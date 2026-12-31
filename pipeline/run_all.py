#!/usr/bin/env python3
"""Run the whole pipeline in order. `python run_all.py --help` for options.

    step 1  catalogue        enumerate every TV programme
    step 2  subtitles        check each one's latest episode for a vtt track
    step 3  rights           ask RTP's rights service about each subtitled title
    step 5a dataset --draft  decide sections (tells step 4 what to fetch)
    step 4  synopses         show-level descriptions for series/recurring strands
    step 5b dataset          merge seasons, fold in rights + synopses
    step 5c zigzag           link kids rows to RTP Play Zig Zag where that works
    step 6  translate        English titles and descriptions (cached)
    step 5c coverage         captions on how many of the last 10 episodes
    step 6b grace            keep titles 28 days after captions were last seen
    step 5d classify         AI suggestion for new titles: Portuguese-made or not
    step 5e auto-place       a new, unreviewed title that looks foreign starts in the foreign section
    step 7  render           index.html + csv

Every step is resumable and caches its HTTP calls, so re-running after a failure
is cheap. Resuming also means a step skips anything its output file already
holds, so a weekly rebuild must start without the uncommitted working files
(weekly_local.sh clears them; issue #73). A full cold run takes about 30 minutes of mostly-waiting on GitHub
Actions at the default politeness settings (about 2 hours from a home
connection in September 2026).
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import os
import socket
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [
    ("catalogue", [sys.executable, "step01_catalogue.py"]),
    ("subtitles", [sys.executable, "step02_subtitles.py"]),
    ("rights", [sys.executable, "step03_rights.py"]),
    ("sections (draft)", [sys.executable, "step05_dataset.py", "--draft-only"]),
    ("synopses", [sys.executable, "step04_synopses.py"]),
    ("dataset", [sys.executable, "step05_dataset.py"]),
    ("zigzag links", [sys.executable, "step05b_zigzag.py"]),
    ("episode coverage", [sys.executable, "step05c_coverage.py"]),
    ("translate", [sys.executable, "step06_translate.py"]),
    ("grace period", [sys.executable, "step06b_grace.py"]),
    ("classify", [sys.executable, "step05d_classify.py", "--optional"]),
    ("auto-place", [sys.executable, "step05e_autoplace.py"]),
    ("render", [sys.executable, "step07_render.py"]),
]


API_STEPS = {"translate": "api.anthropic.com", "classify": "api.anthropic.com"}


def wait_for_network(host: str, limit: float) -> None:
    """Before an API step: wait up to `limit` seconds for `host` to accept a connection
    (the Mac may just have woken up). A plain connection test: this Python may lack the
    certificates for an HTTPS check (it did on Jim's Mac, issue #73)."""
    t0 = time.time()
    while True:
        try:
            socket.create_connection((host, 443), timeout=10).close()
            return
        except OSError as e:
            if time.time() - t0 > limit:
                print(f"no network: {host} unreachable for {limit:.0f}s ({e}); carrying on", flush=True)
                return
            if time.time() - t0 < 1:
                print(f"waiting for the network ({host} unreachable: {e})", flush=True)
            time.sleep(30)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", default="", help="start at this step name")
    ap.add_argument("--no-translate", action="store_true", help="skip the API translation step")
    args = ap.parse_args()

    started = not args.start
    for name, cmd in STEPS:
        if not started:
            started = name.startswith(args.start)
            if not started:
                continue
        if args.no_translate and name == "translate":
            cmd = cmd + ["--no-api"]
        if args.no_translate and name == "classify":
            cmd = cmd + ["--no-api"]
        print(f"\n=== {name} ===", flush=True)
        if name in API_STEPS and not args.no_translate:
            wait_for_network(API_STEPS[name], float(os.environ.get("RTP_NET_WAIT", "0")))
        t0 = time.time()
        r = subprocess.run(cmd, cwd=ROOT)
        if r.returncode:
            raise SystemExit(f"step '{name}' failed with exit code {r.returncode}")
        print(f"=== {name} done in {time.time() - t0:.0f}s ===", flush=True)


if __name__ == "__main__":
    main()

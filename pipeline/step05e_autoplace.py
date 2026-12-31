#!/usr/bin/env python3
"""Step 5e - a new title that looks foreign starts in the foreign section (#95, decision 0015).

Runs after step 5d (the classifier), so its verdicts are available, and before step 7.
A title that nobody has reviewed yet (not in data/reviewed.json) and is in none of the
hand lists of config/overrides.json is moved when it looks foreign: RTP tags it
"Séries Estrangeiras", or the classifier's verdict in data/classify.json is "foreign".
Portuguese TV series and Portuguese films go to Foreign-language fiction, Documentaries
(Portugal) goes to International documentaries. "Cinema Internacional" alone, a verdict
of "unsure" or "portuguese", and every other section (kids, nature, ...) change nothing.

A moved row gets `auto = {"from": <old section>, "why": <reason>}` so the weekly review
issue can list it and ask Jim to confirm. Without a reviewed.json nothing moves.
Offline: no network, no API key.

    python step05e_autoplace.py             # place titles, rewrite data/dataset.json
    python step05e_autoplace.py --dry-run   # only print what would move
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from common import load_json, log, save_json
from step05d_classify import cache_key

FOREIGN_TAG = "Séries Estrangeiras"
TARGET = {"series": "foreign", "film": "foreign", "docs": "intl"}
CONFIG = Path(__file__).resolve().parent / "config" / "overrides.json"
HAND_LISTS = ("foreign_fiction", "international_documentary", "language_and_literature", "confirmed_portuguese")


def pid(url: str) -> str | None:
    m = re.search(r"/play/(?:zigzag/)?p(\d+)/", url or "")
    return m.group(1) if m else None


def pids(row) -> set[str]:
    return {p for p in (pid(u) for u in [row["u"]] + [m["u"] for m in row.get("more", [])]) if p}


def verdict_for(row, cache: dict) -> dict | None:
    """The classifier's entry for the row's main link: exact description, else the latest dated."""
    p = pid(row["u"])
    if not p:
        return None
    exact = cache.get(cache_key(p, row.get("x", "")))
    if exact:
        return exact
    entries = [c for c in cache.values() if c.get("pid") == p]
    return max(entries, key=lambda c: c.get("date") or "") if entries else None


def has_foreign_tag(row, subs: dict) -> bool:
    want = FOREIGN_TAG.strip().lower()
    return any(str(t).strip().lower() == want
               for p in pids(row) for t in (subs.get(p) or {}).get("collections", []))


def auto_place(rows, ov, reviewed, cache, subs) -> list:
    """Move unreviewed, unlisted rows that look foreign; return the moved rows."""
    hand = set()
    for name in HAND_LISTS:
        hand |= {str(p) for p in (ov.get(name) or [])}
    moved = []
    for r in rows:
        old = r.pop("auto", None)
        # a row this step already moved (on an earlier run over the same file) is judged
        # again from the section it came from, so running the step twice changes nothing
        src = old["from"] if old and old.get("from") in TARGET and r["s"] == TARGET[old["from"]] else r["s"]
        if src not in TARGET or reviewed is None:
            continue
        ids = pids(r)
        if ids & reviewed or ids & hand:
            continue
        reasons = []
        if has_foreign_tag(r, subs):
            reasons.append(f'RTP tags it "{FOREIGN_TAG}"')
        v = verdict_for(r, cache)
        if v and v.get("verdict") == "foreign":
            reasons.append(f"AI says foreign: {v.get('reason', '')}")
        if not reasons:
            continue
        r["auto"] = {"from": src, "why": "; ".join(reasons)}
        r["s"] = TARGET[src]
        moved.append(r)
    return moved


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="print what would move; write nothing")
    args = ap.parse_args()

    rows = load_json("dataset.json") or []
    if not rows:
        raise SystemExit("run steps 1-6 first")
    rev = load_json("reviewed.json")
    reviewed = {str(p) for p in (rev or {}).get("pids", [])} if rev is not None else None
    cache = load_json("classify.json") or {}
    subs = load_json("subtitles.json") or {}
    ov = json.loads(CONFIG.read_text(encoding="utf-8"))

    moved = auto_place(rows, ov, reviewed, cache, subs)
    if args.dry_run:
        for r in moved:
            print(f"{r['n']} (pid {pid(r['u'])}): {r['auto']['from']} -> {r['s']}: {r['auto']['why']}")
        print(f"{len(moved)} title(s) would be placed automatically")
        return
    rows.sort(key=lambda o: (o["s"], -int(o["dk"] or 0)))
    save_json("dataset.json", rows)
    log(f"auto-place: {len(moved)} title(s) placed automatically"
        + (f" ({', '.join(r['n'] for r in moved)})" if moved else ""))


if __name__ == "__main__":
    main()

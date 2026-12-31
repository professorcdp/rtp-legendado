#!/usr/bin/env python3
"""Compare this run's list with the previous run's, for the weekly workflow.

    python report_changes.py PREVIOUS.json --out changes.md

Reads data/dataset.json (this run) and PREVIOUS.json (the dataset committed by
the last run, or the September snapshot the first time). Writes a Markdown
summary of added, removed and renamed titles, with a reminder to check new
titles for foreign-language ones, and prints `changed=true|false` for GitHub
Actions (renames alone don't count as a change).

"Added" is measured against data/reviewed.json, the baseline of programme ids
already reviewed for language (decision 0009), not against the previous run, so
a title is listed in every review issue until a review commit marks it reviewed
(tools/mark_reviewed.py). Removed and renamed titles are measured against the
previous run. Without a baseline file, "added" falls back to the previous run.

Rows are matched by RTP program id (pid), not by title: a row matches if it
shares any pid (its main link or a merged season) with a row in the other list.
The title shown is often the latest episode's, so it can change from week to
week while the program stays the same (issue #20).

Exits with an error if this run's list is much shorter than the previous one
(under --min-ratio of it), which usually means RTP had a bad day rather than
that half the catalog vanished. Also exits with an error if more than
--max-same-desc titles share one description, which means a scraping step has
picked up page furniture (in October 2026 RTP's menu text landed on 200 rows),
or if the Portugal-only count is zero or under --min-pt-ratio of the previous
list's, which means the fileKey markup has probably changed. The workflow then
stops before publishing.

Each added title in the Portuguese series, films and documentaries sections
carries the AI suggestion from step05d_classify.py (data/classify.json), e.g.
"AI suggests: foreign – US film". A title that looks foreign (RTP's "Séries
Estrangeiras" tag or a "foreign" verdict) and is not yet reviewed has already been
placed in the foreign section by step05e_autoplace.py (#95, decision 0015); its line
says "placed automatically" and why, and asks Jim to confirm. Other suggestions
("unsure", "Portuguese") move nothing.

Also prints `untranslated=N` (rows missing an English title or description)
and adds that count to the summary.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from common import DATA
from step05d_classify import CONFIG, cache_key

SECTION_NAMES = {
    "series": "Portuguese TV series", "film": "Portuguese films", "fun": "Comedy & entertainment",
    "lang": "Language & literature", "stage": "Theater", "docs": "Documentaries (Portugal)",
    "nature": "Nature & science", "mag": "Magazines & reportage", "food": "Food",
    "kids": "Kids & animation", "music": "Music & concerts",
    "intl": "International documentaries", "foreign": "Foreign-language fiction",
}
# Sections where a foreign-language title could be hiding (see GOTCHAS.md). Nature & science is
# a mix of Portuguese-made and acquired documentaries by design (decision 0010).
CHECK_SECTIONS = {"series", "film", "docs"}


def pid(url: str) -> str:
    m = re.search(r"/play/(?:zigzag/)?p(\d+)/", url)
    return m.group(1) if m else "?"


def pids(r) -> set[str]:
    """Real program ids only; a link without an id contributes nothing."""
    found = {pid(u) for u in [r["u"]] + [m["u"] for m in r.get("more", [])]}
    found.discard("?")
    return found


def match(rows, others) -> dict[int, dict]:
    """For each row (by index), the row in `others` sharing a pid with it, if any."""
    by_pid = {p: o for o in others for p in pids(o)}
    out = {}
    for i, r in enumerate(rows):
        hit = next((by_pid[p] for p in sorted(pids(r)) if p in by_pid), None)
        if hit is not None:
            out[i] = hit
    return out


def line(r) -> str:
    return f"- **{r['n']}** ({SECTION_NAMES.get(r['s'], r['s'])}, pid `{pid(r['u'])}`): {r['u']}"


def auto_note(r) -> str:
    """' · placed automatically …' for a row step05e_autoplace.py moved, or ''."""
    a = r.get("auto")
    if not a:
        return ""
    return (f" · **placed automatically** in {SECTION_NAMES.get(r['s'], r['s'])} "
            f"(would be {SECTION_NAMES.get(a['from'], a['from'])}): {a['why']}. Please confirm.")


def suggestion(r, cache: dict, confirmed: dict) -> str:
    """' · AI suggests: …' for a title in a checked section, or ''."""
    if r["s"] not in CHECK_SECTIONS:
        return ""
    p = pid(r["u"])
    if p in confirmed:
        return " · confirmed Portuguese"
    c = cache.get(cache_key(p, r["x"])) or next((c for c in cache.values() if c.get("pid") == p), None)
    if not c:
        return " · AI suggests: (not classified yet)"
    label = {"portuguese": "Portuguese"}.get(c["verdict"], c["verdict"])
    return f" · AI suggests: **{label}** – {c['reason']}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("previous")
    ap.add_argument("--out", default="changes.md")
    ap.add_argument("--min-ratio", type=float, default=0.7)
    ap.add_argument("--max-same-desc", type=int, default=15)
    ap.add_argument("--min-pt-ratio", type=float, default=0.5)
    args = ap.parse_args()

    new = json.loads((DATA / "dataset.json").read_text(encoding="utf-8"))
    old = json.loads(Path(args.previous).read_text(encoding="utf-8"))
    if len(new) < args.min_ratio * len(old):
        raise SystemExit(f"this run found {len(new)} titles, against {len(old)} last time; "
                         f"too big a drop to publish (limit {args.min_ratio:.0%})")

    desc, n = (Counter(r["x"] for r in new if r["x"]).most_common(1) or [("", 0)])[0]
    if n > args.max_same_desc:
        raise SystemExit(f"{n} titles share the same description ({desc[:80]!r}…); "
                         f"a scraping step is probably broken, so not publishing")

    new_pt = sum(1 for r in new if r.get("pt"))
    old_pt = sum(1 for r in old if r.get("pt"))          # 0 for the September snapshot (no `pt` field)
    if new_pt == 0 or (old_pt and new_pt < args.min_pt_ratio * old_pt):
        raise SystemExit(f"{new_pt} titles have a Portugal-only license, against {old_pt} last time; "
                         f"the fileKey check is probably broken, so not publishing")

    untranslated = sum(1 for r in new if not r.get("ne") or (r["x"] and not r.get("xe")))

    new_to_old, old_to_new = match(new, old), match(old, new)
    # a row kept in its grace period is never new; it is listed under "Not seen with captions" instead
    reviewed = set((json.loads((DATA / "reviewed.json").read_text(encoding="utf-8")) or {}).get("pids", [])) \
        if (DATA / "reviewed.json").exists() else None
    if reviewed is not None:                        # everything not yet reviewed (decision 0009)
        added = sorted((r for r in new if not r.get("grace") and not pids(r) & reviewed), key=lambda r: (r["s"], r["n"]))
    else:
        added = sorted((r for i, r in enumerate(new) if i not in new_to_old and not r.get("grace")),
                       key=lambda r: (r["s"], r["n"]))
    # titles step 6b found pulled by RTP (empty video key, no episodes listed; #50)
    pulled_pids = {pid(r["u"]) for r in json.loads((DATA / "pulled.json").read_text(encoding="utf-8"))} \
        if (DATA / "pulled.json").exists() else set()
    gone = [r for i, r in enumerate(old) if i not in old_to_new]
    by_rtp = sorted((r for r in gone if pids(r) & pulled_pids), key=lambda r: (r["s"], r["n"]))
    removed = sorted((r for r in gone if not pids(r) & pulled_pids), key=lambda r: (r["s"], r["n"]))
    renamed = sorted(((o, r) for i, r in enumerate(new) if (o := new_to_old.get(i)) and o["n"] != r["n"]),
                     key=lambda t: (t[1]["s"], t[1]["n"]))
    # Titles kept for 28 days after their captions were last seen (step06b_grace.py, #21). They
    # are still published, so they count in the totals and the guards above, and only count as
    # removed once they actually drop.
    grace = sorted((r for r in new if r.get("grace")), key=lambda r: (r["grace"], r["s"], r["n"]))
    newly_grace = [r for i, r in enumerate(new) if r.get("grace") and not (new_to_old.get(i) or {}).get("grace")]

    md = [f"Weekly rebuild on {date.today().isoformat()}: {len(old)} → {len(new)} titles, "
          f"{len(added)} added, {len(removed)} removed, {len(by_rtp)} removed by RTP, {len(renamed)} renamed, "
          f"{len(grace)} kept without captions this week. "
          f"{untranslated} title(s) still without English.", ""]
    if untranslated:
        md += [f"**{untranslated} title(s) have no English yet.** If the run had an API key, the "
               "translation step failed for them (see the run's log); they are retried next run.", ""]
    to_check = [r for r in added if r["s"] in CHECK_SECTIONS]
    cache = json.loads((DATA / "classify.json").read_text(encoding="utf-8")) if (DATA / "classify.json").exists() else {}
    confirmed = json.loads(CONFIG.read_text(encoding="utf-8")).get("confirmed_portuguese", {})
    n_auto = sum(1 for r in added if r.get("auto"))
    if added:
        md += [f"### Added ({len(added)}): please check for foreign-language titles", "",
               "Every published title not yet reviewed (since the last review commit), however many "
               "rebuilds ago it appeared. Closing this issue: run `python tools/mark_reviewed.py --issue N` "
               "in the review commit.", "",
               "New titles are already published. RTP labels every Portuguese text track the same way (captions and translated subtitles alike), so "
               "foreign-language fiction and international documentaries can't be told apart automatically. "
               f"Look through the {len(to_check)} new title(s) in Portuguese series, films and documentaries "
               "below (Nature & science mixes Portuguese and acquired documentaries by design, decision 0010). "
               "Each shows an AI suggestion. Titles marked \"placed automatically\" looked foreign (RTP's "
               "\"Séries Estrangeiras\" tag or the AI's verdict) and are already in the foreign section: "
               f"{n_auto} of the {len(added)} added titles were placed automatically. To confirm one, add its pid to "
               "`foreign_fiction` or `international_documentary` in `pipeline/config/overrides.json`. "
               "If one is in fact Portuguese, add it to `confirmed_portuguese`, and it returns to its "
               "Portuguese section at the next rebuild (marking this issue reviewed without listing it "
               "has the same effect). The other AI suggestions (\"unsure\", \"Portuguese\") move nothing: "
               "for any of those that aren't Portuguese-made, add the pid to `foreign_fiction` or "
               "`international_documentary`; the next weekly run (or a manual run of the workflow) moves them "
               "to the right section.", ""] + \
              [line(r) + auto_note(r) + suggestion(r, cache, confirmed) for r in added] + [""]
    if removed:
        md += [f"### Removed ({len(removed)})", ""] + [line(r) for r in removed] + [""]
    if by_rtp:
        md += [f"### Removed by RTP ({len(by_rtp)})", "",
               "RTP has pulled these: the player has no video and the program page lists no episodes. "
               "Dropped at once rather than kept in the grace period. No action needed.", ""] + \
              [line(r) for r in by_rtp] + [""]
    if grace:
        md += [f"### Not seen with captions since … ({len(grace)})", "",
               "Still listed, marked \"captions last confirmed <date>\": their newest episode has no captions. "
               "Each drops off 28 days after that date unless captions come back. No action needed.", ""] + \
              [f"- **{r['n']}** ({SECTION_NAMES.get(r['s'], r['s'])}): not seen with captions since {r['grace']}"
               + (" (new this week)" if r in newly_grace else "") for r in grace] + [""]
    if renamed:
        md += [f"### Renamed ({len(renamed)})", "",
               "Same program, new title (usually the latest episode's). No action needed.", ""] + \
              [f"- renamed: **{o['n']}** → **{r['n']}** ({SECTION_NAMES.get(r['s'], r['s'])}, "
               f"pid `{pid(r['u'])}`): {r['u']}" for o, r in renamed] + [""]
    Path(args.out).write_text("\n".join(md), encoding="utf-8")

    print(md[0], file=sys.stderr)
    print(f"changed={'true' if (added or removed or by_rtp or newly_grace) else 'false'}")
    print(f"untranslated={untranslated}")


if __name__ == "__main__":
    main()

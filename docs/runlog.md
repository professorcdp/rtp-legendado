# Runlog

Newest entries at the bottom. One entry per working session.

Format:
## YYYY-MM-DD
- **Did:** what changed
- **Issues:** #numbers touched, opened, or closed
- **Next:** what the next session should pick up
- **Notes:** anything surprising, blocked, or worth remembering

---

## 2026-10-09
- **Did:** Adopted the 2nd brain workflow. Moved the repo from jamminalley/rtp-legendado to the professorcdp org (Jim ran the transfer himself, because Claude Code's safety check blocked it). The site now lives at https://professorcdp.github.io/rtp-legendado/. Created a public forwarding repo at jamminalley/rtp-legendado (index.html and 404.html redirect to the new address, keeping path, query and #anchor) so the link already shared with students keeps working. Connected this folder to the moved repo. Filled in PROJECT.md from the README, created the issue labels, and recorded decision 0001.
- **Issues:** opened #3 (how long to keep the forwarding site)
- **Next:** Decide how and how often to refresh the list. The build process isn't in the repo yet.
- **Notes:** The repo is public, so CLAUDE.md, PROJECT.md and docs/ are visible to anyone. Keep anything private out of them.

## 2026-10-09 (weekly rebuild, in progress)
- **Did:** Copied the rebuild pipeline from rtp-legendado-pipeline.zip into `pipeline/`. Smoke test on GitHub Actions passed: RTP answers GitHub's machines and placed them in Spain; all 765 September links were re-read with 0 errors (#4, closed). Portugal-only flag vs the September Spain check: 93.6% agreement, flag unchanged since September (#5). Ported the Claude Design look into `pipeline/templates/` and rewrote `step07_render.py` to produce it; step 5 now records the Portugal-only flag. Showed Jim a side-by-side preview built from September data.
- **Issues:** opened #4–#9 (one per step); closed #4.
- **Next:** Jim's OK on the rebuilt page, then publishing from GitHub Actions (#7) and the weekly workflow (#8).
- **Notes:** The zip's workflow ran its smoke test before step 1, so it would always have failed; the new smoke test runs step 1 on one small category first. Without an API key, step 6 would have blanked every English translation; the plan is to seed the translation cache from the September snapshot.

## 2026-10-09 (review)
- **Reviewed:** d8738fe..e8e638b plus uncommitted template and step05/step07 changes (latest commit e8e638b)
- **Verdict:** Mostly sound. Nothing must be fixed now; two things to settle before the weekly rebuild is built.
- **Findings (by rank):**
  - Should fix:
    - a) Weekly rebuild would never drop vanished programmes or re-check existing ones if data/*.json state files are committed between runs (step01 only adds; step02/step03 skip "done" entries). Also pipeline/data/dataset.json is an untracked hand-made file that git add -A would commit.
    - b) Template footer claims "The list is rebuilt every week" before any weekly workflow exists (templates/page_body.html line 37).
    - c) Docs out of sync: issue #4 references docs/decisions/0002-automatic-weekly-rebuild.md, which doesn't exist; runlog has no entry for the pipeline session; PROJECT.md still says the build process isn't in the repo.
    - d) gh is logged in as jamminalley (personal account per decision 0001) on a business-stamped project; confirm this is intended and note it in PROJECT.md.
    - e) No automated tests; suggest a small test running steps 5 and 7 against snapshot/dataset-2026-09-11.json and checking row/section/pt counts.
  - Could fix:
    - f) Hard-coded "1 in 12" in page_body.html line 35 and the 6268 fallback in step07_render.py line 128 will go stale.
    - g) Port lost accent-insensitive search (page_body.html lines 48-52) and the rule hiding English titles identical to the Portuguese one (step07_render.py lines 104-105).
    - h) smoke.yml lines 64-65 re-run the one-off check_pt_only.py comparison on every smoke test (765+ requests to RTP each time).
- **Fixed:**
  - a) Decided the weekly run starts from fresh state: `pipeline/.gitignore` now excludes every `data/*.json` except `dataset.json` (the published list, for comparison) and `translations.json` (keyed by content hash). Recorded in decision 0002. Deleted the hand-made `pipeline/data/dataset.json` (it was preview data built from the September snapshot, not step 5 output).
  - b) Footer reverted to "Treat this as a snapshot."; #8 notes to restore the weekly wording once the schedule is live.
  - c) Wrote docs/decisions/0002-automatic-weekly-rebuild.md, added this session's runlog entry, and updated PROJECT.md.
  - d) Noted in PROJECT.md that the professorcdp org owns the repo and work is done as jamminalley, an org admin. Marked as inferred; Jim to confirm.
  - h) Removed check_pt_only.py from smoke.yml; the script is now marked as a one-off to run by hand.
- **Deferred:** e) #10 (chore, priority: next); f) #11 (chore, priority: later); g) #12 (chore, priority: later).

## 2026-10-10 (weekly rebuild goes live)
- **Did:** Jim approved the rebuilt page. Switched GitHub Pages to publish from GitHub Actions (`.github/workflows/site.yml`); a watcher polling every 3s across the switch saw no downtime, and the first deploy was byte-identical to the old site. Built the weekly workflow (Mondays 04:17 UTC): compares with the previous run's committed list, opens a review issue when titles change, uses claude-sonnet-5-5 or `--no-translate` without a key, RTP_WORKERS 4. Seeded translations from the September snapshot. First manual run (no translations) published broken descriptions on 200 rows and mis-sectioned 49 nature titles because RTP's pages changed (SVG `<path>` matched the paragraph pattern; collection heading now uses `&uacute;`; keywords format changed). Jim chose not to roll back (only two people know the URL). Fixed step02/04/05, added publish guards (no publishing if more than 15 titles share a description or the list shrinks below 70%), re-ran: 664 titles live, 61 nature, 241 Portugal-only, 612 English titles, 562 English descriptions. Restored the "rebuilt every week" footer line.
- **Issues:** closed #5, #6, #7, #8, #9; #13 opened by the workflow (52 added, 37 removed titles to review for foreign-language ones).
- **Next:** Jim adds the `ANTHROPIC_API_KEY` Actions secret (then run the workflow by hand to translate the 101 missing descriptions). Review #13. Then #10 (tests).
- **Notes:** A full rebuild took 31 minutes, not the ~2 hours the pipeline docs predicted. The HTTP cache made the same-day re-run take 7 minutes. RTP placed GitHub's machine in Spain both times.

## 2026-10-10 (translations on)
- **Did:** Jim added the `ANTHROPIC_API_KEY` Actions secret. Ran the workflow by hand with translations: 101 titles and descriptions translated (claude-sonnet-5-5); live page now has English on all 664 titles and all 663 descriptions. Spot-checked new translations; they read well.
- **Issues:** none opened or closed.
- **Next:** Review #13 for foreign-language titles. Then #10 (tests).

## 2026-10-10 (review)
- **Reviewed:** e8e638b..5d25b91 (latest commit 5d25b91)
- **Verdict:** Sound overall; nothing must be fixed now, but two silent-failure gaps should be closed before the first scheduled Monday run.
- **Findings (by rank):**
  - Should fix:
    - a) No guard for the Portugal-only flag collapsing to zero if RTP changes the fileKey markup (pipeline/step05_dataset.py line 150; guards in pipeline/report_changes.py lines 60-66 don't cover it).
    - b) Translation API failures are swallowed (pipeline/step06_translate.py lines 121-122); new titles publish without English and the workflow stays green.
    - c) Page loads the Inter font from Google (pipeline/templates/page_head.html lines 3-5) while the colophon (page_body.html line 39) and PROJECT.md say "no dependencies, no tracking". Pre-dates this range.
    - d) Repo root is stale: root index.html and rtp-play-legendado.csv are the September files; README.md lines 11-17 describe the September list and the removed "SEM DIREITOS" filter; site.yml lines 139-140 fallback is dead code.
  - Could fix:
    - e) gh issue create (site.yml line 108) failing would block the deploy job even though the list is already committed.
    - f) "about 2 hours" is stale in site.yml lines 3 and 18, docs/decisions/0002 line 35 and run_all.py line 14 (real time about 31 minutes).
    - g) GitHub disables scheduled workflows after 60 days of repo inactivity; unclear whether bot commits count. Note it in GOTCHAS.md.
- **Fixed:**
  - a) report_changes.py refuses to publish if the Portugal-only count is 0 or under 50% of the previous list's. Tested: with every row's flag zeroed, it exits with an error; normal runs pass.
  - b) step06 counts failed batches and prints a `::warning::`; report_changes.py outputs the untranslated count and adds it to the review issue; site.yml warns when rows lack English after a run with a key, and opens the review issue in that case even if no titles changed. Tested with a deliberately invalid key on a scratch copy.
  - e) The review-issue step now has `continue-on-error`, so a failure there can't block publishing.
  - f) Timing updated to about 30 minutes in site.yml, decision 0002, run_all.py, pipeline/README.md and GOTCHAS.md.
  - g) GOTCHAS.md notes the 60-day rule and how to re-enable the schedule.
- **Deferred:** c) #14 (chore, priority: next); d) #15 (chore, priority: next).
- Also noted: no automated tests (#10 still open); the reviewer could not run the pipeline locally (requests not installed).

## 2026-10-10 (new-title review)
- **Did:** Reviewed the 28 new titles from #13 in series/films/documentaries/nature with Jim, using RTP's collection tags, descriptions and episode slugs (the .vtt sound-cue counts were near zero for everything, Portuguese-made included, so not a useful signal any more). Jim confirmed all: added 4 to `foreign_fiction` (Dalíland, O Caloiro, Cry Macho, A Febre), 11 to `international_documentary`, and a Brazilian Portuguese note for Bye Bye Brasil. Re-ran the workflow; the live page shows all 16 in the right sections.
- **Issues:** closed #13; opened #16 (per-title notes such as "Brazilian Portuguese" are in the data but never shown on the page or in the CSV).
- **Next:** #14 (Google font vs "no tracking") and #15 (stale repo root), both waiting on Jim's choice; #16; #10 (tests).

## 2026-10-11 (notes, font, tidy-up)
- **Did:** #16: added `page_notes` to overrides.json (Jim approved: Brazilian Portuguese ×3, Much Crioulo, Partly in English); shown as a lavender tag beside the title and in a new CSV "Note" column; the two daily soap/sitcom notes stay data-only. #14: embedded Inter (variable, Latin subset, OFL) in the page instead of loading it from Google; page 726 KB → 796 KB; checked in a browser that Inter loads and nothing outside the page is requested. #15: removed the September root index.html and CSV, removed the dead fallback in site.yml, rewrote README.md, updated METHOD.md and PROJECT.md. Ran the rebuild; live page checked (tags, font, CSV Note column, og.png, old jamminalley link).
- **Issues:** closed #14, #15, #16. The rebuild opened #17 (4 new titles to review).
- **Next:** Review #17. Then #10 (tests), #11, #12 when convenient.

## 2026-10-11 (new-title review)
- **Did:** Closed #17: Catatuas-Negras em Risco de Vida (17264) added to `international_documentary` (RTP2 nature doc about Western Australia); Uma Abelha na Chuva (9155) stays Portuguese. Rebuilt; live page shows it under International documentaries.

## 2026-10-14 (new-title review)
- **Did:** Closed #18: Beautiful Wedding (17253) → `foreign_fiction`, Expedição Quebeque-Labrador (16492) → `international_documentary`, A Ferro e Fogo (17310) stays Portuguese. Rebuilt; live page shows both in their new sections. The rebuild found further changes and opened #19.

## 2026-10-15 (compare by pid)
- **Did:** Fixed #20: `pipeline/report_changes.py` now matches this week's and last week's rows by RTP programme id (any shared pid, including merged seasons) instead of by title, and lists title changes under "Renamed" (renames alone don't open a review issue). Tested on the 12 Oct vs 14 Oct lists (c96be96 → b3ddaf7): A Minha Lancheira (17159) now shows as renamed; 1 added, 7 removed, 1 renamed.
- **Issues:** closed #20. Open: #21 (grace period, needs Jim's decision), #10, #11, #12, #3.

## 2026-10-15 (phone layout)
- **Did:** Fixed #22: on screens up to 640px the pinned bar is now one row (search + "Sections ▾"); the chips and the two checkboxes drop down as a panel that closes on a chip, a tap outside or Escape; section headings land just below the bar. Desktop unchanged (measured against the previous page). Jim approved phone-width screenshots; published with the workflow's publish mode and tested on the live site with a scripted Chrome at 412px.
- **Issues:** closed #22.
- **Next:** Jim to try it on his Pixel 8. Open: #21 (needs Jim's decision), #10, #11, #12, #3.

## 2026-10-17 (spelling, copyright, custom domain prep)
- **Did:** #23: American spelling in reader-facing text (page template, section labels, CSV header now "Program" and "Portugal-only license", review-issue text, README, PROJECT): program(s), license, catalog, Theater, labeling. The `#theatre` anchor id is unchanged so existing links keep working; step05/METHOD/GOTCHAS left as internal. #24: footer now reads "© {year} Jim Ranalli / Professor CDP. Program descriptions © RTP – Rádio e Televisão de Portugal; this page only links to their pages." with the year from the build date. #25: made the site address one setting (`SITE_URL` in site.yml, read by step07, which also writes a CNAME file for a custom domain); decision 0003 records the switch-over order.
- **Not done, deliberately:** did not set the custom domain on Pages or repoint the jamminalley forwarding site. Setting it makes GitHub redirect the current address to legendado.professorcdp.com straight away, which would take the site offline until the DNS record exists. No workflow run: the spelling and copyright changes go live with the next run (scheduled Monday 19 Oct), which still uses the github.io address.
- **Issues:** opened #23, #24, #25; closed #23, #24. #25 waits on Jim's DNS record.
- **Next:** Jim adds DNS (CNAME, host `legendado`, value `professorcdp.github.io`); then follow the steps in decision 0003.

## 2026-10-18 (custom domain live)
- **Did:** Jim added the DNS record in Squarespace Domains (professorcdp.com is managed there, reached from the Workspace Admin console via Manage domains → View details; Google's name servers): CNAME `legendado` → `professorcdp.github.io`. It resolved within a minute. Followed decision 0003: set the custom domain on Pages, switched `SITE_URL` to https://legendado.professorcdp.com and published (this also put #23's spelling and #24's copyright line live), certificate issued straight away, turned on Enforce HTTPS, and pointed the jamminalley forwarding site straight at the new domain. Checked in a browser: jamminalley.github.io/rtp-legendado (with query and #anchor), professorcdp.github.io/rtp-legendado and http:// all land on https://legendado.professorcdp.com/; the old jamminalley CSV link downloads the current CSV from the new address.
- **Issues:** closed #25.
- **Next:** Open: #21 (needs Jim's decision), #10, #11, #12, #3.

## 2026-10-18 (American spelling in translations)
- **Did:** Fixed #26: the translation prompt now asks for American spelling, and `americanize()` in step06 converts new, cached and September-seeded translations (whole words, case kept; the official name "Centre for Ecology, Evolution and Environmental Changes" is left alone). Converted the saved translations without re-translating: 95 of 761 cache entries, 82 rows of dataset.json. "dialogue" and "archaeology" left as they are (standard in American English too). Published (render only); live page has no programme/licence/catalogue in any English text.
- **Issues:** closed #26.

## 2026-10-18 (review)
- **Reviewed:** 5d25b91..9b6977d (latest commit 9b6977d)
- **Verdict:** Sound. Nothing must be fixed; two things worth tidying before building further on the spelling converter and the comparison logic.
- **Findings (by rank):**
  - Should fix:
    - a) americanize() in pipeline/step06_translate.py lines 81-97 rewrites proper names ("Labour Party" → "Labor Party", "Lincoln Centre" → "Lincoln Center"); only one name is protected. No damage found in today's 660 rows.
    - b) No automated tests for report_changes.py (added/removed/renamed and the three guards) or americanize(); verified by hand only.
  - Could fix:
    - c) Site address duplicated: SITE_URL in .github/workflows/site.yml line 31 and the fallback default in pipeline/step07_render.py line 128, though decision 0003 calls it one setting.
    - d) report_changes.py pid() returns "?" for a link without an id, and two such rows would be treated as the same programme; every current row has an id.
    - e) CSV "Note" column was inserted mid-row (step07_render.py lines 208-214), shifting the description columns for anyone using the September column order.
  - Tests run by the reviewer: report_changes.py against b3ddaf7's list (0/0/0, untranslated 0), against a doctored list (1 added, 1 removed, 1 renamed as expected), and with the Portugal-only guard tripped (refused to publish); step07 renders 660 rows with no leftover placeholders and no outside hosts; last six workflow runs succeeded; git history clean of real keys. Phone "Sections" panel not re-checked in a browser this session.
- **Fixed:** none in this session (no Must-fix items).
- **Deferred:** a) #27 (bug, priority: next); b) test cases added as a comment on #10 (no new issue); c) #28 (chore, priority: later); d) #29 (chore, priority: later); e) #30 (chore, priority: later).

## 2026-10-20 (captions, not subtitles)
- **Did:** Fixed #32 and recorded the rule in decision 0004: the page says captions / caption track / captioned for Portuguese-language shows, and keeps subtitles for International documentaries and Foreign-language fiction (translations); the lede explains "captions (same-language subtitles, what RTP calls Português adaptado)"; meta and og:description use both words for search. Also updated the stat label, section blurbs, the review-issue text, README and PROJECT. Published (render only); live page checked: every remaining "subtitle" is one of the allowed uses.
- **Issues:** closed #32; opened #33 (og.png social card still shows the September design and wording).
- **Next:** #27 (spelling converter and proper names), #33, #10.

## 2026-10-20 (titles, social card, Zig Zag, filter default)
- **Did:** #31: with Jim, Beleza Colateral and Sobretudo de Noite (Spanish: *Sobre todo de noche*, not Portuguese as expected) → `foreign_fiction`; Estátua da Liberdade, Vivam os Micróbios!, Austrália Tropical Original, Sozinho num Atol Secreto → `international_documentary`. #33: new og.png drawn by `pipeline/tools/make_og.py` (Claude Design colours, Inter, captions headline, no numbers); Jim approved it. Full rebuild published both. #34: new step `step05b_zigzag.py` links kids rows to RTP Play Zig Zag when the Zig Zag page has its own caption track (Zig Zag returns 200 even for made-up addresses, so a status check isn't enough); 53 of 53 kids rows now link there. #35: Zig Zag's 171 TV programs are all in the weekly sweep; nothing missed. #36: Portugal-only filter unticked by default with a new label (decision 0005); all 662 titles show on load.
- **Issues:** closed #31, #33, #34, #35, #36. The weekly rebuild opened #37 (2026-10-20 review).
- **Next:** #37, then #27.

## 2026-10-20 (section filters, sort, search)
- **Did:** #38: section chips now filter the list to one section, with an "All" chip first, the active chip highlighted, re-tap = All, search always covering every section (with a brief "Searching all sections" note), and the section in the URL hash (#portuguese-tv-series or #series; old section links open that section). Decision 0006. #39: "Newest first | A–Z" switch (A–Z ignores accents, case and a leading article), remembered in localStorage. #12: accent-lenient search; English title line hidden when it repeats the Portuguese (66 rows). Tested locally and on the live site with a scripted Chrome at 1280px and 412px. Published (render only).
- **Issues:** closed #38, #39, #12.
- **Next:** Jim to run /second-opinion in a new chat. Open: #37 (2026-10-20 review), #27, #21, #10, #11, #28, #29, #30, #3.

## 2026-10-20 (review)
- **Reviewed:** bcb7c80..b385383 (latest commit b385383)
- **Verdict:** Sound. Nothing must be fixed; one small robustness gap in the page script is worth closing, and the rest is tidy-ups.
- **Findings (by rank):**
  - Should fix:
    - a) pipeline/templates/page_body.html line 84: decodeURIComponent on the URL hash throws on a malformed hash (e.g. "#100%"); confirmed in Chrome that this aborts the rest of the setup (lines 129-138), leaving the phone "Sections" button dead. Fix: wrap the decode in try/catch and treat failure as "All".
    - b) No automated tests for the page script (filter, sort, search) or step05b_zigzag.py; verified by hand only. Add to #10 as a comment rather than a new issue.
  - Could fix:
    - c) page_body.html lines 91 and 104: every chip tap pushes a history entry, so Back walks through each tap. Reviewer not certain this is unwanted.
    - d) page_body.html lines 77-78: if the Portugal-only box hides every title in the active section, the message reads "Nothing matches . Try a shorter word". Not reachable with today's data.
    - e) step05b_zigzag.py line 8 (and the kids blurb in step07_render.py line 56): the docstring mentions "Also:" season links, which the page stopped showing in f01a5ff; the blurb promises Zig Zag links unconditionally while the step can fall back to /play/.
- **Tests run by the reviewer:** local render of the committed list (662 rows, 53/53 kids links to Zig Zag, no unfilled slots, no outside hosts, byte-identical to the live page; og.png and CSV served); Zig Zag probes (real link has the caption track; made-up episode, made-up program and non-kids program all return 200 "not available" with no track); scripted Chrome at 1280px and 412px (chip filter, re-tap = All, URL hash, search across sections with note, no-match message, Portugal-only box inside a section, A-Z sort and localStorage memory, back button, phone Sections drop-down); malformed-hash load (found item a); secrets scan of the range (clean).
- **Fixed:**
  - a) The hash decode is wrapped in try/catch; a malformed hash means All. Tested in Chrome at 412px with "#100%": no script errors, all 662 rows shown, Sections button opens the panel. Published.
  - e) step05b docstring now says older merged seasons (`more`) are switched though the page no longer lists them; the kids blurb now says the links go to Zig Zag "wherever Zig Zag has the captions".
- **Deferred:** b) test cases added as a comment on #10; c) #40 (chore, priority: later); d) #41 (chore, priority: later).

## 2026-10-20 (new-title review)
- **Did:** Closed #37: Espíritos do Deserto: Os Leões da Costa dos Esqueletos (16774, Namibia's desert lions) → `international_documentary`; Paixão Cigana (17196) checked: an RTP1 documentary series on Portugal's Roma community (Associação Letras Nómadas), so it stays Portuguese. Rebuilt; live page shows both in the right sections; no new review issue.

## 2026-10-20 (azulejo palette)
- **Did:** Fixed #42: restyled the page in the azulejo palette from Jim's NúmerosPT project (decision 0007). Light = cream tile with cobalt lettering, dark = cobalt glaze with cream lettering, gold accent (cobalt in light, gold in dark, as in NúmerosPT). The scheme follows the device; a sun/moon button switches it, remembered in localStorage and applied before first paint. Fonts: Space Grotesk (UI and body) and Instrument Serif (title and section headings), embedded as Latin subsets with their OFL files; Inter removed; step07 now embeds any `{{FONT:file}}` the stylesheet names. Page size 792 KB → 782 KB; no outside requests. Measured contrast in a browser, live: every text pair 6.0:1 or better in both schemes. og.png redrawn in the dark scheme by `pipeline/tools/make_og.py`. Jim approved screenshots (1280px and 412px, both schemes) before publishing.
- **Issues:** closed #42.
- **Next:** Jim to run /second-opinion in a new chat. Open: #27, #21, #10, #11, #28, #29, #30, #40, #41, #3.

## 2026-10-21 (wording)
- **Did:** Fixed #43: removed "comprehensible input" from reader-facing text: page kicker ("For learners of European Portuguese · checked <date>"), Portuguese TV series blurb, social card (og.png regenerated), README and PROJECT. Published (render only); live page checked. The card's kicker and the line under the headline now repeat "for learners of European Portuguese"; left as specified.
- **Issues:** closed #43.

## 2026-10-21 (live chip counts)
- **Did:** Fixed #44: section chip counts (and All) now follow the Portugal-only box and the search, computed in the same render pass that shows and hides rows; each chip counts its own section's matches whichever section is chosen, All is the sum, and a chip at 0 stays, shown in faded ink with a dashed border (still 6.3:1 or better). Tested locally and live at 1280px and 412px: unfiltered = build numbers (662); ticked → 426 = sum; "lisboa" → 26 across 6 sections; clearing restores the originals.
- **Issues:** closed #44.

## 2026-10-22 (notifications)
- **Did:** #45: the weekly "Review the weekly rebuild" issue is now assigned to @jamminalley (so GitHub emails and notifies Jim outside VS Code) and starts with a "What to do" line naming its own number. New `notify-failure` job: if the rebuild or publish fails, it opens "Weekly rebuild FAILED (<date>)" (bug, priority: now, assigned to Jim) with a link to the run, or comments on the one already open from the past week. Tested with a temporary `notify_test` input (now removed): two deliberate failures → one issue, #46 (closed), plus a comment; a forced review run → #47, assigned, "Review issue #47". The live site was unaffected by the failure tests.
- **Issues:** closed #45, #46 (test). #47 left open: today's rebuild found real changes (4 added, 4 removed, 1 renamed), so it is a genuine review.
- **Next:** #47.

## 2026-10-24 (four-week grace period)
- **Did:** Fixed #21 (decision 0008): new step `step06b_grace.py` keeps a title for 28 days after the last rebuild that found captions, with a muted "captions last confirmed <date>" line and its last captioned link; `data/seen.json` (committed by the workflow) remembers last sightings, seeded by `tools/seed_seen.py` from real rebuild commits only (a hand-edit commit on 18 Oct would otherwise have overstated seven dates). Review issue lists kept titles under "Not seen with captions since …" and never counts them as added or removed; guards see the published list. Stats "with a caption track" counts titles captioned now. Tested by replaying the 19/20/22 Oct lists (Leonel das Moscas, Petit, Mouk behaved as expected); full rebuild published: 686 rows, 27 kept (e.g. Petit, last confirmed 22 Oct), 659 captioned now.
- **Issues:** closed #21. Open review issues: #47 (22 Oct) and #48 (24 Oct), both assigned to Jim.
- **Next:** #48 supersedes most of #47; review both in the advisor chat.

## 2026-10-26 (episode coverage, pulled titles)
- **Did:** #49: new step `step05c_coverage.py` checks the last 10 episodes of each non-film title (from RTP's episode feed, /play/bg_l_ep/, oldest first, last page found by probing and bisecting) for the caption track; `data/coverage.json` remembers results. Page shows "Captions on 9 of the last 10 episodes" / "Captions on all 4 episodes" (377 rows); header says "captions checked <date> · rebuilt every Monday"; CSV gains "Recent episodes captioned" at the end. First run: 603 titles in 12 min, 453 all captioned, 150 partly. #50: titles RTP has pulled (empty fileKey and no episodes on the program page) now drop at once instead of being grace-held, and the review lists them under "Removed by RTP". Of the 27 grace-held titles, 19 were pulled; the rerun dropped 21 (incl. A Rainha e a Bastarda) and kept 6. Investigation: RTP's response for p9987 was stable over three uncached fetches; the cache wasn't involved. Also closed #47 and #48 (no changes).
- **Problem and fix:** a rebuild queued behind another checked out the old commit and hit a save clash (run failed, alert #52 fired, site untouched). Runs now check out the newest main at start, and `git pull --rebase -X theirs` keeps the run's own data on any remaining clash.
- **Issues:** closed #47, #48, #49, #50, #51 (superseded), #52. Open: #53 (2026-10-26 review, assigned to Jim).

## 2026-10-27 (tidy)
- **Did:** Closed #53 (superseded by #54) and #54 (O Grito, 15937: RTP1 "Séries nacionais", Portuguese; no changes). #55: the reported duplicate "### Added (1)" was not in the raw issue text, but the list sat under two consecutive headings; merged into one ("### Added (N): please check for foreign-language titles").
- **Issues:** closed #53, #54, #55.

## 2026-10-27 (spelling names, forwarding site)
- **Did:** #27: americanize() keeps proper names: an allow-list (Labour Party, Lincoln Centre, Centre Pompidou, Theatre Royal, …) plus, in descriptions, any British word capitalized mid-sentence; English titles still convert (they are our own translations). Current translations unchanged; the strict rule would have reintroduced British spelling in 11 titles, so titles were exempted. #3: keep the jamminalley forwarding site indefinitely.
- **Issues:** closed #27, #3.

## 2026-10-27 (unreviewed titles, review baseline, AI suggestions)
- **Did:** #56: Jogos de Traições (17167, Reindeer Games) → foreign_fiction; Motel Destino (14889) → Brazilian Portuguese page note; Floresta Selvagem (17322, Westerwald) → international_documentary; full rebuild published, all three confirmed live. #57: `data/reviewed.json` baseline (764 ids) and `tools/mark_reviewed.py`; review issues now list every title not yet reviewed, so nothing is lost between rebuilds (decision 0009). #58: `step05d_classify.py` (claude-sonnet-5-5, low effort, JSON output, server-side fallback on) suggests portuguese/foreign/unsure with a reason, cached in `data/classify.json`; workflow mode `classify`. One-off run: 405 titles, $0.40, 19 foreign (18 acquired nature docs + Ministério do Tempo, a Spanish series) and 38 unsure, posted on #58. Also removed a stray test file committed by mistake.
- **Issues:** closed #56, #57. #58 open, waiting for Jim's confirmation of the suspects; then apply overrides and add suggestions to the weekly review.

## 2026-11-02 (#58: Jim's classification decisions)
- **Did:**
  - **Nature & science stays mixed** (decision 0010). The 18 "foreign" nature flags are dropped, and step05d_classify.py checks only series, films and Documentaries (Portugal).
  - **Ministério do Tempo (13094)** was checked on RTP's page: it is the 2017 Portuguese remake (Iniziomedia, António Capelo and Mariana Monteiro, tagged "Séries Nacionais"). It stays put.
  - **New `confirmed_portuguese` list** in overrides.json. The classifier never asks about the titles on it.
  - **The classifier now reads the credits** on RTP's program page /play/p<pid>/: Título Original, Intérpretes, Realização, Produção, Autoria, RTP labels and "Este conteúdo faz parte de".
  - **Second pass** over the 27 non-nature "unsure" titles, run as classify mode with `recheck_unsure` (run 41441288021): 9.6k input and 1.4k output tokens, $0.03.
    - 19 resolved as Portuguese, now on the confirmed list (20 entries with Ministério do Tempo).
    - 3 look foreign: A Mais Longa Jornada (Spanish), A Ferro e Fogo (South African *Spinners*), A Máscara e as Aldeias (French).
    - 5 still unsure: Bow, Geografia do Descontentamento, Ilhas da Macaronésia, Pólio, Sim Eu Consigo.
  - **Weekly wiring:**
    - run_all runs step05d_classify with `--optional`, which skips it quietly without an API key, and with `--no-api` under `--no-translate`.
    - The rebuild commits classify.json.
    - The review issue shows "AI suggests: **verdict** – reason" (or "confirmed Portuguese") next to each new title in the three checked sections.
    - Nature has been dropped from the review issue's "please check" list.
    - Tested locally with four titles taken out of the baseline.
- **Issues:** #58 stays open, waiting for Jim's call on the 8 titles in the table on #58.
- **Next:** Once Jim confirms, add the foreign ones to `foreign_fiction` or `international_documentary` and the Portuguese ones to `confirmed_portuguese`, rebuild, and close #58.

## 2026-11-02 (Substack link)
- **Did:** Added a link to Jim's Substack article. It sits under the lede ("Read the story of how this list was made →", in the accent color, opening in a new tab), in the footer colophon, and in the README. It is a plain link: no embeds or Substack scripts. Published with a render-only run (41441730560) and checked live at 412px in both schemes: cobalt on cream, gold on cobalt, no sideways scrolling.
- **Issues:** closed #60.

## 2026-11-18 (review catch-up, placeholder title, stats wording)
- **Did:**
  - **Overrides from reviews #59 and #61–#63:**
    - 9 titles to international_documentary, including A Mais Longa Jornada and A Máscara e as Aldeias.
    - 3 titles to foreign_fiction: All The Way Up, Nenhum Anjo, A Ferro e Fogo.
    - Pixote gets the "Brazilian Portuguese" page note.
    - 10 more titles are confirmed Portuguese, bringing that list to 30.
  - **Review baseline:** ran `mark_reviewed.py` for #59, #61, #62 and #63, which added 32 ids (796 in the baseline now).
  - **#64, placeholder title:** "UTILIZAR FICHA" is added to exclude_title_pattern.
    - After the first rebuild the title was still listed, because the grace period re-added it from seen.json. step06b now applies the exclusion pattern to the rows it keeps, and the foreign_fiction / international_documentary overrides too.
    - The first rebuild also left A Máscara e as Aldeias in Portuguese films. RTP files it as fiction, and the "ficcao" rule ran before the override. The international_documentary override now runs right after foreign_fiction.
  - **#65, stats wording:** the band shows "N programs listed" (the same count as the All chip), with "X with captions this week · Y recently captioned" beneath, all counted from the data.
  - **Live check after rebuild 44362576394:**
    - 679 programs listed = All chip; 667 with captions this week + 12 recently captioned.
    - The placeholder is gone and Timor-Leste (17378) remains.
    - All 12 moved titles are in their new sections, and Pixote shows its tag.
- **Issues:** closed #58, #59, #61, #62, #63, #64, #65.
- **Next:** the weekly review as usual. Open "later" items: #10, #11, #28, #29, #30, #40, #41.

## 2026-11-18 ("New this week")
- **Did:** Added a "New this week" filter (#68).
  - **First-seen dates:** seen.json now records `first_seen`: the date each program id first appeared on the published list. It is never reset, so a title that drops off and comes back is not "new". step06b updates it on each rebuild and stamps each row with `fs`, its earliest date.
  - **Seeding:** `tools/seed_first_seen.py` built the dates from the September snapshot plus the 22 weekly rebuild commits, which gives 857 ids.
  - **On the page:**
    - A "New this week (N)" chip comes right after All. It shows titles first seen within 7 days of the build date, grouped under their normal sections, at hash #new, with a live count. It is hidden when N is 0.
    - New rows carry an outlined "New" tag in the accent color, in every view.
    - The CSV has a "First seen" column at the end.
  - **Test with the 16 Nov data:** 8 new, exactly the 8 titles that first appeared in review issue #63, with no returnees among them.
  - **Live check after publish run 44373101498:** 10 new (8 from 16 Nov and 2 from 18 Nov) at 1280px and 412px, in both color schemes. The count follows the search and the Portugal-only box, tapping the chip again returns to All, and there is no sideways scrolling.
- **Issues:** closed #68.

## 2026-11-19 (review #67)
- **Did:** Reviewed the two titles added in #67. Both are Portuguese: José Afonso, Traz Outro Amigo Também (9138) and Vadio (16771). No override changes. Ran `mark_reviewed.py --issue 67` to move the baseline forward.
- **Issues:** closed #67.

## 2026-12-01 (rebuild failure #70)
- **Did:** Re-ran the rebuild by hand (run 46670853681) after the scheduled one failed on 30 Nov (run 46449726469). It failed the same way: step01 got 0 items in every category, with no HTTP errors in the log. The same listing address answers normally from Jim's Mac, so RTP may be blocking GitHub's machines or sending them different pages. Stopped there, as instructed. The live site still shows the 23 Nov list.
- **Issues:** commented on #70 (left open). Opened #71 (chore, priority: next): step01 should exit with "RTP returned an empty catalog" when the total is 0.
- **Next:** decide how to handle RTP refusing GitHub's servers (a question for the advisor chat).

## 2026-12-01 (#70 diagnosis)
- **Did:** Diagnosed #70. No fix attempted.
  - **From Jim's Mac:** step01 (pipeline headers, cache off) returns normal counts: 8,021 programs, 6,484 of them TV. The browser-User-Agent retry wasn't needed.
  - **Temporary workflow `.github/workflows/diagnose-rtp.yml`** (run 46673046416, a GitHub machine in Boydton, Virginia, on Azure) fetched one listing page with the same headers. RTP returned 200 with a 3 KB "Client Challenge" page: a JavaScript bot check (assets under `/_fs-ch-…/`, cookie `_fs_ch_st_…` valid 10 s, served through Varnish), with no listing items.
  - **Conclusion:** RTP now challenges data-center traffic but not Jim's home connection. Because the challenge comes back as 200, step01 sees empty categories (see #71).
  - Findings posted on #70.
- **Next:** decide on a way round this (a question for the advisor chat). Delete diagnose-rtp.yml once #70 is settled.

## 2026-12-01 (weekly rebuild moves to Jim's Mac)
- **Did:** Moved the weekly rebuild to Jim's Mac (decision 0011).
  - **#71:** step01 now stops with "RTP returned an empty catalog or a bot-check page" when it sees a "Client Challenge" page or 0 items in total. Both cases were tested with fake responses.
  - **`pipeline/tools/weekly_local.sh`:**
    - It works in its own copy of the repository (~/Library/Application Support/rtp-legendado/repo, with a venv beside it), so it never touches Jim's project folder.
    - It checks that gh is logged in as jamminalley, and waits for the network.
    - In `--if-due` mode it skips the run if this week's rebuild is already in.
    - It reads the API key from the Keychain (service `rtp-legendado-anthropic`).
    - It runs run_all under caffeinate and the report_changes guards, then commits "Weekly rebuild of the list (date)" (with pulled.json, now tracked) and pushes.
    - It logs to ~/Library/Logs/rtp-legendado.log, and on failure opens or comments on a "Weekly rebuild FAILED" issue.
  - **launchd job `com.professorcdp.rtp-legendado.weekly`:** runs on Mondays at 09:00, and RunAtLoad covers a Mac that was off.
    - The first load failed with "Operation not permitted": macOS blocks background jobs from reading ~/Documents.
    - The job now copies the script from the rebuild's own copy of the repository to $TMPDIR and runs it there.
    - A copy of the plist is in pipeline/tools/.
  - **site.yml:**
    - A pushed rebuild commit triggers render, publish and the review issue. GitHub no longer fetches RTP's catalog.
    - The Monday cron is replaced by a Wednesday check that opens an issue for jamminalley when there has been no rebuild commit in 8 days.
    - The `rebuild` mode is removed and diagnose-rtp.yml is deleted.
  - **Keychain key:** Jim made a new key and added it from the clipboard with `security add-generic-password … -w "$(pbpaste)"`, because pasting into the interactive prompt didn't work.
  - **Test:** a manual run found 8,021 programs (6,484 TV), took 35 minutes and pushed 63aa52e. GitHub published it (run 46751454600) and opened review #72. The live site says "captions checked 01 Dec 2026", with 694 programs listed. The launchd job is loaded: its first start exited 0 with "not due".
- **Issues:** closed #70 and #71. Review issue #72 is open.
- **Next:** review #72. Watch next Monday's run, the first one started by launchd.

## 2026-12-01 (reviews #69 and #72)
- **What changed:**
  - **overrides.json:**
    - international_documentary: 17423 (A Maravilhosa Provença), 17426 (Mulheres Aventureiras de Bicicleta).
    - foreign_fiction: 7049 (Silêncio), 17431 (A Arquiteta), 17432 (Um Dos Rapazes).
    - confirmed_portuguese: 13685 (Alma Viva), 16687 (Grand Tour).
    - All other titles in #72 (which includes all of #69's) are Portuguese or not in a checked section, so they are unchanged.
  - **Applied without a rebuild:** GitHub can't fetch RTP any more, so the five section changes were written straight into the committed dataset.json (only the `s` field of those five rows changed; nothing contacted RTP). A manual "publish" run of the workflow then re-rendered and published it. Next Monday's Mac rebuild applies the same overrides from overrides.json.
  - `tools/mark_reviewed.py --issue 69` and `--issue 72` added 26 ids to reviewed.json, for 824 in the baseline.
- **Issues:** closed #69 and #72.
- **Next:** watch next Monday's run, the first one started by launchd.

## 2026-12-07 (Mac rebuild failed; clean-slate fix, #73)
- **What happened:** the first launchd run (09:00) failed for two reasons.
  - **It reused last week's working files.** The rebuild's own copy kept the uncommitted subtitles.json, rights.json, synopses.json, catalogue.json and dataset_draft.json, so step02 checked 29 programs ("6484 already done"). Steps 1-4 all resume from their own output (step01 even merges in old catalog entries). On GitHub every run started fresh.
  - **The Mac slept mid-run.** The power log shows "Clamshell Sleep" on battery at 09:06 (the lid was closed), so episode coverage took 7,000 s. At 11:03 there was no network: translate failed, the push failed, and the log wrongly said gh wasn't logged in. Nothing was published, so the live site kept the 1 Dec list.
- **Fix (weekly_local.sh, run_all.py):**
  - Each run starts like a fresh checkout. `git clean -fdx -e pipeline/data/cache` clears every uncommitted file except the HTTP cache, and cache entries older than a day are deleted (they expire after 24 h anyway, as on GitHub).
  - `caffeinate -dims -w $$` keeps the Mac awake for the whole script. It can't stop the sleep forced by closing the lid on battery: the run pauses until the Mac wakes. README asks for the lid to be open on Monday mornings.
  - run_all waits up to an hour (RTP_NET_WAIT) for api.anthropic.com before translate and classify. The push waits up to an hour for GitHub and retries 3 times.
  - When GitHub can't be reached, the log says "no network" (not "gh not logged in") and a "RTP list rebuild failed, see log" notification shows on the Mac.
  - The network check was first written as an HTTPS request. The rebuild's Python lacks the certificates for that, so it waited a needless hour in the test run. It is now a plain connection test, verified with the venv Python.
- **Test:** a manual run from a clean slate took 11:35 to 14:52 and logged "checking 6498 programmes (0 already done)". It found 8,036 programs (6,498 TV) and went from 694 to 691 titles. The lid was closed at 12:24 and the run carried on after wake. GitHub published it (run 47916311104): the live site says "captions checked 07 Dec 2026", with 691 rows in the CSV. Review issue #74 opened.
- **Issues:** closed #73. Review #74 is open.
- **Next:** review #74. Next Monday's launchd run is the first with the fix.

## 2026-12-12 (handover)
- **What changed:** PROJECT.md "Current status" now mentions the clean-slate start, about 690 titles, and that the lid must be open on Monday mornings. No code changes since 7 Dec.
- **Open:** review #74 (rebuild of 2026-12-07). The "later" issues are unchanged.
- **Next:** review #74. Check that the 14 Dec launchd run starts by itself and logs "checking ~6,500 programmes (0 already done)" in ~/Library/Logs/rtp-legendado.log.

## 2026-12-12 (new issues)
- **What changed:** no code changes. Opened three issues:
  - #75 (feature, later): retry the weekly Mac run hourly until this week's rebuild is in.
  - #76 (chore, later): a VPN during the run probably triggers RTP's bot check.
  - #77 (bug, later): site.yml classify mode fetches RTP from GitHub and gets the bot check; check whether the ANTHROPIC_API_KEY repo secret is still needed.
- **Next:** review #74. Check that the 14 Dec launchd run worked.

## 2026-12-12 (lead: SPEC.md and slice 1-01)
- **What changed:**
  - **SPEC.md** added and approved by Jim: three stages (1 a safety net, 2 a sturdier Monday run, 3 tidy-ups), each with an exit that can be shown to be true. Three questions for Jim are in DECISIONS-FOR-JIM.md (#77 classify mode, #40 Back button, #11 "about 1 in 12"). None blocks Stage 1.
  - **Slice 1-01, test tooling** (docs/briefs/1-01-test-tooling.md), merged as 6741f4e:
    - The project has its first tests: 16, run by one command from `pipeline/` (`.venv/bin/python -m pytest`; on GitHub `python -m pytest`).
    - `common.fetch` has an offline switch: with `RTP_OFFLINE=1` it refuses to contact RTP (`OfflineError`), and the suite always runs with it on.
    - `common.load_snapshot()` reads the September snapshot (649 rows).
    - The test-writer showed 11 of 16 tests failing first; the builder changed common.py and pipeline/README.md; the reviewer's verdict was PASS in the first round.
  - A local `pipeline/.venv` (ignored by git) holds pytest on Jim's Mac.
- **Issues:** opened #78 and #79 (reviewer's non-blocking findings, both later). #10 is partly done (the tooling), still open.
- **Next:** slice 1-02, a test that step 5 gives the expected count in each section from the snapshot. Stage 1 has four slices left.

## 2026-12-12 (lead: Jim's three decisions and slice 1-02)
- **Decisions (Jim):** the classify mode is removed from GitHub (#77, decision 0012); Back leaves the page instead of stepping through sections (#40, decision 0013); the "about 1 in 12" sentence is reworded with no number (#11). DECISIONS-FOR-JIM.md has nothing open. SPEC.md updated to match.
- **Slice 1-02, tests for step 5** (docs/briefs/1-02-build-the-list.md), merged as e884be4:
  - Step 5's logic moved, unchanged, into `build_rows()` (no file reading or writing) and `load_overrides()`; `main()` calls them.
  - 79 new tests on small made-up inputs: every section rule, what is left out, merging seasons, the main link, Portugal-only, every row field, the order. The suite is now 95 tests.
  - The September snapshot could not be used here: it is step 5's output, and step 5's inputs were never saved. It is used in slice 1-03.
  - The test-writer showed 77 of 79 failing first; the builder changed only step05_dataset.py; the reviewer's verdict was PASS in the first round.
  - Checked by the lead: step 5 before and after the change, run on a scratch copy of the real 7 December inputs, gave byte-for-byte identical `dataset.json` (684 rows) and `dataset_draft.json`, in full mode and in draft mode.
- **Issues:** opened #80 (bug, later) and #81 (chore, later) from the reviewer's non-blocking findings. #10 still open.
- **Next:** slice 1-03, rendering the page and spreadsheet from the September snapshot. Stage 1 has three slices left.

## 2026-12-14 (lead: Monday run checked, slice 1-03)
- **Monday rebuild (checked, no change made):** the 14 Dec launchd run started by itself at 09:00, began from a clean slate ("checking 6514 programmes (0 already done)"), and pushed at 09:57. GitHub published it (run 49328461013) and opened review #82. The live site says "captions checked 14 Dec 2026": 691 → 692 titles. It ran with the step 5 code from slice 1-02.
- **Slice 1-03, tests for step 7** (docs/briefs/1-03-render-the-page.md), merged as c0743c4:
  - Step 7's page and spreadsheet logic moved, unchanged, into `build_page()` (returns the page as text, never reads the clock or the data folder) and `csv_table()`; `main()` calls them.
  - 45 new tests, most on the September snapshot: 649 rows, the count in each of the 13 sections, no unfilled template slot, the stats, nothing that makes an outside request, the spreadsheet's header and cells, and what `main()` writes. The suite is now 140 tests.
  - The test-writer showed 39 of 45 failing first; the builder changed only step07_render.py; the reviewer's verdict was PASS in the first round.
  - Checked by the lead: the page, spreadsheet and CNAME rendered from the real 14 Dec list (692 rows) and from the snapshot, before and after the change, are byte-for-byte identical.
- **Question for Jim (open, not blocking):** the snapshot predates the Portugal-only flag, so its Portugal-only count is 0. The count is tested on a copy with five rows flagged. DECISIONS-FOR-JIM.md asks whether that satisfies SPEC.md's Stage 1 exit.
- **Issues:** opened #83, #84 (chores, later) and #85 (bug, later). #10 still open. Reviews #74 and #82 are open, for a separate chat, started only between slices (it shares this folder).
- **Next:** slice 1-04, the row-matching fix in report_changes.py (#29). Stage 1 has two slices left.

## 2026-12-14 (lead: slice 1-04)
- **Decision (Jim):** the Stage 1 exit's Portugal-only count is shown on a copy of the September snapshot with five rows flagged by the test (the snapshot is older than the flag). SPEC.md Stage 1 exit point 2 reworded; DECISIONS-FOR-JIM.md has nothing open.
- **Slice 1-04, row matching** (docs/briefs/1-04-row-matching.md), merged as 9cf6c66:
  - `pids()` in report_changes.py now returns real program ids only, so a row whose links have no id never matches another row. Before, all such rows shared the id "?" and could be reported as a rename of an unrelated title, hidden from "Added" or filed under "Removed by RTP".
  - 14 new tests (the suite is now 154). The test-writer showed 6 failing on the bug itself; the builder changed four lines in `pids`; the reviewer's verdict was PASS in the first round.
  - Checked by the lead: the change report on the real 14 Dec list against the 7 Dec list is identical before and after (every real row has an id).
- **Issues:** closed #29. Opened #86 (chore, later). #10 still open (its last part is slice 1-05).
- **Next:** slice 1-05, GitHub runs the tests before it publishes, and a failing test stops the publish. Then the Stage 1 exit report. Reviews #74 and #82 are still open, for a separate chat between slices.

## 2026-12-15 (lead: slice 1-05, Stage 1 exit report)
- **Slice 1-05, tests before publishing** (docs/briefs/1-05-tests-before-publishing.md), merged as 36d12a4:
  - In `.github/workflows/site.yml`, the `render` job now installs `requirements-dev.txt` and runs `python -m pytest` before it renders the page. A failing test fails the job, so `deploy` is skipped and the live site keeps the last good list; the existing "Weekly rebuild FAILED" issue tells Jim.
  - 20 new tests that read the workflow file (the suite is now 174); `pyyaml` added to requirements-dev.txt for them. The test-writer showed 13 failing first; the builder changed only site.yml and one README sentence; the reviewer's verdict was PASS in the first round with no findings.
  - Checked by the lead: the suite passes on a fresh clone in a new Python 3.12 environment. On GitHub, a throwaway branch with one always-failing test, run by hand in publish mode (run 49476337541): `1 failed, 174 passed`, the render and upload steps and the `deploy` job skipped, the live site and its newest Pages deployment unchanged. The alert issue it opened (#87) is closed and the throwaway branch deleted.
- **Stage 1 exit:** all five slices are merged and the report is in docs/evidence/stage-1.md. The stage is closed only when Jim has read it and said so.
- **Issues:** closed #10. No new issues. Reviews #74 and #82 are still open, for a separate chat; this is a between-slices moment, so it is safe to run it now.
- **Next:** Jim reads the Stage 1 report. Then Stage 2 (a sturdier Monday run: #75, #76, #77), best started in a fresh /lead chat.

## 2026-12-15 (lead: Stage 1 closed)
- **Stage 1 closed by Jim.** He read docs/evidence/stage-1.md and said to record the stage as closed. All four exit points are proven; the one gap the report names is that no real Monday rebuild has yet passed through the new test step (first one: Monday 21 December).
- **Issues:** none touched. Reviews #74 and #82 are still open, for a separate chat.
- **Next:** Stage 2 (a sturdier Monday run: #75, #76, #77), in a fresh /lead chat. Its first step is to show Jim the list of slices.

## 2026-12-19 (lead: Stage 2 planned, slice 2-01)
- **Stage 2 plan shown to Jim** (four slices): 2-01 remove the classify mode from GitHub (#77); 2-02 the "should a run start?" rules, with a lock that cannot go stale (#75); 2-03 the "turn off the VPN" notification on RTP's bot check (#76); 2-04 the hourly tick in the launchd schedule file and loading the new job on the Mac with Jim (#75). The lead recommends loading the new job on the Mac only after the Monday 21 December rebuild has published, since that run is also the first through the test step.
- **Slice 2-01, the classify mode is removed from GitHub** (docs/briefs/2-01-remove-classify-mode.md), merged as 69ed9d2:
  - `.github/workflows/site.yml` has no `classify` job, a hand-run takes no inputs and always means "re-render and publish", the workflow uses no stored secret, and its permission on the repository's contents is lowered from write to read. `step05d_classify.py` stays and still runs in the Mac's Monday rebuild.
  - 17 new tests that read the workflow file, and one existing test updated for the four jobs (the suite is now 191). The test-writer showed 11 failing first; the builder changed only site.yml; the reviewer's verdict was PASS in the first round with no findings.
  - Checked by the lead: a hand-run of the workflow on the slice branch (run 50455410257). `render` succeeded with the lower permission (`191 passed` on GitHub), there was no classify job, and the publish was refused because GitHub publishes from `main` only. The live site still says "captions checked 14 Dec 2026". The alert issue the run opened (#89) is closed and the branch deleted.
  - Not yet proven: a publish from `main` with the edited workflow. The Monday 21 December rebuild is the first.
- **New request (Jim):** show the hide-sections button on every screen size, not just phones (he needed it on a TV). Logged as #88 (feature, next). It is a page feature, which SPEC.md leaves out, so when it is built is Jim's call (advisor chat).
- **Questions for Jim (open, neither blocks):** may the lead delete the unused `ANTHROPIC_API_KEY` secret on GitHub; and how often a failing hourly retry should report itself (the lead assumes: first failure of the week only).
- **Issues:** closed #77. Opened #88 and #90 (chore, later: pipeline/README.md's "Scheduled rebuilds" section is out of date). Reviews #74 and #82 are still open, for a separate chat.
- **Next:** slice 2-02, the "should a run start?" rules (#75).

## 2026-12-19 (lead: slice 2-02)
- **Decision (Jim):** delete the unused `ANTHROPIC_API_KEY` secret from GitHub. Done by the lead; `gh secret list` is empty. The Mac's Keychain copy is untouched. DECISIONS-FOR-JIM.md has one question open (how often a failing hourly retry reports itself; the lead assumes the first failure of the week only).
- **Slice 2-02, the rules for when a run starts** (docs/briefs/2-02-when-a-run-starts.md), merged as 8e7cc5b:
  - New file `pipeline/tools/weekly_gate.py` (standard library only, runs on the Mac's Python 3.9) holds the two decisions: is a rebuild due (the same rule as before), and may this run take the lock. The lock folder now holds a `pid` file naming the process that has it. A lock whose process is gone, or is no longer a rebuild script, is stale and is taken over; an old-style empty lock is stale after 6 hours.
  - `weekly_local.sh` takes a private copy of the gate before anything else, asks it for the lock and for the due check, and releases the lock through it. If the gate is missing or cannot decide, the run does not start and the Mac shows a notification.
  - 40 new tests (the suite is now 231). The test-writer showed 39 failing first; the builder wrote the gate and changed the script; the reviewer's verdict was PASS in the first round.
  - Checked by the lead on the Mac: the real script run by hand three times with `--if-due`. With no lock it logged "not due"; with a planted stale lock it logged "removed a stale lock left by an earlier run" and then "not due"; with a planted held lock it logged "another rebuild is running; stopping" and left the lock alone. No rebuild started. The gate also runs under `/usr/bin/python3` (3.9).
  - **The Monday 21 December rebuild still uses the old script**: the script's own copy of the repository holds main as of slice 2-01, and launchd copies the script before each run updates that copy. The new script first runs for real on 28 December (or sooner if someone runs it by hand).
  - Not yet checked: the launchd path, where the script runs from `$TMPDIR` and finds the gate in its own copy of the repository. To do after the 21 December run; it goes in the brief for slice 2-04.
- **Issues:** opened #91 (bug, later), from the reviewer. #75 stays open until slice 2-04. Reviews #74 and #82 are still open, for a separate chat.
- **Next:** slice 2-03, the "turn off the VPN" notification when RTP shows its bot check (#76), and with it how often a failing run reports itself.

## 2026-12-19 (lead: the hide-sections button, slice 3-01)
- **Decision (Jim):** add the hide-sections button on every screen size (#88) to SPEC.md and build it next, ahead of slice 2-03. SPEC.md Stage 3 now lists it, with exit point 6; it is the one new page feature in the spec.
- **Slice 3-01, the "Sections" button on every screen size** (docs/briefs/3-01-hide-sections-everywhere.md), merged as aa40671:
  - On screens wider than 640px the button now shows in the pinned bar. The filters start out showing; the button hides them, so the bar is one row, and shows them again. The choice is remembered in the browser (`rtp-legendado-sections`). On wide screens only the button hides them. The phone layout is unchanged.
  - 18 new tests on the page's text (the suite is now 249). The test-writer showed 8 failing first; the builder changed only the two template files; the reviewer's verdict was PASS in the first round with no findings.
  - Checked by the lead in Chrome, on a scratch copy of the page: at desktop width the bar went from 361px to 106px and back; hidden survived a reload; a chip, an outside click and Escape left the filters showing; at TV width the pinned bar went from 41% of the screen height to 12%; the phone drop-down opened and closed as before; no script error and no outside request.
  - Not checked: a real TV's browser, Safari, Firefox.
  - **Not live yet.** It goes out with the next publish: the Monday 21 December rebuild, or a hand-run if Jim says so.
- **Issues:** closed #88. Reviews #74 and #82 are still open, for a separate chat.
- **Next:** slice 2-03, the "turn off the VPN" notification (#76). This chat has now run four slices; a fresh /lead chat is a good idea before the next one.

## 2026-12-19 (lead: hand-run publish)
- **Published by hand, with Jim's yes** (run 50459516930, on main at 6ff9005): the hide-sections button (slice 3-01) is live at https://legendado.professorcdp.com/. The page still says "captions checked 14 Dec 2026" and lists the same 692 titles; only the templates changed.
- **This also closes two "not yet proven" items.** It was the first real publish through the test step (Stage 1 report) and the first from `main` with the edited workflow (slice 2-01: no inputs, no stored key, read-only on the repository). On GitHub: `249 passed`, `render` success, `deploy` success, no alert issue.
- **Checked by the lead after publishing:** the live page holds the new script (`rtp-legendado-sections`) and no longer hides the button on wide screens; professorcdp.github.io/rtp-legendado/ still forwards (301) to the site; the jamminalley.github.io forwarding page still loads and points to the site; the spreadsheet link still downloads.
- **Still to come:** the Monday 21 December rebuild is the first real weekly run through the test step. For Jim: try the button on the TV.
- **Next:** slice 2-03, the "turn off the VPN" notification (#76), best in a fresh /lead chat.

## 2026-12-20 (lead: slice 2-03)
- **Decision (Jim):** a failing rebuild reports itself on GitHub once a week; later failed retries that week go to the log only (option A). Recorded as docs/decisions/0014-one-failure-report-a-week.md. DECISIONS-FOR-JIM.md has no open question.
- **Slice 2-03, the "turn off the VPN" notification** (docs/briefs/2-03-vpn-notification.md), merged as 2edd1ed:
  - When RTP's bot check stops the rebuild, `weekly_local.sh` now shows a Mac notification: "RTP showed its bot check. Turn off the VPN; the rebuild will try again." It shows on every such run. The script keeps a copy of the pipeline's output and asks `weekly_gate.py` whether it holds step 1's bot-check message.
  - Only the first failure of a week (from Monday 09:00) is reported on GitHub. The week is remembered in `~/Library/Application Support/rtp-legendado/failure-reported`, written only after GitHub accepted the report, so a failure with no network is reported by a later retry. Later failures log "already reported this week; not reporting again" and do not contact GitHub.
  - 33 new tests (the suite is now 282). The test-writer showed all 33 failing first; the builder changed only weekly_gate.py and weekly_local.sh; the reviewer's verdict was PASS in the first round.
  - Checked by the lead on the Mac: the three new gate commands under `/usr/bin/python3` (3.9.6) gave the VPN message with exit code 5, then exit codes 0, 0, 6 for report-check, report-done, report-check; the VPN message was shown once with the script's own `osascript` line (exit 0).
  - **Not checked: the new failure path in a real run.** The lead did not run `weekly_local.sh` by hand, because that would update the script's own copy of the repository and the Monday 21 December rebuild must use the script it has always used. The new script (slices 2-02 and 2-03) first runs for real on 28 December. The check goes in the brief for slice 2-04.
- **Issues:** closed #76. Opened #92 (chore, later), from the reviewer. #75 stays open until slice 2-04. Reviews #74 and #82 are still open, for a separate chat.
- **Next:** after the Monday 21 December rebuild has published, slice 2-04: the hourly tick in the launchd schedule file, loading the new job on the Mac with Jim, and the real-run checks left over from 2-02 and 2-03 (#75). Then the Stage 2 exit report.

## 2026-12-21 (lead: the Monday rebuild checked)
- **The Monday 21 December rebuild ran and published.** The Mac's log ends `[2026-12-21 10:00:08] pushed: Weekly rebuild of the list (2026-12-21)`; GitHub run 50840558524 (tests, render, deploy) succeeded; the live page says "captions checked 21 Dec 2026". 692 to 695 titles: 24 added, 1 removed, 9 removed by RTP, 6 renamed. Review issue #93 was opened by the run.
- **This closes the last "not yet proven" item from Stage 1:** a real weekly rebuild has now passed through the test step on GitHub. It ran with the old script, as planned; the script's own copy of the repository now holds main with slices 2-02 and 2-03, so the 28 December run is the first with the new script.
- **Jim:** the Sections button works well in Chrome on his laptop (#88).
- **Next:** slice 2-04, the hourly schedule on the Mac (#75), in a fresh /lead chat. Reviews #74, #82 and #93 are open, for a separate chat.

## 2026-12-28 (the Monday rebuild checked; entry written 30 December)
- **The Monday 28 December rebuild ran and published.** The Mac's log shows it started by itself at 09:00:03, logged `due: last rebuild 2026-12-21, last Monday 2026-12-28`, cleared last run's working files, ran the pipeline and ended `[2026-12-28 09:52:37] pushed: Weekly rebuild of the list (2026-12-28)`. GitHub run 52330483379 (tests, render, deploy) succeeded and the live page says "captions checked 28 Dec 2026". 695 to 723 titles: 61 added, 2 removed, 7 removed by RTP, 6 renamed, 4 kept without captions. Review issue #94 was opened by the run.
- **First real run of the new script** (slices 2-02 and 2-03): the gate's due check and lock let the run start and finish, with no lock or gate complaint in the log. A later start (30 December, 21:25) logged `not due: last rebuild 2026-12-28`, so the lock was released. The failure path (VPN notification, one report a week) was not exercised, because nothing failed; `failure-reported` does not exist.
- **Wednesday check:** GitHub's 30 December stale check (run 52824611568) succeeded: the rebuild was in.
- **Next:** review #94; slice 2-04, the hourly schedule on the Mac (#75).

## 2026-12-30 (reviews #74, #82, #93 and #94)
- **What changed** (Jim's language calls, from the advisor chat's block; #94 lists every title not yet reviewed, so it covers the other three):
  - **overrides.json:**
    - foreign_fiction (15): 17569 (O Rapaz e a Garça), 17552 (Polar Express), 16815 (San Andreas), 16915 (Shrapnel), 17561 (Visão), 17514 (Ataque dos Titãs), 17540 (Belas e Ambiciosas), 17513 (Belzebubs), 17539 (Camaradas), 17321 (Demo Slayer), 17548 (Fullmetal Alchemist: Brotherhood), 17621 (Haikyu!!), 17515 (Porni), 17622 (Steins;Gate), 17512 (Tokyo Ghoul).
    - international_documentary (6): 17528 (A Arte da Boa Mesa), 17471 (A Dinastia Nehru-Gandhi), 17524 (Histórias de Iates), 17526 (Lutécia), 17562 (Mesa Real), 17563 (O Universo dos Ícones).
    - confirmed_portuguese (3): 12864 (Alice, Nova Iorque e Outras Histórias) and 16248 (Amo-te Imenso), both tagged Cinema Internacional; 8775 (Jovens Cientistas da Gorongosa), Mozambique, RTP África.
    - notes and page_notes: 17342 (#FALASÉRIO!) is Brazilian; it stays in Portuguese TV series with the "Brazilian Portuguese" label, like 16884 and 5725.
    - Every other title in #94 is Portuguese or not in a checked section, so it is unchanged.
  - **Applied without a rebuild, the same way as the 1 December review.** The block said to re-run step 5, but step 5's inputs (subtitles, rights, synopses) are working files that exist only in the Mac job's own copy, and re-running it would also mean re-running the translation and grace-period steps. Instead the changes were written straight into the committed dataset.json: the section (`s`) of 21 rows, and the note and tag of one row. Checked against the previous commit: 723 rows before and after, 22 rows differ, and only in those fields. Nothing contacted RTP. Next Monday's Mac rebuild applies the same overrides from overrides.json.
  - `tools/mark_reviewed.py` for #74, #82, #93 and #94 added 61 ids to reviewed.json, for 885 in the baseline.
  - Tests: `282 passed`.
  - **Published by hand, approved by Jim in the block** (commit 61e4a30). The push itself did not publish (run 52902150754 skipped every job: a push publishes only for the weekly rebuild), so the workflow was hand-run: run 52902227138, `282 passed`, render and deploy succeeded.
  - **Checked on the live site** (the spreadsheet at https://legendado.professorcdp.com/, 723 rows): Porni and the other 14 are under Foreign-language fiction; the 6 documentaries are under International documentaries; the 3 confirmed titles are where they were; #FALASÉRIO! is in Portuguese TV series with the note "Brazilian Portuguese". The page still says "captions checked 28 Dec 2026", and professorcdp.github.io/rtp-legendado/ still forwards (301).
- **Issues:** closed #74, #82, #93 and #94. No review issue is open.
- **Next:** slice 2-04, the hourly schedule on the Mac (#75), then the Stage 2 exit report.

## 2026-12-30 (lead: slice 2-04, foreign-looking titles)
- **Decision (Jim, from student feedback: Porni, a Norwegian series, was under Portuguese TV series):** a new title that looks foreign starts in the foreign section, and the weekly review confirms it or moves it back. Recorded as docs/decisions/0015-foreign-looking-titles-start-in-the-foreign-section.md, which replaces the "never applied automatically" point of decision 0010. Added to SPEC.md as Stage 2 work, with a fifth exit point. Issue #95.
- **Slice 2-04** (docs/briefs/2-04-foreign-looking-titles.md), merged as 7dc111d:
  - A new step, `pipeline/step05e_autoplace.py`, runs after the classifier and before the page is rendered. An unreviewed title in none of the hand lists moves from Portuguese TV series or Portuguese films to Foreign-language fiction, or from Documentaries (Portugal) to International documentaries, when RTP tags it "Séries Estrangeiras" or the classifier's verdict is "foreign". "Cinema Internacional" alone, "unsure", "portuguese", Kids and Nature & science move nothing.
  - The review issue marks each such title "placed automatically", with both sections and the reason, and its intro says how many were placed and how to confirm one or move it back.
  - 73 new tests (the suite is now 355). The test-writer showed 69 failing first (4 guard unchanged behaviour and passed from the start); the builder changed step05e_autoplace.py, run_all.py, report_changes.py and pipeline/README.md; the reviewer's verdict was PASS in the first round.
  - Checked by the lead on a scratch copy of the real data (nothing in the project changed, RTP not contacted): on today's list the rule moves 0 titles, so no reviewed title moves. Replayed on the 28 December list as it stood before today's review, it would have placed 21 titles: exactly the 15 and 6 Jim moved by hand today, Porni included, with none wrong and none missed.
  - **Not yet proven: the real Monday run.** On 4 January 2027 the Mac's log should show `=== auto-place ===` after `=== classify ===`, a push, and a publish on GitHub.
- **Issues:** closed #95. Opened #97 (bug, later), from the reviewer: a re-run over an already processed list can leave a reviewed title in the foreign section; no harm in the normal Monday run.
- **Slice numbers:** the hourly schedule on the Mac (#75) is now slice 2-05.
- **Next:** check the Monday 4 January run; slice 2-05 (#75); then the Stage 2 exit report.

## 2027-01-02 (lead: slice 2-05, the hourly schedule; built and loaded 30 December)
- **Slice 2-05, the hourly schedule on the Mac** (docs/briefs/2-05-hourly-schedule.md), merged as 9d55ea6 on 30 December:
  - The schedule file now starts the job every hour, on the hour (`StartCalendarInterval` is `{Minute: 0}`), instead of Mondays at 09:00 only. A failed or interrupted rebuild is retried within the hour.
  - `weekly_local.sh --if-due` now answers "not due" early, from its own copy of the repository, before the lock, before keeping the Mac awake and before any network use. Without this, an hourly start on a Mac with no network would have waited an hour and shown a failure notification each time.
  - 15 new tests (the suite is now 370). The test-writer showed 8 failing first (7 are guards that passed from the start); the builder changed the schedule file, weekly_local.sh and README.md; the reviewer's verdict was PASS in the first round, with no findings.
- **Checked by the lead on the Mac:**
  - Before merging: the new script run by hand with `--if-due` exited 0, wrote one `not due:` line and left no lock or gate copy.
  - After the push: the job's own copy of the repository was reset to main, so launchd runs the new script.
  - With Jim's OK (30 December, 23:04, after he asked why hourly): the schedule file was copied to `~/Library/LaunchAgents/` and the job reloaded. `launchctl print` shows the hourly interval.
  - By 2 January, 00:01: 51 starts had happened by themselves, each logging one `not due: last rebuild 2026-12-28` line; `runs = 52`, `last exit code = 0`. Ticks that fell while the Mac slept ran a few minutes late, on wake. One line is stamped an hour out of order (30 December, 22:01 after 23:04), not explained and harmless.
- **Stage 2 exit:** points 1 to 3 were met earlier. Point 4 has two of its three parts (job loaded, hourly tick logs "not due"); point 5 has its tests, the check on the current list and the wording. Both wait for **the Monday 4 January 2027 rebuild**: it must start from the hourly schedule, run `auto-place` after `classify`, push and publish.
- **Issues:** closed #75. None opened.
- **Next:** after Monday 4 January's run, check the log and GitHub, then write the Stage 2 exit report (docs/evidence/stage-2.md). Best in a fresh /lead chat.

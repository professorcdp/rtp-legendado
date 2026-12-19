# Brief 3-01: the "Sections" button hides the filters on every screen size

**Stage:** 3, tidy-ups (SPEC.md). Built ahead of the rest of Stage 3, between Stage 2's slices, at Jim's request (2026-12-19).
**Status:** merged
**Branch:** slice/3-01-hide-sections-everywhere

## Goal
On a phone the page's pinned bar has a "Sections" button that opens and closes the section filters. On wider screens the button is hidden and the filters are always showing, pinned to the top; on a TV they cover about half the screen. After this slice the button is on every screen size. On wider screens the filters start out showing, the button hides them and shows them again, and the page remembers the choice. The phone layout behaves exactly as it does now.

## Facts
From SPEC.md, Stage 3:
> - The "Sections" button, which hides and shows the section filters, is on every screen size, not just phones (#88). On wider screens the filters start out showing, the button hides them, and the page remembers the choice.

> 6. A test shows the page no longer hides the "Sections" button on wider screens, and the lead checks in a real browser, at desktop and TV sizes, that the button hides and shows the filters and that the phone layout works as before.

From SPEC.md, "Rules for every stage":
> - **Tests never contact RTP or the translation service.** They run on saved sample data only (the September snapshot in `pipeline/snapshot/` and small made-up files).
> - **Tests never change the real data files** in `pipeline/data/` or the published page in `pipeline/site/`.
> - **Already-shared links keep working**, and the page still makes no outside requests.

How tests are run: from inside `pipeline/`, `.venv/bin/python -m pytest`. The suite is 231 tests and passes at the starting commit. There is no browser in the test suite: tests build the page as text and read that text. `pipeline/tests/test_step07_page.py` shows how: `step07_render.build_page(rows, site_url=..., checked_on=..., checked_n=..., today=..., built=...)` returns the whole page as one string, built from the two template files; that file's `page_of()` and `snapshot_rows()` helpers build it from the September snapshot. A new test file may copy those few helper lines.

### The page today
The page is `pipeline/templates/page_head.html` (styles) followed by `pipeline/templates/page_body.html` (markup, then one script at the bottom).

Markup of the pinned bar (page_body.html), which this slice does **not** change:
```
<div class="controls" id="controls"><div class="wrap">
  <div class="bar">
    <input id="q" type="search" ...>
    <button type="button" class="sections-btn" id="sections-btn" aria-expanded="false" aria-controls="panel">Sections <span aria-hidden="true">▾</span></button>
    <button type="button" class="theme-btn" id="theme-btn" ...></button>
  </div>
  <div class="panel" id="panel">
    <div class="checks"> ...two checkboxes and the sort buttons... </div>
    <div class="chips">{{CHIPS}}</div>
  </div>
  <div class="edge"></div>
</div></div>
```
Styles (page_head.html). For every size:
```
.controls{position:sticky;top:0;z-index:5;background:var(--paper)}
.panel{display:flex;flex-direction:column;gap:14px}
.sections-btn{display:none}
section{padding:44px 0 8px;scroll-margin-top:190px}
```
and for phones only, inside `@media (max-width:640px){ ... }`: the button's whole look (`.sections-btn{display:flex;align-items:center;gap:6px;flex:none;font:inherit;font-size:14px;padding:0 14px;border-radius:var(--rm);border:1px solid var(--hair);background:var(--raised);color:var(--ink);cursor:pointer}`), `.sections-btn span{transition:transform .15s}`, the open look (`.controls.open .sections-btn{border-color:var(--accent);background:var(--accent);color:var(--on-accent)}` and `.controls.open .sections-btn span{transform:rotate(180deg)}`), the drop-down panel (`.panel{display:none;position:absolute;...}` and `.controls.open .panel{display:flex}`), and `section{scroll-margin-top:56px}`.

Script (the end of page_body.html):
```
// Phone layout: "Sections" opens the chips and checkboxes as a drop-down
// panel; a chip, a tap outside or Escape closes it. Desktop never shows the button.
var ctl=document.getElementById('controls'),btn=document.getElementById('sections-btn');
function setOpen(o){ctl.classList.toggle('open',o);btn.setAttribute('aria-expanded',o?'true':'false');}
btn.addEventListener('click',function(){setOpen(!ctl.classList.contains('open'));});
document.querySelector('.chips').addEventListener('click',function(e){if(e.target.closest('a'))setOpen(false);});
document.addEventListener('click',function(e){if(!ctl.contains(e.target))setOpen(false);});
document.addEventListener('keydown',function(e){if(e.key==='Escape')setOpen(false);});
```
The page already remembers two choices in the browser's `localStorage`, each wrapped in `try{...}catch(e){}` so the page still works where storage is blocked: `rtp-legendado-theme` and `rtp-legendado-sort`.

### What this slice changes
"Phone" means a window 640px wide or less (the existing `@media (max-width:640px)`). "Wide" means 641px or more.

**Styles (page_head.html):**
1. The button is visible at every size: the for-every-size rule `.sections-btn{display:none}` is replaced by the button's look (the long `.sections-btn{display:flex;...}` rule and `.sections-btn span{transition:transform .15s}`), moved out of the phone block. The page text no longer contains `.sections-btn{display:none}`.
2. A new block for wide screens, written exactly as `@media (min-width:641px){`, which holds:
   - `.controls.shut .panel{display:none}`: the filters are hidden when the bar has the class `shut`.
   - the arrow points up while the filters are showing and down when they are hidden (rotate the button's `span` 180 degrees when the bar does not have `shut`).
   - `.controls.shut~main section{scroll-margin-top:90px}` or an equivalent rule, so that with the filters hidden a jump to a section does not leave a 190px gap. (The exact number is the builder's call, between 70px and 110px.)
3. The phone block keeps its drop-down panel rules, its open look (`.controls.open ...`) and `section{scroll-margin-top:56px}` unchanged. On a phone the class `shut` has no effect on anything.
4. The comment above the phone block is updated to say the button is on every size and what it does on each.

**Script (page_body.html):**
5. One storage key, `rtp-legendado-sections`, holding `shut` or `open`, read and written inside `try{...}catch(e){}` like the two existing keys.
6. On a wide screen, a click on the button toggles the class `shut` on the bar (`#controls`) and saves the new state. On a phone, a click toggles `open` exactly as today and saves nothing.
7. When the page loads, if the saved value is `shut`, the bar gets the class `shut` (on any size; on a phone it has no visible effect). With nothing saved, the filters show on a wide screen, as today.
8. `aria-expanded` on the button always says whether the filters are showing in the current layout: on a wide screen `true` unless the bar has `shut`; on a phone `true` only while the bar has `open`. It is set when the page loads, after every click, when the phone drop-down closes, and when the window crosses the 640px line (a `matchMedia('(max-width:640px)')` change listener, guarded like the existing `if(dm.addEventListener)`).
9. On a wide screen, a click on a section chip, a click outside the bar, and Escape do **not** hide the filters: only the button does. On a phone those three still close the drop-down, as today.
10. The comment above this part of the script is updated; it no longer says "Desktop never shows the button."

Nothing else in either file changes. The markup of the bar, the chips, the checkboxes, the sort buttons, the section links (`#...` addresses) and every other script behaviour stay as they are. No new file, image, font or outside address is added.

## Files it may touch
### Tests (test-writer)
- pipeline/tests/test_step07_sections_button.py (new)
### Code (builder)
- pipeline/templates/page_head.html
- pipeline/templates/page_body.html
### Read only (for reference)
- SPEC.md
- pipeline/step07_render.py
- pipeline/tests/test_step07_page.py (for the helpers and style)

## Out of scope
- The Back-button behaviour of section taps (#40) and the empty-section message (#41): later Stage 3 slices that touch the same script.
- Any change to the phone layout's look or behaviour.
- Any change to the button's wording ("Sections"), the bar's markup, or `step07_render.py`.
- Publishing the page: the lead's step.

## How it will be judged
Points 1 to 7 are checked by tests on the text of the page built from the September snapshot.
1. The page does not contain `.sections-btn{display:none}`, and a `.sections-btn{` rule containing `display:flex` appears before the first `@media (max-width:640px)` in the styles (so it applies at every size).
2. The page contains a block opened by exactly `@media (min-width:641px){`, and inside that block the text `.controls.shut .panel{display:none}`. (A test finds the block's end by matching braces.)
3. Inside the `@media (max-width:640px){` block the page still contains `.controls.open .panel{display:flex}`, `.controls.open .sections-btn{`, a `.panel{display:none;position:absolute` rule and `section{scroll-margin-top:56px}`; and that block does not contain `shut`.
4. The script contains both `localStorage.getItem('rtp-legendado-sections')` and `localStorage.setItem('rtp-legendado-sections',`, and the texts `'shut'` and `matchMedia('(max-width:640px)')`.
5. The button's markup is unchanged: the page contains `<button type="button" class="sections-btn" id="sections-btn" aria-expanded="false" aria-controls="panel">Sections <span aria-hidden="true">▾</span></button>` exactly once, and `<div class="panel" id="panel">` exactly once.
6. The page no longer contains `Desktop never shows the button`.
7. Unchanged behaviour (these may already pass before the code is written; the test-writer says so): the page still contains the two existing storage keys `rtp-legendado-theme` and `rtp-legendado-sort`; it has no unfilled `{{` slot; and every existing test still passes untouched, including "the page makes no outside requests".
8. Tests only build the page as text; none writes under `pipeline/data` or `pipeline/site` or contacts the network. The whole suite passes with `.venv/bin/python -m pytest`.
9. In the code (reviewer, by reading the diff against the starting commit): the script does what points 5 to 10 of "What this slice changes" say, in particular that on a wide screen a chip click, an outside click and Escape do not add `shut` or otherwise hide the filters, that on a phone nothing is saved and `open` behaves as before, that every `localStorage` use is inside `try{...}catch(e){}`, and that `aria-expanded` is set in each of the four cases. Only the two template files changed, and in them only the pinned-bar styles and this part of the script.

## Done or checked by the lead
- **After the code:** run the suite, then `git status`. Evidence: the suite passes and no tracked file was changed by the run.
- **In a real browser, after the reviewer passes and before the merge.** The lead renders the page from the committed list into a scratch folder (never `pipeline/site`), opens it and checks, at a desktop size (1280 wide), a TV size (1920 by 1080) and a phone size (390 wide):
  1. Desktop and TV: the "Sections" button is in the bar; the filters show at first; a click hides them and the pinned bar becomes one row; a second click shows them again. Evidence: screenshots and the bar's measured height before and after.
  2. Desktop: with the filters hidden, reload the page: they stay hidden. Show them, reload: they stay showing.
  3. Desktop: with the filters showing, click a section chip, click outside the bar, press Escape: the filters stay showing and the chip still filters the list.
  4. Desktop: with the filters hidden, an address ending in a section's `#...` link still opens on that section.
  5. Phone: the bar is one row; "Sections" opens the drop-down; a chip, a tap outside and Escape each close it; this holds both with `shut` saved and with nothing saved.
  6. `aria-expanded` on the button matches what is showing in each case above.
  7. The browser's console shows no error, and the network list shows no request other than the page itself.
- **Publishing (Jim's OK needed):** the change reaches the live site with the next publish: the Monday rebuild, or a hand-run of the workflow by the lead if Jim says so.

**Blocks this slice:** any point above not met; a failing, fake or weakened test; a file changed outside the lists above; a security, privacy or data-loss risk; a secret in the code.

## Rework
Filled in by the lead only if the reviewer blocked the slice: the blocking items, and who fixes each.

## Record
Filled in by the lead as each step finishes, and committed each time, not at the end.
- **Started from commit:** dd91a0f (main, with SPEC.md already updated for #88 by the lead, approved by Jim on 2026-12-19). The suite gave `231 passed`.
- **Tests commit:** 22845df. The test-writer wrote 18 tests in the one new file; `git status` showed only that file. Run by the lead (whole suite): `8 failed, 241 passed` (the 241 are the 231 earlier tests plus 10 new).
  - The 8 failures: the page still has `.sections-btn{display:none}`; no `.sections-btn{display:flex` rule before the phone block; no `@media (min-width:641px){` block; no `getItem`/`setItem` for `rtp-legendado-sections`, no `'shut'`, no `matchMedia('(max-width:640px)')` (4 tests); the old "Desktop never shows the button" comment is still there.
  - 10 new tests pass already (unchanged behaviour, points 3, 5 and 7): the phone block's rules and its lack of `shut`, the button and panel markup, the two existing storage keys, no unfilled slot.
  - The "no unfilled slot" test looks for `{{` followed by a capital letter, because a comment in the template itself says "fills the {{...}} slots".
  - The tests read the page's text only; the script's behaviour is the lead's browser check. No test for point 9 (reviewer).
- **Code commit:** 35b32aa. The builder changed only the two template files. Styles: the button's look moved out of the phone block so it shows at every size; a new `@media (min-width:641px)` block hides the panel when the bar has `shut`, turns the arrow, and shortens the jump margin to 90px. Script: the choice is saved under `rtp-legendado-sections`; on a wide screen the button toggles `shut`, on a phone it toggles `open` as before; chip clicks, outside clicks and Escape act only on a phone; one function sets `aria-expanded`. `git diff 22845df -- pipeline/tests` is empty. Run by the lead (whole suite): `249 passed`; `git status` afterwards showed no file changed by the run.
  - The builder's notes for the browser check: the jump-margin rule relies on `<main>` following the bar as a sibling; if the window goes from phone to wide with the drop-down open, the `open` class stays but has no visible effect.
- **Reviewer verdict:** PASS, first round, nothing blocking and no other findings. All 9 judging points met; its own run gave `249 passed`; `git status` was clean after the review. From the diff it confirmed: on a wide screen only the button toggles `shut`; chip clicks, outside clicks and Escape are guarded by the phone check; a phone click saves nothing; both `localStorage` uses are inside `try/catch`; `aria-expanded` is set in all four cases; `<main>` does follow the bar as a sibling. It left the real-browser checks to the lead.
- **Checked by the lead, not the reviewer (2026-12-19):**
  - After the code, the suite passed and `git status` showed no tracked file changed by the run.
  - **In a real browser (Chrome).** The page was rendered from the committed 14 December list (692 rows) into a scratch folder, served on this Mac only, and opened in a fresh browser profile with nothing saved. Clicks were made by script; sizes and states were read from the page.
    1. Desktop, 1280 wide: the "Sections" button is in the bar. Filters showing at first: bar 361px tall, `aria-expanded="true"`. One click: filters hidden, bar 106px (one row), `aria-expanded="false"`, class `shut`, saved value `shut`. Second click: back to 361px, saved value `open`.
    2. Reload with `shut` saved: the filters stayed hidden (bar 106px). A reload with `open` saved was not done as a separate step: the script adds `shut` on load only when the saved value is exactly `shut`, and with nothing saved the filters showed.
    3. Desktop, filters showing: a click on the "Portuguese TV series" chip filtered the list (address `#portuguese-tv-series`, chip active) and the filters stayed showing; so did a click outside the bar and Escape.
    4. Filters hidden, reload at the address ending `#portuguese-tv-series`: the page opened on that section alone, its heading directly below the one-row bar; the section's jump margin read 90px.
    5. TV, 1920 wide (the window was 873 high): with the page scrolled, the pinned bar took 41% of the screen height with the filters showing and 12% with them hidden.
    6. Phone layout (window 500 wide; Chrome would not go narrower, and the phone layout applies up to 640): the bar is one row (86px); "Sections" opened the drop-down; a chip, a tap outside and Escape each closed it. The same with `shut` saved and with nothing saved; on a phone nothing was saved by the button. The button's look read the same as its phone rules (14px text, `0 14px` padding).
    7. `aria-expanded` matched what was showing in every case, including after widening the window from phone to desktop (it went to `true` with the filters showing).
    8. Console: no script error. Network: the page itself and its two embedded fonts (`data:` addresses) only. The one 404 was the browser's own automatic request for `favicon.ico` from the scratch server, not something the page asks for.
  - Not checked: a real TV's own browser, and Safari or Firefox. The script uses nothing newer than the rest of the page already uses (`matchMedia`, `classList`, `localStorage`).
- **Issues opened:** none. #88 closed by this slice.
- **Published (lead, 2026-12-19, with Jim's yes):** hand-run 50459516930 on main; `render` and `deploy` succeeded; the live page holds the new script and no longer hides the button on wide screens; old addresses still forward. See the runlog.
- **Merged as:** aa40671 on 2026-12-19. The suite was run once more before and after the merge: `249 passed`.

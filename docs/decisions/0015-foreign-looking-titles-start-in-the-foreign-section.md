# 15. A new title that looks foreign starts in the foreign section

**Date:** 2026-12-30
**Status:** accepted (replaces the last point of decision 0010, "never applied automatically")

## Context
A student found Porni, a Norwegian series, listed under Portuguese TV series. RTP labels every
Portuguese text track the same way, so a new foreign title lands in a Portuguese section until
the weekly review moves it by hand. Decision 0010 said the classifier's suggestion is shown in
the review issue and never applied automatically. Four weekly reviews in a row were then late
(#74, #82, #93 and #94, all closed on 30 December 2026), so foreign titles sat in the Portuguese
sections for up to a month.

The two possible mistakes are not equally bad. A foreign show in a Portuguese section misleads
learners: they think they are hearing European Portuguese. A Portuguese show in the foreign
section for a week is only harder to find.

## Decision
A new title that looks foreign starts in the foreign section, and the weekly review confirms it
or moves it back (Jim, 2026-12-30; issue #95).

- The rule applies only to a title that has not been reviewed (none of its programme ids is in
  `pipeline/data/reviewed.json`) and is in none of the hand lists in
  `pipeline/config/overrides.json`. Hand lists always win, `confirmed_portuguese` included.
- A title "looks foreign" if RTP's collection tags include "Séries Estrangeiras", or the
  classifier's verdict in `pipeline/data/classify.json` is "foreign".
- Such a title that would land in Portuguese TV series or Portuguese films goes to
  Foreign-language fiction. One that would land in Documentaries (Portugal) goes to
  International documentaries.
- "Cinema Internacional" on its own does not move a title: two Portuguese films carried it in
  the week of 28 December 2026.
- A verdict of "unsure" or "portuguese" changes nothing. Kids and Nature & science are
  untouched (decision 0010 still holds for them).
- The weekly review issue lists each title placed this way, says it was placed automatically
  and why, and still asks Jim to confirm. A confirmed title goes into the hand lists as before.

## Alternatives considered
- **Keep decision 0010 as it was** (show the suggestion, never apply it). Safe against a wrong
  AI call, but it depends on the review being done every week, and it was not.
- **Also move titles the classifier is "unsure" about.** Catches more, but would hide more
  Portuguese titles in the foreign section.
- **Treat "Cinema Internacional" as a foreign sign.** RTP puts Portuguese films in that
  collection too, so it is not reliable alone.

## Consequences
- A foreign title is in the right place from the first Monday it appears, even if the review is
  late.
- A wrong "foreign" call (like Ministério do Tempo, which the classifier once mistook for the
  Spanish original) puts a Portuguese title in the foreign section until the review. Marking it
  reviewed, or adding it to `confirmed_portuguese`, moves it back at the next rebuild.
- Without an API key, or if the classifier fails, only the "Séries Estrangeiras" tag applies
  that week; the title is caught the week the classifier next answers, if it is still
  unreviewed.
- A title reviewed and left alone is never moved by this rule again.

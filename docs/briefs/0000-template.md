# Brief [stage]-[nn]: [short title]

<!-- Copy this file for each slice, named <stage>-<nn>-<short-name>.md (e.g. 1-02-duplicate-payment.md).
     Written by the lead. Helpers read it and start with no other context, so the facts must be complete. -->

**Stage:** [number and name, from SPEC.md]
**Status:** draft
<!-- Allowed values: draft, in progress, merged, stuck. The lead changes it as the slice goes. -->
**Branch:** slice/[stage]-[nn]-[short-name]

## Goal
One or two plain sentences: what the app can do (or refuse) once this slice is merged.

## Facts
Everything a helper needs to know, and nothing it has to guess. Quote the SPEC.md sections that apply rather than paraphrasing them. Name existing functions, records or rules it builds on.
-

## Files it may touch
### Tests (test-writer)
-
### Code (builder)
-
### Read only (for reference)
-

## Out of scope
What this slice deliberately does not do, so nobody adds it.
-

## How it will be judged
Numbered, each one checkable by a test or by reading the change. The reviewer judges against this list only.
1.

## Done or checked by the lead
Steps no helper may do: deploying, changing a real service, creating a file that holds secrets, checking in a real browser or on a device. For each, say what counts as evidence. Write "None" if the slice has none.
-

**Blocks this slice:** any point above not met; a failing, fake or weakened test; a file changed outside the lists above; a security, privacy or data-loss risk; a secret in the code.

## Rework
Filled in by the lead only if the reviewer blocked the slice: the blocking items, and who fixes each.

## Record
Filled in by the lead as each step finishes, and committed each time, not at the end.
- **Started from commit:**
- **Tests commit:** (and the failing output, trimmed)
- **Code commit:** (and the passing output, trimmed)
- **Reviewer verdict:** (the round if reworked, and any findings)
- **Checked by the lead, not the reviewer:** (each lead-only step and its evidence)
- **Issues opened:**
- **Merged as:**

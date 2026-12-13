# 13. The Back button leaves the page instead of stepping through sections

**Date:** 2026-12-12
**Status:** accepted

## Context
Each tap on a section button adds a step to the browser's history (decision 0006 put the
chosen section in the address). A visitor who tapped six sections had to press Back six
times to leave the page (#40).

## Decision
A section tap replaces the current history step instead of adding one (Jim, 2026-12-12).
The address still names the section, so shared links keep working, and Back leaves the page.
The work is Stage 3 of SPEC.md.

## Alternatives considered
- **Keep it as it is**, so Back returns to the previous section. Handy for some, but many
  taps mean many Back presses.

## Consequences
- Back no longer returns to the previously chosen section; the section buttons do that.
- Links that name a section open on that section, as before.

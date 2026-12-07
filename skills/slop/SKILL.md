---
name: slop
description: >-
  Clean up tangled, repetitive, or AI-generated code, improve its structure and
  documentation, recover from repeated edits or failing retries, and review
  application code for security weaknesses with prioritized fixes. Use when the
  user asks to tidy or refactor existing code, break a coding loop, or audit and
  harden code they maintain.
license: MIT
---

# Slop

Infer the scope from the request, current diff, and repository instructions. For
a review, audit, or plan, leave source files untouched and deliver findings. When
the user asks for cleanup or fixes, edit within that scope. For a mixed request,
review the original code first and keep behavior changes traceable to their
findings.

## Establish a baseline

- Read the relevant repository guidance, current diff, entry points, and tests.
  Preserve edits already in progress. Start with the requested slice and follow
  its callers and runtime boundaries as needed.
- Identify observable behavior that must survive, including legacy inputs and
  public interfaces. For edits, use the smallest relevant check to establish a
  baseline when feasible. Record pre-existing failures.
- Prefer existing project tools and conventions. If a check needs unavailable
  tools or credentials, document the missing coverage and continue with
  available evidence.

## Break a coding loop

Use [Loop recovery](references/loop-recovery.md) when the same patch keeps
returning, a supposedly fixed check repeats, or the task repeatedly restarts
without a meaningful change in state. Apply this before another retry.

## Clean up

- Use the project's formatter on the touched source where available. Split
  dense handwritten logic into readable statements and named steps where they
  clarify intent. Keep generated or minified output out of hand edits and use
  the source and generator when relevant.
- Remove dead branches, duplicated logic, and needless indirection only after
  checking callers, registrations, and applicable tests. Share code when its
  callers actually need the same behavior. Favor small changes around existing
  boundaries and preserve public contracts, error behavior, and side effects.
- Update docs alongside edits when setup, usage, or a public contract changes.
  Add comments or docstrings where they explain a non-obvious invariant,
  decision, side effect, or contract. Confirm examples against current code.
- Check each meaningful change with the nearest relevant test. For a cleanup
  with weak coverage, add a focused characterization check when it protects an
  important contract. Keep unrelated formatting and moves out of the diff.

## Review or fix security

Read [Defensive security review](references/security-review.md) for an audit or
hardening request. Select checks based on the app and its trust boundaries.
Trace findings through active code paths and recommend the smallest effective
fix. Apply fixes within the requested scope and verify the intended protections
with local regression checks.

## Handoff

Report what changed or what was reviewed and where, which checks passed or
failed, and any meaningful limits. List security findings in priority order
with evidence, impact, and a concrete fix. If work stalled, report the last
verified state and the missing evidence or dependency that would unblock it.

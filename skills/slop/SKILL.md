---
name: slop
description: >-
  Clean up tangled, repetitive, or AI-generated code, verify changes with the
  repository's checks, recover from repeated coding failures, and review
  application code for security weaknesses. Use when asked to refactor,
  document, break a coding loop, audit, or harden an existing project.
license: MIT
---

# Slop

Identify the requested scope and mode from the user, repository instructions,
and working diff. Reviews and plans are read-only. For requested fixes, preserve
the user's edits and work within the affected area. Keep behavior changes
traceable to the findings that justify them.

## Establish the baseline

1. Find the runtime entry point and the closest relevant tests. Identify what
   callers depend on, including old inputs, error paths, public interfaces,
   side effects, and persisted data.
2. Inspect the current work and verify the expected behavior before changing it
   when feasible. Record failing pre-existing checks and missing prerequisites.
3. Where the project has a trusted Slop configuration, use the bundled [Python
   checker](references/checker.md) to run its configured checks and capture a
   baseline. Otherwise, use the relevant documented project commands and
   report their observed results. Read the commands before running them.

## Clean up and document

Follow [Cleanup and documentation](references/cleanup.md) to pick changes that
simplify the code while preserving behavior. Verify a small slice at a time.
Update usage examples and public contracts where they are stale or affected.

## Break a loop

Read [Loop recovery](references/loop-recovery.md) before repeating a patch or
retry under the same conditions. If earlier check reports exist, compare them
with the bundled checker and use the result to select a discriminating check.
When progress stalls, state the missing evidence and the next observation that
would let work resume.

## Review security

Use [Defensive security review](references/security-review.md) for an audit or
hardening request. Trace relevant trust boundaries, validate findings against
the application, and give prioritized fixes. Keep review requests read-only and
apply verified changes only within remediation scope.

## Verify and report

After edits, rerun the affected tests and any applicable required checks. Inspect
the final diff for scope and unintended behavior changes. Report check results
from observed output, include any baseline failures and coverage gaps, and
separate verified security findings from unresolved leads.

# Loop recovery

A loop is repeated work without new evidence. Compare saved [checker
reports](checker.md) if they are available. A repeated snapshot and failure
means the observed workspace and failure both match a prior attempt. A repeated
failure across distinct snapshots means the edit failed to change the observed
outcome. Check the runtime, generated files, configuration, or other state the
checker could not see before making another edit.

A deliberate retry after fixing a
test runner, refreshing a generated asset, or changing the input can provide
new evidence. Record what changed and verify that the intended entry point is
being exercised.

1. **Pause on repetition.** If the next attempt would repeat the same edit and
   check under the same conditions, pause before editing. Note the expected
   outcome, the actual symptom, the command or entry point that produced it, and
   the last distinct change.
2. **Reconcile the current state.** Reread the named files and current diff.
   Confirm which checkout, artifact, runtime, or test the command is using.
   Compare the actual failure with prior output. Preserve user changes and
   isolate your own edits before considering any reversal.
3. **Run a discriminating check.** State one falsifiable explanation and pick
   the smallest check that can distinguish it from another plausible cause.
   For example, when a source edit seems ignored, confirm whether the test
   imports the source or a built copy before rewriting the edited function.
   When different patches keep failing the same assertion, inspect which path
   reaches it and verify the expected contract.
4. **Make one evidence-led change.** Keep the diff narrow and rerun the check.
   If the result is unchanged, keep investigating only if there is a distinct
   hypothesis and a check you can run. If no such check remains, stop retrying
   and report the exact blocker, what was tried, and what observation or input
   would allow progress. A changed failure is new evidence to evaluate.

For a broad cleanup, capture newly noticed issues separately so they do not
restart the work already verified.

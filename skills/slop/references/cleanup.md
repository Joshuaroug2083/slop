# Cleanup and documentation

## Find the smallest useful edit

- Trace at least the active caller and the relevant test before merging duplicate
  branches or moving code. Duplicate-looking callers may need distinct behavior
  for a permission boundary, side effect, or legacy format.
- Start with a narrow slice. Apply the repository formatter to handwritten files
  in scope. Split nested expressions into steps with names that explain domain
  facts. Extract a function when the boundary helps explain behavior or serves a
  real caller.
- Find references to seemingly unused code, including route registrations,
  configuration strings, public exports and tests. If its use remains uncertain,
  report it and preserve it.
- Find the source and generation command for generated assets. A change to an
  output should follow the source and build workflow.

## Keep docs usable

Check examples against caller signatures and return values. Document inputs,
outputs, errors, or guarantees when a maintainer needs them. Explain a
non-obvious invariant close to the code that enforces it. Run changed examples
where feasible. Remove contradictory or obsolete guidance where you can verify
the replacement.

## Worked example

An invoice formatter has two branches that produce the same output and a README
showing a string where the implementation expects a number. Confirm how the
function is called, and whether its optional mode parameter is public. Collapse
the identical branches, preserve supported calls, and update the README with a
numeric example. Rerun the unchanged legacy-call test and check that the doc
example gives the expected formatted total.

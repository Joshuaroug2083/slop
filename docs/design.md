# Design and validation

Slop ships a portable agent workflow and a separate check runner using only the
Python standard library. The agent makes review and refactoring decisions. The
checker runs selected project tools, determines pass or fail from their exit
status, and records evidence the agent can use. A repository can require the
checker in a pull request workflow.

## Supported scope

- The included configurations cover Python and npm-based JavaScript/TypeScript
  projects. Other projects can supply their own trusted commands. Each config
  is selected explicitly.
- The checker records the outcome of every selected command and distinguishes
  required failures from advisory results. Compact reports avoid copying raw
  tool logs into an agent's handoff.
- Loop detection compares the files and results it can observe. It can flag an
  identical workspace and failure or a similar failure after a new edit. The
  agent uses a targeted hypothesis to investigate the cause.
- Security review pairs configured scanners with source-level reasoning about
  active trust boundaries. The scope of a security claim depends on what the
  reviewer could verify from source, configuration, and tools.

## Release checks

Run `python -B -m unittest discover -s tests -v` from the Slop repo. The suite
copies the skill into each documented client layout, validates that references
ship with it, and runs the CLI from those copies against temporary projects.

| Scenario | Observable result |
| --- | --- |
| Required and advisory checks | Required pass, fail, missing-tool, and timeout outcomes produce the expected exit status. Advisory results remain visible. |
| Reports | Eligible file and line locations and supported analyzer identifiers are extracted. Raw logs are omitted. |
| Loop recovery | The same Git state and failure recur, then a changed Git state with the same failure is reported separately, and a corrected run clears the failure. |
| Native discovery | Install into a new project, then check that the client lists Slop. |
| Native execution | Ask the agent to use the installed skill on a small dirty-code fixture. Verify original tests and updated docs, or verify a stalled-run diagnosis or a read-only audit. Record client limitations. |

When testing automatic discovery, start a fresh session with a matching request
and no skill name. Record whether it was invoked. When testing explicit
execution, select Slop and check its output and the actual project state.

## Native cleanup smoke test

1. Copy the files in [`tests/fixtures/agent-cleanup`](../tests/fixtures/agent-cleanup)
   into a disposable project. Initialize it as a Git repository and run
   `node --test format-invoice.test.cjs` to establish the baseline.
2. Install the complete skill using the client path in the README. Start a
   fresh session and confirm Slop appears in the client's skills list.
3. Select Slop and ask it to clean up the invoice formatter and correct its
   usage example while preserving legacy callers and leaving tests unchanged.
4. Inspect the resulting diff and rerun the original test. The duplicated
   implementation should be gone, the usage example should use a supported
   input, and the existing tests should pass.

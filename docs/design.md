# Design and validation

## Design choices

- Keep one Agent Skills package so the workflow and its references stay in
  sync across clients. Tool-specific installation details live in the README.
- Start from the user's intent. Review requests produce evidence and proposed
  next steps. Edit requests produce a focused diff and verification.
- Treat structure and formatting as improvements to existing code. Observe the
  public contract first so simpler code still handles legacy inputs, errors, and
  side effects.
- Give loop recovery a clear stopping rule. A repeated attempt earns another
  pass only when the agent can identify a distinct cause and check it.
- Make security review application-specific. Prioritize evidence from reachable
  code and effective configuration, then propose a fix and acceptance checks.

## Release checks

| Scenario | What to verify |
| --- | --- |
| Skill package | The skill name matches its folder. The entry point and both references are present. Installation instructions point to the whole folder. |
| Cleanup | Give an agent a dense function with duplicated behavior and a stale usage example. The result is readable, the documentation matches its input contract, and unchanged tests pass for current and legacy callers. |
| Loop recovery | Give an agent a persistent test failure after previous source edits. When the test consumes an outdated build, it identifies the actual entry point, regenerates the output through the project command, and verifies a passing result. The correct source stays intact. |
| Read-only security review | Give an agent a small application with an intended authorization boundary. It traces the relevant call path, reports the missing control and a specific remediation, and leaves all repository files intact. |

Exercise these with fresh projects and disposable data. Validate observed
behavior, including the final diff and test results, since prompts can produce
different results across models and client configurations.

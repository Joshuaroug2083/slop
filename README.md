# Slop

Slop is an open-source skill for people building software with AI coding agents.
It helps your agent untangle existing code, document how it works, get unstuck
when the same edit keeps coming back, and review the parts of your app that
handle sensitive data or permissions.

## Install

Copy the whole [`skills/slop`](skills/slop) folder from a clone or downloaded
ZIP into your agent's project skills directory. Keep `SKILL.md` and the
`references` folder together. Start a new session in the target repository.

| Agent | Project path | How to use it |
| --- | --- | --- |
| Codex | `.agents/skills/slop/` | Select or mention `$slop`. [Codex skills](https://learn.chatgpt.com/docs/build-skills) |
| Claude Code | `.claude/skills/slop/` | Type `/slop`. [Claude Code skills](https://code.claude.com/docs/en/skills) |
| GitHub Copilot in VS Code | `.github/skills/slop/` | Select `/slop` in agent chat. [Copilot skills](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills) |
| OpenCode | `.opencode/skills/slop/` | Ask OpenCode to load and use the `slop` skill. [OpenCode skills](https://opencode.ai/docs/skills/) |
| Other compatible agents | The agent's documented skills directory | Ask it to use Slop. [Agent Skills specification](https://agentskills.io/specification) |

The skill itself has no package dependencies. It uses the checks and tools your
agent can access in the target project.

## Try it

Select Slop in your agent and give it a request with a clear scope.

> Clean up the order service and update its setup notes. Keep API behavior the
> same and run the relevant tests.

> The same test keeps failing after the agent rewrites the same function.
> Inspect the current diff and find out what the test is actually running
> before making another change.

> Review the billing routes for security weaknesses. Rank the findings, show
> the affected code, and give me a concrete fix for each. Leave the files
> untouched.

> Fix the verified authorization findings in the billing routes and add local
> regression coverage for allowed and denied access.

## What you get

- Smaller, readable edits that follow your project's conventions. Setup and
  usage docs stay aligned with the code.
- A checkpoint when the same failure or patch recurs. The agent checks its
  assumptions and reports what would unblock it if evidence runs out.
- Security findings tied to your application's trust boundaries. Reports include
  the affected code, likely impact, and remediation, with limits stated where
  coverage depends on tooling or deployment details.

See the [design and validation plan](docs/design.md) for the release checks.

## Contributing

Open an issue or pull request with a small, sanitized example, the intended
outcome, and the result you observed. Keep real credentials and customer data
out of examples.

## License

[MIT](LICENSE)

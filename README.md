# Slop

Slop helps coding agents clean up existing code, improve documentation, recover
from repeated edits, and review application security. It includes an agent skill
and a Python checker that runs your project tools and records the results.

## Install the skill

Download the [latest release](https://github.com/Joshuaroug2083/slop/releases/latest)
or clone this repository. The installable folder is [`skills/slop`](skills/slop).
Copy that entire folder, including `SKILL.md`, `references`, and `scripts`, into
the **project you want to work on**. Start a new agent session in that project.

| Agent | Resulting path in your project | Invoke |
| --- | --- | --- |
| Codex | `.agents/skills/slop/` | Select or mention `$slop`. [Codex skills](https://learn.chatgpt.com/docs/build-skills) |
| Claude Code | `.claude/skills/slop/` | Type `/slop`. [Claude Code skills](https://code.claude.com/docs/en/skills) |
| GitHub Copilot in VS Code | `.github/skills/slop/` | Select `/slop` in agent chat. [Copilot skills](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills) |
| OpenCode | `.opencode/skills/slop/` | Ask OpenCode to load Slop. [OpenCode skills](https://opencode.ai/docs/skills/) |

Other tools that support the Agent Skills format use their documented skill
directory. [Agent Skills specification](https://agentskills.io/specification)

## Run the checker

The checker needs Python 3.11 or newer. Your configured formatter, linter,
tests, and security tools need to be available in the project environment.
You can use the checker from a terminal or through the installed skill.

1. Copy a [Python configuration](examples/python/slop.toml) or
   [JavaScript/TypeScript configuration](examples/javascript/slop.toml) into
   your project as `slop.toml`.
2. Review the commands and adapt them to your repository. Select check-only
   formatters. Dependency auditors may need network access.
3. Run the checker, using the path to the installed script. The Codex layout
   below is one example.

```sh
python .agents/skills/slop/scripts/slop.py check --root . --config slop.toml
```

Use `--json` to save results for later comparison. Save each attempt outside
the project or in a Git-ignored location. See the
[checker reference](skills/slop/references/checker.md) for report fields,
advisory checks, and how to compare attempts.

## Use it with an agent

> Clean up the invoice formatter and update its usage example. Preserve
> legacy callers and run the project's configured checks before and after.

> The same tax test keeps failing after source rewrites. Compare the last
> two attempts and find out which file the test actually runs.

> Review our billing routes for security weaknesses. Give me verified findings
> with source locations and concrete fixes. Leave source files untouched.

## Require Slop on pull requests

Copy the [GitHub Actions example](examples/slop-check.yml) into your project's
`.github/workflows/` directory. Add the tool and dependency setup for your
project and commit a reviewed `slop.toml` at its root. After a successful run,
configure the **Slop checks** job as a required status check on the target
branch. Require review for changes to the workflow and configuration so the
maintainers control what gets enforced. The example runs on pull requests with
read-only repository access. [Required status checks](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)

## Contributing

Run the [design and validation checks](docs/design.md) before submitting changes.
Use disposable fixtures and sanitized examples in issues and pull requests.

## License

[MIT](LICENSE)

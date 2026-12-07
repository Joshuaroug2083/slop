# Defensive security review

## Scope and evidence

Review source, checked-in configuration, manifests, and existing tests in the
user's authorized repository. Use static inspection and safe local checks,
including repo-approved analyzers where appropriate. Keep review read-only
unless remediation is requested. Avoid live-target probing, exploit development,
and disclosure of secret values. Treat scanner output as a lead and keep private
code and credentials out of external services.

Locate the real entry points, identities and roles, sensitive data, and external
systems. Check what controls are applied in the effective runtime configuration.
Use the paths that fit the application.

| Application surface | Inspect |
| --- | --- |
| Web apps and APIs | Server-side authentication and object-level authorization, tenant scoping, input validation, safe database APIs, output encoding, session rules and browser request protections where applicable. |
| File processing, desktop apps, and CLI tools | Paths and archive destinations, safe process APIs, untrusted file parsing, sensitive local storage, and least-privilege execution. |
| Webhooks, jobs, and integrations | Sender validation, freshness and deduplication where needed, outbound destinations, trusted retry behavior, and handling of partial failures. |
| Dependencies, CI, and deployment | Resolved dependencies, reachable advisory impact, credential permissions, secret storage, sensitive logs, and unsafe production defaults. |

Trace untrusted input or identity through the active handler to the sensitive
operation. Account for middleware, framework defaults, caller checks, and
deployment overrides. For dependency findings, confirm the resolved version
against a reliable advisory and identify whether or how the project uses the
affected component. Label unknown deployment facts and unverified leads
separately. Avoid claiming coverage for code paths or deployment state that
were unavailable.

## Use checker evidence

If the repository has an approved scanner configuration, use the checker report
to record the analyzer, exit status, and available locations or advisory IDs.
A command that could not run leaves that surface unverified. A clean dependency
report covers the dependencies it resolved. A source-level review still follows
identity, input, and sensitive data through the application.

## Findings and remediation

- Order findings by severity and use application impact, exposed data,
  prerequisites, and affected users to justify the order. Keep confidence
  separate from severity. Reference a file and line or symbol, describe the
  missing control and consequence, and give a specific fix. Redact credentials
  and other sensitive data from evidence.
- If a secret is tracked, recommend revocation and rotation and describe the
  affected location without including its value. Treat removal from the current
  file and credential replacement as separate tasks.
- Fix at the boundary shared by affected paths where practical. Keep intended
  access and supported use cases working. Test allowed and denied outcomes in a
  local fixture or with test doubles and rerun relevant checks.
- Record which findings were fixed, which need follow-up, and any deployment,
  data, or compatibility decisions that require the maintainer. If there are no
  verified findings, state the reviewed surfaces and limits.

## Worked example

An authenticated reports route looks up a stored record. Confirm the route
uses a server-provided identity and trace it to the data lookup. If the
application requires tenant isolation, identify where the lookup enforces that
boundary. When the control is missing, report the handler and lookup, name the
affected tenants and data, and propose adding tenant scope at the shared
lookup. Preserve the application's existing denied-response behavior. When a
fix is authorized, verify in local tests that same-tenant access succeeds and
access outside that tenant follows the expected denial behavior.

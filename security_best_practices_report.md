# AMO Security Test Report

## Executive summary

The repository is a local CLI skill package, not an internet-facing web
service. No critical or high-severity issue was found in the reviewed Python
and Node.js helpers. The main identified resource-exhaustion risk was fixed by
adding bounded input handling for JSON, contract, and baseline data.

## Scope

- Python helpers under `scripts/` and `tests/`
- Node.js helpers under `scripts/*.mjs`
- Git worktree and execution-contract parsing
- Secret handling and repository content

Out of scope: provider infrastructure, Ollama itself, Codex/Claude account
authentication, and any remote production deployment.

## Findings

### SEC-001 — Unbounded local input could exhaust resources — Fixed — Medium

The JSON stdin, execution contract, and baseline inputs were previously read
without an explicit size limit. A local caller able to invoke these CLIs could
provide a very large payload and cause excessive memory or parsing work.

Mitigation:

- `scripts/agent_state.py:15,41-48` caps JSON input at 1 MiB.
- `scripts/context_budget.py:17,84-91` caps JSON input at 1 MiB.
- `scripts/verify_patch.py:18-19,41-59,74-81` caps contract input at 256 KiB
  and baseline input at 1 MiB.
- Tests cover oversized JSON and contract inputs.

### SEC-002 — Path traversal in reported changed files — Protected

`scripts/verify_patch.py:62-71` rejects absolute paths, `..` path segments,
empty paths, and the repository root. A regression test covers parent traversal.

### SEC-003 — Command injection through task or provider fields — Not found

The reviewed helpers do not use `shell=True`, `os.system`, JavaScript eval,
or dynamic command construction from task text. Git is invoked with an argument
array in `scripts/verify_patch.py:23-29`.

### SEC-004 — Secret leakage in repository or reports — Not found

The repository scan found no literal API key pattern. Credential guidance
explicitly forbids placing keys in code, prompts, handoffs, logs, screenshots,
or commit messages. Unit coverage checks the guidance and repository content.

## Security checks performed

- Ruff security-adjacent static review and lint checks
- Python compile check
- Node syntax checks
- 17 unit tests, including malformed/oversized input and path traversal
- Secret-pattern scan
- `git diff --check`
- Skill package validator

## Residual risks

- This package does not provide a network service, authentication layer, or
  provider proxy; those integrations need separate security review when added.
- The CLI caller must not let an untrusted user control `--root` or provider
  credential environment variables. Host applications should constrain the
  repository root and use an OS keychain or secret manager.
- Quota and provider API responses are trusted inputs only after the host
  validates their schema and provenance.

## Verdict

The reviewed local helper package is ready for the current v1.1 security scope,
with SEC-001 fixed and regression-tested. No external attack or real credential
was used during testing.

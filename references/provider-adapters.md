# Provider Adapter Reference

The core skill is provider-neutral. Load only the section for the active host.

## Codex

Install the skill into the Codex skills directory or use the built-in skill installer. Keep `agents/openai.yaml` optional and Codex-specific.

## Claude

Place `SKILL.md` in the supported skills directory or plugin package. Keep provider metadata separate from the portable workflow.

## Gemini

Load the Markdown file through the supported skills directory or project instruction file. Do not assume Claude command wrappers are available.

## Copilot and IDE agents

Use the host’s instruction/rules directory. If skill discovery is unavailable, reference the portable `SKILL.md` from the project instructions.

## Ollama and local APIs

The host may run the read-only `scripts/capability_probe.py` helper to discover
the endpoint and model list. It supports Ollama `/api/tags` and the
OpenAI-compatible `/v1/models` endpoint. A model list does not prove tool,
filesystem, or terminal access. Until a separately capability-probed workspace runner exists,
the safe mode is `proposal`: the model may suggest a patch, but the primary
agent must apply and verify it.

The probe reports endpoint reachability, model availability, and the explicit
absence of workspace access. It does not download models or grant permissions.

### Local workspace runner

`scripts/local_agent_runner.py` supports two transport protocols:

- `ollama`: native `/api/chat` messages and tool calls.
- `openai-compatible`: `/v1/chat/completions`, used by llama.cpp,
  LM Studio, vLLM, LocalAI, and similar local servers.

The runner exposes only `read_file`, scoped `write_file`, scoped `apply_patch`,
and one preconfigured `run_test` command. It rejects remote endpoints unless
`--allow-remote` is explicitly supplied, blocks path traversal, limits file and
response sizes, and returns `completed` only when the post-change test passed
and the real working-tree diff is present. If the server does not return tool
calls, the result remains a proposal/no-op.

For hosted quota checks, `scripts/quota_probe.mjs` supports an explicit
OpenRouter key probe. Anthropic and OpenAI quota values remain `unknown` unless
the user supplies an approved provider-admin integration; unknown quota must
pause billable work and ask the user.

## Hosted and host-managed providers

`scripts/provider_runner.py` uses the common AMO tool contract with these
transports:

- `anthropic`: Messages API `tool_use` and `tool_result` blocks.
- `gemini`: `functionCall` and `functionResponse` parts.
- `openai-compatible`: local servers and any explicitly approved compatible
  endpoint.

GitHub Copilot is host-managed: Copilot CLI extensions and IDE agents own the
session, authentication, and tool execution. AMO therefore integrates through
the host adapter contract rather than pretending that a Copilot subscription is
a generic model API key. `scripts/copilot_host_adapter.py` provides a
line-oriented bridge: a Copilot extension sends a normalized `tool_call` event
and receives a scoped `tool_result`. Copilot authentication remains in the host
and is never copied into AMO.

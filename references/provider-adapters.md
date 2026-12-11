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

The skill does not call Ollama directly. The host agent discovers available models, selects one, and passes the relevant task context plus handoff summary.

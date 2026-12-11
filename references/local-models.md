# Local Models Reference

Discover local resources before assigning work. Common sources include Ollama, LM Studio, llama.cpp servers, local OpenAI-compatible endpoints, and IDE agents.

## Discovery

- Check the runtime actually available in the current environment.
- Record model name, context limit if known, tool support, and latency expectations.
- Treat unavailable models as unavailable; do not silently install or download them.

## Good local assignments

- Repository inventory and file relationship checks
- Focused implementation in a bounded file set
- Unit tests, lint, formatting, and repetitive transformations
- Documentation drafts and translation passes
- First-pass accessibility or performance checks

## Escalation signals

Escalate when requirements are ambiguous, context is too large, the same failure repeats, the change is security-sensitive, or the result cannot be independently verified.

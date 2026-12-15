# AMO — Adaptive Model Orchestrator

## Project identity

- Project name: `AMO_adaptive-model-orchestrator`
- Local workspace: `/Users/lventctn/Developer/AMO`
- GitHub repository: https://github.com/lcetin66/adaptive-model-orchestrator
- Second-brain wiki: `/Users/lventctn/Documents/ikinci-beyin/AMO-wiki`
- Graphify project space: `/Users/lventctn/Documents/graphify-beyin/AMO`
- Graphify output: `/Users/lventctn/Documents/graphify-beyin/AMO/graphify-out`

## Purpose

AMO is a general-purpose skill and orchestration approach for choosing the
right AI model for each stage of a project instead of defaulting to the largest
model. It should work across instruction-based AI environments such as Codex,
Claude, Gemini, Copilot, Ollama and OpenRouter.

## Core decisions

1. Break work into stages such as planning, implementation, testing, review,
   security and delivery.
2. Prefer capable local models for bounded, low-risk work when available.
3. Escalate to a stronger hosted model when complexity, uncertainty, risk or
   accuracy requirements increase.
4. Use fixed guardrails together with confidence and failure signals.
5. Require handoff notes whenever the active model changes. Preserve the goal,
   decisions, rejected approaches, changed files, tests and unresolved risks.
6. Keep model aliases and provider-specific configuration separate from the
   general routing policy.
7. Never store API keys, passwords, FTP credentials or database credentials in
   this project context.

## Model ecosystem discussed

- Local: Ollama models, including Qwen coder/general models and Bilge models.
- Hosted/fallback: OpenRouter and other supported AI providers.
- The orchestrator does not train a new model; it routes work and preserves
  context between agents and models.

## Continuity rules for future chats

- Treat this file as the canonical AMO project context.
- Keep AMO independent from the 3CCS Django project and the LCEditor project.
- Before changing architecture, routing rules or public documentation, update
  this context and the corresponding wiki/graph notes.
- Preserve existing decisions unless the user explicitly changes them.

## Related local skill

The installed general skill is located at:

`/Users/lventctn/.codex/skills/adaptive-model-orchestrator/SKILL.md`

## v1.1 execution reliability handoff

The current implementation brief, observed agent failures, fallback policy,
patch verification rules, thread lifecycle requirements and localized agent
identity proposal are recorded in:

`V1.1_AGENT_EXECUTION_HANDOFF.md`

Read this file before changing AMO routing, agent execution or model fallback
behavior. It is also copied to the second-brain and Graphify AMO contexts.

## Local model coding-agent diagnosis and solution

The verified local-agent issue and the proposed fix are recorded in:

`LOCAL_AGENT_RUNNER_SOLUTION.md`

Summary: local models are routed through `scripts/local_agent_runner.py` only
when a capability probe, explicit workspace root/write scope, and primary test
command are configured. The runner supports native Ollama and the
OpenAI-compatible local protocol used by llama.cpp, LM Studio, vLLM and
similar servers. Without that configuration they remain `proposal` agents.
A local agent result is `completed` only after a real diff and post-change test
are verified; plan-only or unchanged results are `no-op`.

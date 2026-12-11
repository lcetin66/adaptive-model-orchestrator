# Adaptive Model Orchestrator

An AI-agent skill for choosing the right model for each stage of a project.

It helps an agent dynamically switch between local and hosted models according to task complexity, context size, quality requirements, latency, cost, and available tools. Local models are preferred whenever they are capable enough for the task.

## Project tree

```text
adaptive-model-orchestrator/
├── SKILL.md              # Provider-neutral orchestration instructions
├── README.md             # Installation, usage, and project overview
├── LICENSE               # MIT license
└── agents/
    └── openai.yaml       # Optional Codex UI metadata
```

`SKILL.md` is the portable core. The `agents/openai.yaml` file is optional and only adds Codex-specific display metadata; other AI systems can use the skill without it.

## What it covers

- Project discovery and planning
- Agent orchestration and task handoffs
- UI and UX work
- Coding and refactoring
- Debugging and testing
- Security, accessibility, and performance reviews
- Delivery and final verification

## Routing principles

1. Use a fast local model for small, low-risk, well-defined tasks.
2. Use a local coding model for focused implementation and test work.
3. Use a stronger model for architecture, large-context work, ambiguous bugs, and high-risk changes.
4. Use independent review for security, authentication, payments, production deployments, and other irreversible actions.
5. Preserve a short handoff summary whenever the active model or agent changes.
6. Never assume a model is available. Discover the environment first and fall back safely when a provider is unavailable.

## Installation

Install from GitHub with the Skills CLI:

```bash
npx skills add https://github.com/lcetin66/adaptive-model-orchestrator
```

For Codex, the skill can also be installed from the repository using the built-in skill installer.

For other agents, install or copy the same skill directory into the agent's supported skills location. The portable entry point is always `SKILL.md`.

## Local models

The skill does not download or select a model by itself. It first checks what is already available through tools such as Ollama, LM Studio, llama.cpp, local APIs, or IDE agents. It then assigns suitable tasks to local models before using hosted models.

Typical local-agent tasks include repository exploration, focused code changes, tests, lint fixes, documentation drafts, and repetitive transformations.

## Supported environments

The core `SKILL.md` is provider-neutral and can be adapted to Codex, Claude, Gemini, GitHub Copilot, Cursor, Antigravity, OpenRouter, Ollama, and other agent systems that support Markdown-based skills or instructions.

The optional `agents/openai.yaml` file only provides Codex UI metadata; it is not required by other agents.

## Handoff format

When switching models, preserve this compact context:

```text
PROJECT:
STAGE:
TASK:
ACTIVE MODEL/AGENT:
REASON:
COMPLETED:
CHANGED FILES:
TESTS:
RISKS/BLOCKERS:
NEXT STEP:
```

## License

MIT. See [LICENSE](LICENSE).

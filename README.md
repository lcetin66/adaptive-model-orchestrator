# 🧠 Adaptive Model Orchestrator

[![Agent Skills](https://img.shields.io/badge/Agent_Skills-compatible-2563eb?style=flat-square)](https://github.com/lcetin66/adaptive-model-orchestrator)
[![Provider](https://img.shields.io/badge/Provider-neutral-0f766e?style=flat-square)](SKILL.md)
[![License](https://img.shields.io/badge/License-MIT-f59e0b?style=flat-square)](LICENSE)

> A provider-neutral skill for choosing the right AI model, agent, and workflow at every stage of a project.

It helps AI systems switch between local and hosted models according to task complexity, context size, quality requirements, latency, cost, and available tools. Local models are preferred whenever they are capable enough for the task.

---

## 📁 Project Structure

```text
adaptive-model-orchestrator/
├── SKILL.md              # Portable orchestration instructions
├── SKILL.tr.md           # Turkish full reference
├── SKILL.de.md           # German full reference
├── README.md             # Documentation and usage guide
├── references/
│   ├── model-routing.md
│   ├── local-models.md
│   ├── provider-adapters.md
│   ├── handoff-protocol.md
│   ├── task-complexity.md
│   ├── security-and-risk.md
│   ├── SKILL.tr.md       # Turkish documentation link
│   └── SKILL.de.md       # German documentation link
├── agents/
│   ├── orchestrator.md
│   ├── model-router.md
│   ├── reviewer.md
│   └── openai.yaml       # Optional Codex UI metadata
├── evals/
│   ├── model-selection.md
│   ├── handoff.md
│   └── local-agent-routing.md
├── docs/
│   ├── getting-started.md
│   ├── codex.md
│   ├── claude.md
│   ├── gemini.md
│   └── copilot.md
├── scripts/
│   ├── validate_skill.py
│   ├── check_environment.sh
│   └── route_report.mjs
└── LICENSE               # MIT license
```

`SKILL.md` is the portable core. References are loaded only when needed. The Python, Shell, and JavaScript helpers are optional validation/reporting tools; other AI systems can use the Markdown core without them. The optional `agents/openai.yaml` file only adds Codex-specific display metadata.

## 🧩 Package Components

- **Core workflow:** `SKILL.md`
- **Decision references:** model routing, complexity, providers, handoffs, and risk
- **Agent roles:** orchestration, routing, and independent review
- **Evaluation cases:** repeatable checks for routing and handoff quality
- **Host documentation:** Codex, Claude, Gemini, and Copilot loading notes
- **Tooling:** Python validation, Shell environment checks, and JavaScript route reports

### 🌍 Documentation Languages

- [English — `SKILL.md`](SKILL.md)
- [Türkçe — `SKILL.tr.md`](references/SKILL.tr.md)
- [Deutsch — `SKILL.de.md`](references/SKILL.de.md)

## 🚀 What It Covers

- **Project discovery:** inspect the repository, tools, constraints, and available models.
- **Planning:** break a project into stages and select an appropriate model for each one.
- **Agent orchestration:** delegate focused tasks and preserve context across handoffs.
- **Implementation:** route coding, refactoring, tests, and repetitive transformations efficiently.
- **Design work:** choose suitable agents for UI, UX, accessibility, and motion tasks.
- **Quality gates:** use stronger or independent review for security, authentication, deployment, and other high-risk work.
- **Delivery:** verify the result and leave a concise, reusable handoff summary.

## 🧭 Routing Principles

1. Use a fast local model for small, low-risk, well-defined tasks.
2. Use a local coding model for focused implementation, tests, and repetitive changes.
3. Use a stronger model for architecture, large-context work, ambiguous bugs, and high-risk changes.
4. Prefer independent review for security, authentication, payments, production deployment, and irreversible actions.
5. Preserve a short handoff whenever the active model or agent changes.
6. Never assume a model is available. Discover the environment first and fall back safely.

## ⚙️ Installation

Install from GitHub with the Skills CLI:

```bash
npx skills add https://github.com/lcetin66/adaptive-model-orchestrator
```

For Codex, the skill can also be installed with the built-in skill installer. For other agent systems, install or copy the same directory into their supported skills location. The portable entry point is always `SKILL.md`.

### Loading into the active AI system

The skill is loaded as instructions; it is not trained into the model. Put `SKILL.md` in the target agent's skills, rules, instructions, or agent-configuration folder. If the system does not support skill folders, paste its contents into the project instructions or custom agent system prompt. When switching models, load the same file and pass the current task using the handoff format below.

## 🏠 Local Models

The skill does not download or select models by itself. It first checks what is already available through Ollama, LM Studio, llama.cpp, local APIs, or IDE agents, then assigns suitable work to local models before using hosted models.

Typical local-agent tasks include repository exploration, focused code changes, tests, lint fixes, documentation drafts, and repetitive transformations.

## 🌍 Supported Environments

The core skill is provider-neutral and can be adapted to Codex, Claude, Gemini, GitHub Copilot, Cursor, Antigravity, OpenRouter, Ollama, and other agent systems that support Markdown-based skills or instructions.

The optional `agents/openai.yaml` file provides Codex UI metadata only. It is not required by other agents, and no provider-specific file is needed to use the portable core.

## 🔄 Handoff Format

When switching models or agents, preserve this compact context:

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

## 📄 License

MIT. See [LICENSE](LICENSE).

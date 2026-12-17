# 🧠 AMO - Adaptive Model Orchestrator

**Version: 1.3.0**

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
├── README.tr.md          # Turkish documentation
├── README.de.md          # German documentation
├── references/
│   ├── model-routing.md
│   ├── local-models.md
│   ├── provider-adapters.md
│   ├── provider-credentials.md
│   ├── handoff-protocol.md
│   ├── execution-contract.md
│   ├── quota-and-consent.md
│   ├── capacity-and-failure.md
│   ├── localized-identity.md
│   ├── retry-and-quota-policies.md
│   ├── context-budgeting.md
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
│   ├── local-agent-routing.md
│   ├── local-agent-integration.md
│   └── quota-and-capacity.md
├── tests/
│   └── test_verify_patch.py
├── docs/
│   ├── getting-started.md
│   ├── codex.md
│   ├── claude.md
│   ├── gemini.md
│   └── copilot.md
├── scripts/
│   ├── validate_skill.py
│   ├── verify_patch.py
│   ├── identity_report.mjs
│   ├── agent_state.py
│   ├── quota_report.mjs
│   ├── quota_probe.mjs
│   ├── capability_probe.py
│   ├── capacity_report.py
│   ├── thread_lifecycle.py
│   ├── local_agent_runner.py
│   ├── provider_adapters.py
│   ├── provider_runner.py
│   ├── copilot_host_adapter.py
│   ├── context_budget.py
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
- [Türkçe — `README.tr.md`](README.tr.md)
- [Deutsch — `README.de.md`](README.de.md)

## 🚀 What It Covers

- **Project discovery:** inspect the repository, tools, constraints, and available models.
- **Capability routing:** scan local models into workspace-coder, patch-coder,
  planning/review, embedding, or general-chat categories and route by evidence.
- **Planning:** break a project into stages and select an appropriate model for each one.
- **Agent orchestration:** delegate focused tasks and preserve context across handoffs.
- **Implementation:** route coding, refactoring, tests, and repetitive transformations efficiently.
- **Design work:** choose suitable agents for UI, UX, accessibility, and motion tasks.
- **Quality gates:** use stronger or independent review for security, authentication, deployment, and other high-risk work.
- **Execution evidence:** require an observable diff and execution contract before accepting coding work as completed.
- **Provider trust:** require explicit credential, quota, data-flow, and external-call consent before using a hosted provider.
- **Capacity honesty:** explain when a local model or computer cannot reliably satisfy a task instead of accepting fabricated output.
- **Delivery:** verify the result and leave a concise, reusable handoff summary.

Runtime helpers provide read-only Ollama capability probing, conservative local
memory-fit reporting, terminal-state thread closure, and an OpenRouter quota
probe. Missing credentials or provider-admin access produce an explicit
`unknown` result and never trigger a billable call automatically.

Runners can also write a privacy-preserving task report with
`--report-file`. It records the orchestrator, delegated provider/model/role,
input/output/total tokens, and known cost totals without storing prompts,
responses, or credentials. Local-token savings are reported as an estimate,
because the cloud counterfactual cannot be observed.

`provider_runner.py` normalizes native Ollama, OpenAI-compatible local servers,
Anthropic, and Gemini tool calls into the same AMO workspace contract. Copilot
uses the same contract through a host adapter because Copilot CLI and IDE
extensions own the session and tool lifecycle.

Model health evidence is recorded with `scripts/model_health.py`; a model that
returns malformed output, no-op tool proposals, or failed tests is routed as
`proposal-only` until a new verified smoke test changes its status.
The runner stores this state under `.amo/model-health.json` by default and
requires an explicit `--force-probe` to retest a rejected model.

## v1.1.1 Changes

- Added privacy-preserving escalation event logging.
- Added trigger categories for repeated no-ops, repeated failures, timeouts,
  scope violations, malformed output, unsupported models, quota thresholds, and
  insufficient local capacity.
- Added escalation summaries so retry and fallback rules can be measured over
  time.
- Integrated repeated retry evidence with the agent-state fallback decision.
- Added end-of-task token, provider-role, local-savings estimate, and cost
  reporting when provider usage and pricing are available.

## v1.1.2 Changes

- Detects a missing first tool call earlier instead of waiting for a long loop.
- Makes the local execution contract explicitly require a write tool and test.
- Records privacy-preserving tool-call summaries for local agents.
- Chooses conservative context and timeout defaults by model family.
- Adds an opt-in, scope-checked text-patch fallback with test verification.

## v1.1.3 Changes

- Classifies JSON-like fake tool calls as `malformed-tool-call` before any tool
  execution and routes them to fallback.
- Caps caller-provided timeouts by conservative model-family limits.
- Couples context input bounds to the selected model context window.
- Adds regression coverage for malformed tool-call detection and the tightened
  limits.

## v1.1.4 Changes

- Writes usage reports for timeout, connection, and response failures.
- Adds an explicit temporary-workspace self-test for `read_file`, `apply_patch`,
  and `run_test`.
- Keeps workspace-agent verification false unless all required tools pass the
  self-test; capability listing alone is not treated as proof.

## v1.1.5 Changes

- Adds a separate, generalizable LM Studio provider adapter.
- Keeps Ollama and OpenAI-compatible message transformations independent.
- Adds stable provider connection, timeout, response, and tool-call errors.
- Makes the workspace self-test temporary, generic, and independent of project
  or model names.
- Keeps test models and projects in test/runtime fixtures rather than core
  routing behavior.
- Makes repeated OpenAI-compatible patch calls idempotent and preserves the
  last verified patch when the tool-round limit is reached.

## v1.1.6 Changes

- Verifies the common OpenAI-compatible loop with real authenticated Jan traffic.
- Fixes `/v1` endpoint normalization for local OpenAI-compatible servers.
- Adds strict self-test enforcement for `read_file → apply_patch → run_test`.
- Adds fixtures for JSON-string arguments and rejected-patch recovery.

## v1.1.7 Changes

- Separates provider transport adapters from model-output format profiles.
- Normalizes native calls, Qwen `<tool_call>` XML text, and JSON text into one
  safe tool-call representation.
- Adds model-format registry and fixtures without hard-coding a provider,
  model name, or project.
- Keeps unknown text non-executable and preserves the existing scope, patch,
  test, and primary-review gates.

## v1.1.8 Changes

- Converts missing or malformed model-format output into a structured failure.
- Prevents parser tracebacks from escaping workspace self-tests.
- Keeps `workspaceAgentVerified` false unless the complete tool chain succeeds.

## v1.1.9 Changes

- Normalizes plain unified diffs and Markdown-fenced `diff`/`patch` output.
- Applies the same normalization to `apply_patch` arguments and text fallback.
- Allows valid text diffs to continue through scope, `git apply --check`, and
  test gates without adding a model-specific adapter.

## v1.2.0 Changes

- Adds automatic registry-driven normalization for native calls, JSON calls,
  Qwen XML, plain/fenced unified diffs, and JSON-contained patches.
- Routes tool-call-incapable models through the safe `patch-text` path.
- Records patch production, patch application, test execution, and workspace
  verification separately for each model.
- Adds an opt-in direct-versus-AMO Ollama comparison helper with raw outputs.

## v1.3.0 Changes

- Adds a persistent local capability registry.
- Classifies models as workspace-coder, patch-coder, planning/review,
  embedding, or general-chat using evidence.
- Routes tasks from the registry without requiring users to know model names.
- Keeps workspace-coder status gated by the real self-test.

Run `scripts/environment_inventory.py` at project start to discover available
local models, classify their intended purposes, compare local capacity, and
produce an approval-gated cloud-only or local routing plan. It never downloads
a model or spends against a cloud provider automatically.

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

## v1.1 Changes

Version 1.1 focuses on agent execution reliability and evidence-based task
completion:

- Added an execution contract with explicit `completed`, `no-op`, `failed`,
  and `unavailable` states.
- Added patch verification against the real Git working tree and declared
  write scope.
- Added a rule that plan-only agent responses cannot be treated as completed
  coding work.
- Added an execution-contract evaluation case for no-op detection and scope
  violations.
- Fixed the package validator so it resolves the repository's `references/`
  routing and handoff files correctly.
- Added provider credential, quota/consent, local-capacity, and localized-agent
  identity guidance for cross-provider workflows.
- Added deterministic agent retry/fallback and quota decision helpers, with
  unit coverage for no-op retries, unsupported models, and quota thresholds.
- Added context budgeting that removes unrelated history while preserving
  goals, constraints, decisions, risks, and the next step.
- Modernized the Python and Node.js helpers with explicit typing, validated CLI
  input, robust error handling, executable script entry points, and lint/format
  checks.

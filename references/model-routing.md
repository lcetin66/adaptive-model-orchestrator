# Model Routing Reference

Use this reference when two or more models can plausibly complete the task.

## Decision order

1. Availability and tool access.
2. Task fit and required language/framework knowledge.
3. Context capacity and expected input size.
4. Quality and error tolerance.
5. Latency, quota, and cost.

Choose the smallest capable model that clears the task threshold. Do not select by parameter count alone.

## Routing matrix

| Task | First choice | Escalate when |
| --- | --- | --- |
| File listing, summarization, simple docs | Fast local model | Context is unusually large or ambiguity is high |
| Focused code change | Local coding model | Multiple modules, unfamiliar framework, or repeated failures |
| UI implementation | UI-capable model plus visual tools | Layout, accessibility, or motion needs independent review |
| Architecture | Strong hosted or strongest available local model | Security, data, or irreversible migration is involved |
| Tests and repetitive fixes | Local coding model | The test exposes a non-local design problem |
| Security/auth/deployment review | Independent strong reviewer | Never downgrade solely to save tokens |

## Required routing record

```text
TASK TYPE:
SELECTED MODEL/AGENT:
WHY THIS FITS:
AVAILABLE FALLBACK:
EVIDENCE:
```

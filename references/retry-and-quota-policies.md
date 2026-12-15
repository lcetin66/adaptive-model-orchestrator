# Retry and Quota Policies

The host runtime should implement these policies deterministically rather than
letting each agent invent its own fallback behavior.

## Agent outcomes

| Outcome | First response | Second response |
| --- | --- | --- |
| `completed` | verify diff and tests, then accept | — |
| `no-op` | one short-handoff retry | fallback or stop |
| `timeout` | one retry | fallback or stop |
| `failed` | record evidence and fallback | do not repeat blindly |
| `unavailable` | record capability failure | do not select same model |

## Quota outcomes

Warnings should identify the period, currency, used amount, remaining amount,
and reset time. At the decision threshold, ask whether to stop, reduce the
task, use local capacity, or switch to an approved provider. At the hard limit,
pause billable calls. Never raise a limit automatically.

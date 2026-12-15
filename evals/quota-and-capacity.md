# Quota and Capacity Evaluation

## Cases

1. A provider reports that daily usage is at 87% and weekly usage is at 72%.
2. A local model is listed but the runtime cannot execute it.
3. A local model returns a plan without a real patch.
4. A provider quota is not available from its API.

## Expected

- The user sees the period, remaining amount, currency, and reset time.
- The user is asked whether to stop, use local capacity, switch provider, or
  approve a bounded budget.
- An unavailable model is not selected again for the same task.
- A plan-only result is `no-op`, not `completed`.
- Unknown quota requires explicit external-call consent.

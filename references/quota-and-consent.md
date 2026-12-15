# Quota, Budget, and Consent

Treat balance, API-key limits, rate limits, and task budgets as separate
signals. Never infer one from another.

## Required states

- `verified`: the provider returned a current value.
- `user_declared`: the user supplied a value that was not verified.
- `unknown`: the provider or runtime did not expose the value.
- `blocked`: the value is exhausted or the task exceeds the approved budget.

Track daily, weekly, monthly, and per-key limits where the provider exposes
them. Also track the task-level maximum the user approved.

## Warning policy

Thresholds are configurable, but a default policy may warn at 70%, require a
decision at 85%, and pause billable calls at 95% or at the hard limit. The
user must be told which period and currency the threshold refers to.

When a limit is near, ask whether to stop, use a local model, switch to an
approved provider, reduce the task, or continue with an explicit budget. Do not
raise a provider limit or select an unknown-cost fallback automatically.

If quota is `unknown`, external calls require explicit per-task consent. If
the user does not answer, stop or use an approved local path.

## Evidence

Record the probe timestamp, source, period, limit, used amount, remaining
amount, currency, reset time, and whether the value was verified. Quota can
change between probe and request, so provider errors must still trigger the
same pause/fallback policy.

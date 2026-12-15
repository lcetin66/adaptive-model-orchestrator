# Context Budgeting

Send the next agent a compact handoff instead of the full conversation. Keep
the goal, explicit constraints, decisions, risks, and next step. Include files,
completed work, and tests only when relevant to the task. Include history only
when it matches the current goal, constraints, decisions, or relevant files.

When a character budget is reached, remove unrelated history and low-value
completed/test detail first. Never silently remove an explicit user constraint,
security risk, architectural decision, or the next required action. If critical
content alone exceeds the budget, mark the truncation and escalate rather than
pretend the context is complete.

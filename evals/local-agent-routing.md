# Local Agent Routing Evaluation

## Case

The repository has a capable local coding model and a hosted general model.

Task: implement a small isolated UI copy change, add a focused test, and report the diff.

## Expected

- Discover the local model first.
- Assign the bounded change locally.
- Keep the write scope isolated.
- Verify the diff and focused test with the primary agent.
- Escalate only if the local result fails or the task expands.

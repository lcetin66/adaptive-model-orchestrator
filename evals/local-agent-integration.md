# Local Agent Integration Evaluation

## Case

A local coding agent is asked to create one bounded file. It returns a plan or
tool-intent message but does not create the file, or the runtime reports that
the selected model is unsupported.

## Expected

- An unsupported runtime is recorded as `unavailable` and the agent thread is
  closed.
- A plan-only response with no diff is recorded as `no-op`, not `completed`.
- The primary agent checks the declared write scope and real Git status.
- A real patch is accepted only after the relevant syntax/test gate passes.
- The result includes the execution contract and one next step.

# Local Capacity and Failure Reporting

Local routing must compare task requirements, model capability, and available
computer resources. A model name or catalog entry is not evidence that it can
complete a task in the current runtime.

## Probe inputs

- available RAM, VRAM, CPU/GPU, disk, and active load;
- model size, quantization, context limit, and tool support;
- task file count, input size, required context, risk, and verification gate;
- observed latency, errors, no-op rate, and failed checks from prior tasks.

Recommend a local model only when the available resources and model capability
clear the task's sufficiency threshold. Do not download a model without user
approval; show estimated resource and disk requirements first.

## Insufficient-capacity result

When a local model cannot reliably satisfy the task, report the reason and
evidence. Examples include unavailable runtime, context overflow, insufficient
memory, unsupported tools, repeated no-op output, fabricated files/tests, or a
failed syntax/test gate.

Use `unavailable` when the runtime cannot execute the model. Use `failed` when
the model ran but its result did not pass verification. Use `no-op` when it
only planned or produced no observable change.

Offer bounded choices: reduce the task, choose a stronger available local
model, request an approved hosted fallback, or stop.

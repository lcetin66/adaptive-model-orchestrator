#!/usr/bin/env node
// Copyright (c) 2026 LCetin
// SPDX-License-Identifier: MIT

const raw = process.argv[2];
if (!raw) {
  console.error("Usage: node scripts/quota_report.mjs '<quota JSON>'");
  process.exitCode = 1;
} else {
  let quota;
  try {
    quota = JSON.parse(raw);
  } catch (error) {
    console.error(`Invalid quota JSON: ${error.message}`);
    process.exitCode = 1;
  }

  if (quota) {
    const used = Number(quota.used);
    const limit = Number(quota.limit);
    const valid = Number.isFinite(used) && Number.isFinite(limit) && limit > 0;
    if (!valid) {
      console.log(JSON.stringify({ status: "unknown", reason: "missing-or-invalid-quota" }, null, 2));
    } else {
      const percentage = (used / limit) * 100;
      let status = "ok";
      if (percentage >= 95) status = "blocked";
      else if (percentage >= 85) status = "decision-required";
      else if (percentage >= 70) status = "warning";

      let actions;
      if (status === "ok") actions = ["continue"];
      else if (status === "warning") actions = ["inform-user", "continue-with-monitoring"];
      else if (status === "decision-required") actions = ["ask-user", "switch-local", "switch-approved-provider", "reduce-task", "stop"];
      else actions = ["stop-billable-call", "switch-local", "ask-user"];

      console.log(JSON.stringify({
        status,
        period: quota.period ?? "unknown",
        used,
        limit,
        remaining: Math.max(0, limit - used),
        currency: quota.currency ?? "unknown",
        resetAt: quota.resetAt ?? null,
        percentage: Number(percentage.toFixed(2)),
        actions,
      }, null, 2));
    }
  }
}

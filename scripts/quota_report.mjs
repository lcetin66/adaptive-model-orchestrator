#!/usr/bin/env node
// Copyright (c) 2026 LCetin
// SPDX-License-Identifier: MIT

const raw = process.argv[2];
if (!raw) {
  console.error("Usage: node scripts/quota_report.mjs '<quota JSON>'");
  process.exit(1);
}

let quota;
try {
  quota = JSON.parse(raw);
} catch (error) {
  console.error(`Invalid quota JSON: ${error.message}`);
  process.exit(1);
}

const used = Number(quota.used);
const limit = Number(quota.limit);
const valid = Number.isFinite(used) && Number.isFinite(limit) && limit > 0;
if (!valid) {
  console.log(JSON.stringify({ status: "unknown", reason: "missing-or-invalid-quota" }, null, 2));
  process.exit(0);
}

const percentage = (used / limit) * 100;
let status = "ok";
if (percentage >= 95) status = "blocked";
else if (percentage >= 85) status = "decision-required";
else if (percentage >= 70) status = "warning";

const actions = status === "ok"
  ? ["continue"]
  : status === "warning"
    ? ["inform-user", "continue-with-monitoring"]
    : status === "decision-required"
      ? ["ask-user", "switch-local", "switch-approved-provider", "reduce-task", "stop"]
      : ["stop-billable-call", "switch-local", "ask-user"];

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

#!/usr/bin/env node
// Copyright (c) 2026 LCetin
// SPDX-License-Identifier: MIT

// Read-only quota probe. It never prompts for or prints credentials.
const provider = process.argv[2];
if (!provider) {
  console.error("Usage: node scripts/quota_probe.mjs <openrouter|anthropic|openai>");
  process.exit(1);
}

if (provider !== "openrouter") {
  console.log(JSON.stringify({
    status: "unknown",
    provider,
    reason: "provider-admin-endpoint-or-credential-profile-required",
    actions: ["ask-user", "use-manual-quota", "do-not-spend-automatically"],
  }, null, 2));
  process.exit(0);
}

const key = process.env.OPENROUTER_API_KEY;
if (!key) {
  console.log(JSON.stringify({
    status: "unknown",
    provider,
    reason: "OPENROUTER_API_KEY-not-provided",
    actions: ["ask-user", "use-manual-quota", "do-not-spend-automatically"],
  }, null, 2));
  process.exit(0);
}

try {
  const response = await fetch("https://openrouter.ai/api/v1/key", {
    headers: { Authorization: `Bearer ${key}` },
    signal: AbortSignal.timeout(5000),
  });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const body = await response.json();
  const data = body.data ?? body;
  const limit = Number(data.limit);
  const usage = Number(data.usage);
  if (!Number.isFinite(limit) || !Number.isFinite(usage) || limit <= 0) {
    console.log(JSON.stringify({ status: "unknown", provider, reason: "provider-returned-no-usable-quota" }, null, 2));
  } else {
    console.log(JSON.stringify({ provider, used: usage, limit, currency: "USD", source: "openrouter-key", verified: true }, null, 2));
  }
} catch (error) {
  console.log(JSON.stringify({ status: "unknown", provider, reason: `quota-probe-failed: ${error.message}` }, null, 2));
}

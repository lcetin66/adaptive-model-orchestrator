#!/usr/bin/env node
// Copyright (c) 2026 LCetin
// SPDX-License-Identifier: MIT


const task = process.argv.slice(2).join(" ").trim();
if (!task) {
  console.error("Usage: node scripts/route_report.mjs <task description>");
  process.exit(1);
}

const text = task.toLowerCase();
const highRisk = /\b(auth|security|payment|production|delete|migration|credential|secret)\b/.test(text);
const ui = /\b(ui|ux|frontend|design|animation|accessibility|responsive)\b/.test(text);
const code = /\b(code|bug|fix|test|refactor|implement)\b/.test(text);
const discovery = /\b(inspect|discover|search|summarize|inventory|requirements)\b/.test(text);

let recommendation = "fast local model";
let taskType = "planning";
let fallback = "stronger available model after capability probe";
let verification = "record model availability, reason, fallback, and evidence";
if (highRisk) recommendation = "strong model plus independent review";
else if (ui) recommendation = "UI-capable model with visual verification";
else if (code) recommendation = "local coding model";
if (discovery) taskType = "discovery";
else if (code) taskType = "coding";
else if (ui) taskType = "design";
else if (highRisk) taskType = "review";

if (highRisk) fallback = "independent strong reviewer; stop if unavailable";
if (discovery) verification = "compare inventory and summary with the primary agent";
if (code) verification = "execution contract, write-scope check, diff, and focused test";

console.log(JSON.stringify({
  task,
  taskType,
  recommendedModel: recommendation,
  localOption: "capability-probed local model",
  fallback,
  verification,
  signals: { highRisk, ui, code, discovery },
}, null, 2));

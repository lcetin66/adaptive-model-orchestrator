#!/usr/bin/env node
// Copyright (c) 2026 LCetin
// SPDX-License-Identifier: MIT


const task = process.argv.slice(2).join(" ").trim();
if (!task) {
  console.error("Usage: node scripts/route_report.mjs <task description>");
  process.exit(1);
}

const text = task.toLowerCase();
const highRisk = /(auth|security|payment|production|delete|migration|credential|secret)/.test(text);
const ui = /(ui|ux|frontend|design|animation|accessibility|responsive)/.test(text);
const code = /(code|bug|fix|test|refactor|implement)/.test(text);

let recommendation = "fast local model";
if (highRisk) recommendation = "strong model plus independent review";
else if (ui) recommendation = "UI-capable model with visual verification";
else if (code) recommendation = "local coding model";

console.log(JSON.stringify({ task, recommendation, highRisk, ui, code }, null, 2));

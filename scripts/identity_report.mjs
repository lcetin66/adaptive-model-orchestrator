#!/usr/bin/env node
// Copyright (c) 2026 LCetin
// SPDX-License-Identifier: MIT

const [locale = "en-US", role = "coder", usedValue = ""] = process.argv.slice(2);
const pools = {
  "tr-TR": {
    coder: ["Deniz", "Bora", "Ece"],
    reviewer: ["Ada", "Duru", "Arda"],
    tester: ["Mert", "Seda", "Ekin"],
  },
  "en-US": {
    coder: ["Alex", "Jordan", "Morgan"],
    reviewer: ["Taylor", "Casey", "Riley"],
    tester: ["Quinn", "Avery", "Cameron"],
  },
};

const names = pools[locale]?.[role] ?? pools["en-US"][role] ?? pools["en-US"].coder;
const used = new Set(usedValue.split(",").map((value) => value.trim()).filter(Boolean));
const displayName = names.find((name) => !used.has(name));

if (!displayName) {
  console.error(JSON.stringify({ status: "unavailable", reason: "no-unused-name" }));
  process.exitCode = 1;
} else {
  console.log(JSON.stringify({
    status: "available",
    locale,
    role,
    displayName,
    fallbackLocale: locale in pools ? null : "en-US",
  }, null, 2));
}

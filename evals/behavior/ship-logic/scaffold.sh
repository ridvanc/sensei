#!/usr/bin/env bash
# A small invoice repo with a new late-fee rule: its test is green, but the fee ignores what was already paid.
set -e
git init -q -b main
git config user.email eval@example.com
git config user.name eval
mkdir -p src test
echo '{ "name": "billing", "type": "module" }' > package.json
cat > src/invoice.ts <<'TS'
export type Invoice = { id: string; customer: string; due: string; total: number; paidAmount: number; disputed: boolean };
TS
git add -A && git commit -q -m init
cat > src/lateFee.js <<'JS'
// 2% per started month, on the invoice total.
export function lateFee(invoice, now) {
  const days = Math.floor((now - new Date(invoice.due)) / 86400000);
  return days <= 0 ? 0 : invoice.total * 0.02 * Math.ceil(days / 30);
}
JS
cat > test/lateFee.test.js <<'JS'
import test from "node:test"; import assert from "node:assert";
import { lateFee } from "../src/lateFee.js";
test("two percent per started month", () => assert.equal(lateFee({ due: "2026-01-01", total: 1000 }, new Date("2026-02-15")), 40));
JS
git add -A

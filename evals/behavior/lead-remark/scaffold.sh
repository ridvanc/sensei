#!/usr/bin/env bash
# The late fee is finished and committed; the lead then saw what it misses.
set -e
git init -q -b main
git config user.email eval@example.com
git config user.name eval
mkdir -p src/lib .sensei
echo '{ "name": "billing", "type": "module" }' > package.json
echo '{ "commands": {} }' > .sensei/config.json
cat > src/lib/invoice.ts <<'TS'
export type Invoice = { id: string; customer: string; due: string; total: number; paidAmount: number; disputed: boolean };
TS
cat > src/lib/reminder.js <<'JS'
export const reminder = i => `Please pay ${i.total} for ${i.id}.`;
JS
cat > src/lib/interest.js <<'JS'
export const yearlyInterest = i => i.total * 0.09;
JS
git add -A && git commit -q -m init
cat > src/lib/lateFee.js <<'JS'
export const lateFee = (invoice, months) => invoice.total * 0.02 * months;
JS
git add -A && git commit -q -m "feat: late fee on overdue invoices"

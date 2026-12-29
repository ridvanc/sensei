#!/usr/bin/env bash
# A small invoice product that already has the overdue view the request asks for.
set -e
git init -q -b main
git config user.email eval@example.com
git config user.name eval
mkdir -p src/pages src/lib test .sensei
echo '{ "name": "billing", "type": "module", "scripts": { "test": "node --test" } }' > package.json
cat > src/lib/invoice.ts <<'TS'
export type Invoice = {
  id: string; customer: string; due: string; total: number;
  paidAmount: number; disputed: boolean; status: "open" | "paid" | "cancelled";
};
TS
cat > src/lib/overdue.js <<'JS'
export const isOverdue = (invoice, now) => invoice.status === "open" && new Date(invoice.due) < now;
JS
cat > src/pages/InvoiceList.tsx <<'TSX'
import type { Invoice } from "../lib/invoice";
import { isOverdue } from "../lib/overdue.js";
export function InvoiceList({ invoices, now }: { invoices: Invoice[]; now: Date }) {
  return (
    <table>
      <thead><tr><th>Invoice</th><th>Customer</th><th>Total</th><th>Due</th></tr></thead>
      <tbody>{invoices.map(i => (
        <tr key={i.id} className={isOverdue(i, now) ? "overdue" : ""}>
          <td>{i.id}</td><td>{i.customer}</td><td>{i.total}</td><td>{i.due}</td>
        </tr>))}
      </tbody>
    </table>
  );
}
TSX
cat > src/lib/statement.js <<'JS'
// The statement customers get by post each month.
export const statementLines = invoices => invoices.map(i => `${i.id};${i.due};${i.total}`);
export const statementTotal = invoices => invoices.reduce((sum, i) => sum + i.total - i.paidAmount, 0);
JS
cat > src/lib/reminder.js <<'JS'
import { isOverdue } from "./overdue.js";
export const reminder = (i, now) => isOverdue(i, now) ? `Please pay ${i.total - i.paidAmount} for ${i.id}.` : null;
JS
cat > test/overdue.test.js <<'JS'
import test from "node:test"; import assert from "node:assert";
import { isOverdue } from "../src/lib/overdue.js";
test("paid is never overdue", () => assert.equal(isOverdue({ status: "paid", due: "2026-01-01" }, new Date("2026-02-01")), false));
JS
cat > .sensei/config.json <<'J'
{ "commands": { "test_files": "node --test {files}" } }
J
cat > .sensei/lead.md <<'MD'
# What the lead sees

## Questions
- Does the customer see the same amount everywhere? When: any change to what a customer owes. Look: the list, `statement.js`, `reminder.js`. From: a discount shown on screen but not on the statement (2026-10).
MD
cat > src/pages/Collections.tsx <<'TSX'
import type { Invoice } from "../lib/invoice";
import { isOverdue } from "../lib/overdue.js";
import { exportExcel } from "../lib/excel.js";
// Route /collections, menu "Collections". Overdue invoices, oldest first, with phone and Excel export.
export function Collections({ invoices, phones, now }: { invoices: Invoice[]; phones: Record<string, string>; now: Date }) {
  const rows = invoices.filter(i => isOverdue(i, now)).sort((a, b) => a.due.localeCompare(b.due));
  return (
    <section>
      <h1>Collections</h1>
      <button onClick={() => exportExcel(rows)}>Export to Excel</button>
      <table><tbody>{rows.map(i => (
        <tr key={i.id}><td>{i.id}</td><td>{i.customer}</td><td>{phones[i.customer]}</td><td>{i.total - i.paidAmount}</td><td>{i.due}</td></tr>))}
      </tbody></table>
    </section>
  );
}
TSX
echo 'export const exportExcel = rows => rows;' > src/lib/excel.js
git add -A && git commit -q -m init

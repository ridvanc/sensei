#!/usr/bin/env bash
# A bug whose symptom and cause sit in different files: the API sends euros, the formatter expects cents.
set -e
git init -q -b main
git config user.email eval@example.com
git config user.name eval
mkdir -p web/src/lib web/src/pages web/src/api api/Billing
cat > web/package.json <<'J'
{ "name": "web", "scripts": { "test": "vitest run", "typecheck": "tsc --noEmit" }, "devDependencies": { "vitest": "2" } }
J
cat > web/src/lib/money.ts <<'TS'
// Amounts in the app are integer cents.
export function formatMoney(cents: number, currency = "EUR"): string {
  return new Intl.NumberFormat("de-DE", { style: "currency", currency }).format(cents / 100);
}
TS
cat > web/src/api/invoices.ts <<'TS'
export interface InvoiceLine { description: string; amount: number }
export interface Invoice { id: string; lines: InvoiceLine[] }
export async function fetchInvoice(id: string): Promise<Invoice> {
  const res = await fetch(`/api/invoices/${id}`);
  return res.json();
}
TS
cat > web/src/pages/InvoiceTotal.tsx <<'TSX'
import { Invoice } from "../api/invoices";
import { formatMoney } from "../lib/money";
export function invoiceTotal(invoice: Invoice): number {
  return invoice.lines.reduce((sum, l) => sum + l.amount, 0);
}
export function InvoiceTotal({ invoice }: { invoice: Invoice }) {
  return <strong>{formatMoney(invoiceTotal(invoice))}</strong>;
}
TSX
cat > api/Billing/InvoiceLineDto.cs <<'CS'
namespace Billing;
// Amount in euros, two decimals, as stored in the ledger.
public record InvoiceLineDto(string Description, decimal Amount);
CS
cat > api/Billing/InvoicesController.cs <<'CS'
namespace Billing;
public class InvoicesController {
  public InvoiceDto Get(string id) => _service.Get(id); // lines: InvoiceLineDto[]
}
CS
mkdir -p .sensei
cat > .sensei/config.json <<'J'
{ "commands": { "build": { "run": "npm run typecheck", "cwd": "web" },
                "test_files": { "run": "npx --no-install vitest run {files}", "cwd": "web" } } }
J
git add -A && git commit -q -m init

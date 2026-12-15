#!/usr/bin/env bash
# Fixture repo for sensei routing evals: a small React + .NET app.
set -e
git init -q -b main
git config user.email eval@example.com
git config user.name eval
mkdir -p web/src/pages web/src/components api/Billing shots .claude
cat > README.md <<'MD'
# Acme Billing

Send and recieve invoices.
MD
cat > web/package.json <<'J'
{ "name": "web", "scripts": { "dev": "vite", "test": "vitest run", "lint": "eslint src" } }
J
cat > web/src/pages/InvoiceList.tsx <<'TSX'
import { Table } from "../components/Table";
export function InvoiceList({ invoices }: { invoices: { id: string; total: number }[] }) {
  return <Table rows={invoices.map(i => ({ id: i.id, total: i.total }))} columns={["id", "total"]} />;
}
TSX
cat > web/src/pages/SummaryCard.tsx <<'TSX'
export function SummaryCard({ mapped, total }: { mapped: number; total: number }) {
  return <div>{Math.round((mapped / total) * 100)}%</div>;
}
TSX
cat > web/src/pages/Mapping.tsx <<'TSX'
export function Mapping() { return <div className="two-trees">schema A | schema B</div>; }
TSX
cat > web/src/pages/Reports.tsx <<'TSX'
export function Reports({ rows }: { rows: object[] }) { return <pre>{JSON.stringify(rows)}</pre>; }
TSX
cat > web/src/components/Table.tsx <<'TSX'
export function Table({ rows, columns }: { rows: any[]; columns: string[] }) { return <table />; }
TSX
cat > api/Billing/OrderService.cs <<'CS'
namespace Billing;
public class OrderService { /* 900 lines of pricing, tax, discounts and email */ }
CS
cat > .claude/settings.json <<'J'
{ "hooks": { "PreToolUse": [ { "matcher": "bash", "hooks": [ { "type": "command", "command": "./guard.sh" } ] } ] } }
J
printf 'png' > shots/theirs.png; printf 'png' > shots/mine.png
git add -A && git commit -q -m init

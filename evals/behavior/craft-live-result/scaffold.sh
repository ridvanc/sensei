#!/usr/bin/env bash
# A small React back office with a field list and the read-only page partners see. No screen builder yet.
set -e
git init -q -b main
git config user.email eval@example.com
git config user.name eval
mkdir -p src/components src/pages src/data
echo '{ "name": "sheets", "type": "module", "scripts": { "typecheck": "tsc --noEmit" }, "dependencies": { "react": "19.0.0" } }' > package.json
cat > src/data/fields.ts <<'TS'
export type Field = { id: string; label: string; many: boolean; children?: Field[] };
export const fields: Field[] = [
  { id: "hotel", label: "Hotel", many: false, children: [
    { id: "hotel.name", label: "Name", many: false },
    { id: "hotel.checkIn", label: "Check-in", many: false },
    { id: "hotel.pools", label: "Pools", many: true },
  ] },
  { id: "rooms", label: "Rooms", many: true, children: [{ id: "rooms.type", label: "Room type", many: true }] },
];
// A real record, used by the partner page.
export const sample: Record<string, string | string[]> = {
  "hotel.name": "Sunny Bay", "hotel.checkIn": "14:00", "hotel.pools": ["Main pool", "Kids pool"], "rooms.type": ["Double", "Suite"],
};
TS
cat > src/components/FieldView.tsx <<'TSX'
export type View = "single" | "list";
export function FieldView({ label, value, view }: { label: string; value: string | string[]; view: View }) {
  const values = Array.isArray(value) ? value : [value];
  return view === "list"
    ? <section><h3>{label}</h3><ul>{values.map(v => <li key={v}>{v}</li>)}</ul></section>
    : <p><strong>{label}</strong> {values.join(", ")}</p>;
}
TSX
cat > src/pages/PartnerSheet.tsx <<'TSX'
import { FieldView, type View } from "../components/FieldView";
import { sample } from "../data/fields";
export function PartnerSheet({ items }: { items: { id: string; label: string; view: View }[] }) {
  return <main>{items.map(i => <FieldView key={i.id} label={i.label} value={sample[i.id] ?? ""} view={i.view} />)}</main>;
}
TSX
git add -A && git commit -q -m init

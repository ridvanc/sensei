#!/usr/bin/env node
// sensei look: render a screen in each of its states and check it, without spending model tokens.
//
//   node look.mjs <spec.json> [--from <dir with node_modules>] [--only state1,state2]
//
// Run it from the repo root: "out", "server.cwd" and "storageState" are relative to the current
// directory; --from only says where Playwright is installed (default: the current directory).
// For every state in the spec it opens a fresh page, fakes the API with page.route, takes a
// half-scale screenshot, and records console errors, page errors, horizontal overflow and
// critical/serious axe findings (when axe-core is installed in the project).
// Output: <out>/<state>.png and <out>/report.json; a short summary on stdout (at most 20 lines).
// Playwright and axe-core are resolved from the project, never installed by this script.
//
// Spec:
// {
//   "baseUrl": "http://localhost:5173",
//   "path": "/invoices",
//   "server": { "command": "npm run dev", "cwd": "web" },        // optional: started if baseUrl is down
//   "storageState": ".auth/user.json",                           // optional: signed-in session
//   "viewport": { "width": 1280, "height": 800 },
//   "out": ".sensei/look/invoices",
//   "states": [
//     { "name": "default" },
//     { "name": "empty", "routes": [{ "url": "**/api/invoices*", "json": [] }] },
//     { "name": "error", "routes": [{ "url": "**/api/invoices*", "status": 500, "json": { "title": "boom" } }] },
//     { "name": "loading", "routes": [{ "url": "**/api/invoices*", "hang": true }] },
//     { "name": "many", "routes": [{ "url": "**/api/invoices*", "jsonFile": "fixtures/invoices-1000.json" }] },
//     { "name": "no-permission", "routes": [{ "url": "**/api/invoices*", "status": 403 }] }
//   ]
// }

import { createRequire } from "node:module";
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const args = process.argv.slice(2);
const specPath = args.find((a, i) => !a.startsWith("--") && !["--from", "--only"].includes(args[i - 1]));
const fromIdx = args.indexOf("--from");
const onlyIdx = args.indexOf("--only");
const only = onlyIdx >= 0 ? new Set(args[onlyIdx + 1].split(",")) : null;
const root = process.cwd();
const from = path.resolve(fromIdx >= 0 ? args[fromIdx + 1] : root);
if (!specPath) {
  console.error("usage: look.mjs <spec.json> [--from <dir>]");
  process.exit(64);
}
const spec = JSON.parse(fs.readFileSync(specPath, "utf8"));
const specDir = path.dirname(path.resolve(specPath));
const req = createRequire(path.join(from, "package.json"));

function load(names) {
  for (const n of names) {
    try {
      return req(n);
    } catch {}
  }
  return null;
}

const pw = load(["playwright", "@playwright/test"]);
if (!pw) {
  console.error(`sensei look: Playwright not found from ${from}. Install it in the project (npm i -D @playwright/test) or pass --from.`);
  process.exit(3);
}
let axeSource = null;
try {
  axeSource = fs.readFileSync(req.resolve("axe-core/axe.min.js"), "utf8");
} catch {}

async function up(url) {
  try {
    const r = await fetch(url, { signal: AbortSignal.timeout(2000) });
    return r.status < 500;
  } catch {
    return false;
  }
}

async function ensureServer() {
  if (await up(spec.baseUrl)) return null;
  if (!spec.server) {
    console.error(`sensei look: ${spec.baseUrl} is not reachable and the spec has no "server".`);
    process.exit(4);
  }
  const child = spawn(spec.server.command, {
    cwd: path.resolve(root, spec.server.cwd || "."),
    shell: true,
    stdio: "ignore",
    detached: true,
  });
  for (let i = 0; i < 90; i++) {
    if (await up(spec.baseUrl)) return child;
    await new Promise((r) => setTimeout(r, 1000));
  }
  try { process.kill(-child.pid); } catch {}
  console.error(`sensei look: server did not come up at ${spec.baseUrl} within 90 s.`);
  process.exit(4);
}

async function route(page, r) {
  await page.route(r.url, async (rt) => {
    if (r.hang) return; // never answer: the loading state stays on screen
    if (r.delayMs) await new Promise((res) => setTimeout(res, r.delayMs));
    let body = r.body;
    if (r.jsonFile) body = fs.readFileSync(path.resolve(specDir, r.jsonFile), "utf8");
    else if (r.json !== undefined) body = JSON.stringify(r.json);
    await rt.fulfill({
      status: r.status || 200,
      contentType: r.contentType || (r.json !== undefined || r.jsonFile ? "application/json" : "text/plain"),
      body: body ?? "",
    });
  });
}

async function shoot(browser, state) {
  const ctx = await browser.newContext({
    viewport: spec.viewport || { width: 1280, height: 800 },
    deviceScaleFactor: spec.scale ?? 0.5,
    storageState: spec.storageState ? path.resolve(root, spec.storageState) : undefined,
  });
  const page = await ctx.newPage();
  const consoleErrors = [];
  const pageErrors = [];
  page.on("console", (m) => m.type() === "error" && consoleErrors.push(m.text().slice(0, 200)));
  page.on("pageerror", (e) => pageErrors.push(String(e.message || e).slice(0, 200)));
  await page.route("**/favicon.ico", (rt) => rt.fulfill({ status: 204, body: "" }));
  for (const r of state.routes || []) await route(page, r);

  const url = new URL(state.path || spec.path || "/", spec.baseUrl).toString();
  await page.goto(url, { waitUntil: "domcontentloaded" });
  const hangs = (state.routes || []).some((r) => r.hang);
  if (!hangs) await page.waitForLoadState("networkidle", { timeout: 10000 }).catch(() => {});
  await page.waitForTimeout(state.waitMs ?? 400);

  const overflow = await page.evaluate(() => {
    const d = document.documentElement;
    return d.scrollWidth > d.clientWidth + 1 ? d.scrollWidth - d.clientWidth : 0;
  });
  let axe = null;
  if (axeSource) {
    await page.addScriptTag({ content: axeSource });
    axe = await page.evaluate(async () => {
      const r = await window.axe.run(document, { resultTypes: ["violations"] });
      return r.violations
        .filter((v) => v.impact === "critical" || v.impact === "serious")
        .map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help }));
    });
  }
  const out = path.resolve(root, spec.out || ".sensei/look/screen");
  fs.mkdirSync(out, { recursive: true });
  const file = path.join(out, `${state.name}.png`);
  await page.screenshot({ path: file, fullPage: !!state.fullPage });
  await ctx.close();
  return { state: state.name, screenshot: path.relative(root, file), consoleErrors, pageErrors, overflow, axe };
}

const server = await ensureServer();
const browser = await pw.chromium.launch();
const results = [];
try {
  for (const s of (spec.states || [{ name: "default" }]).filter((x) => !only || only.has(x.name))) {
    try {
      results.push(await shoot(browser, s));
    } catch (e) {
      results.push({ state: s.name, failed: String(e.message || e).split("\n")[0] });
    }
  }
} finally {
  await browser.close();
  if (server) try { process.kill(-server.pid); } catch {}
}

const out = path.resolve(root, spec.out || ".sensei/look/screen");
fs.mkdirSync(out, { recursive: true });
fs.writeFileSync(path.join(out, "report.json"), JSON.stringify({ spec: spec.path, results }, null, 1));

const lines = [];
let clean = true;
for (const r of results) {
  if (r.failed) {
    clean = false;
    lines.push(`✗ ${r.state}: could not render: ${r.failed}`);
    continue;
  }
  const issues = [];
  // A state that fakes a failing response expects the browser's own "Failed to load resource" line.
  const st = (spec.states || []).find((x) => x.name === r.state) || {};
  if ((st.routes || []).some((x) => (x.status || 200) >= 400))
    r.consoleErrors = r.consoleErrors.filter((m) => !m.startsWith("Failed to load resource"));
  if (r.consoleErrors.length) issues.push(`${r.consoleErrors.length} console error(s): ${r.consoleErrors[0]}`);
  if (r.pageErrors.length) issues.push(`page error: ${r.pageErrors[0]}`);
  if (r.overflow) issues.push(`horizontal overflow ${r.overflow}px`);
  if (r.axe && r.axe.length) issues.push(`axe: ${r.axe.map((v) => `${v.id} (${v.impact}, ${v.nodes})`).join(", ")}`);
  if (issues.length) clean = false;
  lines.push(`${issues.length ? "✗" : "✓"} ${r.state}: ${r.screenshot}${issues.length ? " · " + issues.join(" · ") : ""}`);
}
if (!axeSource) lines.push("axe-core not installed in the project: accessibility scan skipped");
console.log(lines.slice(0, 20).join("\n"));
process.exit(clean ? 0 : 1);

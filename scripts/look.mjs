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
// Exit codes: 0 every state clean, 1 a state has issues, 3 Node, Playwright or its browser missing,
// 4 the app is not reachable, 64 bad arguments or spec, 70 internal error.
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
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

class Stop extends Error {
  constructor(code, message) {
    super(message);
    this.code = code;
  }
}

function fail(code, message) {
  console.error(`sensei look: ${message}`);
  process.exit(code);
}

if (Number(process.versions.node.split(".")[0]) < 18)
  fail(3, `needs Node 18 or newer (fetch, AbortSignal.timeout); this is ${process.version}.`);

const USAGE = "usage: look.mjs <spec.json> [--from <dir with node_modules>] [--only state1,state2]";
const VALUE_FLAGS = ["--from", "--only"];
const args = process.argv.slice(2);
const unknown = args.find((a) => a.startsWith("--") && !VALUE_FLAGS.includes(a));
if (unknown) fail(64, `unknown option ${unknown}. ${USAGE}`);

function flag(name) {
  const i = args.indexOf(name);
  if (i < 0) return null;
  const value = args[i + 1];
  if (value === undefined || value.startsWith("--")) fail(64, `${name} needs a value. ${USAGE}`);
  return value;
}

const specPath = args.find((a, i) => !a.startsWith("--") && !VALUE_FLAGS.includes(args[i - 1]));
if (!specPath) fail(64, USAGE);
const onlyArg = flag("--only");
const only = onlyArg ? new Set(onlyArg.split(",").map((x) => x.trim()).filter(Boolean)) : null;
const root = process.cwd();
const from = path.resolve(flag("--from") || root);

let spec;
try {
  spec = JSON.parse(fs.readFileSync(specPath, "utf8").replace(/^\uFEFF/, ""));
} catch (e) {
  fail(64, `cannot read the spec ${specPath}: ${String(e.message || e).split("\n")[0]}`);
}
const specDir = path.dirname(path.resolve(specPath));
const states = checkSpec();
const fileName = (name) => name.replace(/[^\w.-]+/g, "-");
const outDir = path.resolve(root, spec.out || ".sensei/look/screen");

// Every spec problem at once, before anything starts: a browser or a dev server for nothing is slow.
function checkSpec() {
  if (!spec || typeof spec !== "object" || Array.isArray(spec)) fail(64, `the spec ${specPath} is not a JSON object.`);
  const problems = [];
  try {
    new URL(spec.baseUrl);
  } catch {
    problems.push(`"baseUrl" must be a full URL like http://localhost:5173 (it is ${JSON.stringify(spec.baseUrl)})`);
  }
  if (spec.states !== undefined && !Array.isArray(spec.states)) problems.push(`"states" must be a list`);
  const all = Array.isArray(spec.states) && spec.states.length ? spec.states : [{ name: "default" }];
  const names = [];
  for (const st of all) {
    const name = st && typeof st.name === "string" ? st.name.trim() : "";
    if (!name) {
      problems.push(`every state needs a "name"`);
      continue;
    }
    if (names.includes(name)) problems.push(`the state "${name}" is listed twice`);
    names.push(name);
    for (const r of st.routes || []) {
      if (!r || typeof r.url !== "string") problems.push(`a route of "${name}" has no "url"`);
      else if (r.jsonFile && !fs.existsSync(path.resolve(specDir, r.jsonFile)))
        problems.push(`"${name}": jsonFile ${r.jsonFile} not found next to the spec`);
    }
  }
  if (spec.server && typeof spec.server.command !== "string") problems.push(`"server.command" must be a string`);
  if (spec.storageState && !fs.existsSync(path.resolve(root, spec.storageState)))
    problems.push(`storageState ${spec.storageState} does not exist: sign in once and save the session there`);
  if (only) {
    const missing = [...only].filter((n) => !names.includes(n));
    if (missing.length) problems.push(`no state named ${missing.join(", ")} (states: ${names.join(", ")})`);
  }
  if (problems.length) fail(64, `bad spec ${specPath}:\n- ${problems.join("\n- ")}`);
  return all.filter((st) => !only || only.has(st.name.trim()));
}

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
if (!pw) fail(3, `Playwright not found from ${from}. Install it in the project (npm i -D @playwright/test) or pass --from.`);
let axeSource = null;
try {
  axeSource = fs.readFileSync(req.resolve("axe-core/axe.min.js"), "utf8");
} catch {}

// ---------------------------------------------------------------- the app's server

let server = null;
const serverLog = [];

function stopServer() {
  if (!server) return;
  const pid = server.pid;
  server = null;
  try {
    // The command runs in a shell: take the whole process tree, not only the shell.
    if (process.platform === "win32") spawnSync("taskkill", ["/pid", String(pid), "/T", "/F"], { stdio: "ignore" });
    else process.kill(-pid, "SIGTERM");
  } catch {}
}
process.on("exit", stopServer);
for (const sig of ["SIGINT", "SIGTERM", "SIGHUP"]) {
  process.on(sig, () => {
    stopServer();
    process.exit(130);
  });
}

async function up(url) {
  try {
    const r = await fetch(url, { signal: AbortSignal.timeout(2000) });
    return r.status < 500;
  } catch {
    return false;
  }
}

async function ensureServer() {
  if (await up(spec.baseUrl)) return;
  if (!spec.server) throw new Stop(4, `${spec.baseUrl} is not reachable and the spec has no "server".`);
  const cwd = path.resolve(root, spec.server.cwd || ".");
  if (!fs.existsSync(cwd)) throw new Stop(4, `the server's cwd ${cwd} does not exist.`);
  const child = spawn(spec.server.command, {
    cwd,
    shell: true,
    stdio: ["ignore", "pipe", "pipe"],
    detached: process.platform !== "win32",
    windowsHide: true,
  });
  server = child;
  const keep = (data) => {
    for (const line of String(data).split(/\r?\n/)) {
      if (!line.trim()) continue;
      serverLog.push(line.slice(0, 200));
      if (serverLog.length > 20) serverLog.shift();
    }
  };
  child.stdout.on("data", keep);
  child.stderr.on("data", keep);
  let failed = null;
  child.on("exit", (code) => {
    if (code) failed = `exited with code ${code}`; // 0 may be a command that starts a daemon
  });
  child.on("error", (e) => (failed = String(e.message || e)));
  const limit = Number(spec.server.timeoutSec) || 90;
  const end = Date.now() + limit * 1000;
  while (Date.now() < end) {
    if (await up(spec.baseUrl)) return;
    if (failed) break;
    await new Promise((r) => setTimeout(r, 1000));
  }
  const log = serverLog.slice(-5).map((l) => "  " + l).join("\n");
  throw new Stop(4, `\`${spec.server.command}\` ${failed || `did not bring up ${spec.baseUrl} within ${limit} s`}.${log ? "\n" + log : ""}`);
}

// ---------------------------------------------------------------- one state

async function route(page, r) {
  const file = r.jsonFile ? fs.readFileSync(path.resolve(specDir, r.jsonFile), "utf8") : null;
  await page.route(r.url, async (rt) => {
    if (r.hang) return; // never answer: the loading state stays on screen
    if (r.delayMs) await new Promise((res) => setTimeout(res, r.delayMs));
    let body = r.body;
    if (file !== null) body = file;
    else if (r.json !== undefined) body = JSON.stringify(r.json);
    await rt
      .fulfill({
        status: r.status || 200,
        contentType: r.contentType || (r.json !== undefined || file !== null ? "application/json" : "text/plain"),
        body: body ?? "",
      })
      .catch(() => {}); // the page may be gone already
  });
}

async function shoot(browser, state) {
  const ctx = await browser.newContext({
    viewport: spec.viewport || { width: 1280, height: 800 },
    deviceScaleFactor: spec.scale ?? 0.5,
    storageState: spec.storageState ? path.resolve(root, spec.storageState) : undefined,
  });
  try {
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
    fs.mkdirSync(outDir, { recursive: true });
    const file = path.join(outDir, `${fileName(state.name)}.png`);
    await page.screenshot({ path: file, fullPage: !!state.fullPage });
    return { state: state.name, screenshot: path.relative(root, file), consoleErrors, pageErrors, overflow, axe };
  } finally {
    await ctx.close().catch(() => {});
  }
}

async function launch() {
  try {
    return await pw.chromium.launch();
  } catch (e) {
    const msg = String(e.message || e);
    if (/Executable doesn't exist|playwright install/i.test(msg))
      throw new Stop(3, `Playwright's Chromium is not installed: run \`npx playwright install chromium\` in ${from}.`);
    throw new Stop(3, `Chromium did not start: ${msg.split("\n").find((l) => l.trim())}`);
  }
}

// ---------------------------------------------------------------- run

const results = [];
let browser = null;
let code = 0;
try {
  browser = await launch(); // before the server: a missing browser should not cost a dev server start
  await ensureServer();
  for (const st of states) {
    try {
      results.push(await shoot(browser, st));
    } catch (e) {
      results.push({ state: st.name, failed: String(e.message || e).split("\n")[0] });
    }
  }
} catch (e) {
  code = e instanceof Stop ? e.code : 70;
  console.error(`sensei look: ${e instanceof Stop ? e.message : "internal error: " + (e.stack || e)}`);
} finally {
  if (browser) await browser.close().catch(() => {});
  stopServer();
}
if (code) process.exit(code);

fs.mkdirSync(outDir, { recursive: true });
const reportFile = path.join(outDir, "report.json");
fs.writeFileSync(reportFile, JSON.stringify({ spec: spec.path, results }, null, 1));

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
  const st = states.find((x) => x.name === r.state) || {};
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
if (lines.length > 20) lines.splice(19, lines.length, `… ${lines.length - 19} more in ${path.relative(root, reportFile)}`);
console.log(lines.join("\n"));
process.exit(clean ? 0 : 1);

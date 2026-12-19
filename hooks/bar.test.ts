import { expect, test } from 'claude-code/testing'

const PLAN = 'mcp__ccd_turn__update_plan'
const ANSWERED = { content: [{ type: 'text' as const, text: 'Plan updated.' }], isError: false }
const LINE = '🥋 sensei │ ███░░░░░ 33% Write │ ✅ tests green'
const ran = (exitCode: number, stdout: string, stderr = '') => ({
  value: { exitCode, stdout, stderr, isStdoutTruncated: false, isStderrTruncated: false },
})

test('in the desktop app the bar pins gate.py line and hands it the app plan', async ($, on) => {
  const plans: unknown[] = []
  let shown: (text: string | undefined) => void = () => {}
  let gateRan: () => void = () => {}
  const status = () => new Promise<string | undefined>(resolve => (shown = resolve))
  const run = () => new Promise<void>(resolve => (gateRan = resolve))
  on('session.surfaces', () => ({ value: ['desktop'] as const }))
  on('session.cwd', () => ({ value: '/work/app' }))
  on('process.hookEnv', () => ({ value: { CLAUDE_CODE_SESSION_ID: 'abc' } }))
  on('process.run', (_, e) => {
    const input = JSON.parse(e.init?.stdin ?? '{}')
    expect(e.argv.slice(-2)).toEqual(['statusline', '--quiet-off'])
    expect(input.session_id).toBe('abc')
    plans.push(input.plan)
    gateRan()
    return ran(0, LINE + '\n')
  })
  on('ui.status', (_, e) => {
    shown(e.text)
    return { value: undefined }
  })
  on('tool.call', () => ({ result: ANSWERED }))

  const first = status()
  await $.tool.call({
    tool: PLAN,
    items: [
      { content: 'Read', status: 'completed' },
      { content: 'Write', status: 'in_progress' },
      { content: 'Ship', status: 'pending' },
    ],
  })
  expect(await first).toBe(LINE)
  expect(plans.at(-1)).toEqual({ done: 1, total: 3, step: 'Write' })

  const second = run()
  await $.tool.call({ tool: PLAN, advance: true })
  await second
  expect(plans.at(-1)).toEqual({ done: 2, total: 3, step: 'Ship' })
})

test('in a terminal the bar leaves the line to Claude Code own statusLine', async ($, on) => {
  let asked: () => void = () => {}
  const surfacesAsked = new Promise<void>(resolve => (asked = resolve))
  let runs = 0
  on('session.surfaces', () => {
    asked()
    return { value: ['terminal'] as const }
  })
  on('process.run', () => {
    runs += 1
    return ran(0, LINE)
  })
  on('tool.call', () => ({ result: ANSWERED }))

  await $.tool.call({ tool: 'mcp__other__ping' })
  await surfacesAsked
  expect(runs).toBe(0)
})

test('with no Python that runs gate.py the bar shows nothing and stops trying for a while', async ($, on) => {
  const tried: string[] = []
  const shown: (string | undefined)[] = []
  const waiting: { n: number; resolve: () => void }[] = []
  let cwdAsked = 0
  const refreshes = (n: number) =>
    new Promise<void>(resolve => (cwdAsked >= n ? resolve() : waiting.push({ n, resolve })))
  on('session.surfaces', () => ({ value: ['desktop'] as const }))
  on('session.cwd', () => {
    cwdAsked += 1
    for (const w of waiting.filter(w => w.n <= cwdAsked)) w.resolve()
    return { value: '/work/app' }
  })
  on('process.hookEnv', () => ({ value: {} }))
  on('process.run', (_, e) => {
    tried.push(e.argv[0] ?? '')
    return ran(9009, '', 'Python was not found')
  })
  on('ui.status', (_, e) => {
    shown.push(e.text)
    return { value: undefined }
  })
  on('tool.call', () => ({ result: ANSWERED }))

  // Refreshes run one after another, so by the third the second has finished.
  for (let n = 1; n <= 3; n += 1) {
    await $.tool.call({ tool: 'mcp__other__ping' })
    await refreshes(n)
  }
  expect(tried).toEqual(['python3', 'python', 'py'])
  expect(shown).toEqual([])
})

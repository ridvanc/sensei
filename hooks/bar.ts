import type { EngineInterface, Register } from 'claude-code'

// sensei's status line where Claude Code draws no statusLine of its own: the desktop app and
// VS Code. It is pinned under the prompt and kept current while Claude works, a long
// /sensei:ship included. The line is gate.py's, the one the terminal shows. The desktop app
// keeps its plan list off disk, so the bar follows that list call by call and hands it over.

type Step = { content: string; status: string }

const PLAN_TOOL = /(^|__)update_plan$/
const PYTHONS: readonly (readonly string[])[] = [['python3'], ['python'], ['py', '-3']]
const TICK_MS = 3000
const AFTER_TURN_TICKS = 5 // the Stop hook runs the tests once the turn ends: keep watching a while

let steps: Step[] = []
let python: readonly string[] | null = null
let resting = 0 // refreshes to skip after no Python ran gate.py
let shown: string | undefined
let busy = false
let again = false
let working = false
let ticks = 0
let timer: { cancel: () => void } | null = null

function plan() {
  if (!steps.length) return undefined
  const now = steps.find(s => s.status === 'in_progress') ?? steps.find(s => s.status === 'pending')
  const done = steps.filter(s => s.status === 'completed').length
  return { done, total: steps.length, step: now?.content ?? '' }
}

// The app's plan list: `items` replaces it; `done`, `advance` and `start` move through it.
function follow(input: Record<string, unknown>) {
  if (Array.isArray(input.items)) {
    steps = input.items
      .filter((i): i is Record<string, unknown> => typeof i === 'object' && i !== null)
      .map(i => ({ content: String(i.content ?? ''), status: String(i.status ?? 'pending') }))
    return
  }
  const at = (n: unknown) => (typeof n === 'number' ? steps[n - 1] : undefined)
  for (const n of Array.isArray(input.done) ? input.done : []) {
    const step = at(n)
    if (step) step.status = 'completed'
  }
  if (input.advance === true) {
    const now = steps.find(s => s.status === 'in_progress')
    if (now) now.status = 'completed'
    const upNext = steps.find(s => s.status === 'pending')
    if (upNext) upNext.status = 'in_progress'
  }
  const start = at(input.start)
  if (start) start.status = 'in_progress'
}

async function gateLine($: EngineInterface): Promise<string> {
  const env = await $.process.hookEnv()
  const stdin = JSON.stringify({
    session_id: env.CLAUDE_CODE_SESSION_ID ?? '',
    cwd: await $.session.cwd(),
    plan: plan(),
  })
  const gate = `${$.plugin.root}/hooks/gate.py`
  if (resting > 0) {
    resting -= 1
    return ''
  }
  const own = env.SENSEI_PYTHON ? [[env.SENSEI_PYTHON]] : []
  for (const cmd of python ? [python] : [...own, ...PYTHONS]) {
    try {
      const ran = await $.process.run([...cmd, gate, 'statusline', '--quiet-off'], {
        stdin,
        env: { ...env, NO_COLOR: '1' },
        timeoutMs: 10000,
      })
      if (ran.exitCode === 0) {
        python = cmd
        return ran.stdout.trim()
      }
    } catch {
      // no such Python on this machine: try the next
    }
  }
  python = null
  resting = 20 // about a minute while Claude works: don't start three programs every tick
  return ''
}

async function refresh($: EngineInterface): Promise<void> {
  if (busy) {
    again = true
    return
  }
  busy = true
  try {
    do {
      again = false
      // The terminal has Claude Code's own statusLine (sensei's, once set up): no second line there.
      const surfaces = await $.session.surfaces()
      const text = surfaces.some(s => s !== 'terminal') ? (await gateLine($)) || undefined : undefined
      if (text !== shown) {
        shown = text
        $.ui.status(text)
      }
    } while (again)
  } catch {
    // a status line never gets in the way of the work
  } finally {
    busy = false
  }
}

// While a turn runs, and a little after it for the tests the Stop hook starts.
function watch($: EngineInterface) {
  ticks = 0
  if (timer) return
  timer = $.clock.every(TICK_MS, () => {
    void refresh($)
    ticks += 1
    if (!working && ticks > AFTER_TURN_TICKS && !(shown ?? '').includes('tests running')) {
      timer?.cancel()
      timer = null
    }
  })
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const started = await next(e)
    void refresh($)
    return started
  })

  on('prompt.submit', async ($, e, next) => {
    if (steps.length && steps.every(s => s.status === 'completed')) steps = [] // that plan is done
    return next(e)
  })

  on('turn.start', async ($, e, next) => {
    working = true
    watch($)
    return next(e)
  })

  on('tool.call', async ($, e, next) => {
    const result = await next(e)
    if (PLAN_TOOL.test(e.tool) && result.deny === undefined && !result.isError) {
      follow(e as unknown as Record<string, unknown>)
    }
    void refresh($)
    return result
  })

  on('turn.complete', async ($, e, next) => {
    working = false
    const last = steps[steps.length - 1]
    if (last?.status === 'in_progress') last.status = 'completed' // the app checks it off as the turn ends
    watch($)
    void refresh($)
    return next(e)
  })
}

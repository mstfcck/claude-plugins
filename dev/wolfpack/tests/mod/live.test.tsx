// The pane, the row above the prompt and the status line. `make mod-wolfpack` runs it; it needs Claude Code.
import { expect, mock, test } from 'claude-code/testing'

const T0 = Date.parse('2027-01-01T12:00:00Z')
const slice = (question = '') => ({
  id: 'S-002', title: 'Reset <b>', question, rounds: 0, max_rounds: 3,
  steps: [
    { role: 'builder', mode: 'code', state: 'done', calls: 20, rereview: false },
    { role: 'verifier', mode: 'privacy', state: 'running', calls: 0, rereview: true },
  ],
  checks: [{ name: 'unit', state: 'passed' }, { name: 'lens:privacy', state: 'missing' }],
})
const state = (slices: object[] = [slice()]) => ({
  project: 'shop', mode: 'build', agents: [{ task: 'S-002-2', role: 'verifier', mode: 'privacy', seconds: 64 }], slices,
  done: 62, open: 1, backlog: { P0: 0, P1: 2, P2: 26 },
  roles: [{ name: 'lead', runs: 1, output: 4000, usd: 0.57, assumed: false }],
  stuck: [{ label: 'Reviews that ran again', count: 57 }], waits: { count: 3, hours: 0.1 },
})

// The engine beneath the plugin.
const engine = (on: any, data: object | null, surfaces: string[], isPlaced = true) => {
  const clock = mock.clock(on, { now: T0 })
  const seen = { runs: [] as string[][], status: [] as unknown[], commands: [] as string[], stored: [] as unknown[], closed: 0 }
  on('command.register', () => ({ value: { command: 'wolfpack-live' } }))
  on('store.get', () => ({ value: undefined }))
  on('store.set', (_: unknown, e: any) => { seen.stored.push(e.value); return { value: undefined } })
  on('session.start', (_: unknown, e: any) => ({ cwd: e.cwd }))
  on('session.surfaces', () => ({ value: surfaces }))
  on('process.hookEnv', () => ({ value: { CLAUDE_PLUGIN_ROOT: '/plugin' } }))
  on('process.run', (_: unknown, e: any) => {
    seen.runs.push(e.argv)
    return { value: { exitCode: 0, stdout: e.argv.includes('--json') ? JSON.stringify(data) : 'as text', stderr: '' } }
  })
  on('ui.open', () => ({ value: isPlaced ? { isPlaced } : { isPlaced, reason: 'no-surface' } }))
  on('ui.close', () => { seen.closed += 1; return { value: undefined } })
  on('ui.status', (_: unknown, e: any) => { seen.status.push(e.text); return { value: undefined } })
  on('turn.start', (_: unknown, e: any) => ({ turnId: e.turnId }))
  on('turn.complete', () => ({ text: '' }))
  on('command.run', (_: unknown, e: any) => { seen.commands.push(e.command); return { text: '' } })
  on('ui.render', ($: any, e: any) => { const { Text } = $.ui.resolve(e); return <Text>beneath</Text> })
  return { clock, seen }
}
const begin = { cwd: '/p', surface: 'desktop', isInteractive: true } as const
const band = (surface: string) => ({
  plugin: 'wolfpack', component: 'AbovePrompt', surface,
  props: { hasSurvey: false, isCollapsed: false, isWorking: false, maxRows: 12, bodyColumns: 100, scroll: { offset: 0, bodyRows: 12 }, view: {} },
}) as any
const pane = (surface: string, placement = 'dock') => ({
  plugin: 'wolfpack', component: 'Pane', requestId: 'wolfpack-live', surface,
  props: { title: 'Wolfpack', isFocused: false, bodyColumns: 40, placement, scroll: { offset: 0, bodyRows: 40 }, view: {} },
}) as any
const words = async (ui: any): Promise<string> => (await ui.findAll({ type: 'Text' })).map((t: any) => t.text).join('\n')
const SURFACES = ['terminal', 'desktop', 'vscode', 'mobile']

test('the row shows the slice, and Details opens the columns', async ($, on) => {
  const { clock } = engine(on, state(), SURFACES)
  await $.session.start(begin)
  await clock.settle()
  for (const surface of SURFACES) {
    const ui = await $.ui.mount(band(surface))
    expect(await words(ui)).toContain('S-002 · 1/2 steps')
    await ui.press({ key: 'details' })
    if (surface === 'desktop') {
      const drawn = (await ui.find({ type: 'Svg' })) as any
      expect(drawn.props.source).toContain('Reset &lt;b&gt;')
    } else expect(await words(ui)).toContain('1 of 2')
    await ui.press({ key: 'details' })
    await ui.unmount()
  }
})

test('a question stands in the row, and the step button runs the command', async ($, on) => {
  const { clock, seen } = engine(on, state([slice('Which mail service?')]), ['desktop'])
  await $.session.start(begin)
  await clock.settle()
  const ui = await $.ui.mount(band('desktop'))
  expect(await words(ui)).toContain('S-002 waits for you: Which mail service?')
  await ui.press({ key: 'next' })
  expect(seen.commands).toEqual(['wolfpack:next'])
  await ui.unmount()
})

test('the pane draws on every surface, with and without a slice', async ($, on) => {
  const { clock } = engine(on, state(), SURFACES)
  await $.session.start(begin)
  await clock.settle()
  for (const surface of SURFACES) {
    const ui = await $.ui.mount(pane(surface))
    const text = await words(ui)
    for (const part of ['verifier privacy · S-002-2', 'not run yet', 'about $0.57', 'Reviews that ran again']) expect(text).toContain(part)
    await ui.unmount()
  }
  const small = await $.ui.mount(pane('desktop', 'widget'))
  expect(await words(small)).toContain('S-002 1/2 steps')
  await small.unmount()
})

test('the command opens the pane where an app can draw it', async ($, on) => {
  engine(on, state(), ['desktop'])
  await $.session.start(begin)
  expect((await $.command.run({ command: 'wolfpack-live', args: '' })).text).toContain('open in the pane')
})

test('without an app that draws, the command answers in text and the status line has the summary', async ($, on) => {
  const { clock, seen } = engine(on, state(), [])
  await $.session.start(begin)
  await clock.settle()
  expect(seen.status.at(-1)).toBe('Wolfpack · S-002 1/2 steps · 1 agent · checks 1 of 2 · $0.57')
  expect((await $.command.run({ command: 'wolfpack-live', args: '' })).text).toBe('as text')
})

test('a pane that is not placed is closed again and the text answers', async ($, on) => {
  const { seen } = engine(on, state(), ['mobile'], false)
  await $.session.start(begin)
  expect((await $.command.run({ command: 'wolfpack-live', args: '' })).text).toBe('as text')
  expect(seen.closed).toBe(1)
})

test('without a Wolfpack project nothing is added', async ($, on) => {
  const { clock, seen } = engine(on, null, ['desktop'])
  await $.session.start(begin)
  await clock.settle()
  const ui = await $.ui.mount(band('desktop'))
  expect(await words(ui)).toBe('beneath')
  await ui.unmount()
  expect(seen.status.filter(text => text !== undefined)).toEqual([])
})

test('band switches the row off and keeps the choice', async ($, on) => {
  const { clock, seen } = engine(on, state(), ['desktop'])
  await $.session.start(begin)
  await clock.settle()
  expect((await $.command.run({ command: 'wolfpack-live', args: 'band' })).text).toContain('is off')
  expect(seen.stored).toEqual([false])
  const ui = await $.ui.mount(band('desktop'))
  expect(await words(ui)).toBe('beneath')
  await ui.unmount()
})

test('the records are read again only while something can change', async ($, on) => {
  const quiet = { ...state(), agents: [] }
  const { clock, seen } = engine(on, quiet, ['desktop'])
  await $.session.start(begin)
  await clock.settle()
  const before = seen.runs.length
  await clock.advance(60000)
  expect(seen.runs.length).toBe(before)
})

test('page and stop go to the CLI, anything else gets the usage', async ($, on) => {
  const { seen } = engine(on, state(), [])
  await $.session.start(begin)
  await $.command.run({ command: 'wolfpack-live', args: 'page --port 4747' })
  expect(seen.runs.at(-1)?.slice(2)).toEqual(['live', '--page', '--port', '4747'])
  expect((await $.command.run({ command: 'wolfpack-live', args: 'page; rm x' })).text).toContain('shows the state here')
})

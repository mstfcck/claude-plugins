import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { CheckState, Slice, Snapshot, StepState } from '../types'

const COMMAND = 'wolfpack-live'
const PANE = 'wolfpack-live'
const EVERY_MS = 5000
const SLOW = 6
const USAGE = `/${COMMAND} shows the state here. /${COMMAND} band shows or hides the row above the prompt. /${COMMAND} page [--host ADDRESS] [--port NUMBER] opens a page that updates itself, /${COMMAND} stop ends it.`

const live = atom({ plugin: 'wolfpack', key: 'live' } as const, null, { shape: 'live-1' })
const details = atom({ plugin: 'wolfpack', key: 'details' } as const, false)
const band = atom({ plugin: 'wolfpack', key: 'band' } as const, true)

type Mark = { mark: string; word: string; color: string }
const STEPS: Record<StepState, Mark> = {
  done: { mark: '✓', word: 'done', color: 'success' },
  blocker: { mark: '✕', word: 'found a blocker', color: 'error' },
  partial: { mark: '◐', word: 'continued', color: 'inactive' },
  user: { mark: '?', word: 'needs you', color: 'warning' },
  weigh: { mark: '!', word: 'cost is weighed', color: 'warning' },
  running: { mark: '●', word: 'running', color: 'suggestion' },
  report: { mark: '○', word: 'started, no report yet', color: 'inactive' },
  open: { mark: '○', word: 'waiting', color: 'inactive' },
}
const CHECKS: Record<CheckState, Mark> = {
  passed: { mark: '✓', word: 'passed', color: 'success' },
  failed: { mark: '✕', word: 'failed', color: 'error' },
  stale: { mark: '○', word: 'code changed since', color: 'inactive' },
  missing: { mark: '○', word: 'not run yet', color: 'inactive' },
  undecided: { mark: '?', word: 'could not decide', color: 'warning' },
}

/** The CLI's arguments for what the person typed, or null when it is none of the forms above. */
export function argsOf(typed: string): string[] | null {
  const words = typed.trim().split(/\s+/).filter(word => word !== '')
  const [what, ...rest] = words
  if (what === undefined) return ['live']
  if (what === 'stop' && rest.length === 0) return ['live', '--stop']
  if (what !== 'page' || rest.length % 2 !== 0) return null
  const isKnown = rest.every((word, i) => (i % 2 === 0 ? word === '--host' || word === '--port' : !word.startsWith('-')))
  return isKnown ? ['live', '--page', ...rest] : null
}

async function cli($: EngineInterface, args: readonly string[]) {
  const env = await $.process.hookEnv()
  return $.process.run(['python3', `${env.CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py`, ...args], { env, timeoutMs: 60000 })
}

/** Reads the records again. A state that cannot be read leaves the last one on screen. */
async function load($: EngineInterface): Promise<Snapshot | null> {
  const ran = await cli($, ['live', '--json'])
  if (ran.exitCode !== 0) return read($, live)
  const next = JSON.parse(ran.stdout) as Snapshot | null
  await update($, live, () => next)
  return next
}

const ready = (x: Slice): number => x.steps.filter(s => s.state === 'done' || s.state === 'blocker' || s.state === 'partial').length
const cost = (s: Snapshot): string =>
  s.roles.length === 0 ? '' : `$${s.roles.reduce((sum, r) => sum + r.usd, 0).toFixed(2)}`
const time = (seconds: number): string =>
  seconds < 60 ? `${seconds}s` : seconds < 3600 ? `${Math.floor(seconds / 60)}m` : `${Math.floor(seconds / 3600)}h ${Math.floor((seconds % 3600) / 60)}m`
const short = (n: number): string => (n >= 1e6 ? `${(n / 1e6).toFixed(1)}M` : n >= 1000 ? `${Math.round(n / 1000)}k` : String(n))

/** The checks of the open slices in one phrase. */
function checksOf(s: Snapshot): { text: string; color: string } | null {
  const all = s.slices.flatMap(x => x.checks)
  const failed = all.filter(c => c.state === 'failed').length
  const passed = all.filter(c => c.state === 'passed').length
  if (all.length === 0) return null
  if (failed > 0) return { text: `✕ ${failed} failed`, color: 'error' }
  return passed === all.length ? { text: '✓ passed', color: 'success' } : { text: `${passed} of ${all.length}`, color: 'inactive' }
}

export type Column = { label: string; value: string; sub: string; color?: string }

export function columns(s: Snapshot): Column[] {
  const x = s.slices[0]
  const checks = checksOf(s)
  return [
    x === undefined
      ? { label: 'slice', value: 'none open', sub: `${s.done} done · ${s.open} not started` }
      : { label: 'slice', value: x.id, sub: x.title },
    ...(x === undefined ? [] : [{ label: 'steps', value: `${ready(x)} of ${x.steps.length}`, sub: s.slices.length > 1 ? `${s.slices.length} slices open` : '' }]),
    { label: 'agents', value: s.agents.length === 0 ? 'none' : String(s.agents.length), sub: s.agents.map(a => `${a.role} ${a.mode} ${time(a.seconds)}`).join(', ') },
    ...(checks === null ? [] : [{ label: 'checks', value: checks.text, sub: 'on the current code', color: checks.color }]),
    { label: 'cost', value: cost(s) || '–', sub: 'estimate, this checkout' },
    { label: 'backlog', value: `P0 ${s.backlog.P0} · P1 ${s.backlog.P1}`, sub: `P2 ${s.backlog.P2}` },
  ]
}

const escape = (text: string): string => text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
const fit = (text: string, max: number): string => (text.length > max ? `${text.slice(0, Math.max(1, max - 1))}…` : text)
const FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',system-ui,sans-serif"
// An image cannot read the app's theme, so its colors follow the system's.
const STYLE = `text{font:12px ${FONT};fill:#87867f}.v{font:600 16px ${FONT};fill:#1f1e1d}.success{fill:#2e7d32}.error{fill:#c62828}line{stroke:#87867f;stroke-opacity:.35}`
  + '@media (prefers-color-scheme:dark){.v{fill:#f5f4ef}.success{fill:#5dc466}.error{fill:#ff7b72}}'

/** The details as one image, for the desktop app: its proportional font does not keep columns of text in line. */
export function svg(cols: readonly Column[], width = 760): string {
  const w = width / cols.length
  const body = cols.map((c, i) => {
    const x = i * w + (i === 0 ? 0 : 12)
    return (i === 0 ? '' : `<line x1="${i * w}" y1="6" x2="${i * w}" y2="56"/>`)
      + `<text x="${x}" y="15">${escape(c.label)}</text>`
      + `<text class="v ${c.color ?? ''}" x="${x}" y="36">${escape(fit(c.value, Math.floor((w - 16) / 9)))}</text>`
      + `<text x="${x}" y="54">${escape(fit(c.sub, Math.floor((w - 16) / 6.4)))}</text>`
  }).join('')
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="60" viewBox="0 0 ${width} 60"><style>${STYLE}</style>${body}</svg>`
}

/** One line for an app that attaches nothing to draw on, such as one that reaches this session over Remote Control. */
export function line(s: Snapshot): string {
  const x = s.slices[0]
  const asks = s.slices.find(one => one.question !== '')
  const checks = checksOf(s)
  if (asks !== undefined) return `Wolfpack · ${asks.id} waits for you`
  return [
    x === undefined ? 'Wolfpack · no slice open' : `Wolfpack · ${x.id} ${ready(x)}/${x.steps.length} steps`,
    s.agents.length === 0 ? '' : `${s.agents.length} ${s.agents.length === 1 ? 'agent' : 'agents'}`,
    checks === null ? '' : `checks ${checks.text}`,
    cost(s),
  ].filter(part => part !== '').join(' · ')
}

let isWorking = false
let isLoading = false
let ticks = 0

async function refresh($: EngineInterface): Promise<void> {
  if (isLoading) return
  isLoading = true
  try {
    const s = await load($)
    const isDrawn = (await $.session.surfaces()).length > 0
    $.ui.status(s !== null && !isDrawn && (await read($, band)) ? line(s) : undefined)
  } catch {
    // the last state stays on screen; `/wolfpack-live` says what is wrong
  } finally {
    isLoading = false
  }
}

/** Only while something can change, and less often where only the status line shows it: each reading starts a process. */
async function tick($: EngineInterface): Promise<void> {
  ticks += 1
  const s = await read($, live)
  if (s === null || !(isWorking || s.agents.length > 0)) return
  if (ticks % SLOW === 0 || (await $.session.surfaces()).length > 0) await refresh($)
}

async function openPane($: EngineInterface) {
  return $.ui.open({ id: PANE, title: 'Wolfpack' })
}

/** The live view: `/wolfpack-live`, a pane, and a row above the prompt. The CLI reads the records; no model runs. */
export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command
      .register({ name: COMMAND, description: 'Show what Wolfpack does now and what it cost, without using tokens', argumentHint: '[band | page | stop]' })
      .catch(() => undefined)
    const shown = await $.store.get('band').catch(() => undefined)
    if (shown === false) await update($, band, () => false)
    void refresh($)
    $.clock.every(EVERY_MS, () => tick($))

    return next(e)
  })
  on('turn.start', ($, e, next) => {
    isWorking = true
    return next(e)
  })
  on('turn.complete', async ($, e, next) => {
    const done = await next(e)
    isWorking = false
    void refresh($)
    return done
  })

  on('command.run', { command: COMMAND }, async ($, e) => {
    if (e.args.trim() === 'band') {
      const isOn = !(await read($, band))
      await update($, band, () => isOn)
      await $.store.set('band', isOn)
      void refresh($)
      return { text: isOn ? 'The row above the prompt is on. An app that cannot draw it gets a status line.' : `The row above the prompt is off. \`/${COMMAND} band\` brings it back.` }
    }
    const args = argsOf(e.args)
    if (args === null) return { text: USAGE }
    try {
      if (args.length === 1 && (await $.session.surfaces()).length > 0 && (await load($)) !== null) {
        const opened = await openPane($).catch(() => null)
        if (opened?.isPlaced === true) return { text: 'Wolfpack is open in the pane.' }
        await $.ui.close({ id: PANE }).catch(() => undefined) // nothing draws it here: the answer below does
      }
      const ran = await cli($, args)

      return { text: `${ran.stdout}${ran.stderr}`.trim() || `Wolfpack gave no answer (exit ${ran.exitCode}).` }
    } catch (error) {
      return { text: `Wolfpack could not run: ${error instanceof Error ? error.message : String(error)}` }
    }
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const s = await read($, live)
    if (s === null || e.props.hasSurvey || !(await read($, band))) return next(e)
    const isOpen = await read($, details)
    const { Box, Button, Text } = $.ui.resolve(e)
    const width = e.surface === 'terminal' ? e.props.bodyColumns : undefined
    const x = s.slices[0]
    const checks = checksOf(s)
    const asks = s.slices.find(one => one.question !== '')
    const cols = columns(s)
    const buttons = [
      <Button key="next" plain label="Next step" onPress={() => $.command.run({ command: 'wolfpack:next', args: '' })} />,
      <Button key="pane" plain label="Open" onPress={async () => {
        const opened = await openPane($)
        if (!opened.isPlaced) $.ui.toast(`This app cannot show the pane. Type /${COMMAND}.`)
      }} />,
      <Button key="details" plain label={isOpen ? 'Compact' : 'Details'} onPress={() => update($, details, was => !was)} />,
    ]
    const question = asks === undefined ? null : <Text color="warning" wrap="truncate-end">? {asks.id} waits for you: {asks.question}</Text>

    if (!isOpen) {
      return (
        <Box flexDirection="column" width={width}>
          {question}
          <Box alignItems="center" gap={2}>
            <Text wrap="truncate-end"><Text color={s.agents.length > 0 ? 'suggestion' : 'inactive'}>●</Text> {x === undefined ? 'Wolfpack · no slice open' : `${x.id} · ${ready(x)}/${x.steps.length} steps`}</Text>
            {s.agents.length > 0 && <Text dimColor>{s.agents.length} {s.agents.length === 1 ? 'agent' : 'agents'}</Text>}
            {checks !== null && <Text color={checks.color}>checks {checks.text}</Text>}
            {cost(s) !== '' && <Text dimColor>{cost(s)}</Text>}
            <Box flexGrow={1} />
            {buttons}
          </Box>
        </Box>
      )
    }
    let metrics = (
      <Box gap={2}>
        {cols.map(c => (
          <Box flexDirection="column" {...(width === undefined ? { flexGrow: 1 } : { width: Math.max(10, Math.floor(width / cols.length) - 2) })}>
            <Text dimColor>{c.label}</Text>
            <Text bold color={c.color} wrap="truncate-end">{c.value}</Text>
            <Text dimColor wrap="truncate-end">{c.sub}</Text>
          </Box>
        ))}
      </Box>
    )
    if (e.surface === 'desktop') {
      const { Svg } = $.ui.resolve(e)
      metrics = <Svg source={svg(cols)} alt={cols.map(c => `${c.label}: ${c.value}`).join(', ')} />
    }
    return (
      <Box flexDirection="column" width={width} gap={e.surface === 'desktop' ? 1 : 0}>
        {question}
        <Box alignItems="center" gap={2}><Text bold>Wolfpack</Text><Box flexGrow={1} />{buttons}</Box>
        {metrics}
      </Box>
    )
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Button, Progress, Text } = $.ui.resolve(e)
    const s = await read($, live)
    if (s === null) return <Text dimColor>Wolfpack is not set up here. Run /wolfpack:setup.</Text>
    const x = s.slices[0]
    const asks = s.slices.filter(one => one.question !== '')
    if (e.props.placement === 'widget') {
      return (
        <Box flexDirection="column">
          <Text bold wrap="truncate-end">{x === undefined ? 'No slice open' : `${x.id} ${ready(x)}/${x.steps.length} steps`}</Text>
          {asks.length > 0 ? <Text color="warning">Waits for you</Text> : <Text dimColor>Agents: {s.agents.length || 'none'}</Text>}
        </Box>
      )
    }
    const row = (left: string, right: string, mark?: Mark) => (
      <Box justifyContent="space-between" gap={2}>
        <Box gap={1} flexShrink={1}>
          {mark !== undefined && <Text color={mark.color}>{mark.mark}</Text>}
          <Text wrap="truncate-end">{left}</Text>
        </Box>
        <Box flexShrink={0}><Text dimColor>{right}</Text></Box>
      </Box>
    )
    return (
      <Box flexDirection="column" gap={1}>
        {asks.map(one => (
          <Box flexDirection="column" borderStyle="round" borderColor="warning" paddingX={1}>
            <Text bold color="warning">{one.id} waits for you</Text>
            <Text>{one.question}</Text>
          </Box>
        ))}
        <Box flexDirection="column">
          <Text bold>{s.agents.length === 0 ? 'No agent at work' : `Agents at work: ${s.agents.length}`}</Text>
          {s.agents.map(a => row(`${a.role} ${a.mode} · ${a.task}`, time(a.seconds), STEPS.running))}
        </Box>
        {x === undefined && <Text dimColor>{s.mode === 'discover' ? 'Discovery: the brief is not sealed yet.' : 'No slice is open.'}</Text>}
        {s.slices.map(one => (
          <Box flexDirection="column">
            <Text bold>{one.id} {one.title}</Text>
            {one.steps.length > 0 && <Progress label="Steps" value={ready(one)} max={one.steps.length} valueText={`${ready(one)} of ${one.steps.length}`} />}
            {one.steps.map(st => row(`${st.role} ${st.mode}${st.rereview ? ' (re-review)' : ''}`, `${STEPS[st.state].word}${st.calls > 0 ? ` · ${st.calls} calls` : ''}`, STEPS[st.state]))}
            {one.checks.map(c => row(c.name, CHECKS[c.state].word, CHECKS[c.state]))}
            {one.rounds > 0 && row('Failed check rounds', `${one.rounds} of ${one.max_rounds ?? '?'}`)}
          </Box>
        ))}
        <Box flexDirection="column">
          <Text bold>Slices and backlog</Text>
          {row('Done', String(s.done))}
          {row('Not started', String(s.open))}
          {row('Backlog', `P0 ${s.backlog.P0} · P1 ${s.backlog.P1} · P2 ${s.backlog.P2}`)}
        </Box>
        {s.roles.length > 0 && (
          <Box flexDirection="column">
            <Text bold>Cost in this checkout: about {cost(s)}</Text>
            {s.roles.slice(0, 8).map(r => row(r.name, `$${r.usd.toFixed(2)}${r.assumed ? '?' : ''} · ${r.runs} runs · ${short(r.output)} out`))}
          </Box>
        )}
        {(s.stuck.length > 0 || s.waits.count > 0) && (
          <Box flexDirection="column">
            <Text bold>Where work got stuck</Text>
            {s.stuck.slice(0, 5).map(one => row(one.label, String(one.count)))}
            {s.waits.count > 0 && row('Waited for you', `${s.waits.count} · ${s.waits.hours} h`)}
          </Box>
        )}
        <Button key="refresh" label="Refresh" onPress={() => refresh($)} />
      </Box>
    )
  })
}

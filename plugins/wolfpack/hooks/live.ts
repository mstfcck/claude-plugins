import type { Register } from 'claude-code'

const COMMAND = 'wolfpack-live'
const USAGE = `/${COMMAND} shows the state here. /${COMMAND} page [--host ADDRESS] [--port NUMBER] opens a page that updates itself, /${COMMAND} stop ends it.`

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

/** `/wolfpack-live`: the CLI answers in the chat, so no model runs and no tokens are used. */
export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command
      .register({ name: COMMAND, description: 'Show what Wolfpack does now and what it cost, without using tokens', argumentHint: '[page | stop]' })
      .catch(() => undefined)

    return next(e)
  })

  on('command.run', { command: COMMAND }, async ($, e) => {
    const args = argsOf(e.args)
    if (args === null) return { text: USAGE }
    try {
      const env = await $.process.hookEnv()
      const ran = await $.process.run(['python3', `${env.CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py`, ...args], { env, timeoutMs: 60000 })

      return { text: `${ran.stdout}${ran.stderr}`.trim() || `Wolfpack gave no answer (exit ${ran.exitCode}).` }
    } catch (error) {
      return { text: `Wolfpack could not run: ${error instanceof Error ? error.message : String(error)}` }
    }
  })
}

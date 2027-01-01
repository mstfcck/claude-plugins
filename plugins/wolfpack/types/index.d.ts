// What `wolfpack.py live --json` prints (scripts/wplib/live.py, snapshot), and what the live view keeps.
export type StepState = 'done' | 'blocker' | 'partial' | 'user' | 'weigh' | 'running' | 'report' | 'open'
export type CheckState = 'passed' | 'failed' | 'stale' | 'missing' | 'undecided'
export type Slice = {
  id: string
  title: string
  question: string
  rounds: number
  max_rounds: number | null
  steps: { role: string; mode: string; state: StepState; calls: number; rereview: boolean }[]
  checks: { name: string; state: CheckState }[]
}
export type Snapshot = {
  project: string
  mode: string | null
  agents: { task: string; role: string; mode: string; seconds: number }[]
  slices: Slice[]
  done: number
  open: number
  backlog: { P0: number; P1: number; P2: number }
  roles: { name: string; runs: number; output: number; usd: number; assumed: boolean }[]
  stuck: { label: string; count: number }[]
  waits: { count: number; hours: number }
}

declare module 'claude-code' {
  interface PluginState {
    wolfpack: { live: Shaped<Snapshot | null>; details: boolean; band: boolean }
  }
}

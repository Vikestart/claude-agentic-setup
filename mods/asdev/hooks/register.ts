import type { Register } from 'claude-code'
import { register as band } from './band'
import { register as compaction } from './compaction'

// The engine takes one hooks module per plugin; each concern keeps its own file.
export const register: Register = (on, options) => {
  band(on, options)
  compaction(on, options)
}

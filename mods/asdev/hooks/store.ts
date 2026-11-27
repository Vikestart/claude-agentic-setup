import type { EngineInterface as Engine } from 'claude-code'

// A crash mid-write left the store file all zero bytes, and every read threw after that: the band
// hid itself in every chat until the file was moved aside (2026-11-27). The store holds only figures
// the mod rebuilds, so an unreadable store counts as empty and a failed write is dropped.
export async function fromStore($: Engine, key: string): Promise<unknown> {
  try {
    return await $.store.get(key)
  } catch {
    return undefined
  }
}

export async function toStore($: Engine, key: string, value: Parameters<Engine['store']['set']>[1]): Promise<void> {
  try {
    await $.store.set(key, value)
  } catch {
    // Dropped: the next write tries again.
  }
}

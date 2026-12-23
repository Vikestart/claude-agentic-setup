declare module 'claude-code' {
  interface PluginState {
    asdev: { isCollapsed: boolean; lastReply: string; compactingSince: number; cacheAt: number; brainSetUp: string }
  }
}


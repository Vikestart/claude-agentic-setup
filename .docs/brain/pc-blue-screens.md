---
name: pc-blue-screens
description: "the owner's laptop blue-screens and freezes; what the crash dumps showed on 2026-12-13 and what is still untested"
metadata:
  node_type: memory
  type: project
  originSessionId: 77343937-3f9a-4a05-b6d7-b246540456f6
  modified: 2026-12-13T15:38:21.557Z
---

The owner's ThinkPad T14s Gen 1 (Ryzen 7 PRO 4750U) restarts on its own: 8 blue screens from
2026-11-08 to 2026-12-13 (stop codes 0x50, 0x139, 0x1E, 0x0A, 0xD1; none logged June to November)
and 2 freezes in sleep. WinDbg on the 5 dumps: every fault is in Windows' own code (`nt`,
`volume.sys`), no third-party driver on any stack, so hardware (memory, processor, board) or power
saving is more likely than a driver. Not proven. A BIOS update (about 2026-11-27) did not stop it.

**Why:** the owner asks about it again after each crash; this saves repeating the reading.

**How to apply:** check `MemoryDiagnostics-Results` in the System log for a memory test result (none
had ever run on 2026-12-13). Dumps were copied to `Documents\crashdumps`; WinDbg is installed
(`cdbX64.exe`). Open items are in [owner-task](../owner-task.md).
The owner is moving to a new laptop ([list](../new-laptop.md), planned for the week of 2026-12-23). After that these notes
concern the old PC only.

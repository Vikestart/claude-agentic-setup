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

Checked again 2026-12-25: 18 unexpected restarts since 2026-11-08, 15 with a blue screen, almost daily from 12 to 20 December,
none since 2026-12-20 16:59. No sleep was logged after 13 December, yet 10 more came, so sleep is not the only cause. 7 of
the last 11 came after over 30 quiet minutes in the chats, 4 with a chat active in the last half hour; the PC was quiet
46% of the time anyway, so "only at rest" is wrong and "more often at rest" unproven. The standard memory test of
2026-12-14 found nothing; two later runs were cancelled. No hardware error, Windows update or driver explains the pause.

2026-12-26: two more, 20 in all, 16 with a blue screen. Between 08:41 and 08:52: no stop code and no dump (a freeze or lost power).
10:38: 0xD1 (null address, execute), dump `122626-17171-01.dmp`, not read (needs administrator). No chat had worked since 04:20
before the first, and only a few lines at 10:20 before the second. No sleep, no hardware error logged.
Three more the same day, five in all: 13:30 and 14:39 (each: the crash file could not be written, volmgr 161), 14:10 (0x1E, access violation).
Gemini's report that day named the wrong laptop (an MSI with Intel and an RTX 4070); its times and codes were right.
Trial since 2026-12-26 about 15:00, plugged in only: PROCTHROTTLEMAX 99 (was 100), IDLEDISABLE 1 (was 0),
PERFBOOSTMODE 0 (was 2; 99% alone did not stop the boost), to stop boost and idle states.
Undo with `powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR <name> <old value>`, then `powercfg /setactive SCHEME_CURRENT`.
Deeper look the same day: Windows 11 26H2 came on 2026-10-31, the first blue screen on 8 November (three restarts without a code before that,
since June). The crash of 10 December was in `nt!PoIdle` (the processor going idle); 19 December has the same offset. 12 December: the
scheduler's idle code read an address exactly 2^35 above a real stack address, which points to a fault in the processor or memory.
Updates were paused 21 November to 26 December, so 2026-12 (KB5143579) is waiting. To read dumps: `cdbX64.exe -i C:\Windows\System32`,
backslashes in the symbol path, and `.reload /i /f nt`.
The owner's own observation fits: no crash 21 to 25 December while it worked day and night, five on the 26th while mostly at rest.

**Why:** the owner asks about it again after each crash; this saves repeating the reading.

**How to apply:** check `MemoryDiagnostics-Results` in the System log for a newer memory test result. Dumps were copied to `Documents\crashdumps`; WinDbg is installed
(`cdbX64.exe`). Open items are in [owner-task](../owner-task.md).
The owner is moving to a new laptop ([list](../new-laptop.md), planned for the week of 2026-12-23). After that these notes
concern the old PC only.

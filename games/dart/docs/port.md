# Dart port notes

## Original installation

The supported launcher is `DART.BAT`. It runs `VESA_A`, `T-TIME`, `TSRVOC` and `DART0.EXE` in order, then removes the sound driver. The alternate `DART1.EXE` has a different hash. Only the program selected by the batch file is translated.

The SHA-256 of `DART0.EXE` is `dde43e052821e40151127afb09ba14df4a3f3870b1dd0bd0413bd0294687fecb`. The [generator](../generate.py) also checks the T-Time files, `TEST.HED` and `TEST.JMC`, and the `VOC` pair. The main archive includes the campaign maps, pictures and music. The battle renderer reads the left and right PAK and DIC pairs, and the ending player reads the WIN and LOST pairs. Keep the fonts and BUH files with them. The LE image contains the game code. The launcher utilities and DOS extender are unnecessary at runtime.

## Running the game

Launch `DartPort.exe` from a writable copy of the installation. Press a key or click to skip the publisher sequence. Wait for the title to fade. The three choices start a game, load a save or return to DOS. Left-click a portrait or save row. Right-click to leave a menu. Use the arrows or the compass to scroll and P to toggle the clock. Escape on the main map exits immediately.

Choose 系統 and then 存進度 to save. Select one of the five rows, then right-click to return. The same menu offers 讀進度. Keep a backup before replacing a slot. The port resolves resources relative to the executable and limits game writes to `SAVE_0` through `SAVE_4` and `TEMP`. The original exit path invokes INT 21h with AX=4C05h, so a normal menu exit returns 5. A replay stopped by its time limit returns 0.

## Translation and services

- The relocated DOS/4GW image starts at 400000h. Its entry is 411A38h and its initial stack top is 45BC30h. The static dispatcher has 9,393 basic blocks. Missing transfers report the target and caller.
- Watcom stack checks, relocated callback addresses, the interrupt stub table at 4167F0h and explicit assembly entries seed discovery. The call at 41D8ADh passes a table address on the stack. The callee removes it before returning. The FLI routines remain in the inventory even though the supported executable jumps over their original startup call.
- Like [TSC](../../tsc/docs/port.md), the port uses the supplied T-Time palette and sprite records for the publisher screen. The game sets VBE mode 101h and a 1,024-byte scan line. It installs a mouse callback at 4009A6h, a keyboard handler at 41289Ah and a timer handler at 412A7Dh. IRQ0 chains to the saved BIOS vector.
- The palette fade polls 3DAh at 412FC9h. With a wall clock the sub-millisecond retrace pulse could elapse during presentation. Both modes now advance the same guest clock by 400 microseconds per 512 dispatches, plus the runtime's per-read increment. The desktop paces the frame callback at 70 Hz. A separate launch with SDL's dummy video and audio drivers reached the map resource loads within 30 seconds, including the publisher sequence.
- The host serves MIDPAK calls on INT 66h from the game's unpacked XMIDI buffer. The driver receives zero length registers here, so the host uses the size decoded from the archive header. INT 61h plays the selected TSRVOC sample using paragraph offsets from `VOC.HED`. The mixer handles unsigned PCM and Creative 2.6-bit ADPCM. The headless checks measure audio activity. They do not establish waveform equivalence to a physical sound card.

## Reproducing the tests

Use a pristine copy with the supplied saves. The [campaign suite](../tests/campaign.py) identifies each original slot by SHA-256 before using its positions or editing a copy. Playing and the smoke test do not require these specific saves. The tested DOS Ports base is `9ff614d8e6806e338357d0459c8e60732a03c3f2`, with pcrecomp `f32e9a498fea50891485f508960c3277ffc1b978` on Windows x64.

```powershell
.\build.cmd dart --game "D:\DOS\DART" --test
.\build.cmd dart --game "D:\DOS\DART" --verify --coverage
.\build.cmd dart --game "D:\DOS\DART" --verify
```

Run these commands one at a time. The coverage build writes the ordered block map, per-launch bitmaps, `probes.tsv`, `summary.csv` and `uncovered.md` into the reported coverage directory under `.work/dart/`. Each replay uses an isolated installation and a fixed epoch.

The round trip removes the second slot in the copy, saves a new game into it, exits through the menu and cold-loads the new record. It checks the 97,957-byte length, company, date, cash, map and dispatch window. The first 26 bytes are the slot preview. Scenario and company follow at offsets 26 and 28. The live date starts at 48 and the daily and monthly counters at 54 and 58. Office records start at 66 with a 1,400-byte stride. The tests preserve the game's serialized relative pointers.

### Starting points and outcomes

- Each of the four portrait routes begins with a normal new game. After saving through the menu, set both dates to December 31 of year 49, advance the clocks to the last tick and set reputation to 100 in the preview and headquarters. The next launch loads the slot and acknowledges the ranking screen. Repeat after each automatic advance. The tests check the saved scenario number, all sixteen maps across the four routes and each final victory scene. These are prepared year-end transitions. The suite does not simulate fifty years per stage.
- The fifth slot starts on October 30 of year 2. It reaches the rival's defeat and the player's victory without edits. The first slot supplies the other year-end comparisons, a low-ranking loss and a bankruptcy after two negative balances. Separate cases place the rival at 999,999, 1,000,000 and 1,000,001 after its 100,000 upkeep charge. At 40F9AAh only a value above one million keeps that rival in play.
- Other cases inspect an escort party, change its orders, use the map, compare hiring offers, transfer staff, buy and sell horses, borrow and repay money and handle travel events. The loyalty cases straddle both checks on 100 minus loyalty. The second and third slots supply contract and relief decisions.
- The fourth slot leads into the bridge battle. The short routes test movement, orders and healing. The coverage-only replay issues orders for 20 rounds, checks enemy movement and returns to the strategic map before the victory sequence at retrace 92,700.

### Scope of the x86 checks

The [probe](../../../common/tests/probe32.c) links the generated game objects. [Reference tests](../tests/paths.py) run the relocated instructions in Unicorn with matching inputs, then compare next EIP, integer registers, defined flags, memory writes and I/O events. The probe uses Watcom's 53-bit precision control word from 45A474h. The Watcom FPATAN fallback has a block boundary at FNSAVE (41630Ch) to test the preceding store and the save with independent x87 states. The runtime does not reproduce all x87 tag and last-instruction metadata after a pop. Each comparison applies to the selected register and memory state. Full x87 environment equivalence is outside the scope of the probe.

## Coverage

Save-based verification is **Complete** for this installation on Windows x64.

| Windows x64 pass | Normal replays | Gameplay blocks | Gameplay | All tests |
| --- | ---: | ---: | ---: | ---: |
| New game and save round trip | 3 | 1,981 | 21.09% | 100% |
| Supplied slots, management, battle and year-end | 30 | 4,612 | 49.10% | 100% |
| Campaign progression, extended combat and boundary cases | 73 | 5,138 | 54.70% | 100% |
| Party controls, staff transfer, landmarks and keyboard exit | 79 | 5,305 | 56.48% | 100% |
| Village and party detail screens | 82 | 5,336 | 56.81% | 100% |

The 70 Hz desktop timing change preserved all 82 replay bitmaps, the ordered block map and the x86 report. The regular build repeated the 81 shared launches. The two runs matched across 199 retained BMP pairs (135 game frames and 64 publisher images), final traces and save files in 64 pairs of isolated directories. The long battle ran only with counters.

The final run had 9,393 eligible blocks, zero exclusions and no special entries. All 9,393 blocks matched the x86 probe for at least one fixture. The union was 9,393 blocks. Gameplay alone left 4,057 unvisited, including 844 in the software floating-point handler and 254 interrupt stubs.

### Remaining gameplay gaps

The addresses below are linear EIPs in the relocated program. No block is excluded from the denominator. The DOS comparison for each block is separate from these playthroughs.

| Region and examples | What the replays exercise and what remains |
| --- | --- |
| Startup and map data, 40003Bh, 401783h, 4028ADh and 40B04Fh | All four portraits, saved maps and stage changes use the packed data. Allocation failures need a different memory environment. The isolated routines for writing level files and constructing map tables have no normal caller in this revision. |
| Travel and encounters, 401B3Bh, 402E82h, 4031D0h and 409E1Ch | Scrolling, village details from both maps, agency rosters, party routes, ambush orders, transfers and help requests are covered. The manual gift dialogue requires a party to finish a suitable leg with the right destination and control mode. The dispatch trials and the existing in-transit saves did not provide that arrival. The active routes also contain offsets into the matching map. Changing just the destination would leave them inconsistent. |
| Combat, 4034F9h, 4057FBh, 406276h and 40655Bh | The bridge encounter covers orders, movement, healing, AI responses, casualties and round expiry. Other formations, two-party clashes, interrupted orders and alternate sprite clipping need a different encounter or precise timing. The combat state is not an independent save slot. Repeating the same movement and rest orders through the round limit did not supply those formations. |
| Management, 4071F5h, 4080CCh, 40905Ch, 40A00Fh and 40D5D1h | The tests vary staffing, loyalty, wages, purchases, office construction, loans, repayments and destination choice. Some refusal and list-scroll cases depend on the generated applicant pool, longer rosters or filled branch and loan tables. Artificially increasing a count would not create matching staff, debts and assignments. |
| Simulation, 40B878h, 40C42Fh, 40CBC9h and 41071Dh | Varying the date and office balance covers annual rankings, a failing rival and player bankruptcy. Prepared weather and long runs cover travel events. Rare combinations of hazards, victims and losses at individual branches depend on active jobs and random choices. Varying the remaining time before the next day on slots 1 through 3 produced repeated event selections. No event routine was entered directly. |
| Menus and endings, 40E0BCh, 40E642h, 40F282h and 410242h | The suite uses keyboard and menu exit, restart, right-click cancellation, settings, five original slots, fresh saves and all four victory sequences. Other paths depend on transaction state, failed requests or losing earlier in another campaign. Some isolated jumps follow an unconditional transfer. |
| Drivers and movies, 410A99h, 411105h and 41205Eh | The tested installation selects the default sound setup and succeeds in VBE mode 101h. Missing drivers and failed video calls require a different hardware setup. The jump at 40D2F3h skips the startup movie path. The external FLC file is absent. The WIN and LOST sequences use their own player. |
| Graphics and runtime, 4122A2h, 414365h, 415AA5h, 4167F0h, 418C64h and 41C31Ah | Replaying the maps and battle exercises the selected drawing routines. Other clip directions depend on off-screen geometry. Watcom includes generic interrupt stubs, stream and formatting libraries, exception handling and an x87 software handler. Normal play on this host uses only two stubs and does not invoke the software FP handler. Triggering the rest would require different CPU capabilities, faults or other application callers. |

The tests cover Windows x64. Other platforms, physical DOS audio hardware and full-length campaigns without prepared saves remain untested.

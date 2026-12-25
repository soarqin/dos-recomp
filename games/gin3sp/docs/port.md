# Legend of the Galactic Heroes III SP

## Original installation

GIN3.COM launches OPEN.EXE and GIN3PS.EXE with the DOS command tail `-MSDOS`. A nonzero campaign exit selects ENDING.EXE with `9 1` or `9 2`. RESSOUND.COM is a separate configuration reset utility. Keep the original files together, including GIN3PS.EXE, which the campaign reopens during save operations.

The [generator](../generate.py) checks SHA-256 for all four programs. The supported GIN3PS.EXE is 189,536 bytes with digest `1efa4bd95e73415efba440af63c6a480665d60a67d8876b5f230f5c391aa2381`. At generation time Unicorn runs its DOS loaders until the relocated Datalight C entry at 0600:0079. The original COM launcher, both Microsoft C children and the extracted main program run as compiled blocks. The campaign uses DS-relative switch tables, a custom keyboard interrupt and a mouse callback. Its two INT86 variants return through 3F40:0054. The host polls four times per millisecond to avoid missing input in interrupt-masked mouse loops.

## Controls and saves

Left-click to skip the introduction. Select Empire, Alliance, two-player mode or Load. Press Enter at the admiral prompt on this edition. Left-click to select and right-click to return. On the strategic map use the rightmost command menu for execution, load, save, settings and exit. In battle click empty space for the corresponding menu.

Keep SAVEDATA.IDX and the matching ADMIRAL, STELLAR, PLANET, FLEET, SHIP and WORK tables together. The index has eleven 48-byte records. Suffixes DT0 through DT7 are player slots. DT8, DT9 and DTA are supplied scenarios.

## Coverage

Save-based verification is **Complete** on Windows x64. The base is DOS Ports `9ff614d8e6806e338357d0459c8e60732a03c3f2` with pcrecomp `f32e9a498fea50891485f508960c3277ffc1b978`. Other platforms were not tested.

The final instrumentation run used **83 normal replays**. Gameplay reached **15,360 of 20,361 eligible blocks (75.44%)**. No special entries were used. DOS comparisons reached 20,361 blocks across 8,409 paths with 66,514 visits. The union was 20,361 of 20,361 (100%). Two fault-path blocks are excluded from the 20,363 generated blocks.

| Program | Gameplay | Eligible | All tests |
| --- | ---: | ---: | ---: |
| GIN3.COM | 42 | 56 | 56 |
| OPEN.EXE | 1,063 | 1,739 | 1,739 |
| GIN3PS.EXE | 12,790 | 16,396 | 16,396 |
| ENDING.EXE | 1,465 | 2,170 | 2,170 |

Use `--verify --coverage` and then `--verify` with the [build command](../README.md#build). Only the coverage run includes DOS path comparisons. The final regular and coverage runs used fresh copies. Across 78 directories per build, the 182 retained frames, final logs, save indexes and player tables matched byte for byte. The smoke and setup replays reuse their own directory across fresh processes. Their intermediate checkpoints are checked before the next run.

## Replays

The [smoke test](../tests/smoke.py) starts a new Empire game, reads the reports, writes all six slot files, returns to DOS, and starts a new process to load the save. The [full suite](../tests/verify.py) also covers both sides of all three scenarios, two-player handoff, budgets, shipbuilding, intelligence, ship and admiral lists, formation changes, withdrawal, tactical movement and weapons. Every branch starts in its own copy. The RTC uses a fixed date for replay and local time for desktop play.

The suite makes these starting positions with the original menus, then changes fields in the copied saves before a new process loads them.

- The strategic saves begin on 1 January 796. WORK offset 4 and index offset 14 count three-day turns. Turns 9 and 119 precede the month and year changes. A second turn 9 case starts with an empty treasury.
- The S1 tactical save precedes the first orders at Amritsar. Moving the sixteenth Alliance fleet and its ships together puts them at two different ranges. Strengths 1,999, 2,000, 2,001 and 3,000 test the 1,000-ship repair limit. Changing the support unit to a transport in SHIP and FLEET tests empty stocks and transfers just below, at and above the missile and fighter limits of 12,000 and 36,000. Each test checks the resulting ship record in a new save.
- The newly formed sixth fleet starts at Fezzan for occupation tests. The fixture updates the fleet location and the counts in both systems. With 1 or 500 defense the first execution captures the planet. At the original 8,800 defense, the fleet continues the siege over multiple turns. The S2 save places the three Imperial fleets near Iserlohn by translating their formation coordinates and viewport. The replay checks reconnaissance, weapon selection, the fortress cannon, damage and the next round.
- **Prepared endings** begin one strategic execution before the result. Each case changes the owner byte in the planet records of Valhalla or Bharat, preserving the old system owner. The game recalculates control at 0821:078E. Losses return to DOS. Victories return 1 or 2 to GIN3.COM, which supplies the original command tail to ENDING.EXE. Both endings run through the credits and final picture, then exit on a click. A separate run checks the Empire presentation with the MPU-401 at 330h. These runs do not establish a full campaign from the opening turn.

## Reading the gaps

The game uses compiled code for the entire replay. The DOS checker separately compares registers, defined flags, guest memory, control flow and I/O against Unicorn. See [path fixtures](../tests/path_cases.py) for the divisors, return frames and switch bases. The two exclusions are 2 3741:01D0 and 2 3741:01D7. The first contains an invalid MOV to CS at 01D3, which faults in Unicorn. The trailing RETF has no other entry. Neither block was reached by a replay.

The local baseline under `.work/gin3sp/coverage-jbz2hfom/` includes the ordered block list, individual bitmaps, paths.tsv, blocks.tsv, summary.csv and uncovered.md. Representative gaps after the gameplay survey are grouped below.

| Area | Examples | Remaining conditions |
| --- | --- | --- |
| Launcher and runtime | 0 0200:011A, 1 07F5:0020, 3 08E0:001E, 2 3D81:0069 | No EMS, insufficient conventional memory, incompatible DOS, failed startup, and unused C formatting or error paths. The launcher, both exits, empty slots and repeated saves ran with the supported hardware and intact files. Save changes cannot select a different DOS version or compiler library. |
| Presentation and sound | 1 0600:0034, 1 073C:015C, 2 3E6D:00FF, 3 07E0:0141 | The opening ran to the title and was also skipped. The suite covers both endings, FM, MIDI, sound off and PCM combat. Unseen driver commands and alternate device failures depend on the supplied streams and hardware responses. The linked MIDI interface at 330h is the tested one. |
| Strategic decisions | 2 310B:00C0, 0821:0243, 14CA:000F, 13F1:0082 | Other combinations of fleet orders, system control, revolts and computer decisions. Both factions, a human handoff, low funds, changed capital owners and the Fezzan transition were tried. Later decisions also depend on a consistent sequence of earlier orders and allocations. A date change alone did not reproduce those histories. |
| Fleet and information screens | 2 0AB0:0027, 0DD7:00BC, 10A1:0473, 12AB:0064, 162A:0046 | Remaining invalid assignments, roster limits, intelligence levels and context-sensitive list actions. Several formations, deputy choices, empty and occupied systems and both fleet lists were tried. More detailed enemy reports depend on contact and the individual commander's knowledge. |
| Tactical outcomes | 2 1BE7:0185, 1D62:03F1, 2189:00A9, 236B:016B, 251B:0049, 34D6:0471 | Alternate supply sources, simultaneous targets, capture, promotion, destruction and damage outcomes. The support thresholds, close engagements, retreat and fortress battle exercised these systems. Exact combinations of surviving units, ammunition, visibility and AI targets are not independently selectable from the orders menu. Arbitrary changes to live combat buffers would bypass the menu-loaded state. |

## Generator review

The campaign supplies its data segment to [pcrecomp's switch recognizer](../../../docs/build.md#switch-discovery-and-dos4gw-dispatch) for both indexed BX jumps and DI searches with REPNE SCASW. The nested loader stop, data segment address, audio continuations and vector addresses remain specific to these images.

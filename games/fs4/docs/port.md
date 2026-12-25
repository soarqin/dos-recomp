# Farland Story IV

## Controls

Choose ＣＤ at the sound prompt for music or 無聲 to skip it. Left-click to select, advance dialogue and confirm. Click during the TGL logo to skip the opening. The title offers a new game, load and a second menu for music, settings and exit.

On the map, left-click a unit to move, attack, heal or manage items. Right-click to cancel or open the field menu. Open 系統指令 and choose 儲存進度, a slot and 是. Exit to the title and choose 讀取進度 to resume. The 14 manual slots use `SAVE00.DAT` through `SAVE13.DAT`. The last entry is the automatic save in `SAVE14.DAT`. Keep `SAVEFS.IDX` with the data files. The included installation has an automatic save on turn 2 of stage 1. Make a separate copy before playing if you want to keep that position.

## Supported installation

`FSW.BAT` runs `MIMIC -b -m64`, starts `FSMAIN.EXE` and removes MIMIC afterwards. This installed Traditional Chinese edition has loose resources and a 22-track `CD/FS4.cue` with an ISO data track and 21 local Vorbis files. Keep the CD directory even when selecting silence. The port does not need an optical drive. `MCONF.EXE` is a separate setup program. The tested configuration is the supplied 12-byte `MCONF.DAT`. Other editions, hardware settings and packed disk images are untested.

[The generator](../generate.py) verifies all five MZ files by SHA-256 before using revision-specific addresses. It relocates FSMAIN at 0400 and its children at 0600. Each child returns through its own INT 21h termination stub at offset 0046. The launcher's state survives at 0400 and its MIMIC work area at C000. FSMAIN checks EMS, allocates 57 persistent pages, then reads the program number at offset zero of that work area.

| Module | File | Role |
| --- | --- | --- |
| 0 | FSMAIN.EXE | Starts at 04CE:00DC. Runs the child loop at 0400:018C until selection 6. |
| 1 | MENU.EXE | Sound prompt, logo, intro, title, music player and save selection. |
| 2 | GAME1.EXE | Prologue and stages 1–15. |
| 3 | GAME2.EXE | Stages 16–29. |
| 4 | GAME3.EXE | Stages 30–40, endings and credits. |

The child selection table also names OPENING and ENDING executables. Neither is supplied or needed on the tested routes. MENU runs the opening when the logo times out. GAME3 reads `STAGE50.MSG` and `ENDING.MSG` itself. The gameplay programs share the same entry address but have separate dispatchers, IRQ handlers, mouse callbacks and 45-entry far action tables. The generator also follows the compiler's dense and sparse switch tables.

## Host services

- INT D3h maps logical drive prefixes to files beside the executable. MIMIC's 0502h size request and 0202h read both use the expanded size for SLZ1 files. The decoder uses a 4 KiB history starting at offset 0FEEh. The game reads its own Chinese glyphs from the MBP files into EMS. No system font is required.
- The host retains FSMAIN's EMS allocation across EXECs and releases the child's own handles on return. The credits contain the pairs 8382h and 834Fh, outside the ordinary Big5 table. GAME3 requests page FFE7h twice. The EMS handler reports 8Ah and retains the current mapping, which the game continues to use. These glyphs may look unusual.
- The original Sound Blaster routines install IRQ 5. The CD driver uses MSCDEX on D: and reuses a 20-byte IOCTL header when submitting its play request. The port supplies the expected packet length to the common CD reader. The original polling code checks the busy flag to restart music. Audio checks use the local CD and PCM files.
- Save and configuration writes are confined to the numbered slots, the 210-byte index and MCONF.DAT. Test workers use separate copies. Each replay restores the initial files before entering the game through FSMAIN.

## Coverage

Save-based verification is **Complete** on Windows x86-64.

The survey used DOS Ports base `9ff614d8e6806e338357d0459c8e60732a03c3f2` and unchanged pcrecomp `f32e9a498fea50891485f508960c3277ffc1b978`. The initial `SAVE14.DAT` SHA-256 was `c5beaf3e52cfb421ba61c2c559888c0705f5658c38f9ed439a9c5913e10b2751`. The [build guide](../../../docs/build.md) describes the two verification commands. Use a fresh copy of the same installation. The test cases depend on the original automatic save and sound settings.

The smoke test saves to the first manual slot, returns to the title, exits FSMAIN, launches a new process and reloads the same field. The initial two replays reached 3,096 blocks (5.66%). Adding campaign, menus and combat brought the 161-replay run to 23,880 (43.69%). Inventory and counterattacks brought the 250-replay run to 26,146 (47.83%). Budget thresholds at the stores, the travelling merchant and allied healing brought 269 replays to 26,818 (49.06%).

The last three routes cover overwriting a slot, changing chapters from the field and finding a chest. In 272 normal replays, gameplay reached 26,899 of 54,661 eligible blocks (49.21%). There were no special entries or exclusions. The comparison harness checked all 54,661 blocks in 22,740 short DOS paths (199,822 visits). The union was 54,661 of 54,661 (100%). The path fixtures supply the opening's VGA and backup buffers, interrupt stack frames, menu descriptor callbacks and sparse switch indices.

| Module | Gameplay | Eligible | Gameplay coverage |
| --- | ---: | ---: | ---: |
| FSMAIN | 84 | 360 | 23.33% |
| MENU | 2,680 | 3,568 | 75.11% |
| GAME1 | 7,966 | 16,665 | 47.80% |
| GAME2 | 7,816 | 16,621 | 47.02% |
| GAME3 | 8,353 | 17,447 | 47.88% |

The final counter-enabled and regular Release suites ran on separate writable copies. The 293 frame checkpoints matched, as did the full bytes of the 159 frames left after repeated timestamps, the final save and configuration files and the last trace in each directory. The ordered block list and both path reports matched the 250-replay baseline. All 269 earlier replay bitmaps were reproduced. The local evidence is in `.work/fs4/coverage-1ckl88jr/`, `.work/fs4/verified-cov.log` and `.work/fs4/verified-plain.log`. The builder creates a new coverage directory on each run.

### Prepared saves

The 10,634-byte save has a zero-based stage word at offset 4, a map header at 38, terrain at 86, 62 unit records of 50 bytes at 3,686, twelve item and quantity pairs at 6,786 and a 60-column occupancy grid at 6,834. [The fixtures](../tests/campaign.py) use the installation's MAP and UNT resources, preserve the map stride and update the slot index. The title loader or the in-game load menu reads each prepared position. No execution address is injected.

- The [campaign replays](../tests/verify.py) cover a new game, all 40 stage numbers, the end of a turn, defeat, automatic saving and transitions. Stage 15 starts with one enemy left. Defeating him transfers to GAME2 and loads stage 16. In stage 29 the hero starts at (19, 30). Moving to the exit on row 31 transfers to GAME3 and loads stage 30.
- Both endings begin in stage 40 with the party present, a strengthened hero and the final opponent at one HP. The boss occupies five cells in a cross. Its center must be two rows from the attacker for the melee strike. At 17C9:2227 GAME3 tests equipment 46. With that sword the epilogue uses track 20, without it the alternative uses track 21. The sword route also plays track 22. Both return to MENU.
- The chest test starts the hero beside the first treasure record on stage 1. The field-load test uses the system menu to load a stage 30 save directly from GAME1. The overwrite test checks that the first manual slot contains the same 10,634 bytes as the automatic save after confirmation.
- The stage fixtures deliberately shorten battles and reposition units. Loading every map does not establish a continuous playthrough, every objective, all optional encounters or every outcome of a long campaign. Only Windows x64 was tested.

### Remaining gameplay gaps

These are groups of unvisited blocks from `uncovered.md`. Addresses are guest CS:IP within the named module. The DOS path comparison includes these blocks. A visit there only checks a short instruction sequence.

| Group | Evidence and limits |
| --- | --- |
| Launcher and error handling | Module 0 at 0400:0111, 0141 and 0150 requires a missing MIMIC area, failed EMS probe or older EMS. 0444:0004 and 0450:0020 lead into the runtime's reporting and formatting code. Normal starts, both chapter handoffs, quitting and returning from the credits have the same memory services. No save can remove those services. |
| Menu and hardware | Module 1 at 0890:0C6D and 11F9 handles low memory and EMS version errors. 0F3D:000A is the disk prompt handler. The installation has loose files on one drive. The logo timeout, skipped opening, sound settings, music selection and full opening exercise both startup routes. Other branches in 0A3E (for example 0056) depend on interrupt and input timing within the presentation. Saves load after it. Alternative DSP and resident-driver probes at 1044:002D and the corresponding GAME segments 371C, 381D and 3A3F would require other hardware or a different sound setup. |
| Files and resources | The 0600:003E child startup guard emits a runtime diagnostic when the TGL sentinel is corrupted. GAME1 and GAME2 at 1413:0013 and GAME3 at 1420:0000 include DOS drive checks. The supplied hard-disk configuration uses the automatic slot. Disabled drivers, removable media, damaged files and allocation failures (for example GAME3 17C9:0215) are outside normal play. These were not simulated by changing the guest. |
| Field and events | GAME1 17BC:0177 is the default arm of a stage switch. GAME2 17BC:1858 depends on the stage 21 stair tile. GAME3 17C9 includes conditional reinforcements and dialogue. The survey used 40 stage saves, 14 approaches to map objectives, a new campaign, enemy turns and prepared victories. Some approaches stopped at a movement menu or a tile that could not be entered. Other branches require a particular arrival order, prior dialogue, recruitment, turn count or terrain changes. The only supplied progress is from stage 1. The stages 4 and 38 probes also tried moving the two combatants to a second pair of adjacent cells. Neither position exposed an attack against the scripted unit. A late-stage position assembled from the map and roster does not reconstruct that history. |
| Orders, equipment and items | The unit-state scans in GAME1/2 at 1005:0020 and the corresponding GAME3 logic at 1012, plus movement and target selection at 0EEF and 0EFB, depend on which units are alive, active and in range. The tests include the field and unit menus, inventory, sales, healing, a chest and a cross-chapter field load. The shop runs use 1,999/2,000/2,001 gold in stages 11 and 23, 999/1,000/1,001 in stage 36, and the five- and ten-item choices. Rejection paths such as 11B4:05B2 need a particular chest reward and a party whose members cannot take it. A full stock of ordinary items alone does not establish those conditions. |
| Combat | The 45-entry tables at DS:3A1A, 37CE and 3D28 dispatch by class. The tested chapter rosters leave some handlers without a matching opponent. For example GAME1 callbacks 13–16 at 2D8C, 2B63, 2C03 and 29E7 are for later recruits. GAME2 2549 needs class 34 or 35 and GAME3 355F needs 38. Importing arbitrary classes from other chapters can hit the game's missing-sprite error. Those combinations were not counted. |
| Combat variants | The unit-specific code, including GAME1 1F93:000C and 23FA:00E7, GAME2 1D2F and 2197, and GAME3 1E77 and 22DE, includes context-dependent attacks, recovery, summoning and status effects. The suite varies the actor, team, equipment, distance, remaining HP and acting side. It includes enemy-initiated encounters and a healer beside an injured companion. Repeated clicks, stronger units and a single remaining enemy still leave combinations of weapon, class, target, random outcome and animation phase unobserved. The fixtures test representative outcomes without forcing the result of the original combat routines. |

### Reusable code review

The generator uses the pcrecomp loader, relocation helpers and block lifter. Its 27 sparse switches use the [shared recognizer](../../../docs/build.md#switch-discovery-and-dos4gw-dispatch). The callbacks, EMS font exception, resource format and stage tables remain local to this port.

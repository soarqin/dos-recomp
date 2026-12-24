# Farland Story V

## Controls

Choose CD or silence at the initial sound prompt. The third choice opens the Sound Blaster settings. The tested configuration is port 220h, IRQ 5, DMA 1. Right-click to leave setup. Left-click to advance the logo and title sequence. The first title menu offers New Game, Load and Next Page. The second page includes the music player and Exit.

Left-click a unit to see commands. Choose Action, then a destination or a target. Right-click to cancel or open the field menu. The first field command ends the turn. The bottom command opens the system submenu with Load, Save, Settings and Quit. Quitting from the field returns to the title.

Save slots 1 through 14 use `SAVE00.DAT` through `SAVE13.DAT`. The last row loads the automatic save in `SAVE14.DAT`. Keep `SAVEFS.IDX` with those files. A new autosave replaces the previous one.

## Supported installation

PLAY.BAT runs MIMIC.COM and FSMAIN.EXE. FSMAIN starts MENU.EXE and GAME1.EXE through GAME5.EXE via INT D3h. See [generate.py](../generate.py) for the seven supported MZ hashes.

| Module | Image | Stages | Load segment |
| --- | --- | --- | --- |
| 0 | FSMAIN.EXE | Launcher | 0400h |
| 1 | MENU.EXE | Sound, title, music and loading | 0A00h |
| 2 | GAME1.EXE | 1 and the opening movie | 0A00h |
| 3 | GAME2.EXE | 2–15 | 0A00h |
| 4 | GAME3.EXE | 16–21 | 0A00h |
| 5 | GAME4.EXE | 22–33 | 0A00h |
| 6 | GAME5.EXE | 34–40 and the ending | 0A00h |

All entries start at IP 4. The first two words store SP and SS. The children check for a zero environment segment at PSP offset 2Ch and return with RETF. The host keeps the parent registers and shared MIMIC buffer across calls. The shared EMS handle holds fonts, samples and transfers between programs. The DOS extensions in JEMM578B are unnecessary on the host.

The generator follows relocated pointers between DGROUP and the original stack, immediate callback addresses and the timer, processor, mouse and DSP handlers. Dense switches use the pcrecomp BX helper. The sparse form scans CX keys and jumps through the adjacent near pointer table. The runtime executes only the generated dispatchers.

The installed files are flat. MIMIC 0502h and 0202h return the expanded size and contents respectively. SLZ1 wraps maps, text glyphs, unit lists and other assets in a 4 KiB LZSS window. Writes via 0300h are limited to the fixed-size index, save and configuration records. The optional EMS page query reports unsupported so the game stores battle tiles in conventional memory. Sharing the remapped sound and text windows with these tiles corrupted the combat background. IRQ0 delivery waits for the guest's end-of-interrupt signal, including during the Stage 1 opening.

The supported `img/FS5.cue` refers to a single 405,884,640-byte MODE2/2352 BIN with a 150-sector pregap before track 2. The installed files supply the game data. The port handles MSCDEX drive discovery, status, track positions, playback and stop. It streams the original 20 stereo tracks directly from the BIN. The tested BIN has SHA-256 `61630b396841d1011421e46a59676651bc531089b74ee3d9370e3fe4293a3809`. The builder checks the CUE hash and BIN size. A truncated BIN fails at launch.

## Replay preparation

The suite starts from the installation's 10,634-byte Stage 1 automatic save and 210-byte index. Each run directory receives an independent copy. The smoke route saves into slot 1, exits through both menus and starts a new process to open that slot and select a unit. The field frames before and after reloading must match. Additional checks cover the new game prologue, sound setup and music selection, field reload, inventory, selling, healing, overview, party, two battle modes, leveling up and defeat.

The save begins with fourteen words and ten bytes of extra state. The 3,648-byte map at offset 38 holds a 48-byte header and a 60-column tile plane. Unit records begin at 3,686 with a 50-byte stride. The 60-column occupancy grid starts at 6,834 and the trigger records at 10,434. The 14-byte index entry and save word at offset 4 must name the same zero-based stage.

The [prepared positions](../tests/stages.py) use the installed maps, STAGE.UNT records and GAME1's event table. The suite varies class, actor, equipment, side, HP, experience and the opponent. It always launches FSMAIN and loads through MENU. No code or resources are substituted. The positions represent individual test situations. They do not establish continuous campaign progression.

At the north gate the leaders and Pavel start within five tiles of the exit and the guards have been cleared. The next move starts the scripted sequence, opening movie, change to GAME2 and first Stage 2 save. The later scenarios place a final enemy next to the party. Some stages have location or story objectives and continue after that attack.

The [ending test](../tests/campaign.py) begins on Stage 40 with a strengthened leader and the first boss form at one HP. The game transforms the boss and writes a second-turn autosave after a counterattack. The test sets the second form to one HP in this file, restarts and loads it. It checks the epilogue, credit roll and return to MENU.

## Coverage

Save-based verification is **Complete** on Windows x64. The final replay suite and DOS path checker ran on the binaries from `--verify --coverage` after extending the exit checks. A fresh `--verify --package-assets` build without counters reproduced all 194 frame checkpoints, the 17 final save and index digests and the ordered block inventory. Other platforms were not tested.

The first pass loaded Stage 1 from slot 15, saved to slot 1, exited and reopened it. Gameplay reached 3,046 of 76,489 eligible blocks (3.98%). All 76,489 blocks passed DOS comparisons in 31,668 paths. There were no exclusions or special entries.

The campaign batch reached 23,132 blocks (30.24%), including normal menu loads for every stage, the first module handoff and the ending. All 76,489 blocks again passed DOS comparisons.

The next pass added class and opponent variations, Sound Blaster configuration, item use and sale, display settings and reloading from the field. Gameplay reached 26,580 blocks (34.75%) with the same DOS results.

Repeating the field commands in the later executables and adding level-up, defeat and a second magic attack raised gameplay to 29,733 blocks (38.87%) in 109 replays. All blocks passed the same DOS comparisons.

Eight charged-weapon encounters raised gameplay to 30,557 blocks (39.95%). Extending the four later save cases through the exit menus added 177 blocks on the same instrumented build. The final run used the DOS Ports base `9ff614d8e6806e338357d0459c8e60732a03c3f2` on Windows x64 and the unchanged pcrecomp revision `f32e9a498fea50891485f508960c3277ffc1b978`. The ordered inventories and comparison paths matched.

| Module | Gameplay | Gaps | Eligible | Compared |
| --- | ---: | ---: | ---: | ---: |
| FSMAIN | 70 | 254 | 324 | 324 |
| MENU | 1,414 | 889 | 2,303 | 2,303 |
| GAME1 | 5,709 | 5,043 | 10,752 | 10,752 |
| GAME2 | 5,456 | 9,025 | 14,481 | 14,481 |
| GAME3 | 5,426 | 10,688 | 16,114 | 16,114 |
| GAME4 | 6,038 | 10,258 | 16,296 | 16,296 |
| GAME5 | 6,621 | 9,598 | 16,219 | 16,219 |
| Total | 30,734 | 45,755 | 76,489 | 76,489 |

The 117 normal replays reached 40.18% of the inventory. The DOS comparisons covered all 76,489 blocks in 31,668 paths (273,449 visits). There were no exclusions or special entries. The union was 76,489 of 76,489 (100%). The retained evidence in `.work/fs5/coverage-onddrtc8/` includes the inventory, per-launch bitmaps, comparison paths and [coverage report format](../../../docs/build.md#guest-block-coverage). Other hosts and editions remain untested.

### Gameplay gaps

The addresses below use the module numbers and relocated segments in the table above. Each executable links its own copies of common routines. A hit in one module does not count towards another.

| Group | Examples | Survey and limits |
| --- | --- | --- |
| FSMAIN, module 0 | `0415:011D`, `0415:015C`, `0451:017E` | The launcher ran every child and handled return to the menu and exit. The missing MIMIC and EMS version, resource and startup error paths depend on a different DOS environment. A save cannot select those conditions. |
| Menu and hardware, module 1 | `0CC2:0048`, `10E6:03CD`, `11D4:012D` | Setup, sound selection, music track changes, new game, load, back and exit exercise the installed CD edition. The unused media utilities, allocation failures and alternate DSP detection outcomes need other devices, failed reads or different hardware settings. The host supplies the installed assets and a fixed Sound Blaster. |
| Shared VGA, sound and input services, modules 2–6 | `0A00:005D` in GAME1, `1212:16E0`, `1205:18FD` in GAME2 | The replays exercised map scrolling, title and movie fades, dialogue, sprite compositing, PCM, CD and silent battles. Clipping, device failures and interrupt arrival between individual drawing operations depend on exact geometry or timing. A save restores a board, not an interrupted drawing operation. |
| Orders, inventory and AI | `155C:100E`, `1730:139C`, `154F:0F34` in GAME2, `154F:0F74` in GAME3, `1723:13E6` in GAME4, `172E:13E4` in GAME5 | Tested terrain and party views, item use and sale, settings, movement, manual and automatic saves, enemy turns, defeat and level-up. More branches require a particular combination of inventory, prior events, reachable targets and unit classes. The single supplied position lacks later party and shop histories. The prepared boards cannot establish those histories or force a particular AI decision. |
| Story and handoffs | `1D2B:102E` in GAME2, `1D2B:1051` in GAME3, `1D2B:0823` in GAME4, `1D36:0785` in GAME5 | Tested the new game, north gate, opening, all 40 stage loads, battles, the boss transformation and credits. The turn and target checks do not establish every exit, recruitment or dialogue branch. Loading a later stage skips the preceding script. The one-foe positions cannot reproduce every scripted formation, and the game does not save mid-scene. |
| Combat and field effects | `1090:067E`, `2268:08AA`, `3013:0DAA` in GAME2, `352C:0DA6` in GAME3, `2CE9:0DB9` in GAME4, `2D57:0DB2` in GAME5 | Varied seven party members, promoted forms, opponents, HP, experience, initiative, combat mode and charged equipment. The charge cases exercise weapons 30, 54 and 57 where the corresponding classes are available. The remaining callbacks include phase, impact, camera position, hit and reaction combinations. These depend on transient animation state and the linked roster. Forcing a callback or modifying a live counter would bypass normal input. |

The [path fixtures](../tests/path_cases.py) set a VGA destination for horizontal fills, stack returns for interrupt thunks, the launcher environment, menu descriptor pointers and sparse switch registers. A separate fixture places the two combatants at different horizontal coordinates for a signed division. The shared checker compares compiled paths against the DOS bytes. These comparisons do not establish that every presentation or branch is reachable in gameplay.

### Generator review

The MZ loader, relocated pointer helpers, switch discovery and instruction lifter handled the linked programs. The sparse dispatch uses a short or near jump past a specific key scan. No toolchain fix was needed. The handlers, table layout, MIMIC services and CD format remain local to FS5.

# Celtic Tales: Balor of the Evil Eye

## Playing

Run `CelticTales.exe` in a writable directory with the runtime DLLs and the original `XM` directory. The executable uses its own location even if the working directory differs. F11 or Alt+Enter toggles fullscreen.

1. Wait for the title after the KOEI logo, then click once. Choose **Begin a New Game**, click through the introduction and select a champion. Confirm the choice, finish player selection and accept the roster.
2. At the first tribute demand, choose payment, negotiation or combat. For combat, choose a champion and confirm. A battle order may require a reachable target.
3. On the province map, the building in the middle opens the hall. Click the map's lower-right end-turn button to advance. The left-hand **File** menu includes **Save Game**, **Load Game**, **Restart** and **Quit**.
4. Choose one of the six slots and confirm. Use **Load a Saved Game** at the title to resume after exiting. Keep the slot files and index together when moving progress.

## Supported installation

The input is the English 1995 DOS release of Celtic Tales. Pass the directory containing `KOEI.BAT` and `XM` to `--game`. The [generator](../generate.py) checks SHA-256 for the eight programs under XM. CT.EXE has SHA-256 `21b75be30a6ff65d53ed764675bc9e81ff99894ce5598d360254dd55b8cd7032`. The original installation includes alternate audio launchers and installation tools. This port follows the Sound Blaster path.

| Module | Original file | CS:IP at startup | Purpose |
| --- | --- | --- | --- |
| 0 | SBDRV.COM | 0200:0100 | FM, PCM and timer interrupts |
| 1 | BGMDRV.COM | 0390:0100 | Music sequencer and chained INT 66h |
| 2 | GRPDRV.EXE | 0480:0000 | Planar 640 × 480 graphics |
| 3 | CHECKSYS.EXE | 0B0F:0014 | Check the installed services |
| 4 | OPENING.EXE | 11CA:001E | Logo, title and introduction |
| 5 | STARTUP.EXE | 29E0:001C | New game, load, demonstration and quit |
| 6 | CT.EXE | 191E:0012 | Campaign and battles |
| 7 | ENDING.EXE | 0F84:001A | Ending and credits |

The host follows the batch file's error levels. A failed check stops startup. STARTUP returns 2 to run CT. CT returns 2 for an in-game load, 3 to restart at STARTUP and 4 for ENDING. Closing the native process releases the resident drivers. The port does not run the install tools or the batch file's final driver removal commands.

The five children share a load segment at 0B00h. The generator enters their C runtimes directly. It uses the LINK manager's two tables at handler offset 07CAh to resolve 15 opening, 1,037 campaign and 13 ending stubs across 4, 73 and 4 numbered overlays respectively. Analysis segments start at 5000h. Only the resident data go into guest RAM. The emitted code uses fixed destinations for overlay switches, including a shifted byte index at 52BD:0B43. The graphics routines map four EMS windows at a time. A partial final group receives DOS status 8Ah for unused windows.

The guest opens files relative to XM. GDT contains artwork, palettes and tables. PCX contains sampled effects. The host limits writes to the progress index, configuration, ending marker, masters and slot files. `KEEP.DAT` holds the slot index and current filenames. Slot zero passes a new game from STARTUP to CT. Each slot has six files.

| File pattern | Bytes |
| --- | ---: |
| KPWORLDn.DAT | 83,466 |
| KPHEROSn.DAT | 6,004 |
| KPTRIBEn.DAT | 12,320 |
| KPLPORDn.DAT | 62 |
| KPMOVDTn.DAT | 560 |
| KPETCDTn.DAT | 42 |

## Reproduction

Run from the repository root on Windows x64.

```powershell
.\build.cmd celtict --game "D:\DOS\celtict" --test
.\build.cmd celtict --game "D:\DOS\celtict" --verify --coverage
.\build.cmd celtict --game "D:\DOS\celtict" --verify
```

All replays start fresh processes on isolated copies without DOS executables. The tests reset user slot occupancy in the copy, start a campaign, save slot 1 from the File menu and reload it after quitting. They advance the campaign through an envoy's visit, save slot 2, then load it in further processes. The cases also cover overwriting slot 1 and saving and reloading slot 6. Checks include reads and writes, original file lengths, module transitions, FM and PCM activity and frame digests.

For the workshop tests, the slot 1 world record contains 4,408 grain, 278 metal, 334 wood, 2,707 folk and 137 cattle at byte offset 82,014. Tests check the original five little-endian words, change only the requested stock values, then load through the title. They exercise 19 and 20 wood with adequate metal, 39 and 40 metal at 20 wood and 29, 30 and 31 wood for the club. Each case checks the available orders and response.

The ending test is a **special entry**. It sets the four-byte `END` plus NUL marker in the private ENDID.INF and runs ENDING from its first CRT instruction after the three drivers and CHECKSYS. The suite checks the opening of the ending sequence, later scenes, music, marker consumption and successful return. The handoff from a normal campaign victory remains untested.

## Coverage

Save-based verification is **Complete**.

The initial Windows x64 run reached 19,625 of 81,595 blocks (24.05%) in three normal replays. It covered Medb, payment of tribute, saving, a cold reload and quitting. The shared DOS checker compared all 81,595 blocks in 41,476 paths. No exclusions or special entries contributed to that run.

The next batch covered the opening loop, two-player selection, tribute, duels, crafting, council, a change of season and a spring envoy. It reached 30,621 blocks (37.53%) in 32 normal replays. A separate ending replay reached 2,888 blocks including the drivers and CHECKSYS. The DOS comparison and union remained 81,595 of 81,595.

### Windows x64 results

The final suite uses DOS Ports base `9ff614d8e6806e338357d0459c8e60732a03c3f2` with this port, pcrecomp `f32e9a498fea50891485f508960c3277ffc1b978`, CMake 3.31.10 and Zig 0.15.2. The original installation is identified above. The pcrecomp checkout and pin are unchanged.

The 46 normal replays reached **40,494 of 81,595 eligible blocks (49.63%)**. The special ending replay reached 2,888 blocks including setup. There were no exclusions. The shared checker compared every eligible block in 41,476 paths. The union reached **100%**. A repeated generation reproduced all eight C modules, images and the ordered block list byte for byte. Its SHA-256 is `b5236b6a5a39b9dc457a6a9153f61d9c4a2c9cb65aac70df46f960b131c9da40`.

| Module | Gameplay | Special entry | DOS comparisons | Eligible |
| --- | ---: | ---: | ---: | ---: |
| SBDRV | 405 | 392 | 632 | 632 |
| BGMDRV | 209 | 176 | 364 | 364 |
| GRPDRV | 928 | 386 | 1,451 | 1,451 |
| CHECKSYS | 435 | 435 | 1,091 | 1,091 |
| OPENING | 2,508 | 0 | 4,611 | 4,611 |
| STARTUP | 5,108 | 0 | 13,114 | 13,114 |
| CT | 30,901 | 0 | 56,816 | 56,816 |
| ENDING | 0 | 1,499 | 3,516 | 3,516 |
| Total | 40,494 | 2,888 | 81,595 | 81,595 |

The uninstrumented suite repeated the 45 shared normal replays. All 91 common frames matched the coverage build by SHA-256. The coverage-only cases add five checkpoints from the eight-minute demo and three from ENDING. The local baseline is under `.work/celtict/coverage-atih0ejv/`, including the ordered inventory, 47 bitmaps, both comparison reports and `uncovered.md`. New runs use fresh directories.

### Reading the remaining gaps

The [block report](../../../docs/build.md#guest-block-coverage) counts the entire discovered program, including startup and hardware paths. A DOS comparison starts with matching registers, memory and input in a short path. It checks register results, defined flags, control flow, memory and I/O. It cannot establish that every campaign will play to a conclusion. The following groups give representative guest addresses.

| Group | Routes tried and limits of normal play |
| --- | --- |
| Sound and graphics drivers, 0200:010A, 0390:010A, 0480:21C7 | All starts install the SB and BGM interrupt chain. The long opening, pause between decisions, duels, field combat and ending use different tunes, blits and samples. Alternate far-call services, setup for other hardware and TSR removal need a different caller or environment. The native shutdown releases the process. |
| CHECKSYS, 0B00:0039 and 0B0F:001C | Each start supplies the same DOS version, mouse, EMS, fixed drive and drivers. The missing-device messages and runtime error exits occur before a player can load a save. |
| Opening and runtime, 0B00:0190, 11CA:0026, 1559:12B1 | Compare a click on the title with 75 seconds without input, including the fighting sequence. The same installation selects the same graphics and sound services. Saves are not consulted during the opening. |
| STARTUP, 1358:0044, 1C63:00CE, 14EE:0022, 2BAF:004E | The suite uses a solo roster, Morrigan and Medb together, demonstration mode, unoccupied and occupied slots, and a return from CT. Large parts of the linked class library are only initialized in this executable. For example 1C63 calls 1358, which calls 14EE. A game save cannot select an arbitrary object type at a virtual call. Editing campaign resources only changes the later child. |
| CT shared routines, 1DCA:002E, 2DC6:0000, 5F34:0184, 9755:01C8 | The workshop boundaries, building order, grassland axe request, hurling, trade, migration, item amounts, overwriting and reloading exercise object and resource checks. Other outcomes depend on terrain, active inhabitants, lists and inventory agreeing across the map, hero and tribe records. The stock edits are confined to fields validated by the UI. |
| CT council and diplomacy, 68AD:00D8, A234:0086, BF5E:0086 | The first save has little contact with other rulers. The second follows the envoy. Tests accept and decline, inspect tribal ties and assignments, and select targets and messengers for tribute and a caravan. Replies depend on the other ruler, previous relations, travel and simultaneous orders. The same stock changes cannot establish those relationships. |
| CT combat and AI, 87D5:016F, AACC:0164, B349:0116 | Three duel choices, a complete cattle raid and an attack on Gort with zero or 2,000 grain cover different routes. The battle tests try attack and talk without a target, defend and rest. The 480-second demo follows AI combat, captures and seasonal changes into year three. Other attack, spell and retreat branches require specific units, positions, initiative, weather and opponent moves. The available saves resume at the province level. They do not restore a particular battle round. |
| Late campaign and ending, C412:013A, module 7 at 0B00:0046 | Neither the playable saves nor the long demonstration reach the final Balor encounter or a natural handoff to ENDING. The ending marker selects playback only. It does not create an advanced campaign. The separate entry checks the original ending without counting it as gameplay. |

The supplied game directory contains no occupied user slots. The replays construct the two campaign positions using the game's own menus. No late-game save with a validated succession, champion roster, map ownership and turn order was available. Long-term conquest, all possible selectable champions, all battle outcomes and other platforms remain unverified.

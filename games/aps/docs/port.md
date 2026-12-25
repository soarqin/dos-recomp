# Port notes

## Installation

`APS.BAT` invokes `VESA_A` and `T-TIME` before `APS0`. This installation names the publisher files `T_TIME.EXE`, `T_TIME.GSV` and `T_TIME.ISV`. The generator checks all three by SHA-256. The host displays the logo from the palette and 32 sprites. The opening, game and endings are in `APS0.EXE`. The desktop program does not invoke `DOS4GW.EXE`, `INSTALL.EXE` or any VESA utility.

Keep the `HUP` subdirectory, graphics, fonts, input tables, `SETUP.INI`, `GMIDI32.DRV`, `DSND32.DRV`, both sound archives and the game settings beside the executable. This edition spells `PL_1`, `END_A` and `END_B` with underscores. When the hyphenated names are missing, generation adjusts the corresponding strings in the relocated image only.

## Playing

Click to skip the logo and again to skip the opening. Choose `遊戲開始`. Enter accepts the default name. Tab switches input method. Click through the planetary briefing, then confirm the landing site at the bottom of the map. Drag a rectangle to select vehicles. Use the lower-left panel to build, load, save or return to the title screen. From the title choose `載入進度` to resume. F11 and Alt+Enter toggle fullscreen.

The game can write `GAME0.SAV` through `GAME9.SAV`, `GAME.SET` and `LIST.SET` in the executable directory. Back these up before clearing a local build. The original menu's Exit path returns status 1. A replay stop returns 0.

## Translation and host

The LE loader relocates the code object to `00400000` and the data object to `00450000`. Startup uses EIP `00445320` and ESP `004E9740`. The Watcom stack checker is at `00444ABE`. The generator validates the 256 interrupt stubs at `0044741E` and audits aligned and unaligned switch tables before the MOD player. Inline filenames, integer tables and video data are outside the instruction inventory. The timer wrappers at `004419A8` and `004440CC` and the INT 33h mouse callback at `0042BAD9` enter compiled blocks. Unresolved transfers report the guest address and caller.

APS writes `8013h` to VGA port `3D4h`. The host reflects that 1024-byte pitch in the banked mode 101h framebuffer while keeping visible dimensions and mouse coordinates at 640 by 480. The name editor reads the BIOS keyboard ring directly. Key-down events supply scan and character bytes in that ring as well as the DOS32 keyboard queue. The game loads its audio drivers and calls INT 66h. The host consumes the original sample buffers and sends the game's XMIDI sequences to the shared synthesizer. The replay clock advances 400 microseconds per 512 blocks in addition to DOS32 clock reads.

## Reproducing the tests

Replay mode samples timer counter 0 high byte first and starts DPMI conventional memory at segment `0100h`. The recorded actions depend on the clock and the number of allocation attempts during sound driver startup. Desktop play uses the runtime defaults, including low-byte-first reads and segment `0800h`.

From the repository root on Windows x64 run

```powershell
.\build.cmd aps --game "D:\DOS\APS" --test
.\build.cmd aps --game "D:\DOS\APS" --verify --coverage
.\build.cmd aps --game "D:\DOS\APS" --verify
```

The tests use isolated copies under `.work/aps/`, a fixed replay clock and the supplied sound setup. They reset the leaderboard from `LIST.BIN` and set the in-game options in the copy. Keep the `coverage-*/` directory with `blocks.txt`, `play-*.bin`, `probes.tsv`, `summary.csv` and `uncovered.md`. The probes run the actual generated objects against the relocated instructions in Unicorn. Each comparison checks the next address, general registers, defined flags, written memory and recorded interrupts and port I/O. A fixture fault in the reference can be retried. Any discrepancy fails the test.

### Saves and endings

There are no bundled saves. [The smoke test](../tests/smoke.py) starts from the title screen, lands, saves via the menu, exits and loads the colony in a new process. The 460,706-byte slot begins with a 964-byte record repeated at `1D8B6h`. It stores planet, year and month in the last three bytes of each copy. The clock starts at `3CEh`. The game stores money and population plus one at `3DAh` and `3E2h`.

[The campaign](../tests/campaign.py) starts the first failure on day 30 of month 12 of year five. Each prepared victory starts **after the objective is resolved**, with the victory delay at `1DCF4h` set to one and population set to the planet's target. For planets two and four the rival defeat state and its date are set at `219E0h`. The original game advances the clock, scores the colony and starts the next mission. The test lands and saves each new colony using normal input. On the fourth victory it checks both ending movies and the return to the title. These are transition tests. The suite does not play the entire campaign from scratch.

[The extended replays](../tests/colonies.py) use separate copies of those saves. Construction tests place facilities on the second planet, save them and prepare the second 36-byte building record one day before completion. The research runs each start one point below a technology's cost, close the completion panel and save through the menu. They check the new level and zero progress for all 32 subjects. The trade case waits for a ship to dock after the month changes. The combat case saves the fourth planet after the rival lands, advances the calendar in a copy and selects a tank to attack the rival's administrative centre. Long runs check later resource warnings and rival expansion.

## Coverage

Save-based verification is **Complete** for the tested Windows x64 revision.

The final coverage and counter-free suites passed on fresh copies. The retained coverage run is `.work/aps/coverage-ut7i2a85/`. Its 17,349 ordered inventory entries matched the DOS probe report. The two suites produced identical sets of file names and SHA-256 digests, including multiplicities, for the 210 captured BMP files, the save files in the 70 isolated run directories, the settings, the final input scripts and the traces. This includes repeated files inherited from the campaign copy. The test's 140 named campaign and colony frame checks are in [checkpoints.txt](../tests/checkpoints.txt). The counter-free executable also reached the title resources through the desktop startup path using SDL dummy video and audio.

Tested on Windows x64 with DOS Ports base `9ff614d8e6806e338357d0459c8e60732a03c3f2`, pcrecomp `f32e9a498fea50891485f508960c3277ffc1b978` and `APS0.EXE` SHA-256 `8533da8e65879d8c036ea9120d5399490195d4bd19f0291213aaef138df14a1f`. The generator translated 86,370 instructions. There were no exclusions, injected entries or special replays.

| Windows x64 pass | Gameplay blocks | Gameplay | DOS comparisons | Union |
| --- | ---: | ---: | ---: | ---: |
| First landing, save and cold load | 5,790 | 33.37% | 17,349 | 100% |
| Opening, deadline and four mission transitions | 7,397 | 42.64% | 17,349 | 100% |
| Construction, facilities, debt and resource shortages | 11,314 | 65.21% | 17,349 | 100% |
| 85 replays including research, trade, production, reports and combat | 12,963 | 74.72% | 17,349 | 100% |

### Remaining gameplay gaps

The ranges below partition the 4,386 unvisited blocks in `uncovered.md`. All were included in the DOS comparison. These counts measure executed block heads. A comparison from one valid state does not test every outcome of a branch.

| Linear EIP range | Gaps | Representative addresses, attempts and limits |
| --- | ---: | --- |
| 400000–4016D7 | 59 | The title code jumps from 40027B to 400292 in this revision, skipping the call to 400482. New games, cold loads, the full opening and both types of exit leave that prompt, unused startup routines such as 4006F7 and error paths untouched. |
| 4016D8–404DCE | 261 | The input loop gates the keyboard commands at 40172A on a separate program flag. Normal starts, reverse and forward box selection, four map edges, minimap, unit and build clicks exercised scrolling and orders. The remaining combinations at 4025B3 and 403C06 depend on cursor bounds, timing and the exact selected object. A save does not preserve a held mouse gesture. |
| 404DCF–407FFF | 51 | The campaign reaches all four rank screens, the high scores and both failure messages. Remaining branches at 404E55, 406829 and 406BEA require other rank histories, rankings or interrupted menu choices. Scores combine several objectives and prior missions. |
| 408000–40F1DD | 218 | The four maps, landing arrows, graphics, construction and selection tests leave uncommon clipping and object redraws such as 409118 and 40EA88. The exact sprite mask, draw order, bank boundary and partial viewport are not saved. |
| 40F1DE–41417C | 213 | Housing, resources, demolition, construction completion and a tank assault reach building updates. Destruction at 411417 and related paths through 412725 need specific live targets, damage and tile ownership. The prepared victory has already resolved the rival objective. |
| 41417D–41AF45 | 294 | The 31,000-retrace attack, group movement, defence, repair and 32,000-retrace rival survey leave alternate targeting, collision and path decisions around 415289, 4189C4 and 41A71D. They require matching moving units, terrain, weapon timers and AI decisions. |
| 41AF46–421257 | 235 | Saving to different slots, in-game reload, settings, building and unit panels cover the normal paths. Remaining paths at 41B349, 41DD70 and 41E992 require unusual dialog state or specific object types, assignments and connection status. |
| 421258–42707F | 333 | A docked trade ship, active laboratory, military intelligence, education and factory jobs cover the main facility menus. Further branches at 422FF2, 424A78 and 4255FA depend on research prerequisites, timed intelligence outcomes or production limits across multiple facilities. The one-job fixtures do not model those interdependent queues. |
| 427080–42DD20 | 170 | Report tabs, subcategories, page arrows, repair settings, chart periods and mouse drags leave list boundaries at 428596 and 429A1C and alternate pointer paths at 42BFAD. Some lists need more than a page of simultaneously damaged structures or units. |
| 42DD21–4359F4 | 335 | All 32 first research advances, trade, a depleted economy, an active rival and combat ran. Higher upgrades and alternate construction and military decisions near 431420 and 4343F8 require a mature settlement with linked production, units and enemy locations. |
| 4359F5–43DFDF | 530 | Calendar rollover, debt thresholds, timed mission failure and opposing colonies leave alternate event and terrain conditions, including 437D29 and 439DBE. English, phonetic and Cangjie input, edits and cancellation cover player naming. 43D795 belongs to the skipped prompt and 43C67D depends on the live candidate list. |
| 43DFE0–440353 | 230 | The late-game tank order and long rival run exercised enemy scheduling. The different orders at 43ED01 require an eligible set of available hostile units on the AI decision tick. 43F0A0 has additional time, population and defeat conditions. The timed update at 43F38D also needs the live counters at 480554 and 480556 to match. Shifting the mission date alone does not synchronize the units or the event queue. |
| 440354–444ABD | 332 | The supplied setup selects the Sound Blaster drivers. The normal startup diagnostics, opening and endings do not select the alternate MOD playback code at 4404C2 or failure diagnostics at 4441B4. These depend on hardware and driver setup outside the saves. |
| 444ABE–44960F | 1,125 | The Watcom library includes stack failure at 444AE2, formatting and file error handlers, and 253 unused interrupt stubs in the table at 44741E. Normal menu and file operations cannot select arbitrary DOS interrupts. |

Interactive device behaviour, alternate driver configurations, other DOS revisions and non-Windows targets were not tested. Audio tests check mixed samples and MIDI activity. Audible fidelity remains unverified.

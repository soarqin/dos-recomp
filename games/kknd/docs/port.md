# K.K.N.D. port notes

## Original installation

Start `KKND.EXE` directly. The DOS/4G loader wraps a Watcom LE image. The installed executable matches `KKND/KKND.EXE` on the supplied ISO. The installation contains the local LEVELS tree, screen configuration and campaign progress. The CD also supplies mission briefings, movies and audio.

| Input | Size in bytes | SHA-256 |
| --- | ---: | --- |
| `KKND.EXE` | 1,062,033 | `27e4d1196a379bd389a15e1807345da561b9a932ef8c4c0b2242b849bd30cb0b` |
| `CD/kknd.iso` | 486,944,768 | `f41b07ef59dcef4485e0a1e799548cea1db44fbb14965a42aecc7b30bba2e731` |

The generator checks both hashes and compares the two executable copies. The runtime checks the primary volume, size and KKND label at startup. The disc remains in memory during play. Keep about 465 MiB available for it in addition to the game and display buffers.

The game expects a binary installation record at `C:\KKND.CFG`. The reader at 400FC0h needs three bytes followed by the path. The host supplies drive D, local levels and the seven characters of `C:\KKND`. The text file `C:\KKND\KKND.CFG` still comes from the installation. The menu repeatedly opens and closes `D:\KKND\LEVELS\MUTE1.SON` at 422BF9h to detect the disc. This check runs independently of music playback.

## Controls and saves

- Esc skips each movie after it starts. Use the mouse to select New Game and choose the left emblem for Survivors or the right emblem for Evolved. Play Mission lists available missions. Click the faction name above the list to switch sides.
- Left-click a unit and then its destination. Use the right-hand toolbar to build or train. The oil drop shows funds and the O button opens Options. F11 or Alt+Enter toggles fullscreen.
- In Options, select Save Game, select a slot, click Save, type a name and press Enter. Use Load Game from the main menu or Options. Keep `save.lst` with the matching `game0.sav` through `game19.sav`. The campaign list uses `KKND.SVE` separately. The asset pack includes progress from the installation and starts without battle slots.
- To select the original optional unit definitions, run `KkndPort.exe -stats UNITS.CFG`. Normal launches keep the built-in values. Pass `--licenses` to show dependency notices.

## Translation and devices

The LE base is 00400000h, entry 00428CC4h and initial stack 004D6210h. Discovery combines LE code pointers, callback relocations, aligned Watcom frame starts and two interrupt stub tables. The formatter at 48EB1Dh passes its inline decimal table by CALL. The list walk at 422DA2h uses the zero result of IMUL, whose ZF is architecturally undefined. The local lifter follows the x86 reference here. The graphics loops use pcrecomp's byte and word ADC helpers.

The guest programs the PIT, installs IRQ handlers and draws banked VESA mode 101h. The host acknowledges keyboard LED commands without changing desktop lock keys. The supplied installation lacks the root sound setup file. A read-only `C:\THEVOICE.CFG` advertises stereo digital output. The host replaces HMI SOS driver entry points at the Watcom register interface. It mixes eight PCM voices, handles sample position and gain, and calls back into the compiled decoder at 4453E6h to refill streaming buffers. The original .386 driver binaries are unnecessary.

## Reproduction

Run from the repository root with the original installation in place.

```powershell
.\build.cmd kknd --game "D:\DOS\KKND" --test
.\build.cmd kknd --game "D:\DOS\KKND" --verify --coverage
.\build.cmd kknd --game "D:\DOS\KKND" --verify
```

Tests use isolated copies under `.work/kknd/`. The smoke test checks the Chinese title, CD footage, menu, first briefing, battle frame and a vehicle order after reloading. Verification also checks missing and malformed media. Three independent replay directories share the campaign workload. Allow space for four copies of the disc plus snapshots per verification run.

## Coverage

### pcrecomp review

The [shared carry fix](../../../docs/build.md#dos32-reuse-review) covers byte and word ADC without a local C adapter. Only the address-specific IMUL condition remains in KkndStep. The 80 gameplay and six special bitmaps, 35,154 ordered block keys and DOS probes matched the previous pin on Windows x64. The regular build also passed.

### Original survey

Save-based verification is **Complete** on Windows x64.

The first Windows x64 coverage run reached 8,183 of 35,154 blocks (23.28%) in two normal launches. The x86 comparison matched 35,154 blocks. The first Survivors mission saved 30,048 bytes. A cold load reproduced the battle frame, then the selected vehicle moved northwest.

The second run added all 15 Survivors and 15 Evolved missions. Each mission starts from the Play Mission menu with a prepared progress file. The replay skips the briefing with Esc, saves from Options, quits the process and restores the slot in a fresh process through Load Game. The 62 launches reached 12,705 blocks (36.14%).

The extended suite ran on Windows x64 from DOS Ports 2c8158a with the KKND changes and pcrecomp `f682cc3e0baff31f9bbf730afae43e762eef4c7c`. The generator lifted 167,533 instructions. Counts refer to the generated block inventory. The standalone DOS loader, the external HMI drivers and their host replacements are outside that inventory.

| Measurement | Blocks |
| --- | ---: |
| Eligible | 35,154 |
| Excluded | 0 |
| Gameplay, 80 launches | 14,474 (41.17%) |
| Six special replays | 9,403 |
| Special only relative to gameplay | 263 |
| DOS comparisons | 35,154 |
| All tests, unique blocks | 35,154 (100%) |

The probe links the generated objects into an isolated library. Each test compares the next EIP, integer registers, defined flags, writes and I/O events with a matching Unicorn x86 state. The cases include valid interrupt frames, stack switches, far vectors, switch indices and numeric operands. These comparisons exercise individual blocks and do not establish that every game state is reachable.

The final coverage run and a fresh regular build both passed. Their ordered block lists matched. SHA-256 comparisons matched all 557 retained files, including repeated copies of 260 frames, 53 battle saves, 34 progress files, 34 slot lists and 176 replay or trace files. The local baseline under `.work/kknd/coverage-vhzdb3_n/` includes the inventory, bitmaps, `probes.tsv`, `summary.csv`, `uncovered.md` and `checkpoints.json`. Rebuilding creates a new coverage directory.

The regular package also passed a main-menu exit from another working directory and a separate `-stats UNITS.CFG` replay. A real-time launch with SDL's dummy video and audio drivers reached the first CD movie. Physical display, speaker output, other platforms, network play and uninterrupted campaign runs from the first mission to the credits remain untested.

### Save preparation

The progress loader at 401E80h reads two 48-byte records. Each holds a three-digit count followed by 15 check values derived from the executable's tables. [campaign.py](../tests/campaign.py) sets the count from 0 to 14 and regenerates both records. The game selects the last available mission. Slot metadata uses levels 2–16 for Survivors and 17–31 for Evolved. Each replay saves through the game's own dialog and checks the slot title and level.

The extended [scenarios](../tests/scenarios.py) also play the entire intro, start a new Evolved campaign, visit multiplayer setup, change settings, restart, return to the menu, quit and load a slot from within a battle. The production cases place a building, attempt a blocked site and issue orders for troops and vehicles. Survivors 15 tests a 50-credit infantry order with 0, 49, 50 and 51 credits. Only the local balance changes at save offset 8. The final balances are 0, 0, 0 and 1. A separate 30-credit start tests a building that cannot finish. Survivors 12 runs through combat to retrace 8,000.

The six special cases rebuild the list of entity IDs and the corresponding length-prefixed records in a copy of an early battle save. The original code decides the result after a normal menu load. They remove one side's roster and retain neutral records. They do not represent full campaign playthroughs.

- Survivors 6 and Evolved 8 advance to the next mission. Survivors 2 stays on its original map with the opponent roster absent.
- Evolved 15 starts without the player's forces, shows the defeat notice and restarts.
- Both endings begin in the last mission just after the briefing, with the opposing forces removed. The game plays the corresponding CD movie and reaches the credits. The suite compares both movie frames and both credits frames.

### Remaining gameplay gaps

The gameplay column leaves 20,680 addresses outside normal replays. The following groups use representative linear addresses from `uncovered.md`. The special outcomes and reference comparisons remain separate from this column.

| Group | Attempts and limits |
| --- | --- |
| Network sessions, 402780h, 403BD0h, 424BB0h, 425815h, 43A420h, 43CBB0h, 44EFA0h | The multiplayer menu and adapter probes run. A local slot cannot supply IPX peers, a modem, serial events, remote disconnects or synchronized multiplayer orders. The host reports these devices absent. |
| Unit behavior and objectives, 4085B6h, 421150h, 42EE70h, 430700h, 447B80h | Both factions, all maps, vehicle movement, combat, placement, queues, depleted funds, restart and prepared outcomes cover different unit mixes. The remaining task callbacks depend on particular target types, AI orders, sabotage, losses and objective histories. The early slots cannot reproduce all combinations of live controller and unit state. Removing rosters is restricted to the six special tests. |
| Save and resource errors, 412690h, 412E31h, 419878h, 41CD10h | Fresh saves, cold and in-game loads and campaign progress exercise valid records. Short or inconsistent records and critical DOS disk errors require damaged data or I/O faults. The host rejects a missing or invalid ISO before guest startup. |
| Display and codec alternatives, 4550E0h, 457930h, 45A530h, 4699A8h, 474B22h, 4758DEh, 4833F7h | The supplied 640 × 480 resources use banked mode 101h. The intro, both sides' briefings and ending movies exercise the linked decoders. Other driver and pixel-format paths depend on different hardware, VBE/AF, modes or encoded input. A slot cannot switch the installed driver or the encoding of these files. |
| Interrupts and runtime libraries, 4057D9h, 444A94h, 45D7C8h, 482F40h, 48990Bh | The timer, keyboard, mouse, sound and clean exit run through the host. Real-mode callbacks, alternate devices, unused INT table entries, external command execution and keyboard LED retries require other DOS services or hardware. |
| Diagnostics and exception handling, 470E20h, 476B42h, 47B0C1h, 4848B9h, 485B69h, 48CF46h, 48DB01h | The normal and optional unit settings complete without a diagnostic session. Heap analysis, stack tracing, debug dialogs, exceptions and numeric formatting fallbacks require specialized program inputs or faults. Normal mission saves do not request those services. |

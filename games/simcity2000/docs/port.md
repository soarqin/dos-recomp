# Chinese DOS edition

## Input and layout

`SC2000.EXE` starts the game directly. The supported executable has SHA-256 `95db565410e06e485adfdc5a559cf3326d7f3075402bcecbbe367229e13a344b`. The DOS/4GW Professional loader precedes a BW module and a nested MZ with an LE header at file offset 0x270CC. The generator relocates the image to 0x400000 with entry 0x461CA8 and stack top 0x4D9B70.

The first object contains Watcom application code and MetaWINDOW graphics routines. Some fixups point to other tables in the same section. The input and graphics dispatch tables use six-byte records. The call at 0x46C3A9 supplies a pointer to inline decimal constants. The table at 0x4780F4 points to eight graphics patterns. The generator translates 190,555 instructions into the C dispatcher. Unexpected destinations report both the missing address and its caller.

Keep the original `SC2000.DAT`, `CHINESE.15`, `SC2000.CFG`, CIM files, cities and `SCENARIO` directory beside the executable. Tests use the supplied VESA and Sound Blaster configuration, five unmodified sample cities and five scenarios as inputs. Preserve these files in the installation used with `--game`. The program uses its own directory for saves. Only SC2 city files are writable by the guest.

## Host services

- The real-mode DOS list of lists at ES:BX exposes a free memory control block covering the conventional arena for the startup check. DPMI still performs the allocations.
- The Watcom find-first wrapper at 0x4637DE passes its buffer in EBX. Select it before searching. Reusing the previous search's stack buffer can corrupt the return from Save As. The scenario selector can enter the SCENARIO directory and return to the game root.
- MetaWINDOW installs the INT 33h callback at 0x46C7EE. The host restores the caller's interrupt enable flag after its far return. Otherwise a cursor update can block later button events.
- The game selects and reads XMIDI and VOC resources. The host handles the Miles driver calls for the 16 KiB sequence buffer and the 40,000-byte sample buffer. It uses the shared FM synthesizer and unsigned 8-bit PCM. The DOS sound DLLs are unnecessary. The tests check audio activity, without claiming sample-for-sample hardware equivalence. The adapter plays one PCM block per effect and does not implement arbitrary VOC loops.

## Controls

Press Escape to advance the introduction. Select the first menu item to load a city, the second to found one, the third to edit terrain or the fourth to play a scenario. Hold a toolbar button to choose a subtool. Use the keyboard to enter names. Save As is the second save command on the leftmost menu. Dismiss the save notification and return to the map before exiting so the game can finalize the FORM length. F11 and Alt+Enter toggle fullscreen.

## Coverage

Save-based verification is **Complete** on Windows x64 (`x86_64-windows-gnu`) using pcrecomp `f682cc3e0baff31f9bbf730afae43e762eef4c7c`. Other platforms are untested. Run from the project root with the original installation.

```powershell
.\build.cmd simcity2000 --game "D:\DOS\SIMCITY2" --test
.\build.cmd simcity2000 --game "D:\DOS\SIMCITY2" --verify --coverage
.\build.cmd simcity2000 --game "D:\DOS\SIMCITY2" --verify
```

### Replay design

The smoke test loads HAPPYLND, uses Save As to create ZCITY, checks the IFF container length, exits through the menu and starts a second process. The cold load must reproduce HAPPYLND's name and $19,218 balance. A road changes the balance to $19,208. The smoke test checks both versions of the title bar, the road tool, audio counters and the exit prompt.

The extended suite checks all bundled cities and scenarios, a new 2050 city, map generation, all eight disaster menu choices, zoning, transit, the underground view, a tunnel rejection, budget details, issuing a bond, city statistics and accelerated play. It checks stable regions of the actual 640 × 480 frames.

The prepared cities enter through the normal file picker. The $9, $10 and $11 HAPPYLND variants exercise both sides of the $10 road cost, including an exact purchase leaving zero. The 2090 NEWCITY fixture replaces altitude, terrain, buildings and tile flags with level, clear ground. It preserves the other chunks and updates the FORM length. The placement tests check spending on schools, police, airport zoning, high-density industry and a stadium. A marina away from water produces a refusal.

Only the two shortened Dullsville scenarios count as special entries. They start at the ordinary scenario menu with a one-month deadline. The loss retains the original goals. The victory lowers the population goal to one and removes the land-value requirement. Both check the result dialog. No full-length scenario victory is claimed.

The reference test runs the generated object code and the relocated x86 block with matching inputs. It checks the next address, integer registers, defined flags, memory writes and an interrupt and port event digest. Reference faults use alternate inputs, including valid selectors, stack frames and raster widths. These are individual state comparisons. They do not cover all possible inputs or establish that every indirect target has been discovered.

### Host results

| Cumulative batch | Replays | Gameplay hits | Gameplay |
| --- | ---: | ---: | ---: |
| Save, cold load and Charleston | 3 | 11,534 | 25.32% |
| Cities, scenarios, disasters, tools and charts | 34 | 16,169 | 35.50% |
| Prepared balances, budgets, transit and scenario results | 60 | 18,349 | 40.28% |
| Bridges, flat city and map layers | 72 | 18,982 | 41.67% |
| Terrain, neighbors, ordinance, bond repayment and large map | 80 | 19,323 | 42.42% |

The last run contains 78 ordinary launches and two special launches. The special launches hit 7,349 blocks, of which 51 were additional. The x86 comparisons covered 45,549 of 45,549 eligible blocks. The union is 45,549 (100%) with zero exclusions. The inventory SHA-256 was `9444c2df3f02e1ae1db2f98b2b5e7abf47fb3806e00c29d4feb81b24f0d029da` throughout. The builder keeps the ordered inventory, individual bitmaps, `probes.tsv`, `uncovered.md` and `summary.csv` under the printed `.work/simcity2000/coverage-*/` directory.

A second full run without counters used fresh directories. All 86 retained BMP files and the ZCITY save matched byte for byte. The 79 retained traces matched on input ticks, video modes, audio counts and exit results after ignoring the sampled program counter. The cold load reuses the first process's directory and replaces its trace. The ZCITY SHA-256 was `d4af98b4949360f7b534109c0a882468a4b164c23f10968b052eeda7da4c98d6`.

### Remaining gameplay gaps

The following groups account for the 26,226 blocks outside the ordinary replay union. Addresses are linear, hexadecimal and representative. A region can contain several libraries and game subsystems. Counts include the 51 blocks found only in the special replays before x86 comparison.

| Address range | Gaps | Conditions and survey limits |
| --- | ---: | --- |
| 400000–40BFFF | 1,554 | Startup options and exceptional keyboard paths (400044, 4005A6), resource errors (40264B) and tile-dependent queries (406183). The normal launch has no alternate command line. The five cities, inspection tool, signs, keyboard naming and editor cannot supply every tile state or failed allocation. |
| 40C000–41FFFF | 1,941 | Growth and overlay combinations (413DCC), tunnel exits (417AE1), bridges (41BB93). The survey switched map layers, ran fast simulation, checked an unstable tunnel exit and built both available bridges. The coastal, obstructed-bank and existing-bridge branches require specific paired slopes and transport alignments. The flat fixture removes those conditions. |
| 420000–42FFFF | 2,144 | Military base proposal at 42895C, further neighborhood and terrain tests around 42BF9A and 42D74E, and failure exits at 42F91E. Raising, lowering, leveling and removing zoning were tried on the same tile. No supplied city is at a reproducible military offer. The normal disaster and accelerated runs did not establish one. File and memory failures require a damaged or constrained environment. |
| 430000–43FFFF | 1,586 | File conversions and overwrites, label and building-specific naming branches (43B21F), plus window clipping. Tests used a fresh save, multiple menu loads and a sign. Overwriting a user file is unnecessary to test a fresh save. No supplied save contains every combination of existing labels and special building types. The loader also offers conversion for a different game format. |
| 440000–44FFFF | 1,497 | Miles device hooks (44175F), secondary financial, award and arcology dialogs (44E43F). The suite opens every budget detail, borrows and repays, selects a plant and places large civic buildings. Changing the year alone does not supply the population, awards and development history needed for every offer. |
| 450000–460FFF | 2,303 | DOS driver initialization (450C64, 45169D), exceptional redraw allocation (4535B9), old SimCity importer (458EAB), alternate neighbor presentations and credits (45F36C). The port replaces the external DOS drivers. The neighborhood view and the large map were exercised. The installation includes SC2 and SCN files only, with no earlier SimCity save to convert. |
| 461000–46C4FF | 2,788 | Watcom library, exception, interrupt and numeric conversion paths (46679A, 467214, 46BA70). The int386 table contains all 256 interrupts. Ordinary VESA, file, input and clock calls use a subset. Corrupt selectors and arithmetic faults would need artificial processor states. |
| 46C500–46FFFF | 866 | Alternative input and display device handlers (46C8AB, 46E40B). Mouse presses, drags and keyboard input use the installed driver callbacks. A save cannot select a different physical controller. |
| 470000–47AFFF | 2,474 | MetaWINDOW device setup, fonts and accelerator paths (472B60, 474F7E, 476590). The VESA configuration, original fonts and software cursor select one set of device procedures across all cities. |
| 47B000–48FFFF | 6,076 | Alternate raster tables and pixel operations (47B464, 48B5C0). The map, terrain view, statistics, animation, text, zoom and rotation use the 8-bit banked mode. Other pixel formats and hardware paths need another display configuration. |
| 490000–499637 | 2,997 | Low-level fills, masks and blits (4905B0, 492C20). Enlarging the map exercised additional raster paths. Many table variants depend on device capabilities, pixel alignment and clipping combinations. These cannot be selected independently by a saved city. |

For manual checks outside the percentages, open Credits in the File menu of HAPPYLND. For the sign editor, select the sign tool, click (245, 212), enter a short name and press Enter. Select the same tile again, clear its text and press Enter. Clicking the floating label and clicking its map tile can select different cells.

The survey leaves import from the earlier SimCity game, naturally completed long campaigns, every possible award, physical audio output and other desktop targets unverified. All revision-specific callbacks and the sound and display integrations remain in this port. The generator uses the pinned loader and discovery APIs directly. No toolchain change was required.

# Anvil of Dawn

## Original installation

The normal executable is `ANVIL.EXE`. The low-memory variants and Gravis patch loader are separate. The installation supplies local resources in DATA, the Chinese font, HMISET.CFG and the ANVIL_STD disc in CD/AOD.iso.

The game identifies itself as v1.0.E95. The input hashes are in [generate.py](../generate.py). The generator checks both SHA-256 hashes and compares the installed executable with `ANVIL/ANVIL.EXE` in the ISO. The supported configuration has `Local = .` and `CD = D`, Sound Blaster 16 and Roland Sound Canvas. Keep the full ISO, the six local RES files (000, 001, 003, 005, 006 and 008), `CHINESE.15` and the HMI files staged by the generator. To keep existing preferences, copy `DATA/OPTIONS.DAT` separately.

## Controls

With no saves, skip the logos and introduction with Esc to reach the five heroes. Click a portrait, then accept it or open the details to allocate points. With an existing save the title offers Load in the upper left and New Game in the upper right. Arrow keys move and turn. P operates a switch, G picks up an item, C opens the character sheet and A opens the automap. T throws the item on the cursor, D drops it and L and R use the equipped hands. F1 toggles help, F2 opens save and restore, F3 opens options. Use Esc to return to the title and the lower right button to quit.

## Runtime

The DOS/4G binding contains a second MZ and an LE image. The entry is 0043AC30, the load base is 00400000 and the stack starts at 00481E50. Discovery checks the inline jump tables through 0042E5B4. The numeric formatter passes a table address by calling 00442D2E, which pops it into EDI. The dispatcher stops on unknown targets.

The host mounts the ISO primary volume in memory and opens independent streams under `D:\ANVIL\DATA`. The guest's Watcom runtime rejects file numbers starting at 20. The port gives both drives handles 5 through 19. Writes are limited to options, numbered saves, numbered automap exports and the working level, text and variable files under WORK. Keep the directory writable for SAVES, WORK/GSR and AUTOMAPS. The original installer and DOS setup programs are unnecessary at runtime.

The host handles calls into the linked SOS library at 0042E5B4–0043AAE3 and leaves the external .386 drivers unloaded. The game timer calls the original 100 Hz handler. Six 11,111 Hz mono voices notify the guest on completion. The HMP reader streams the installed resources through the shared MIDI synthesizer. A fade request stops the music immediately. The tests check audio activity. Exact timing and timbre have not been compared against physical DOS hardware.

## Coverage

Save-based verification is **Complete** on Windows x64. The installation had an empty SAVES directory. The suite plays the compiled game on isolated copies to create the base saves and prepares variants for later scenes. No test writes to the source installation.

The verification host is Windows x64. The DOS Ports base is `5598650bac1ec746cbdd605403b0fe4b08267ba8` with the local `anvilcn` changes. The pcrecomp checkout is `f682cc3e0baff31f9bbf730afae43e762eef4c7c`.

Run both commands from the repository root.

```powershell
.\build.cmd anvilcn --game "D:\DOS\ANVILCN" --verify --coverage
.\build.cmd anvilcn --game "D:\DOS\ANVILCN" --verify
```

The first run stores its inventory, replay bitmaps, `probes.tsv`, `summary.csv` and `uncovered.md` under `.work/anvilcn/coverage-*/`. The probe links the same generated pages. Each comparison uses a matching initial state in Unicorn and checks the next address, integer registers, defined status flags, memory and I/O. Fixtures supply valid interrupt frames, selectors, switch indices and divisors. These comparisons do not cover the native SOS interface or establish campaign completion.

### Windows x64 results

The coverage run recorded **12,400 of 18,782 gameplay blocks (66.02%)**. The suite used 352 normal replays including 332 campaign menu loads. The separate missing and truncated ISO checks failed cleanly before DOS startup. There were zero special entries and zero exclusions. All 18,782 block comparisons matched the x86 reference, bringing the union to **18,782 of 18,782 (100%)**.

The retained report is `.work/anvilcn/coverage-k1wv2zr3/`. It includes the ordered `blocks.txt`, 352 `play-*.bin` hit maps, `probes.tsv`, `summary.csv` and `uncovered.md`. The ordered inventory SHA-256 is `790a85b62bb656588678671992a20fbe0c79eb6921e4b351460cf81301cabe76`.

The instrumented run in `.work/anvilcn/smoke-t8b40k0k/` and the regular run in `.work/anvilcn/smoke-gic8f39s/` started with fresh copies. The ordered inventory was identical. Comparing relative paths and SHA-256 digests gave zero differences across 3,464 retained files.

| File type | Matching files |
| --- | ---: |
| Captured frames | 1,589 |
| Prepared and game-written save files | 341 |
| Working level, text and variable files | 515 |
| Automap exports | 3 |
| Options | 17 |
| Driver settings | 333 |
| Input scripts | 333 |
| Execution traces | 333 |

The first 20 replays share a directory and the remaining 332 use one directory per case. The counts reflect files retained after the last run in each directory. The six opening slots and later mission saves were created through the menus. Both builds opened the disc 18 times in the opening smoke test and reported nonzero PCM and MIDI activity. A separate copy in `.work/anvilcn/release-hk05fbsy/` used the original installation's options and matched six introduction frames and the trace of the earlier desktop build.

### Save construction and route checks

[smoke.py](../tests/smoke.py) and [verify.py](../tests/verify.py) start with empty slots, play the introduction both ways, choose the five heroes, descend from the palace and exercise six save slots. [campaign.py](../tests/campaign.py) uses slots 3 and 4 as templates for independent starts. Each campaign case stages the executable in its own directory, starts a new process, selects Load at the title and loads the first slot. The cases share read-only resources from the isolated game copy. All writable files, including option and driver settings, are private to the case.

The version 1 save contains 125 signed 16-bit variables at `0x41A4`, 59 journal records of 41 bytes and a 524-byte player record at `0x4C13`. The loader at `00429B96` reads 23-byte objects for the cursor and equipment before the existing pack lists and level records. Prepared saves preserve this order, the object references, weight and the original level data. There is no checksum. The loader rebuilds the scene. No test enters a guest routine directly, changes a running process or replaces a game script.

- **Palace departure.** Face north from (24,37) on level 0 and learn two spells from the wizard. Load his new save facing east at (12,9) on level 1 and receive weapon 8 from the armorer. Carry that save to (8,17) facing south for the elder. Check the learned spell bytes, the added object record and the opened passage flag. Load the elder's new save unchanged, turn right, advance to Gryphon Keep and check `WORK/LEV.003`.
- **Dungeons.** The survey inspected all 32 level records. Level 7 has no placed encounters. [scenes.py](../tests/scenes.py) retains nearby positions on all 28 maps with type 4 spawns, 38 type 5 placements and 44 floor or wall interactions. Some placements are conditional. A tested position does not imply that every conversation opened. The tests also revisit four longer fights and three extended conversations.
- **Experience.** Walk east from (50,19) on level 2. Weapon and magic XP of 2,499 and 499 skip the award panel at `0041F468`. The pairs (2500, 499), (2499, 500) and (2501, 501) enter it at `0041F45F`. Replays then spend points and capture the resulting screens.
- **Combat and items.** Face the level 3 guard with each of the 24 spell indices and eight weapons. Compare zero, one and 66 spell points for the ice spell at `0041FD52`, `0041FDBC` and `0041FDC9`. Exercise spell books with 16 and 24 entries, defeat, 48 item uses, equipping, pack transfers and held-button inspection. Compare blocked, empty-handed and successful throws, including the special treatment of object 21.
- **Overland travel.** The suite includes 25 starting routes, four longer walks, the two-way links 6–8 and 11–13, the causeway at node 4 facing east versus an invalid location, and four approaches to the waterwheel with object 230. Try each socket at nodes 36, 38, 40 and 42. Then compare the south exit at node 36 with three and four sockets filled. Only the fourth opens the route at `0041E3CF`. Other loads vary the crossing animation using variables 11, 22 and 98.
- **Endings.** These saves begin **at overland node 86 facing east**, before the portal decision. Advance with flag `0x100`, box 187 on the cursor and amulet 219 worn to reach `0041DF70`. Removing the flag or the amulet gives the other victory sequence at `0041DF94`. Removing the box returns at `0041DFAB`. Click with the wrong item for `0041E024`, or drop the box to reach `0041DFF8`. The unskipped failure case plays both animations and returns to the title. The unskipped victory runs to tick 20,000, through the Chinese and English credits to the Hall of Heroes screen at `0042297C`.

### Regressions found during the survey

- Map 5 at (27,25) and (10,31) uses a narrow horizontal span. The jump at `00403232` indexes 320 addresses at `00453915`. The generator validates every suffix against `00402DB0 - 15 * width`. Both replays require `00401C76` in their hit maps.
- Effect `0x75` has equal start and end offsets in `RES.009` entry 401. Queuing its completion at the next poll allows the original callback at `0042D0D0` to run without reading a sample. The tests use item 211 at (1,17) facing south on level 5 with and without item 210 in the other hand.
- Disk output from the automap used to stop at the DOS file error prompt. The port now accepts creation of `AUTOMAPS` and writes only `AUTOdd.TXT` there. The tests check repeated exports on two floors and exporting the other floor from the cellar. They compare the file names, all file bytes and the return to play. Printer mode reports the absent device and creates no map.

### Replay history

Every measured batch matched all eligible blocks in the DOS comparison, with zero special entries and zero exclusions. Each report is under `.work/anvilcn/`. The inventory changed during discovery, so each row uses its own denominator.

| Replays | Gameplay blocks | Coverage | Additions | Report folder |
| ---: | ---: | ---: | --- | --- |
| 2 | 4,037 / 18,489 | 21.83% | Central hero, save and cold restore | `coverage-0m3aa3r_` |
| 8 | 5,923 / 18,736 | 31.61% | Detached resource access, decimal formatting, chest, doors, map and stairs | `coverage-ed78av81` |
| 14 | 6,195 / 18,736 | 33.06% | Two-map restore, smith, cells, return upstairs and DOS exit | `coverage-cg8j9xrj` |
| 16 | 6,386 / 18,736 | 34.08% | Unskipped introduction, character name and ten attribute points | `coverage-n7q6dt9j` |
| 20 | 6,547 / 18,736 | 34.94% | All five heroes, journal, subtitles and a scrolled slot | `coverage-9lffcp0q` |
| 154 | 9,848 / 18,736 | 52.56% | Dungeon encounters, NPCs, wizard lesson, sockets, spells and ending decisions | `coverage-5ughc_ot` |
| 202 | 10,492 / 18,782 | 55.86% | 46 new span leaders with the same 66,809 instructions, floor features and XP thresholds | `coverage-wzljav3y` |
| 279 | 11,604 / 18,782 | 61.78% | Linked mission saves, packs, equipment, consumables, map notes and a silent sample | `coverage-je7eulat` |
| 298 | 11,787 / 18,782 | 62.76% | Held inspection, low spell points, book text, longer combat, conversations and walks | `coverage-544hzwp5` |
| 316 | 11,934 / 18,782 | 63.54% | Crossings, waterwheel, causeway, wrong items, muted, single-device and FM configurations | `coverage-h0bfbc4u` |
| 336 | 12,231 / 18,782 | 65.12% | Map scrolling, floor selection, keyboard shortcuts, blocked and successful throws | `coverage-nl7w_b61` |
| 352 | 12,400 / 18,782 | 66.02% | Disk and printer map output, conditional crossings, three versus four sockets, world view and unskipped failure | `coverage-k1wv2zr3` |

### Remaining gameplay gaps

The ranges below partition all 6,382 unvisited blocks in the retained `uncovered.md`. Each example is a linear EIP in the relocated image. The ranges are inclusive and group nearby callers. The tests compare all of these blocks individually. Some may still occur in a longer campaign. This survey found no further reproducible menu route for the conditions below.

The survey included 169 feature trials from adjacent unoccupied tiles, 100 overland starts and variations of hand use, equipment, spells and dialogue. [The retained fixtures](../tests/scenes.py) and [campaign inputs](../tests/campaign.py) keep cases that add coverage or protect a regression. Only the retained replays contribute to the totals.

| Range | Gaps | Example EIPs | Conditions, attempts and limits |
| --- | ---: | --- | --- |
| `400000–402FFF` | 189 | `40016E`, `400CAC`, `401AFF` | Startup checks and drawing routines. The normal CD launch and level 5 span regressions exercise valid allocations and visible widths. The remaining cases include less than 3 MB free, failed allocations, detached entries and widths beyond the game viewport. |
| `403000–404FFF` | 59 | `403009`, `403F73`, `40402F` | Level loading and scene setup. The 32 installed records and both stair directions were surveyed. The alternate loader requests `AOD99.LVL`, which is absent from this installation. Other cases require nonstandard tile or view data. |
| `405000–407FFF` | 233 | `405255`, `40595E`, `4077EE` | Collision and input dispatch. Tried doors, sidesteps, view changes, motion with an object, held buttons and all function keys. Remaining branches test simultaneous movement restrictions, transient focus and detached handlers without a binding in the regular controls. |
| `408000–409FFF` | 143 | `408D96`, `409C2A` | Damage, XP and moving projectiles. The four XP pairs, longer fights and blocked and clear throws leave negative XP, a missing projectile and collision ordering within a single update. A saved turn has no pending input queue to reproduce those races. |
| `40A000–40CFFF` | 228 | `40A6F6`, `40A7F2`, `40B9DC` | Actor attacks and movement. The 28 spawn maps, sustained attacks, casting and low-HP cases leave particular enemy attack rolls and simultaneous collisions. The save stores placements, with the game choosing the next attack and its timing. |
| `40D000–40FFFF` | 276 | `40D771`, `40D83D`, `40D916`, `40DAF7` | Entity creation and animation. The feature and enemy starts exercise the shipped definitions. Slot exhaustion, too many types or teleporters, unsupported frame counts and overlap of transient spawns have no reproducible placement in those levels. |
| `410000–411FFF` | 206 | `41069C`, `410E36`, `4118E5`, `411C86` | Transitions, locks and spell lookup. Tried the two cinematic links both ways, exits, NPC approaches and every spell index. Other branches depend on a scripted actor with resource `800300C0`, an invalid animation, a key with no associated door or an invalid spell number. The surveyed placements did not provide the scripted actor in that state. |
| `412000–414FFF` | 426 | `41292A`, `412940`, `41456D` | Player and inventory controls. Tried all heroes, point allocation, inspection, equipment swaps and pack actions. Negative maxima and invalid cursor locations violate the save format. Remaining drag outcomes require specific ownership, load and modal state together. The same inputs with other ordinary items repeated the tested paths. |
| `415000–418FFF` | 354 | `415280`, `416306`, `416ACE`, `41762F` | Heap, input queues, devices and resource layout. Both startup sequences, mouse and keyboard runs and sound variants leave allocator dumps, a broken queue, missing mouse driver and malformed data. None is a state a menu save can request. |
| `419000–41CFFF` | 283 | `41A238`, `41A2B6`, `41B491`, `41C5B1` | Map and text controls. Panning to the edges, switching floors, editing notes, repeated exports and the no-printer response cover normal output. Remaining branches include overlong map text, failed writes, a ready parallel printer, layout-specific clipping and key encodings outside the replayed controls. |
| `41D000–41DFFF` | 33 | `41D006`, `41D342`, `41D442` | Overland map gestures and messages. The world map, help toggles, movement and complete ending animations leave pointer offsets and transitions between regions during a drag. No stable saved state resumes a drag in progress. |
| `41E000–41EFFF` | 53 | `41E14D`, `41EB53`, `41ED8D` | World routing. Tried exits and turns, four sockets, item checks, the three-to-four socket transition, quest variables, both view settings and extended walks. Some alternate link values require a preceding chain of world changes. An isolated step could not reproduce that chain. The detached key handler at `41ED74` has no known menu binding. |
| `41F000–420FFF` | 128 | `41F07D`, `41F7C7`, `4204C6` | Spell gestures, target states and skill panels. Varied cost, target, learned spells and XP. Invalid hand coordinates and precise combinations of object charge, quest counters and effects in flight could not be reproduced with those starts. |
| `421000–422FFF` | 165 | `421140`, `421623`, `421C01` | Spell lists, journal and scripted screens. Tried one spell at a time, four and six pages, learned spells from the wizard, the journal and both credit sequences. Further entries need a particular sparse order of learned spells or linked journal events. The menu cannot select empty entries directly. |
| `423000–424FFF` | 219 | `42373F`, `4239AF`, `42497D` | Weapons, loot and item actions. The weapon, pack, throw, cooldown and item trials leave missing-object diagnostics and specific target, charge and damage combinations. Additional ordinary item substitutions at the surveyed contacts repeated the same checks. |
| `425000–426FFF` | 250 | `42548F`, `426421`, `426B9E` | Quest scripts and dialogue. Tested encounter placements, additional replies, the mission chain, paired items and world interactions. Other branches depend on an earlier keyword, inventory transfer and actor state together. No later campaign save supplied that history. An invalid encounter keyword would require altered data. |
| `427000–428FFF` | 199 | `4276AE`, `428580`, `428A73`, `428F50` | Resource loading and caching. Long films and map changes succeeded with the original archives. Allocation failure, invalid descriptors and cache diagnostics require damaged resources, memory pressure or a diagnostic caller. |
| `429000–42AFFF` | 191 | `429433`, `429B65`, `429BB3`, `42A32A` | Save and work files. Cold restores across two levels, additional slots and exports leave file errors, the wrong save version, mismatched variable counts and invalid object records. These require broken files or an unwritable game directory. |
| `42B000–42E5B3` | 249 | `42B2F2`, `42CCA8`, `42D521`, `42D65D` | Options, hero setup and sound configuration. Tried five portraits, rename, point allocation, default audio, FM, muted and single-device variants. Missing CD configuration, negative statistics, write errors and unsupported drivers fall outside the validated installation. |
| `43AAE4–43D707` | 510 | `43AB08`, `43B896`, `43CA38` | Watcom startup, files and formatting. Launch, quit, multiple saves and text exports leave alternate startup arguments, file failures and format combinations without a caller in those paths. |
| `43D708–43DA07` | 254 | `43D708`, `43D83A` | Interrupt stubs. Two of the 256 entries ran. The others require software interrupts the tested executable does not request through this table. |
| `43DA08–43EFFF` | 201 | `43DAA5`, `43EA98`, `43EF34` | Runtime services and exceptions. Screen changes and orderly DOS exit leave alternate library calls and the exception handler. A valid menu load does not raise the required CPU fault. |
| `43F000–441FFF` | 861 | `43F002`, `440759`, `44157E` | Watcom arithmetic and numeric conversion. XP, item statistics and score display use a limited set of numbers and formats. The remaining x87 and formatter paths have no identified game control supplying the required types and values. |
| `442000–4442C6` | 672 | `44231F`, `442ED9`, `443316` | Decimal and BIOS screen helpers. Formatted scores and automap output leave other numeric representations, video pages and BIOS font modes. The game uses its own 320 × 200 display and Chinese font. |

### Scope and toolchain

The generator uses the pinned LE loader, block discovery, switch audit and lifter. The extra callback roots, span table, formatter return and disassembly boundaries describe this executable revision. They stay in the port. No pcrecomp source or pin changed.

The SOS driver address range `42E5B4–43AAE3` is served by native code and has no compiled guest blocks in the inventory. The zero exclusions refer to the generated block list. The DOS fixtures do not verify all floating-point register states or validate external sound hardware. The suite does not establish a continuous start-to-finish campaign, every quest permutation, alternate executables, physical printer support or compatibility on other platforms.

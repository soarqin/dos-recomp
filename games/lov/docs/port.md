# Legends of Valour

## Original installation

This port targets the Traditional Chinese DOS release in `D:\DOS\LOV`. The [generator](../generate.py) checks the three packed programs and all six sound modules by SHA-256. The executable revisions are identified by the following digest prefixes.

| Module | File | Size | SHA-256 prefix | Stack at entry |
| --- | --- | ---: | --- | --- |
| 0 | TITLE.EXE | 7,068 | `5185846c1bd3e59d` | 0425:0100 |
| 1 | RUN.EXE | 82,151 | `3bda704a438b7cd1` | 2133:0100 |
| 2 | CHARDES.EXE | 10,509 | `2f4610df24f9e4a1` | 05B6:0100 |

`LOV.BAT` launches the title, the game and optionally the character designer. The host consumes the batch marker requests in memory and closes the previous program's files on each change. The supplied game has no LOVPLUS expansion. Keep the original FCB, FAB, FLI, DAT and PAT files, sound modules and `TITLE.EXE` with the native executable. The game reads the latter as data when entering certain shops.

### Translation

The PKLITE stubs start at 01F0:0100. During generation Unicorn stops at each relocation loop to record the decompressed end in ES:DI, then follows relocation to 0200:0000. RUN's Chinese text begins at 2143:0000, above its stack. Truncating at SS loses the strings that the first street conversation expands at 0200:1185.

The font routine at 10B6:03D7 writes five INT 21h instructions into its own code, reads and checks `TITLE.EXE`, reloads its font buffer and restores the slots. The analysis image and DOS reference paths use the live instructions. Guest RAM starts with the exact unpacked data. The game still performs the writes and checks. The trade and stone replays exercise these calls.

RUN installs IRQ0 at 0200:03F4 and IRQ1 at 0200:0322. It loads the AdLib, Roland or PC speaker driver into 8130:0000 and rewrites the segments in its entry table. Modules 3–8 translate the three EFF/MUS pairs separately. RUN uses their play, initialize and timer entries. The host supplies OPL, MPU-401 and PC speaker output. Gameplay uses the compiled blocks throughout.

## Controls and saves

- Press Esc during the intro to skip it. With no `SNDDVR`, choose a sound device with the mouse. The middle choice selects AdLib.
- The bottom row of the main menu starts play, selects an existing character, opens the designer or quits. In the designer click the strip below the face controls on the upper right, confirm and type a name. Press Enter to continue.
- Use the arrow keys to walk and turn. Right-click to switch between the panel and mouse turning. F1 attacks, F2 shows the map, F5 opens the sleep panel and Ctrl+Enter opens the character sheet.
- Click the disk at the lower left. The bottom row of the panel loads, saves or returns to the main menu. Right-click to close the panel. To open the supplied Tony save, start play and load the first slot.
- Keep each `LOV1_1.SAV` through `LOV1_8.SAV` with its character file, respectively `CHAR09.DAT` through `CHAR16.DAT`. The designer uses `CHAR01.DAT` through `CHAR08.DAT`. `AUTOLOAD` stores a little-endian slot number, with zero for a new game. The game recreates `START.DAT` at startup.

## Reproducing the tests

Run from the project root. Use the original installation for verification. The normal build and smoke test do not require Tony. The extended replays use the original first slot (SHA-256 prefix `d8b68afac32a0b63`) and its matching `CHAR09.DAT`. All writes go to isolated copies.

```powershell
.\build.cmd lov --game "D:\DOS\LOV" --test
.\build.cmd lov --game "D:\DOS\LOV" --verify --coverage --package-assets
.\build.cmd lov --game "D:\DOS\LOV" --verify --package-assets
```

[Smoke](../tests/smoke.py) checks the logo, Chinese menu, outdoor scene, first greeting and audible AdLib output. [Round trip](../tests/verify.py) loads Tony through the menu, turns, saves into an empty second slot, returns to the main menu and quits. A fresh launch checks both automatic and manual reloads against the pre-save viewport. It also checks the player position, changed heading, paired character file and preservation of slot one.

[Scenes](../tests/scenes.py) runs the uninterrupted title and all four animations, selects each sound device, creates and equips an elf, saves and selects her, buys food, and tries the 170-gold room with 169, 170 and 171 gold. A pending offense leads to the court, a music driver switch and the prison map. Zero health and a value of 51 at CA72h exercise the two death branches.

[Travel](../tests/survey.py) uses the game's 54,914-byte DS snapshots. Prepared saves vary position, floor, heading or individual event fields. Each run starts at the title and uses the game's own loader. The cases include walking to guilds and shops, trading, a floor change, map and sleep panels, relative turning, moving items, conversation topics and a quest hand-in. The promotion case saves the first contract in slot two. One replay places its assigned item at the character's feet, picks it up and earns the first promotion. A separate special replay constructs the fifth assignment and completion state from the guild table and watches the ceremony through the return to the counter. It does not establish a full quest chain or a campaign ending.

[DOS comparisons](../tests/path_cases.py) use the same compiled objects and the shared runner. The fixtures give full-screen copies separate memory and supply a resident far callback for driver call frames. Each driver is also compared in its own module. A separate input checks the invalid speaker command branch up to its jump into data.

The final batch returns to the title via the doorway, edits the dwarf name with Backspace, buys armor, tries a second item and declines to save. It checks every existing character file for changes. In another copy it cancels replacement of the first slot, verifies that its original bytes survived, confirms replacement, and restarts to load the new player.

## Coverage

Save-based verification is **Complete**.

Tested on Windows x64 with DOS Ports base `2c8158a`, the game revisions above and pcrecomp `f682cc3e0baff31f9bbf730afae43e762eef4c7c`. Other hosts and the optional expansion were not tested.

| Replay batch | Gameplay | Eligible | Gameplay coverage | All tests |
| --- | ---: | ---: | ---: | ---: |
| First greeting, Tony's room and two reloads | 2,356 | 9,964 | 23.65% | 100% |
| Intro, designer, rent, audio devices, court, deaths | 4,342 | 9,964 | 43.58% | 100% |
| Same cases with the five live INT instructions | 4,342 | 9,969 | 43.56% | 100% |
| Trading, guilds, travel, menus and inventory | 5,581 | 9,969 | 55.98% | 100% |
| Final suite with overwrite, cancellation and dwarf creation | 5,666 | 9,969 | 56.84% | 100% |

The final suite has 44 normal replays and one special promotion replay. The special case reached 2,338 blocks, including 32 outside the normal replays. The DOS checker compared 9,969 blocks across 4,611 paths with 34,913 visits. The union was 9,969 of 9,969 blocks with zero exclusions. A second generation reproduced all 11 translation outputs byte for byte.

The local baseline is in `.work/lov/coverage-4puafb9j/`. It contains the ordered inventory, replay bitmaps, summary, gap list, path and block reports, generated source digests and instrumented executable.

The coverage and ordinary Release builds both passed all 45 replays on fresh copies. Their ordered inventories, 118 retained frames, replay logs, saves, character records and sound settings matched across 36 run directories. Only the tested Windows x64 build is covered by this result.

### Remaining gameplay gaps

The examples below use hexadecimal CS:IP. RUN uses CS 0200h unless another segment is shown. The coverage report lists every remaining block individually.

| Group | Examples | Cases and limits |
| --- | --- | --- |
| Title and system probes (0) | 0200:0046, 009F, 023E, 0E90 and 032C:0000 | Both a full intro and Esc, the return from the menu and first-time sound selection were tested. The fixed VGA, mouse and memory configuration cannot select the fallback hardware or allocation errors. The stock INT 80h vector matches the saved BIOS segment, so the alternate prompt and its font code are skipped. |
| Startup, files and fonts (1) | 004A, 005E, 04CE, 10B6:0019, 10B6:0273 | The main menu, startup save, previous save, fresh character, overwritten slot and shop file check all ran. The expansion branch requires the absent LOVPLUS installation. Failed allocation, bad font files and alternate glyph encodings are outside the intact revision. |
| Rendering and input (1) | 1742, 20AB, 2CEC, 3CF7, 401F, A22A, EB13 | Replays used the panel, relative mouse mode, turns, combat, three floors, animated scenes and map views. Remaining branches depend on combinations of sprite clipping, depth, map edges, animation phases, control selection and exact input timing. The saves capture world state and omit live video and mouse state. |
| Movement and player state (1) | 46F6, 495A, 4A2C, 52E3, 57A1, 6110, 6802, 6A6F, 712A | Floor changes, sleep, object pickup and drop, character sheet, death, court and prison were exercised. The remaining paths combine specific tile pairs, equipped or held item types, skill levels, spell effects and timers. Moving the player alone cannot recreate the associated histories. |
| Trading, dialogue and encounters (1) | 7DF3, 852A, 8BD5, 915F, 98F9, ADC1, B6E4 | Cases cover the first street conversation, meals, a room price boundary, guild assignments and training, shop sales prompts, a purchase, tunnels and attacks. Exact merchant inventories, a particular speaker's history and multi-actor combat depend on earlier transactions, schedules and encounters. The supplied slot starts at the inn with no active contract. |
| World events and progression (1) | BBE5, C321, C56F, C66E, D27C, DA45, E344 | Several location callbacks, the first guild delivery and a separate fifth-rank ceremony ran. Other branches require coordinated quest records, actors, reward objects and previous guild decisions. No late campaign save was supplied. Arbitrarily changing the quest number alone would leave those references inconsistent. A complete campaign, its final outcome and other guild chains remain untested. |
| Character designer (2) | 0200:0087, 022B, 0718, 0A23, 20C6, 2500 and 046F:0099 | The elf and dwarf routes vary portrait, gender, name editing, stores, equipment and save decisions. Remaining paths include cosmetic wraparounds, other combinations of equipment, prices and starting settlements, font alternatives and failed writes. The designer has no mid-creation save. |
| Sound (3–8) | 8130:063C, 07D9, 0B4B, 03EA, 0475 | All three devices run their own effect and music programs, including switching back after sentencing. Remaining commands depend on the actual sequences, simultaneous voices and hardware polling. Forcing an unused command or a malformed stream would require changing the driver data. |

### Generator review

The three PKLITE stop addresses, high text segment, DOS interrupt slots, table offsets and driver layouts belong to this revision. The generator uses existing MZ loading, near-table discovery, mutable transfer and real-mode lifting APIs. No new shared toolchain rule or pcrecomp patch was needed.

# Eye of the Beholder III

## Original installation

The supported Chinese release starts with `PLAY.BAT`, which runs `EOB3FIX` and calls `EYE.BAT`. The latter starts `AESOP EYE START`. A DOSBox Staging reference run of the supplied helper on an isolated copy left the SHA-256 of `EYE.RES` unchanged at `167f7943a89fb0936363a90ff468fad4a44a7593272f2c6fefe12948ab7718eb`. The native build opens that archive read-only. It retains the game's manual lookup.

[The generator](../generate.py) checks the executables, drivers, resources and four GFF files by SHA-256. The main input is `AESOP.EXE` (`fb8900a114ad6c468be2e01737b9c3735ff8a9ec69126c9e3126293577670593`). Use the supplied AdLib and Sound Blaster configuration, the MGA character graphics overlay and the original quick-start files. Changing the DOS driver selection or using another edition is untested. The sound setup utility and the standalone EOB II conversion utility are outside this port.

## Playing

- Press Esc to leave the introduction. Choose the second menu entry to continue. Use the arrows and Enter to select a save. The supplied first slot is Quick Start Party.
- For a new party, choose the third entry. Click a portrait space, then pick race, class, alignment and appearance. Accept the statistics and enter a name. Repeat for four characters and click PLAY.
- Use the six arrows next to the compass to turn and move. Click a face to inspect equipment. Right-click a weapon to attack. Use the lower-right options button for camp, spells, saves, loading and exit.
- When the manual question appears, select the indicated letter section of the [Chinese game table](https://chiuinan.github.io/game/game/intro/ch/c12/eob3/password.htm). Find the first number (行) **along the top** and the second (列) **down the left**. Type the five digits and press Enter. A wrong answer changes the question. After a correct answer the game returns to the dungeon. Open the menu again if needed.
- Back up all of `SAVEGAME` together. The directory lists slot names. Each slot contains an item file and fourteen level files. The `_00.BIN` files supply the initial state. The active game also writes temporary level files. Character creation uses `CHARGEN/CREATE.SAV`, preferences and a temporary screen file.

## Translation

Unicorn runs the PKLITE stub only at generation time. The relocated entry is 0200:0000 with stack 2B86:0080. The compiled AESOP engine dispatches the original resource scripts through a 256-entry bytecode table and 137 native function pointers. The block inventory measures translated x86 code. It cannot measure how much of the campaign's script data the player has seen.

The Borland runtime copies its EXEC stub to 9FE9:00FF. The host handles its DOS overlay request at 9FE9:011E and returns through the stub with the child's original command line. The character generator has three VROOMM overlays with 51 far entries. They live above the VGA aperture. Its original EMS and XMS overlay-cache requests are redundant. The host keeps the original allocations for EMS sample data.

The cinematics load XVA and two Miles drivers from their resources. The embedded digital driver is different from the loose installation file. The main program uses the DIGPAK COM image with an interrupt 66h entry. Polling the interrupt controller every 100 microseconds allows the short DMA detection transfer to complete during all four movies. There is no DOS emulator in the native executable.

## Verification

Run from the project root on Windows x64.

```powershell
.\build.cmd eob3 --game "D:\DOS\EOB3" --test
.\build.cmd eob3 --game "D:\DOS\EOB3" --verify --coverage
.\build.cmd eob3 --game "D:\DOS\EOB3" --verify
```

[Smoke](../tests/smoke.py) checks the Chinese menu, slot one, level 3, a right turn and a forward step. [Verification](../tests/verify.py) creates four fighters, saves to slot three, checks the fifteen files and directory entry, and exits through the game. A fresh process loads slot three, approaches the ghosts, attacks, takes damage and reaches the defeat menu. The replay tries an empty slot and returns to Quick Start. The [other cases](../tests/scenarios.py) cover stat changes, portrait browsing, missing transfer data, equipment, grave interaction, number-key entry for the manual, spell preparation and options.

The normal movie route runs the entire opening without a skip. Coverage builds also exercise the other three GFF files by choosing CINE arguments 2, 3 and 4 at the original EXEC boundary. Each starts at the beginning of the movie and returns to AESOP. These are special entries. No late-game save or completed campaign is claimed.

[The reference fixtures](../tests/path_cases.py) supply stack frames, callbacks, table indices, separate copy buffers and the Borland stack-built interrupt stub. The processor probe uses 386 semantics for the reserved AC bit. The shared checker compares control flow, registers, defined flags, memory and I/O against DOS paths.

## Coverage

Save-based verification is **Complete** on Windows x64. The build uses the Chinese revision above and pcrecomp `f682cc3e0baff31f9bbf730afae43e762eef4c7c` with no toolchain changes.

| Replay batch | Gameplay | Eligible | Gameplay share |
| --- | ---: | ---: | ---: |
| Quick Start, creation, cold load | 9,305 | 21,676 | 42.93% |
| Full opening and combat, with CINE error and formatter callbacks | 9,965 | 21,783 | 45.75% |
| Manual, menus, inventory, spell preparation and defeat | 10,258 | 21,783 | 47.09% |
| Empty slot warning followed by restoring another party | 10,269 | 21,783 | 47.14% |

The final eight normal replays hit 10,269 blocks. All 21,783 eligible blocks passed comparison in 8,947 DOS paths (68,950 visits). No blocks were excluded. The all-tests union was 21,783 (100%). The three special movies hit 4,969, including 139 outside the normal runs. The last reload added 11 blocks, including 1065:125B and 1511:0FC8 in AESOP. The ordered inventory, individual bitmaps and DOS reports are under `.work/eob3/coverage-tcftzbej/`.

A separate `--verify` build without counters reproduced all 63 retained frames, the seven replay directories' final traces and scripts, all 286 files under their `SAVEGAME` directories (including source copies and scratch files), and the character creation files byte for byte. The new party and its cold load share a directory. The inventory SHA-256 was `fc5b88b337fc992cfbdffb6f59d8334456a000557381e9f8c411deb51bb6d5da`. Local logs and the comparison are in `.work/eob3/{coverage,regular,evidence}.log`.

### Remaining gameplay gaps

The following groups refer to the normal runs. The exact list is in `uncovered.md` beside the bitmaps.

| Module | Remaining | Representative paths and limits |
| --- | ---: | --- |
| 0 AESOP | 2,599 | 0200:006D and 0200:0174 are startup and exception branches. The fixed memory layout and valid resources avoid them. 133A:02B7, 1511:003D and 19E0:001E belong to engine routines shared by multiple scripts. Both the supplied and newly created parties enter level 3. Camp, death, two successful restores, the empty slot and transfer warning exercise different states. No EOB II transfer file or late-level party is supplied. Hand-editing individual object references without a consistent item and level set would not establish a valid save. |
| 1 CINE | 3,844 | The normal opening plays to completion and the short paths skip it. The other branches at 0597:00A9 and 0597:00DD require later story events. They are in the special runs. All four movies leave unused animation and resource paths at 083C:0005 and 0A4D:0006. A saved party cannot change the GFF contents. The error handler at 15BB:00BE needs a failed driver or resource. |
| 2 CHGEN | 2,695 | Starting four characters, rolling, editing strength, browsing portraits, using the name editor and saving exercise the active creation path. 0200:006D, 0E95:26FF, 1805:0063 and B000:0037 represent runtime, graphics and character generation gaps. Existing saves bypass creation. The tested driver, fonts and keyboard layout leave other input, allocation and drawing branches untested. |
| 3 XVA | 1,205 | The movies call a subset of the 66 jump slots. Slots such as 8000:000C and 8000:0015 and their drawing routines depend on the authored movie commands. All four supported files were exercised. |
| 4 AdLib | 439 | AIL exposes more operations than these music sequences use, including 8000:1302. The full movies and both parties use the supplied patch bank. Other instrument banks and MIDI devices would change the hardware case. |
| 5 DIGPAK | 68 | The installed handler at 8000:0254 services combat and grave sounds. 8000:0282 and 8000:0290 chain requests outside its command range to a previous resident driver. No such driver is installed. |
| 6 MGA | 468 | 278D:03D1 and 278D:0401 are among the drawing paths left by the supported graphics mode. Character creation uses fixed-size assets. Different level saves do not change this overlay. |
| 7 EXEC | 2 | 9FE9:014F and 9FE9:015B report overlay load failure. All three executable images are validated before generation. |
| 8 Movie audio | 194 | The original DMA probe and IRQ run with the supplied port, IRQ and DMA settings. 8000:017E and 8000:0213 are among the remaining hardware branches. Normal party input cannot select a different sound card. |

The survey does not establish completion of the campaign, import from the previous game, every class or spell combination, or operation on another platform.

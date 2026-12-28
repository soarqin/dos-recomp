# Macross port

## Original installation

The supported version is the Traditional Chinese PC release with the MAIN 1.06 banner. The [generator](../generate.py) checks SHA-256 digests for `MAC.COM`, `OP.EXE`, `MAIN.EXE` and `CTMIDI16.DRV`. Keep the installed `CONFIG.INI` with `DRIVE=CTMIDI16.DRV` and the Sound Blaster at 220h, IRQ 7, DMA 1. The tested installation has two optional saves. Their digests are in [smoke.py](../tests/smoke.py).

`EXEC.BAT` runs `MAC.COM`. The launcher checks hardware and runs SPIC, OP, PASS, SPIC, MAIN and finally SPIC. This target plays OP and starts MAIN. It omits the standalone SPIC slides, PASS, the DOS shell and setup utility. The build reads the two original EXEC command tails from MAC.COM for the program segment prefixes. There are no original programs or resources in the repository.

The game reads `FILE.DEF`, `HWAEI000.DAT`, BIN scripts and tables, OZM sprites, RGB palettes and MAP and DAT resources. It uses SBG sequences and the MACVOC files for sound. The executable looks for resources in its own directory. Only `MACROSS0.SAV` through `MACROSS9.SAV` can be written by guest file calls.

## Controls

Wait for the logo to finish drawing and left-click to open the title menu. From top to bottom the choices are new game, load and quit. Use the left mouse button to select and confirm. Right-click to cancel or back out. In the cabin, choose the computer for saves and options. In a battle use the bottom row for deployment, formation or system menus. Click the squad name under the portrait to deploy and select a highlighted tile. End the turn from the system menu. The close battle has its own movement, weapons and transformation controls.

## Translation

The pinned pcrecomp revision is `f682cc3e0baff31f9bbf730afae43e762eef4c7c`. Both EXEPACK programs start at 0300:0000. [Reference tests](../tests/reference.py) run their DOS loaders in Unicorn and compare registers, stack and the complete 108,928-byte MAIN and 8,784-byte OP images with the static loader. The release runs compiled code.

- MAIN registers IRQ0 at 04A7:0054 and INT 1Ch at 17C5:04D1. The sample driver writes its own vector pointing to 1703:0848. The scenario dispatcher at 071D:00EA uses 55 near offsets. MAIN and OP have separate tables for nonzero OZM escapes.
- The Creative driver is translated at logical segment 6000h. The host recognizes the loaded copy before its first call and preserves the actual DOS segment. Port 61h bit 4 supplies the refresh toggle used by the driver's delay loop.
- The game shortens VGA mode 12h to 640 by 400. For XMS function 0Bh, transfers involving A000h go through the active VGA plane. This matters for the skull background on the title and restoring the map after confirmation dialogs.
- DOS FindFirst supplies file sizes and packed timestamps for exact names. Replays use a fixed date so the save menu is deterministic.

## Coverage

Save-based verification is **Complete** on Windows x64. Test runs use private copies with the original resources and only the required slots. Run the following from the root.

```powershell
.\build.cmd macross --game "D:\DOS\MACROSS" --test
.\build.cmd macross --game "D:\DOS\MACROSS" --verify --coverage
.\build.cmd macross --game "D:\DOS\MACROSS" --verify
```

### Save and replay cases

1. The installation without saves reaches the title, quits through the DOS option and starts a new game in a separate process. The long opening advances through speech and the ship city. Replays check raw frames and both FM and PCM output activity.
2. The original cabin save in slot 0 is 15,538 bytes. Save in slot 2, exit through the menu, compare every byte and load the new slot in a fresh process. Additional routes visit the bridge and hangar.
3. The original tactical save in slot 1 is 28,302 bytes. Deploy Skull Squadron over Pluto, write slot 3, reload it, watch the enemy attack and write slot 4 at turn two. Check both new save hashes. Separate launches from slot 4 cover missile and close attack, fighter movement, weapon selection, transformation and formation. The menu tests include normal and fast roster displays, a pilot record, aircraft information, refitting and sound settings.
4. A prepared cabin save changes the chapter word at 0002h to 12, the script index at 0210h to 45h and its resume position at 0212h to the instruction following the matching cabin save command in S12_ARMY. The suite verifies that command against S01_ARMY, loads slot 7 normally and visits the second page of the city menu and the arcade. The party and inventory are still those of the original cabin fixture.
5. Two direct script resumes count separately. Slot 5 starts at byte 4521 in S01_VIS (production after the first battle), spends 2 of 40 units on aircraft and the remaining 38 on development. Slot 6 starts at byte 2 of ENDING.BIN and reaches GRL-END8 and the credits. These cases do not establish a continuous campaign clear. The tests skip dependent cases if the supplied save is missing or has changed.

### Results

Tested on Windows x64 with the 1.06 release above. The final suite retained 17 normal replays and two special entries. The first five replays reached 3,090 of 9,731 blocks. After adding the DSP handler and explicit IRQ returns, deployment and combat reached 5,989 of 9,757. The ship, roster, formation and refit cases reached 6,196. The later cabin and second combat turn raised the count to 6,595. Accepting a fighter move brought it to 6,675 and the fast roster to 6,806.

| Module | Gameplay | Special | DOS paths | Union | Eligible |
| --- | ---: | ---: | ---: | ---: | ---: |
| MAIN | 6,076 | 2,208 | 8,528 | 8,528 | 8,528 |
| OP | 183 | 183 | 247 | 247 | 247 |
| CTMIDI16 | 547 | 535 | 982 | 982 | 982 |
| Total | 6,806 | 2,926 | 9,757 | 9,757 | 9,757 |

Gameplay reached **69.76%**. The special runs added 241 unique blocks beyond normal gameplay. The 4,095 DOS comparison paths made 37,532 block visits and covered **100%** of the inventory. There were no exclusions. The denominator is the set of statically discovered blocks in the three supported images.

The retained local baseline is `.work/macross/coverage-j6vc9q6f/`. It includes the ordered block map, replay bitmaps, DOS path and per-block reports, summary and gameplay gaps. The fresh release run without coverage counters matched all 40 retained raw frames and ten save files across six private directories. The game directory was read in place. The generator uses the existing EXEPACK loader and near-table helpers. Its remaining offsets describe this game and driver revision. No toolchain changes were needed.

### Remaining gameplay gaps

The saved `uncovered.md` lists the individual addresses. These groups describe how the survey exercised the corresponding code and what remains outside the normal replays.

- **Scenario scripts and campaign state** (MAIN 071D:019C, 071D:0865, 071D:11C1, 1660:003B and 1979:0002). New game through the city, the two chapter-one saves and the chapter 12 cabin exercise the interpreter. Additional chapter 4 and 10 cabin returns at offsets 831 and 852 reached the same code as the retained cases. A chapter number alone does not change the script cursor. The other opcodes depend on the actual branches and parameters in later event scripts. The two supplied saves predate the first victory. They do not contain the party, earlier decisions and mission outcomes needed to exercise those branches in sequence.
- **Production and end-of-mission transitions** (071D:1641, 14D7:0004 and 09AE:380F). The first mission has a production command after combat. The normal saves resume inside a cabin or on the map. The resource-allocation and credits cases therefore use the two separately counted script locations described above. Altering the program counter to reach additional commands would have the same restriction. No pre-victory or late campaign saves were supplied.
- **Strategic map and unit menus** (09AE:002D, 09AE:220A, 09AE:269E, 09AE:39D8, 08D2:0031 and 182B:022A). The two tactical turns cover the flagship, a deployed squad, two roster layouts, refitting, a change of formation, speed and audio choices. Ship and unit-specific actions vary with damage, remaining reserves, legal targets and whether squads can return. Many of those conditions require different rosters or the end of the engagement. Changing a lone unit byte can leave its occupancy, reserve and pilot records inconsistent.
- **Close combat and AI** (1008:0034, 1167:0026, 1378:0058, 0DB0:012D and 0EE8:00E4). Replaying slot 4 with either missile fire or close battle, letting the computer act, then accepting or cancelling movement, firing and changing form reaches both command and damage processing. Several adjacent destinations were unavailable. The retained move costs one point. Different weapon inventories, destruction and retreat paths require a different fight. The tactical save predates entry to this smaller map, so deploying a different squad also changes the enemy actions before the player turn.
- **Graphics, text and input** (0330:0004, 0554:05B9, 0671:036A, 15E2:00A0, 1987:00DB, 050B:0195, 04B6:007F and 15B4:006F). The opening, multiple portraits, two maps, combat effects, dialog restoration and credits exercise both VGA pages and their XMS backing. Remaining paths depend on other asset encodings, clipping, script parameters or mouse states between polls. The OP module has fixed inputs and no save entry.
- **DOS, memory and startup failures** (0300:022D, 03D6:0004, 04A7:00F5, 0663:0058, 06E4:00DB, 1592:000C, 15A8:001C, 1AE1:0067 and OP 0314:0026, 032E:008D, 0470:000E). Empty and occupied slots cover ordinary file lookup. Many blocks are character-at-a-time console diagnostics for failed opens, reads, writes or allocation. A valid installation supplies the expected launch tail, memory and resources. Corrupting a file or making the save directory unwritable would test a failure outside these normal inputs.
- **Audio** (1703:0025, 17C5:0033, 1AEA:0026 and driver 6000:00E1). The tested driver, dialogue, battle samples and music controls exercise initialization, playback, timer events and shutdown. The remaining device probes, alternate driver paths and channel or system commands need hardware or sequence data absent from the tested configuration.

The survey covers the supported Windows x64 configuration. Other platforms, other drivers, the standalone DOS utilities, all possible battle outcomes and a continuous start-to-finish playthrough remain untested.

# ED1 CD edition

## Playing

Use the arrow keys to move or select, Enter to confirm or advance text, and Esc to open the command menu or cancel. F8 opens Save and F9 opens Load. The second title choice resumes a saved adventure. With a fresh copy, select the first item and let the original opening play.

Keep the game directory writable. Back up `DATA.002` and `SAVEFLAG.DAT` together. The former contains 1 KiB records, with the last selected slot and page at bytes 2 and 3 and the first save at file offset 400h. The signature at slot offset 1FCh is DS-6. PROG:314D stores the sum modulo 256 and XOR of the first 1022 bytes in the last two bytes. SAVEFLAG.DAT enables Continue. Keep `ED1.INI` and `GAME.INI` from this release.

## Programs and media

The supported PLAY.BAT runs TITLE.EXE, NONE.COM, CDDRV.COM and STARTUP.COM. The port ends with the launcher, so the two resident drivers disappear with the process. The launcher checks the child files before EXEC. START.EXE runs the menu and opening, PROG.EXE runs gameplay, ENDING.EXE and END.EXE play the two parts of the ending. INT 65h carries startup state. The driver at 0200h calls INT 60h from IRQ0. CDDRV at 0240h handles INT 62h requests through MSCDEX. Each child loads at 0800h with the launcher preserved at 0400h.

The shared read-only D drive mounts CD/ED1.CUE with a 35-sector MODE1/2048 track, a two-second pregap and tracks 02 through 20 in stereo Ogg Vorbis. The lead-out is at sector 294026. No system drive mount is needed.

The generator checks each executable, the ISO and the immutable script area of DATA.002. PROG:319B reads file records into two windows. A resource word encodes the file in its high nibble and the 1 KiB record as eight times DL plus the low nibble of DH. Map code at E000h and battle code at DD00h reuse addresses. Each translated image uses its file record number as a module ID. PROG loads records 512 and 618 directly, independently of the cached map selector. Records 809 through 895 are residual Japanese data with incompatible state offsets and call targets. The CD event bank ends with the final castle at 807 spanning two records. Battle records 896 through 1005 have four entry stubs and per-enemy callbacks at DD20h.

## Verification routes

Run `build.cmd ed1 --game "D:\DOS\ED1" --verify --coverage` and then repeat with `--verify` alone. Each replay uses a private copy. The suite keeps the game data and executable together, starts a new process for each load, and leaves the input installation untouched.

- **First save.** The test starts at the publisher logo, checks a menu frame and CD tracks 17 and 14, waits through the opening, advances the first conversation, moves in the castle and opens the command menu. It uses F8 to write slot 1. It checks the marker, signature, checksum and unchanged later records. After a cold load, the castle frame must match the one captured after saving. Moving south triggers the guard. F9 reload and F6 system settings run separately. A title-menu replay writes the two options to ED1.INI and exits.
- **Map arrivals.** The [scene table](../tests/scenes.tsv) records offsets of original transition descriptors, expected map numbers and frame hashes. PROG:4153 copies three bytes of party position and 31 bytes of map state. Map variants use the event number selected by the world scripts. Only the actor initialization pass clears the resume flag at 031Fh. These passes count as special. On 41 stable arrivals, F8 saves the game, then a fresh process reloads the native slot through Continue, moves and interacts. Only the second process counts toward gameplay. The additional dialogue checks on records 582, 622 and 786 exercise command 15h as the scene advances.
- **Extra event windows.** Separate prepared slots place the player by the minigame opponent in event 500 and the storyteller in event 613. Confirming the conversation loads event 512 or 618 respectively. The tests check the file request, resulting text and restoration of the caller.
- **Combat.** Each of the 110 group selectors is placed in the adjacent world actor of a checksummed slot. A cold load, movement and confirmation exercise the original contact handler, combat display, AI and damage routines. The suite checks the battle music, first battle frame and continued execution. The fixtures do not demonstrate that each group normally appears at that world location.
- **Ending.** A prepared slot begins in the last castle room, with map 807's actor table, a strengthened single hero and weapon 1Fh. The normal conversation and attacks lead to the boss handoff through INT 65h, ENDING.EXE, END.EXE and launcher exit. The suite checks both ending programs, the last CD track and the final screen. This route skips preceding quests.

The shared DOS checker uses the same generated objects as the game. [Path fixtures](../tests/path_cases.py) supply the Borland exit callback, IRQ frames, copy width, loop bounds and resident return addresses. When a short path crosses between a loaded record and PROG, the runner continues in the matching dispatch unit and compares that block with the same bytes in Unicorn. No emulator is linked into the game.

## Extended save routes

The [route table](../tests/routes.tsv) records the inputs and the observed game events for 1,677 additional launches. Each starts a new process. The first save slot opens through Continue and two confirmations. All actions after loading are keyboard input. The tests never start execution at a chosen address.

- **Locations.** PROG:416F compares facing and coordinates with location tables. PROG:4169 checks the destination of a movement. The 825 interaction cases and 25 movement cases exercise both checks. The table's `item` is the selector from the location list. The saved position is in `x` and `y`, with facing 0, 2, 4 or 6 for up, left, down or right. The viewport must contain the player. Some dungeons use the same event record for multiple rooms. The 45 overrides in `entrance` select a room descriptor from DATA.002 so the viewport and tile bank agree.
- **People.** 613 cases face an actor from the map's roster and confirm. The actor number in `item` corresponds to the NPC table used by PROG:4293. Locations and actors can share a response. A case is kept for what it actually reaches. The `events` column records resource loads in order. Each `checkpoint` is a separately verified module and block address.
- **Preparing a map.** For 174 records the game first writes an F8 slot before the first movement. That setup counts as special. Further cases use copies of the slot with position, direction and text speed adjusted. When a scripted arrival preempts saving, `actors` records the offset of the original map's actor template. The builder verifies the MOVSW count and copies those records into a checksummed save. These cases test resuming prepared states, including story variants. They do not establish that the same party could reach every event in one campaign.
- **Story flags.** 215 cases across 91 records change one bit tested by the event. The `flag` column gives the hexadecimal address and mask. The exploration used the same inputs on both sides of the flag change. The retained set includes 75 matched pairs. Other variants are kept when their control's blocks were already exercised by another route. The tests preserve the original code and recompute the slot checksum.
- **World travel and defeat.** The world map tests use 43 entries of its 12-byte entrance table starting at E30Ah. They convert absolute coordinates to a region and local position. Another 27 cases start adjacent to an enemy at low HP and select a last town via the original defeat menu.
- **Combat.** 144 cases activate all four party records, keep the original names and vary attack, speed, spell lists and control mode. The four groups cover a fast attacking party, slower durable fighters, magic users and manual command selection. They supplement the original low-level encounters.
- **Longer inputs.** The suite plays a move in the board game in event 394, accepts and leaves the contest in 512, and follows the extended conversation in 618 back to 613.

The instrumented run checks the route's block and ordered event loads. Both builds record SHA-256 digests of the sampled frame bytes followed by the trace for every row. Compare the two `checkpoints.tsv` files in the `ed1-routes-*` directories printed by the builds. Index zero is the first data row.

## Coverage

Save-based verification is **Complete** on Windows x64. The CD revision has PROG.EXE SHA-256 `13254aa161743bfd17357bab96c80263a0402d1821c3eed09d8ff23e9bdf0ca7`. [The generator](../generate.py) records the other hashes. The toolchain is unmodified pcrecomp `f682cc3e0baff31f9bbf730afae43e762eef4c7c`.

The previous gameplay baseline reached 8,240 blocks (27.25%). The extended suite reached 19,075 (63.07%), preserving every prior gameplay hit. The ordered inventory and both DOS comparison tables are byte-identical to the previous run. No changes were made to the generator, guest code, runtime or coverage rules during the extension.

| Area | Previous gameplay | Current gameplay | New blocks | Eligible |
| --- | ---: | ---: | ---: | ---: |
| Logo, drivers, launcher and menu | 1,795 | 1,798 | 3 | 3,097 |
| Main program | 2,435 | 2,861 | 426 | 3,794 |
| Map events | 851 | 10,235 | 9,384 | 16,929 |
| Battle records | 1,229 | 2,251 | 1,022 | 4,092 |
| Both ending programs | 1,930 | 1,930 | 0 | 2,331 |
| Total | 8,240 | 19,075 | 10,835 | 30,243 |

| Windows x64 evidence | Blocks | Share of 30,243 |
| --- | ---: | ---: |
| Gameplay, 1,837 replays | 19,075 | 63.07% |
| Special setup, 393 replays | 8,886 | 29.38% |
| Both replay sets combined | 19,414 | 64.19% |
| DOS comparisons, 17,559 paths | 30,243 | 100% |
| Union, no exclusions | 30,243 | 100% |

The two replay sets overlap. Only 339 additional blocks came from special setup. Gameplay entered 339 of the 343 modules, including all battle records. The remaining four were exercised in special setup. The comparison runner visited 73,244 blocks along the DOS reference paths. This checks individual instruction sequences given particular inputs. It does not measure completion of the story.

The baseline directories are `.work/ed1/coverage-00r8ppy6/` (previous) and `.work/ed1/coverage-b5oglfwq/` (extended). Each holds the ordered inventory, per-replay bitmaps, comparison paths, hit counts, summary and uncovered lists. The SHA-256 of `blocks.txt` is `d275945c69feb664a649d047dac92e2e2f6785366f6d585671d20c7acd73b7a8`.

The final `--verify --coverage` and `--verify` runs passed on separate copies. All 24 first-route frames, the ending trace, the final trace in each replay directory and all 1,677 route digests matched. The two `checkpoints.tsv` files in `.work/ed1/ed1-routes-d_7w9cch/` and `.work/ed1/ed1-routes-yl8bq1zx/` have SHA-256 `66f4b116eb9e355799d21d890792b5f35fa3a933c8a54967485df2d6e9787d3c`. The previous playable copy has the same executable code and data sections as the tested release. Only build identifiers differ.

## Gameplay gaps

The table groups the 11,168 blocks absent from ordinary replays. Record numbers identify modules and all addresses are hexadecimal guest IPs. The full list is in `uncovered.md` in the extended coverage directory.

| Group | Gaps | Conditions, attempts and limits |
| --- | ---: | --- |
| TITLE, resident drivers and STARTUP | 1,025 | TITLE:006D and the error formatter need alternate DOS startup conditions or file failures. NONE:015A, CDDRV:0D13 and STARTUP:0103 include optional driver services, removal and argument parsing. The CD launcher uses fixed driver choices, no arguments and process exit for cleanup. No save changes these conditions. |
| START, ENDING and END | 675 | START:1CFD and 3C53 include the resource error exit and legacy disk tools. New, Continue, Settings and Quit ran on the CD route. ENDING:0956 and END:10AA include alternate sound and keyboard timing paths. The credits were allowed to finish. Disk utility operations and failing hardware are outside a normal save round trip. |
| PROG | 933 | 003E expects a missing launcher vector. 3209 and 32BB need failed reads or writes. The survey tested F8, F9, equipment, all six system options and prepared party profiles. Additional item effects and travel choices around 7E00 depend on inventory, learned spells, story progression and destinations that are not interchangeable. The supplied copy had no late-game party saves. |
| World, locations and dialogue | 6,694 | 256:F4BF and 264:EFA1 depend on travel history and the return town. The suite tried world entrances, defeat returns, alternate rooms and one-bit story branches. Castle 272:E055 and later NPCs require sequences of earlier conversations, party changes and quest flags. 394:E087 depends on the board-game outcome, and 512:E062 on contest decisions. Repeated input gave diminishing returns once a specific board position or reward was required. The storyteller branch in 618 was followed through its return to 613. |
| Battle records | 1,841 | The first pass loaded each enemy group. A second pass varied party strength, turn order, spells and commands, including both losing and winning parties. 896:DD12, 938:DD98 and 1005:DE6D depend on particular attack types, enemy decisions or spell effects. Exhausting every random choice and status combination would require controlling execution beyond normal input. |

Records 279, 597, 728 and 742 account for 196 of the event gaps. The first-arrival sweep reaches all four. The early F8 attempts did not produce a same-map save for these scripted transitions. Their normal predecessors depend on travel mode, a linked conversation or an active sequence. Attempts at the port in 420, the NPC in 601 and the encounter in 774 did not reproduce the complete prerequisite chains. Early exploration also exposed invalid test positions in multi-room dungeons. The retained routes check camera bounds and use the matching room descriptor. Off-screen test placements that caused a division fault at PROG:50A1 were discarded.

No other platform was tested. Frame and audio checks use the headless host. Physical display, speaker output and an uninterrupted start-to-finish campaign remain untested.

# China 2.0

## Original installation

This port targets the Traditional Chinese DOS/4GW release identified by
`CHINA Version 2.0  Data:1996,9,10`. The 634,645-byte `CHINA.EXE` has SHA-256
`1ae950abef8e8403942faff7a36ad8da7d737177a58d0eb4e0e02803df91d5c7`.

`PLAY.BAT` mounts the installation with FAKECD, tests VESA 101h, tries
UNIVESA if necessary, runs `START.EXE` and then `CHINA.EXE`. The native port
starts at `CHINA.EXE`, including its seal, main menu and built-in 1911 sequence.
The separate opening program, standalone END and sound configuration utilities
are outside the port. The batch file never invokes END. The installed files
supply both disk and CD resources. No separate ISO or CD audio is needed.

Keep the original resources beside the executable. The replay suite stages
the root font and palette files, GRAPH, HELP, HISTORY, IMAGE, MUSIC, SCIENCE
and the fixed starting scenario `SAVE/DYNA-00.DAT`. The original scenario is
322,336 bytes. It is read-only. User saves require a writable SAVE directory.

## Playing

Press Enter after the seal appears. Click History or Random, choose one of
five difficulties, then select a ruler or enter a name from the character
grid. Enter advances the ruler introduction. Click a settler on the map to
open the order list. The arrow keys and Enter select an order. The first
order founds a city. Accept the name with the completion button and use
the city screen to adjust production, taxes and resources.

Use Space to end a turn. The first top menu opens Save and Load. Each of
the ten slots consists of an entry in `SAVE/SAVE.DAT` and a file named
`SAVE/SAVE-0.DAT` through `SAVE/SAVE-9.DAT`. Keep these files together.
The last top menu returns to the title after confirmation. Choose the last
title item to exit. F11 and Alt+Enter toggle fullscreen.

## Implementation

The [generator](../generate.py) relocates the LE objects to 00400000h and
00480000h. Initial EIP is 0041C654h and ESP is 00492870h. The inventory
contains 101,946 x86 instructions in 20,963 blocks. Discovery uses LE code
pointers, Watcom calls to 004026E0h, the int386 stub table at 0045CBA2h
and selected callback fixups. Addresses 0041CF96h and 0041CF9Eh belong to
inline graphics data. Unexpected targets stop with both source and target.

- Timer IRQ0 at 00431094h increments the delay counter at 004310ECh and
  periodically chains to the BIOS vector. The delay loop at 00402808h can
  poll immediately after a taken back edge. Only the timer can advance it.
- The mouse callback at 004085F4h records button transitions. The port
  reports and clears each button's press or release count on INT 33h
  functions 5 and 6. The original cursor drawing and menus still run.
- The game uses a 640 × 480 8-bit VESA window. INT 10h function 4F07h
  selects scanline 0 or 512. The second page occupies banks 5–9. The
  renderer combines the active A000h window with saved banks and the DOS
  palette, so the cursor, unit information and menus follow page flips.
- The game parses WAV headers before passing PCM data to its Miles
  wrappers. The adapter handles 16 voices, volume and playback rates.
  The game allocates eight sequence handles and plays the first one.
  The shared XMIDI reader and MIDI synthesizer play the installed music.
- The host resolves DOS paths locally and allows game writes only to the
  index and numbered slots. Test capture files are separate host output.

## Verification

Run these commands from the repository root on Windows x64.

```powershell
.\build.cmd china --game "D:\DOS\CHINA" --test
.\build.cmd china --game "D:\DOS\CHINA" --verify --coverage
.\build.cmd china --game "D:\DOS\CHINA" --verify
```

Each run starts with copies under `.work/china/`. The original installation
supplied no numbered saves. The suite starts Huang Di on General difficulty,
saves at 2697 BCE, returns to the title, exits to DOS and reloads in a new
process. It checks the 250-byte index, the 333,815-byte first slot and the
date, then settles Youxiong. Saving again to slot two produces 337,647 bytes.
The [campaign tests](../tests/campaign.py) also cover Chi You, Yan Di, a
custom ruler, keyboard movement, help, national reports, city controls,
tax allocations, unit orders, technology and the options menu.

### Prepared saves

The writer at 0043ADFAh stores a 19-byte header, maps and fixed tables.
The 152 × 120 tile array starts at byte 18,259 with 15 bytes per tile.
Country records start at 315,163 and occupy 252 bytes each. The first
variable record starts at 317,935. Each country's cities precede its units
and take 117 and 17 bytes per record respectively. The fixture positions
apply to the verified starting slot only. All changes happen on disk before
launch. The replays use the title menu to load the result.

- The frontier cases move one unit west of Yan Di's city or field force
  and synchronize its coordinates, view, map references, visibility and
  unit counts. A guarded variant moves the defender inside. The same east
  arrow then exercises trade, combat, capture, intelligence, theft, bribery
  or negotiations. The diplomatic cases select six city actions and nine
  audience options. Different requests can return to the same map.
- Money is at offset 40 in the country record. Recruitment at 59, 60 and
  61 gold and bribery at 119, 120 and 121 check both sides of the prices
  and the exact-cost case. A separate low-support case reaches defeat.
  The second slot tests a small city with low morale and public order.
- The 1911 tests begin from the first slot with the signed year at byte 1
  and the index year at byte 22 both set to 1910. They check the score
  screen and both answers to the continuation question. The longer route
  returns to play. This is a prepared ending.
- The game's own demonstration mode exercises AI expansion, diplomacy
  and warfare for 70,000 retraces from the first save. A separate fresh
  Emperor start runs for 16,800 retraces. Neither route changes the
  program counter or substitutes game scripts.

### Reference checks

The [probe](../../../common/tests/probe32.c) links the same generated object files as the
game. [The comparator](../tests/paths.py) checks the ordered inventory,
next EIP, integer registers, defined flags, memory changes and I/O events
against Unicorn. Fixtures supply valid selectors, the mouse and timer
return frames, VESA window dimensions, nonzero country counts for x87
ratios and a saved Watcom stack. A reference fault can retry with another
fixture. A mismatch fails immediately. These single-block checks do not
exercise the host services or prove a full playthrough.

## Coverage

**Complete** for save-based verification on Windows x64 with CHINA 2.0 and pcrecomp
`f682cc3e0baff31f9bbf730afae43e762eef4c7c`. No toolchain changes.
The four reports are retained in `.work/china/`. The last directory
holds the final ordered inventory, per-run bitmaps, `probes.tsv`,
`summary.csv`, `uncovered.md` and build log.

| Report | Batch | Replays | Gameplay blocks | Gameplay |
| --- | --- | ---: | ---: | ---: |
| `coverage-s7l4wg4n` | Start, save, reload and settle | 3 | 4,049 | 19.31% |
| `coverage-_wl0pc2n` | Campaigns, encounters, 1911 and AI | 36 | 8,882 | 42.37% |
| `coverage-hhfcqj0y` | Price boundaries, second save, defeat and longer AI | 52 | 10,232 | 48.81% |
| `coverage-n6621w2q` | Orders, options, city view and reports | 65 | 10,438 | 49.79% |

All four reports have 20,963 eligible blocks, zero exclusions, zero
special-entry hits and 20,963 DOS comparisons. The final union is
20,963/20,963 (100%). The last two inventories and probe tables matched
byte for byte. The final 10,525 gameplay gaps include DOS services and
library branches represented only by the block comparisons.

The regular Release build repeated all 65 replays without counters.
The two builds produced identical bytes for all 44 retained BMP files,
25 save and index files (including copies) and 13 final traces. Cases
that reuse a frame number compare it immediately before the next replay.
The final coverage directory retains `regular-comparison.tsv` with their
SHA-256 digests. All 52 earlier replay bitmaps also matched files in the
final batch. The game-specific callback and data addresses remain local.
The generator uses the existing LE, Watcom and flat dispatch helpers.

### Remaining gameplay gaps

The ranges below group **uncovered** addresses from `uncovered.md` by
linear EIP, including library code linked among the game routines.
The block comparison checks all of them independently. These are limits of
the save and menu survey. They do not imply the code is unreachable.

| Range | Representative gaps and conditions |
| --- | --- |
| 400000–401FFF | The year test and both choices at the 1911 score screen are covered. The alternative continuation prompt at 400BCA and the foreign fleet at 400CB1 depend on different campaign events. The long AI run did not reach early unification or a foreign invasion. The other entry at 400000 traps in a loop. |
| 402000–407FFF | Initialization, graphics and error branches. Different starts and cold loads exercise resource reads and palette changes. The invalid nation diagnostic at 4020F2, sample size error at 405CE0 and palette allocation failure at 4061BF need inconsistent data or failing services. |
| 408000–413FFF | Mouse, text, contextual orders, terrain and movement. The tests use both mouse buttons, help, directions and the unit order list. Missing mouse 40877F and font seek failure 40A103 require broken inputs. Later orders require a matching unit, researched ability, selected terrain and sometimes a carrier or home city. The starting settlers have disabled land improvement orders. Changing one record cannot establish a valid fleet or road network. |
| 414000–421FFF | Succession, recruitment, event art and scoring. Low support, a shrinking city, three rulers and the AI campaigns cover different populations and outcomes. A palace coup at 415321, a failed levy at 418FA4 and alternate histories at 41B505 depend on the order of succession, production and defeat. The small city disappeared before it could finish a levy. Other paths include missing artwork, alternate drawing routines and Watcom startup failures. |
| 430000–434DFF | Timing, VESA setup, PCX and save dialogs. Both display pages and two save slots work. The alternate timer work at 4311D1 and decoder errors at 4327EA and 432848 depend on pending hardware work, low memory or incompatible files. |
| 434E00–43BFFF | Miles startup, debug and driver services at 43503B, 437104 and 438729 are behind the host audio adapter. Playing longer exercises different songs and effects through the same calls. Save index allocation failures at 43ABD3 and 43B451 need a failing heap. |
| 43C000–447FFF | Reports, negotiations, movement and combat. The suite opens all three science reports, visits the embassy, captures a defended and undefended city and fights a field unit. The remaining responses and coastal branches around 440446 and 4471C8 depend on existing treaties, technologies, cargo, terrain and enemy orders. An opening turn offers only nine audience requests. Later treaty-dependent choices require compatible prior negotiations. |
| 448000–453FFF | City state, construction, scoring and technology changes. The tests save a city, adjust spending, view the city map, enable self-rule and advance the AI. The resident demand at 44E45A, four styles of unification near 450251 and automatic army upgrades near 452D43 require specific buildings, completed research and a consistent multi-city history. The preset 1910 date changes none of those records. |
| 454000–45CDFF | DOS library and driver internals, including the INI parser at 4561EF, sample reader at 45874E, MDI selection at 45AAF0 and unused interrupt stubs. The original driver setup programs do not run. Save changes cannot switch the host back to real-mode hardware. |
| 45CE00–468FFF | Spying, trade, village outcomes and city editor. Prepared envoys and traders cover money, theft, intelligence and persuasion. The starting settlement has no buildings to sabotage at 45F418 or purchase at 4671DB. Increasing the treasury and setting technology flags alone left construction unavailable. The adjacent village yielded warriors. The alternate encounter at 46267A depends on the random state. |
| 469000–473D38 | Watcom numeric, allocation, stream and exception helpers mixed with a few map and diplomacy routines. The suites exercise repeated resource and save I/O. They cannot force the alternate floating-point support paths, a failed portrait allocation at 470D2A or the exception allocator failure at 4731C4 while preserving valid play. |

No other platform was tested. A full campaign from the start to 1911,
every victory score, large naval actions and all research chains remain
untested. The block inventory covers the discovered main program only.

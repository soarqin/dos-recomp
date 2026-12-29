# ED2 desktop port

## Playing

The tested release is the Traditional Chinese DOS CD edition of Dragon Slayer: The Legend of Heroes II. Keep the original CD folder with the game. The native executable opens its own files relative to its directory. It creates SAVE there if needed.

Use the arrow keys and Enter to select a menu item. The publisher animation lasts about 14 seconds. The second option starts a new game, including the opening. With an existing resume file, the first option continues the adventure. The DOS menu initially checks the file's timestamp. The tested installation included an all-zero resume file. The game rejects its contents and uses the initial player state.

Enter advances dialogue and interacts with people. Use the arrow keys to walk and Esc to open the field menu. Under Other (其他), choose Save (儲存進度) or Load (載入進度). The first slot is SAVE/S_000.DAT. The game also writes SAVE/S_00@.DAT for Continue. The final Other menu item exits to DOS. Confirm with Up and Enter. After the ending, press a key on the copyright screen.

## Revision and layout

The generator checks the executable and overlay hashes, the data track and the two sets of scene and monster programs. Each set digest covers the uppercase ASCII file name and contents of every JUN member in name order. See [generate.py](../generate.py). The tested ED2.EXE is 5,715 bytes with SHA-256 ee3e933f21cc193c4e4488c2e7c948fcec67f9d3fe481c87e480eaebdc7771c0.

PLAY.BAT starts TITLE.EXE, NONE.COM, CDDRV.COM and ED2.EXE in that order. The host runs the original publisher animation, then the two resident drivers at 0200h and 0240h. DOS service 31h advances to the next program. Process exit releases the drivers. The launcher installs INT 65h at 0400:0000 and transfers to UTY.JUN at 1373:0000.

| Module | Purpose |
| --- | --- |
| 0–2 | Timer, CD driver and resident ED2 loader |
| 3–6 | Menu, opening, field and battle engine, ending at 1373h |
| 7 | OMAKE1.JUN at 8373h, called during startup |
| 8 | TITLE.EXE before the drivers load |
| 9–364 | SCENA programs in the 6 KiB buffer at 1373:DCA4 |
| 365–463 | MON programs in the 2 KiB buffer at 1373:F4B0 |

Each overlay has its own statically translated dispatch table. The runtime selects the scene and encounter independently as the loader reads them. The guest keeps its original IP, stack and near calls to shared PROG routines. The generator follows script headers, embedded actor and coordinate tables, text commands 15h and FF F6h and writes to callback slots. Scene routines may enter PROG by placing a target on the stack and returning to it. The DOS path checker follows calls across this boundary.

PROG installs its divide exception handler at 1373:29CE. Quotient overflow can occur in normal battle arithmetic, for example when the attacker's speed is high relative to the target's. The port raises guest INT 0 at the two-byte DIV instruction. The original handler advances the faulting IP and returns FFFFh in AX. The reference tests use the original DIV with a real-mode interrupt frame.

## Disc and sound

The reader mounts CD/ED2.cue as DOS drive D. Its first track is a 35-sector ISO. The two-second pregap puts track 2 at logical sector 185. Tracks 2 through 33 are individual stereo Ogg Vorbis files, even though their CUE entries say MP3. The tested lead-out is 267,698 sectors. GAME.INI selects port 220h, IRQ 7 and DMA 1. Keep the original audio files in place. No system CD mount is needed.

Some battles request EFFECT/032.EFC. This file is absent in the tested installation. The DOS service can reuse the previous sound buffer on a failed open. The test checks battle state and CD changes without assuming that this missing effect is audible.

## Verification

Run the Windows commands from the repository root. Each replay uses an isolated resource directory. The comprehensive tests stage several copies for concurrent runs.

```powershell
.\build.cmd ed2 --game D:\DOS\ED2 --test
.\build.cmd ed2 --game D:\DOS\ED2 --verify --coverage
.\build.cmd ed2 --game D:\DOS\ED2 --verify
```

- The short suite checks the publisher logo, menu, opening text, tracks 33 and 31 and PCM activity. The full suite also watches the opening through the castle, advances the tutor's dialogue, saves, restarts, walks, reloads and exits. A save has 1,024 bytes. Its ED-2 signature starts at 1FAh. Bytes 1FEh and 1FFh hold the byte sum and XOR excluding those two fields.
- The 330-location survey uses the 34-byte transitions from the original scene files. PROG:2A2D copies three bytes into the player actor and 31 into the map state. [scenes.txt](../tests/scenes.txt) records the destination, source, offset and expected frame digest prefix. C_616, C_632 and D_200 need their fixed actor counts before the enemy update loop. Short survey copies omit TANDON.TTN to use TITLE's normal missing-movie return.
- [variants.txt](../tests/variants.txt) changes the script ID in another room's record. These special tests check alternate dispatch and do not establish that the player can reach that room from its neighbor. [battles.txt](../tests/battles.txt) exercises 98 encounter files in a fixed room. Cross-chapter combinations and four rescue routes count as special tests. The separate M_511 tests check defeat, victory and the return to the map with 4,500 gold.
- The five chapter breaks start with event flags in T_212, D_410, C_504, F_200 and T_555. The tests check the requested V script and music change. They do not play through all dialogue in each chapter.
- The ending replay begins at the final confrontation in C_734. It loads a prepared save with four strengthened actors, follows both M_500 and M_501, and checks the transfer to ENDING.JUN, track 32, scenes from the credits and the copyright screen. A final key returns to DOS. The boosted stats are for testing only. The suite does not generate player saves in the original installation.

### NPCs and area transitions

The earlier 42,629-block inventory covered 12,814 blocks through gameplay. In the follow-up survey, 12 interactions in C_00A, C_00E, C_012, T_530 and T_532 reached unmapped dialogue callbacks. For example, the C_00A script calls 1373:DD5D through the extended command FF F6. PROG:4986 calls the same routine at 48E2 as text command 15h and branches on the returned carry flag. Discovery now follows both forms in the pinned SCENA set. All 12 interactions are retained in the tests. No script instructions or dialogue were replaced.

The extra cases in [events.txt](../tests/events.txt) load through Continue in fresh processes. Each line begins with the scene and test type and ends in the expected 16-digit SHA-256 prefix for the final frame. All table offsets are hexadecimal offsets into the validated scene file. The suite uses [events.py](../tests/events.py) to reconstruct the following conditions.

- `npc` identifies the actor table offset, decimal actor number and hexadecimal callback IP. The test locates the original SI, DI and CX loads, copies the actors to the save, positions the player facing the active actor and presses Enter. It checks the callback in the scene's own coverage bitmap. Each of the 12 previously failing interactions must finish with its expected frame.
- `exit` identifies a coordinate table row and its target IP. PROG:0C69 and 0C6F select a five- or seven-byte row by direction and position. The test loads near the trigger and verifies that the intended handler actually ran. Not every handler changes maps. Some test a flag, start a conversation or initiate a fight.
- `init` loads the original area descriptor with the entry flag at 831Fh clear, so the guest performs room initialization. This also applies to the coordinate cases. These are prepared, checksummed records, distinct from snapshots captured after the room was already initialized. No replay writes to live guest memory.

Early probes using only the starting castle's actor state were invalid in several later areas. In D_500, the DOS loop at DE9Ah subtracts one from the actor count and follows the saved pointer. A zero count caused a wraparound and writes into unrelated data. The resume fixture now keeps the original table at E00Fh, count 13 and the matching twelve actor records. The pending-entry tests let the guest initialize them. The chapter at 8341h selects the encounter file number. Using the prologue chapter for C_503, C_513, T_570, D_512, D_514 or C_640 can request a nonexistent MON program. The tests set chapter and room together. The loader still rejects unknown programs.

The suite retains 1,172 actor interactions, 1,039 coordinate events and 224 area initialization cases. Repeated probes that reached the same handler and added no blocks were not retained. The actor and exit cases also assert the exact target when running with counters. A per-replay check is important because different rooms reuse the same instruction addresses.

## Coverage

**Save-based verification: Complete on Windows x64.** Both the instrumented and release suites passed. This status covers the retained save survey, including the prepared ending. It does not certify every quest path or a continuous playthrough.

Host verification used Windows x64 (x86_64-windows-gnu), DOS Ports ba7b3e0fbd4e5f7dde34fe8f2975f266fb0312ef with the ED2 port, and pcrecomp f682cc3e0baff31f9bbf730afae43e762eef4c7c. The original installation contained one zero-filled 1,024-byte record. All tests use a fresh save directory or checksummed records derived from the game in an isolated copy.

| Measure | Result |
| --- | ---: |
| Gameplay | 22,001 / 42,713 (51.51%) |
| Special replays | 5,887 |
| Additional blocks from special replays | 2,139 |
| Gameplay and special combined | 24,140 |
| DOS comparisons | 42,713 |
| Exclusions | 0 |
| All tests | 42,713 / 42,713 (100%) |

The earlier Windows run in `.work/ed2/coverage-a446hi39/` reached 12,814 of 42,629 blocks through gameplay (30.06%). The current survey added 9,187 gameplay hits and 84 eligible blocks. The increase is 21.45 percentage points with both denominators recomputed. By module and address, 9,173 previously unvisited blocks and 19 newly translated blocks were reached. Five earlier hits occurred solely in the invalid D_500 fixture (PROG:0AF3, 0B18 and module 135:DEAF, DEB5, DEB7). They remain eligible and passed the DOS comparison.

The 2,778 gameplay replays reached 355 modules. Together with 119 special replays they reached all 464 modules. The union of the two replay categories includes 24,140 distinct blocks. The 26,200 short DOS comparison paths cover 91,822 block visits, checking registers, defined flags, stack and memory changes and I/O.

The retained run is in `.work/ed2/coverage-kdicpqgu/`. It includes the replay bitmaps, summary.csv, uncovered.md, blocks.tsv, paths.tsv and blocks.txt. The SHA-256 of the ordered inventory is `3411e343a7cc2e14df8a5d3a081522197bbda75304e44bf4333ad5a59eeaa2f3`. The release run used fresh resource directories and the same ordered inventory. Both builds passed the frame and save checks. The release run also matched the main run’s 39 retained frames, two saves and final trace byte for byte. Pairing the survey directories by the last resume record also matched the remaining captures. Across 11 pairs, 114 retained frames, 12 save files and 11 traces agreed byte for byte.

### Remaining gameplay gaps

The following sample addresses use the module number followed by CS:IP. The coverage report lists every remaining address. The last column describes the conditions the tests could establish and what remains unverified.

| Programs | Gameplay hits | Sample gap | Limits |
| --- | ---: | --- | --- |
| NONE and CDDRV | 155 / 254 | 0 0200:0159, 1 0240:013D | The normal batch installs both residents. Removal with /R happens after process exit in DOS. The host drops resident state on exit. Unusual driver calls and error replies are outside a normal save. |
| ED2 loader and UTY | 728 / 936 | 2 0400:003D, 3 1373:0175 | Empty, valid and numbered slots exercise file handling. Device faults, floppy prompts and return paths after a successful non-returning overlay transfer are not normal CD loads. |
| TITLE and OMAKE | 916 / 1,696 | 8 0400:006D, 7 8373:0033 | Full movie and missing-file startup both run. Other runtime library errors and unused service numbers need different files or callers. |
| OPENING and ENDING | 2,407 / 2,493 | 4 1373:006B, 6 1373:0074 | Intro, final battle, complete credits and keypress exit run with the supplied settings. Hardware variants and alternate timing branches cannot be selected from a save. |
| PROG | 3,176 / 5,404 | 5 1373:01D8 | Movement, field menus, save, load, battle, defeat and victory cover the main loops. Equipment, spell combinations and exact combat thresholds depend on party history. Strengthened parties do not establish normal balance. |
| C, D, E | 7,410 / 13,225 | 9 1373:DCC7, 105 1373:DCD1, 157 1373:DCB7 | The survey varies entrance flags, actor positions and exit coordinates. Some doors, enemy updates and event branches require specific actor slots, positions or story flags. A mismatched actor count can underflow a DOS loop. The cases for C_616, C_632 and D_200 preserve the minimum counts. |
| F, G, H | 1,185 / 3,056 | 158 1373:DCEE, 170 1373:DCB9, 192 1373:DCE4 | Overworld, interior transitions and four defeat rescues run. Alternative exits and rescue targets depend on prior travel and chapter state. |
| T and V | 5,760 / 10,330 | 195 1373:DCBF, 360 1373:DD24 | Town visits cover actor-specific conversations and optional replies, including the conditional text calls. All five chapter breaks load their own scripts and music. They do not reproduce the choices and inventory leading into every NPC conversation. |
| MON | 264 / 5,319 | 365 1373:F608 | The field and door cases enter encounters through their own room handlers, including M_405 in D_512 and M_504 in D_514. The separate M_511 and final encounter cases exercise both outcomes. The fixed-room tests exercise all other encounter loads, but the original party and arena can influence later actions. |

The initial resume survey searched all 356 SCENA members for destination records. The 330 distinct destinations, the five chapter breaks, four post-defeat rescue programs and 17 alternate scripts account for the entire scene set. No independent entrance record was located for those last 17. Replacing just the script ID tests the alternate code with the original room geometry. It cannot supply the prior quest decisions, party and object state needed to validate story continuity. The original blank record supplies none of these. Reconstructing such states by changing independent flags could cause the original code to choose impossible branches.

The follow-up pass used actor indices in the scene table and the first matching coordinate for each distinct exit handler. Multiple triggers that enter the same routine were kept only where they added coverage. The remaining coordinate, conversation and battle paths require more than a new entry position. Branches within an event often depend on its original sequence of movement, dialogue decisions, party equipment and previous battles. Further normal verification of those combinations would require campaign histories absent from this installation. A useful follow-up with a player save is to enter T_011 through its original quest transition and compare its actor table with the T_010-based fixture. No toolchain changes were needed.

No game data is distributed with the source. The suite does not cover other platforms or other revisions.

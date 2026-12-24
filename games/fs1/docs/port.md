# Farland Story port

## Installation

The supported Traditional Chinese edition starts with `FS.BAT`. The batch file starts XCSTR, MIMIC and FMP3, runs the MCONF hardware utility and launches FSMAIN.EXE. The port uses the saved `MCONF.DAT` settings. It opens with the Unalis logo and title. The separate `OPENING.BAT` / `OP.EXE` presentation, installation tools and hardware setup program are outside this launch path.

The generator checks both input programs before translation.

| Input | Bytes | SHA-256 |
| --- | ---: | --- |
| FMP3.COM | 20,386 | `907e5cc8ea249e9a9a1d5c04ec4df260360c8244e663f9ca61448a3a4cfc702d` |
| FSMAIN.EXE | 253,984 | `f1926abebf23803291697ed8952a19b01712d612d827904b13e5ac75b1987263` |

The FMP3 PSP starts at 0700h. Its IRQ0 and INT D2h handlers remain resident when INT 21h/31h starts the relocated MZ image at 1000h. The game installs a mouse callback at 1E9B:0208 and a Sound Blaster interrupt at 1F4F:0008. The generator follows the stage and animation callback tables in DS 3903h, the selection callbacks and four sparse switches. The executable uses static dispatch throughout play. Closing it releases both images.

The host supplies MIMIC's INT D3h operations for ordinary files in one directory. Virtual drive prefixes refer to that directory. The DOS/V INT 10h/1800h service reads XCSTR's Latin and Big5 glyphs from MAPCHIP3–5.GEM. Two strings need the original byte arithmetic and file semantics. STAGE01.MSG ends one double-byte sequence with a zero trail byte. ENDING.MSG asks for 99FCh past the font file's end. The service preserves the unread portion of the guest's cleared buffer. Some original credit text consequently has missing or unusual glyphs.

## Controls and saves

Use the mouse on the 640 × 400 playfield. Left-click a unit to move, attack, view equipment or use items. Right-click an empty hex for turn, map and system commands. The last command opens the system menu. Choose the second row there to save or the first row to load. Choose the bottom row and confirm to return to the title. The fourth title option exits.

Only `SAVEFS.IDX` and `SAVE00.DAT` through `SAVE14.DAT` can be written. The 210-byte index has 15 records of 14 bytes each. The last slot is the autosave. Each populated slot has 15,410 bytes. The scripts update little-endian fields in a copy created during the test.

| Offset | Contents |
| --- | --- |
| 0000h, 0002h | Viewport origin |
| 0004h, 0006h | Zero-based stage and gold |
| 0014h | Completed turns |
| 0022h | MAP header followed by terrain |
| 1952h | 62 unit records of 36 bytes with a one-based ID, coordinates, stats and equipment |
| 220Ah | 48 two-byte inventory entries |
| 226Ah | Occupancy map with an 80-byte stride |

## Reproduction

```powershell
.\build.cmd fs1 --game "D:\DOS\FS1" --verify --coverage
.\build.cmd fs1 --game "D:\DOS\FS1" --verify
```

The smoke replay uses a new index and the Sound Blaster preset. It follows the prologue to the first autosave. Verification selects that slot, saves via the system menu, exits, restarts and loads the manual slot. It compares the saves byte for byte. Other cases cover zoom, the roster, help, a herb taking the leader from 1 to 21 HP, and a sword costing 800 gold with balances of 799 and 800.

Every campaign replay loads a turn-one save using the title menu. Each victory writes the next autosave. The scripts change positions and the occupancy grid together. Stage 1 starts outside the village with its guards defeated. Stage 11 starts outside the last door with the key. For the other stages the leader starts next to a one-HP target. The fixtures adjust the leader's attack, agility and later level and HP, the wards in stages 4 and 7, encounter state in stages 6 and 7 and the transformation in stage 9. The ending starts from the prepared stage 14 battle. It includes the epilogue, credits and a click back to the title. These cases do not establish a continuous unedited campaign.

## Additional cases

The suite branches from the original autosave for each stage. Twenty-two battle replays vary the party member, opponent, weapon and attack distance. They give the opponent enough HP to counterattack. Fourteen replays end the first turn and check the incremented turn number in the game's next autosave. Stage 1 also runs through a second enemy turn, reloads the result with General MIDI, and tests the title return after losing the leader in a separate battle.

The map cases place the leader next to an event hex and select Move. They cover the stage 5 mountain pass, the island in stage 6, both sides of the stage 9 guard condition, the paired switches in stage 11, its last door without the key and six triggers on the stage 13 map. All of these start with a normal load. No test enters a guest address directly.

## Coverage

Save-based verification is **Complete** on Windows x64. The first Windows x64 run reached 2,907 of 16,100 blocks (18.06%) across three gameplay replays. DOS comparisons reached all 16,100 in 7,572 paths. No special entries or exclusions.

The second run added one prepared save per stage through the ending and returned to the title. Its 17 replays reached 5,735 blocks (35.62%). The same 7,572 comparisons covered all 16,100 blocks.

Adding settings, map, shop, inventory, battle and enemy turn cases brought gameplay to 8,621 of 16,100 blocks (53.55%) in 61 replays. All 16,100 also passed DOS comparison.

The fourth run reached 9,307 blocks (57.81%) in 80 gameplay replays. FMP3 reached 608 of 1,149 and FSMAIN reached 8,699 of 14,951. The 7,572 DOS comparison paths covered all 16,100 blocks. No special entries or exclusions.

The regular release build passed the same 80 replays in fresh directories. Its ordered inventory matched the coverage build. SHA-256 comparisons matched all 62 retained frames and 29 save and index files. The DOS comparisons check short paths from matching register and memory states. Their union with gameplay is 16,100 of 16,100 (100%). This measures block coverage, not every possible program state.

### Remaining gameplay gaps

The runs used DOS Ports base `1bcf48b4b4ef2a53450a5c194b4171c3db0d6d55` on Windows x64 and pcrecomp `f32e9a498fea50891485f508960c3277ffc1b978`. The original run's ordered inventory, bitmaps, missing addresses and DOS path reports are in `.work/fs1/coverage-8jgnx3hr/`. Each new coverage run creates its own directory.

| Area | Examples of missed CS:IP | What the replays established and what remains |
| --- | --- | --- |
| FMP3, module 0 | 0700:0308, 0700:3A5F, 0700:4130, 0700:474D | The title, battles, map changes and ending drive FM playback. A later load uses General MIDI. The remaining commands depend on the encoded scores, timer state, driver switches and device setup. A save cannot select arbitrary driver commands. |
| Runtime and DOS services | 1000:003E, 13F7:000D, 13F7:02A7, 3846:0230, 386D:0002, 38EF:0004 | Startup, slot writes, cold loads and clean exit exercise the installed edition. Missing-index retries, fatal cleanup, runtime diagnostics and low-memory alternatives would require removing files, changing the machine or invalidating the installation. |
| Display, menu, mouse and audio | 1000:0CBF, 149E:0C1F, 15A9:041D, 1627:2260, 1C91:098F, 1E9B:05FA, 1F4F:00B8, 1F94:088A | The tests change the four preferences, pan and zoom, inspect a roster, enter help, save and resume with different devices. Further branches involve clipping, individual pixel masks, cancelled prompts, pointer edges, missing resources and interrupt timing. Exact register and latch states do not persist in the saves. |
| Orders, AI and items | 18F1:0BDB, 19B6:0B5B, 1B05:11CD, 1DB2:035B, 3733:0E77 | The suite covers full enemy turns on every map, repeated attacks, defeat, healing and a gold boundary. Other paths depend on exact terrain, formations, AI searches, inventory combinations and random results. The longer stage 1 run covers three enemies reaching the party. It does not establish every later turn or item combination. |
| Campaign events and ending | 2097:0481, 222B:02DC, 22C9:0120, 2307:00F1, 2345:0207, 2377:0176, 23A8:0387, 2402:0729, 24C5:0597, 254A:00A8, 21EE:0218 | The final-turn saves, event hexes and paired plates exercise both sides of several guards. Some recruitment, rescue and ward branches require a particular surviving party and earlier event order. The prepared route does not supply all those histories. Editing a branch flag alone can leave the script searching for an absent unit. The credits run continued through the terminal click and title return. |
| Combat and effects | 25E7:0331, 26FF:10CF, 2895:0D9A, 2D23:0720, 2FB0:0465, 31F5:10D1, 357F:0A5B | The stage battles and additional melee, ranged and magic pairings cover hit, counterattack, loss and victory. Much of the remaining code belongs to animation callbacks. The game selects them by character form, weapon, range, side, hit result and sequence position. A saved formation cannot resume partway through an attack. Unseen combinations and incidental animation branches remain unverified. |

The scope is the supplied `FS.BAT` edition. Other platforms, additional hardware profiles, the standalone opening and an uninterrupted playthrough have not been verified.

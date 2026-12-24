# Farland Story II

## Controls

Use the left mouse button to choose a command, advance dialogue, select a unit or confirm a tile. Right-click to cancel or open the field menu. The title offers a new game, load and a second menu with music, settings and exit. A new game offers the side story starting at Stage 1 and the main story starting at Stage 4.

To save, right-click on the field, choose 系統指令 and 儲存進度, select a slot and confirm. Choose 讀取進度 at the title to resume. Slots 1 through 14 use `SAVE00.DAT` through `SAVE13.DAT`. The game also writes `SAVE14.DAT` automatically, including at the end of a turn. Keep `SAVEFS.IDX` with the data files. A game exit from the field returns to the title. Use 次頁選單 and 遊戲結束 to quit.

## Supported installation

`PLAY.BAT` starts XCSTR, MIMIC and FSMAIN, then removes the resident programs. FSMAIN contains both the field and animated battle code. The separate `BTL3.EXE` is not in this launch path. This port targets the installed, unpacked files and the supplied Sound Blaster configuration. The generator checks SHA-256 before using either program's offsets.

| File | SHA-256 |
| --- | --- |
| FSMAIN.EXE | `251a69f14102f312dfd14ec45f9cf8c3eaf6d118c78571399baa8dd9d68fc779` |
| CTMIDI.DRV | `5c2141fac122770fd14318c6b9ed1e81d75cdc25071b6ebe81902c2b91715a0f` |

- Module 0 loads the Borland MZ at `0400:0000`. The segment in the startup MOV selects DGROUP at `39BA`. The relocated stage and combat callbacks start at offsets `148C` and `39D4`. Discovery includes the mouse callback, DSP IRQ, startup and termination tables and four sparse jump tables. The processor probe models the reserved FLAGS bits and AC test.
- Module 1 translates CTMIDI at a nominal `5000:0000`. The original loader reads the driver and publishes its actual segment at `39BA:4852`. Only the dispatcher page lookup uses the nominal base. The timer handler at offset `0103` and the MIDI command handlers run with the original registers and memory. A port-specific read of bit 4 at I/O port `61h` lets the driver's initialization delay observe refresh transitions.
- XCSTR's INT 10h/1800h reads 15-row Latin and Big5 glyphs from `MAPCHIP3.GEM` through `MAPCHIP5.GEM`. The host caches these files. A read past EOF leaves the glyph bytes in place, as in the DOS file path. The main prologue makes such a request during a text transition. The BIOS data area supplies the VGA CRTC port for switching between the two 640 by 400 pages.
- The MIMIC services resolve logical drives to files beside the executable. DOS opens the resources directly. INT D3h handles file size queries and save writes. Only the fifteen named save files and index are writable. The port requires the supplied local files and does not handle packed disks, alternative sound setup programs or CD music.

## Coverage

Save-based verification is **Complete** on Windows x86-64.

The Windows x86-64 survey used DOS Ports base `1bcf48b4b4ef2a53450a5c194b4171c3db0d6d55` and unchanged pcrecomp `f32e9a498fea50891485f508960c3277ffc1b978`. No other platform was tested. Use the same directory as the build command with `--test`, `--verify --coverage` or `--verify`.

The tests use copies of the supplied saves. The first slot is Stage 1 and the last is Stage 4. The first fourteen records initially share the same contents. The smoke test saves to slot 2, verifies the save state and date, exits to DOS, then reloads in a fresh process. The full suite uses deterministic mouse events, frame digests and file and audio traces. The first four replays reached 3,257 blocks. Adding the tactical scenarios and ending brought 66 replays to 9,068 blocks.

The expanded suite added shop, inventory, treasure and stage transition checks. It reached 9,679 blocks (50.40%) in 96 normal replays. All 19,206 blocks passed the independent DOS comparison.

| Module | Gameplay | Special entries | DOS comparisons | Union | Eligible |
| --- | ---: | ---: | ---: | ---: | ---: |
| FSMAIN | 9,128 | 0 | 18,278 | 18,278 | 18,278 |
| CTMIDI | 551 | 0 | 928 | 928 | 928 |
| Total | 9,679 | 0 | 19,206 | 19,206 | 19,206 |

There were no exclusions. The DOS checker recorded 8,967 paths and 75,196 block visits. The retained local evidence in `.work/fs2/coverage-tw4cu03l/` includes the ordered inventory, 96 replay bitmaps, block and path reports, `uncovered.md` and `summary.csv`. The inventory SHA-256 is `c4229419c1724780c8dc7a327e3e2fc582832776d670e3c49bc7098ae0434b20`.

A separate run without counters matched all 151 frame checkpoints in order. The final smoke and campaign traces matched byte for byte. All 58 frame files still present after reuse of the replay directories also matched byte for byte. The standalone smoke test passed again with counters off. The two full runs are recorded locally in `.work/fs2/cov5.log` and `.work/fs2/release.log`.

### Preparing the saves

`SAVEFS.IDX` has fifteen 14-byte entries. Each 16,234-byte save starts with a 38-byte header that includes camera coordinates, zero-based stage and gold. The map at byte 38 has a 48-byte header and 80-byte tile rows. The 62 unit records at byte 6486 have a 50-byte stride. Twelve item and quantity pairs start at byte 9586. The 80 by 80 occupancy grid at byte 9634 mirrors the unit coordinates. The final 200 bytes store chest data.

The suite uses normal title loads for all prepared saves. It moves units in both tables, assembles small encounters from the installation's MAP and UNT files and varies HP, experience, items and gold. Each replay starts from an independent situation. Selected checks cover all eleven opening allies, ranged and melee attacks, the enemy turn, defeat, leveling up, shop prices just below and at the purchase amount, weapon exchange, the two opening sequences and map changes.

The ending case starts on Stage 14 immediately before attacking the final boss at one HP. It supplies all fourteen party records for the seven statistics panels. The replay continues through the epilogue, credits and return to the TGL logo. The DOS comparison separately runs the compiled dispatchers against the relocated 16-bit code from matching states, including registers, defined flags, memory, I/O and control flow.

### Remaining gameplay gaps

The 9,527 gaps below are grouped by the segment of each emitted block. The DOS path comparison covers these separately.

| Group | Gaps | Representative addresses and limits |
| --- | ---: | --- |
| Battle dispatch and animation | 5,095 | Segments 1E6C through 2F56 and 343B through 3609. Branches at `1E6C:115B`, `202E:15FC`, `268D:0F60` and `343B:0D1A` depend on the actor, weapon, animation phase and opponent reaction. The suite tried all eleven starting allies, one- and two-tile attacks, normal and simplified battles, retaliation, both sides winning, one-HP enemies and a level-up. Repeated hits select the same phases. Many combinations of class, equipment, range and response cannot be selected independently from a save. Animation counters are transient. |
| Stage callbacks | 672 | Segment 1AF0 and segments 3169 through 3436. Examples include `1AF0:02BF`, `328D:0231`, `3352:0200` and `33D3:01BB`. Both new-game branches, a Stage 1 victory, individual maps, selected last-enemy defeats and the ending exercise different callbacks. Other branches require earlier recruitment, particular units or objective flags at a particular turn. The installed saves represent only two distinct campaign histories. The combat fixtures cannot establish every predecessor history, and guessing the script state could create impossible events. |
| Borland runtime, driver loader and support libraries | 1,397 | Segment 0400 and segments 378A through 3908. The successful cold boots, reload, exit and music menu use the same CPU, memory layout and driver. Alternate initialization at `0400:0067`, library callbacks such as `0400:2725`, the failed driver search at `378A:004C` and its diagnostic output at `37EB:002A` depend on different runtime inputs or missing files. Normal saves do not replace the executable, environment or driver. |
| Other field, interface and host-service code | 1,986 | Remaining module 0 segments. Map scroll, movement, roster, help, inventory use and exchange, the chest, and shop tests at 99/100 and 2699/2700 Gold exercise the user-facing branches. Examples of remaining conditions include terrain-specific actions at `0E74:0F44`, unit-specific events at `0F90:0D8C`, alternate item handling at `1119:0040`, the stat clamp at `3021:0B26` and the ending's special weapon display at `1BF2:065A`. Legal combinations depend on campaign progression and class. The complete installation also avoids configuration fallback at `09E3:003B`, save error exits at `198A:079D` and alternate interrupt conditions at `1BAD:0024`. |
| CTMIDI | 377 | The title, music menu, maps and battles drive the Sound Blaster API and timer. Other driver requests, out-of-range commands at `5000:00E1`, timing branches such as `5000:014F` and unused MIDI handlers such as `5000:0CB2` depend on the client and the event streams. The game supplies a fixed driver configuration and tracks. Replacing the driver, injecting MIDI events or forcing the IRQ state would no longer test the installed game through its menus. |

The result is a save-based survey on this host. A continuous playthrough, every optional recruitment and weapon outcome, damaged installations, physical audio hardware and other platforms remain untested.

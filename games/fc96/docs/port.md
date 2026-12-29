# FC96 port notes

## Original installation

The tested DOS installation contains `PLAY.BAT`, which loads a mouse driver and runs `FC96.COM`. The launcher runs `INITMEM.COM`, checks memory with `TESTMEM.EXE`, clears the screen, then runs `START.EXE`, `TITLE.EXE` and `FOOTBALL.EXE`. The host supplies the mouse and XMS and follows the successful launch sequence directly. The installer, shell and memory test are not part of the compiled inventory.

[The generator](../generate.py) checks the following revisions before decoding any fixed offsets.

| Module | File | SHA-256 |
| --- | --- | --- |
| 0 | `INITMEM.COM` | `30ef81df2b452bd1d1a398f9ea922436f7bde0356e38f956b4635663a149ea14` |
| 1 | `START.EXE` | `fa787ab5232fb166be06f15fc9ecaaa27ebef55e8ee444add484ae623ed82fa7` |
| 2 | `TITLE.EXE` | `4def024edaf17e6178fe8db3197597cbe34607f78ccdfb9dfeac878bd305b03f` |
| 3 | `FOOTBALL.EXE` | `27bd508378a3bdab9a04810b62d5192de89aa9e5bf66b98c24e79016b6e9f283` |

The COM file starts at `0200:0100`. Its timer and FM interrupt vectors stay resident across the three relocated MZ images at `0400:0000`. The driver changes its first delta-time reader at `0200:0C8D` into a return and writes the immediate at `0200:0DF3` to enable playback. Both changes are read from guest memory. The programs use Borland initialization and exit records, software floating point and stack-generated interrupt calls. Discovery also follows the FLIC decoder methods, interrupt handlers and menu callbacks. There is no runtime instruction decoder.

`START` plays `GAMERES/TCZ.LIB` in mode 13h. The other two images use VBE mode 101h with a 64 KiB bank at A000h. `GAMEBMP`, `GAMEVIEW`, `GAMEDOC` and `GAMERES` supply the pictures, gameplay data, help, input tables and fonts. Fixed-width DOS names are trimmed before the extension. The host supports resizing XMS buffers when opening dialogs.

The FM driver plays the supplied CMF through OPL. The supplied `GAMERES/VOICE.DRV` checks for an external `CTMMSYS$` device that the installation lacks. The host implements the game's CT-VOICE far calls and the one-byte ADC probe. The looping unsigned mono crowd sample from `GAMEVOC/DIGI.VOC` uses the shared Sound Blaster mixer. This is specific to the shipped assets and driver interface.

## Controls and saves

Wait for the animated logo. Press Esc during the title sequence to reach the menu sooner. Select a highlighted command with Enter or click it. The initial menu also accepts the arrow keys. To take over a team, open the first name field, type a syllable in full pinyin, and press the digit shown beside the desired character. Confirm the name, move right, press Enter and choose the existing club option. Select a team and confirm the player list. The city and club fields can also be filled in separately for a new club.

The computer icon at the lower right opens system settings. The red disk saves and the green disk loads. The door returns to the main menu. Esc there opens the exit credits. Press a key when the credits have finished fading in. Use the two players at middle right to start a match or hand control to the next manager. Click a team during play to change the lineup. Right-clicking a player or sponsor opens additional actions.

Only slots `GAMESAVE/FC96SAVE.A` through `.L` are writable. An empty slot can produce a failed read in the trace. Tests start with empty save directories, create slot A in the game and copy it to separate replay directories. They never read or modify the player's saves.

## Coverage

Save-based verification is **Complete** on Windows x64. DOS Ports base `ceec679` uses the pinned pcrecomp `f682cc3e0baff31f9bbf730afae43e762eef4c7c`. Run both commands from the repository root.

```powershell
.\build.cmd fc96 --game "D:\DOS\FC96" --verify --coverage
.\build.cmd fc96 --game "D:\DOS\FC96" --verify
```

The [smoke test](../tests/smoke.py) starts a Shanghai career, saves on 7 April 1996, exits through the credits, then launches a fresh process and loads through the menu. The [survey](../tests/verify.py) checks frame digests and audio from normal starts. The [DOS comparisons](../tests/path_cases.py) run the compiled blocks and original instructions with the same register and memory fixtures. The 34 exclusions are the two hardware coprocessor probes at `0400:0397–03E7` in TITLE and FOOTBALL. The environment selects Borland software math with `87=N` and the BIOS reports no coprocessor.

The initial 17 normal replays reached 12,082 of 20,089 eligible blocks (60.14%). All 20,089 passed DOS path comparison. No special entries. The baseline covers both the full title and early dismissal, a five-star custom club, two managers, a match with an injury and a claim, three rounds with effects disabled, stadium projects with sufficient and insufficient cash, training, tactics, transfers, reports and linked help pages. The follow-up adds later rounds, transfer bids, contract renewal and end-of-season results.

The final 24 normal replays added 792 blocks and retained all previous hits. There were no special entries. Across 8,787 short DOS paths, the checker compared every eligible block (79,877 visits). It compares branches, registers, defined flags, memory and port activity, independent of the gameplay replays.

| Program | Gameplay | DOS comparisons | Union | Eligible |
| --- | ---: | ---: | ---: | ---: |
| INITMEM | 367 | 562 | 562 | 562 |
| START | 632 | 1,104 | 1,104 | 1,104 |
| TITLE | 1,635 | 3,257 | 3,257 | 3,257 |
| FOOTBALL | 10,240 | 15,166 | 15,166 | 15,166 |
| Total | 12,874 (64.08%) | 20,089 | 20,089 (100%) | 20,089 |

The local baseline is under `.work/fc96/coverage-73hc8kso/`. The final evidence in `.work/fc96/coverage-i4_hhrlx/` includes the ordered inventory, per-replay bitmaps, path and block reports, summary, remaining addresses and source snapshot. These files are ignored by Git.

Both verification commands passed. The regular build matched all 66 shared frame checks (16 hexadecimal SHA-256 digits). The two runs also matched byte for byte on 65 retained frames and 16 save files. The coverage continuation reuses the April frame number 16600 after the June load, so the April comparison for that checkpoint uses the logged digest. The ordered inventories matched. Repeating generation reproduced all four translated units, the image table and the block inventory byte for byte.

### League and transfer survey

The longer survey keeps all saves inside the replay directories. In the coverage run, Shanghai saves to B on 28 April, cold loads to inspect the populated scorers and transfer lists, then plays six more fixtures and saves to C on 9 June. Another fresh launch loads C, crosses the summer break and reaches the round 17 lineup warning. The regular run repeats the April market and scoring checks. The June save and longer second half are coverage-only. Each April or June slot is written by the original game code. The two-manager test separately lists a player in Shanghai and places a bid from Beijing.

The **prepared season ending** starts before the last fixture on 10 November 1996. It copies the first Shanghai save, sets the signed word at file offset `0x3F` to 20 and updates the month and day in the displayed date. The normal saves at rounds 1, 4 and 10 have values −1, 2 and 8 there. The game advances the round on load and compares the season counter with 22 at `1149:34D1`. The length and other records are unchanged. The game accepts this slot through its ordinary load menu. Earlier results are not simulated, so the award values do not represent a full season. The replay checks round 22, the end-of-season screen, the awards, a player record and a successful pay negotiation in April 1997.

### Remaining gameplay gaps

The counts use the union of the retained replays. Independent DOS comparisons do not count as gameplay. Each region below groups related branches from `uncovered.md`. Addresses are representative.

| Module and region | What the suite exercised and what remains |
| --- | --- |
| 0, `0200:0B6F`, `0200:1448`, `0200:1D22` | Cold starts, FM playback, pause and restart exercise the driver with the installed board settings and CMF events. Other MIDI controllers, alternate interrupt vectors, removal switches and hardware errors require different driver input or hardware. |
| 1, `0400:006D`, `06DB:03E1`, `075A:07CA` | The complete logo plays from TCZ.LIB. Unused frame types and file, allocation or format errors require different animation data or a failed load. There is no save input in this program. |
| 2, `0AD1:0025`, `0DB3:0015`, `10B7:041A` | Replays let the credits play or dismiss them early. File and display fallbacks, raw mouse handling and failed DSP detection are independent of career data. |
| 1–3, `0400:006D` and runtime library, 2 `1159:0012` and 3 `3FBE:0012` | Setup, strings, file I/O, salaries, finance and fades use Borland CRT and software math. Alternate environment sizes, exceptional values, unsupported formats and arithmetic errors generally need machine or operand fixtures. |
| 3, `1ACE:0188`, `32AA:0009`, `34A3:0014`, `3585:002C` | The survey covers pinyin, new and existing clubs, one and two managers, hardest difficulty, save selection, empty slots and help links. Further input-method paging, list positions, duplicate names and alternate text layouts depend on the exact text and roster. Missing, malformed or truncated files are outside the valid-save survey. |
| 3, `2137:0606`, `2410:008E`, `276A:0131`, `2FA5:000A` | Tried low and high construction budgets, insurance, advertising, individual player actions, transfer offers from one or two managers and salary renewal. Other bidders, retirement, refusals and insolvency depend on contract histories, funds and AI decisions. Changing one balance alone does not recreate these histories. |
| 3, `0A6A:0515`, `0E5F:0143`, `1149:021B`, `16AA:01DE`, `1FD0:060A`, `2A92:0022`, `2CF0:0006` | Tested starting tactics, training, substitutions, injury and halftime stoppages, animated and text matches, reports, two fixtures at once and season rollover. The June continuation reached a lineup with too few eligible players in round 17. Repeated dismissals returned to lineup selection. Different injuries, suspensions, fixtures, relegation and multi-year financial results require a different campaign history. No uninterrupted championship or multiple complete seasons are claimed. |
| 3, `3699:0016`, `38E6:0051`, `3B2A:006E`, `3C79:001C`, `3F1C:0012` | The modal save, match and management screens exercise XMS growth, VBE banking, input and audio. The remaining device probes, failed allocations, unsupported display modes and file errors cannot be selected from a normal save on this host. |

Only Windows x64 was tested. No shared runtime or pcrecomp changes were needed. The driver writes, menu callbacks, graphics and save layout are specific to this revision.

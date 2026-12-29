# Jagged Alliance for DOS Ports

## Supported installation

This port targets the Chinese DOS release. The program identifies itself as release 1.13 (15 May 1995) and Chinese version 1.1 (28 September 1995). The SHA-256 of `JA.EXE` is `e4338ef68fb085ded94bd33c236ec4a2a2c74029d34fbfd1c7272a4bdb36ffb6`. The [generator](../generate.py) verifies that digest. The [sprite compiler](../sprites.py) verifies eleven additional files in `DAT`.

`JAVM.BAT` sets `DOS4GVM=@ja.vmc` and starts `JA.EXE`. The desktop build uses the relocated LE program directly. It does not invoke the DOS extender, swap utility, sound setup or DOS drivers. Keep `CD.ROM` (drive C in this installation), `SOUND.CFG`, the three JA fonts, the three PCX files and the `DAT`, `EDT`, `FX`, `MISC` and `SNDS` directories next to the new executable. The supplied files show the two publisher screens and the title. They do not include the optional `INTRO\SAT.DAT` or a full set of CD speech directories. Some lines have Chinese text only.

## Play and save

- Start `JaggedAlliance.exe` in a writable copy of the installation. Keep `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` beside it. Run `JaggedAlliance.exe --licenses` to print the notices.
- Wait for the main menu or press Esc at the publisher screens. Choose a new campaign, select the difficulty and weapon setting, then use the computer on the desk to recruit mercenaries. Use the bed to start the next day. Select the destination on the planning map and confirm the deployment.
- In the office, use the upper part of the wall calendar to save and the lower part to load. Enter a slot name and press Enter. Choose the second item on the main menu to return to the office.
- On the tactical screen, click a destination and confirm the move. Right-click a target to aim. Scroll at the edge of the screen. Page Down opens the overview from the initial view. Right-click the overview to recenter. Page Up cycles back through the tactical views.
- Use the tactical options panel to save. Accept the resume prompt on the next launch. The port allows writes to `GAME0.SAV` through `GAME9.SAV`, `QUICK.SAV`, `DAY.SAV`, `OFFICE.SAV`, `SECnn.TMP` and `REPLAY.REC`. The game replaces its working saves as the campaign advances. Keep a backup of existing saves before using a shared installation.

## Translation and host

The Watcom LE image has base `00400000`, entry `00467A98` and stack `00797FB0`. The generator lifts 155,196 instructions in 37,867 blocks. Roots include relocated function and switch pointers, stack frames, the INT table at `0048B10E`, keyboard IRQ `00477FC9`, mouse callback `00468F28`, critical error handler `004697E8` and three timer callbacks. The call at `0049015D` passes the following table address through the stack. Its target pops that address into EDI.

The indirect call at `00450BBC` draws tiles and small items. The loader at `00450CE6` strips a count and relocates the resource offsets. At build time the sprite compiler converts the straight-line stores and row advances into 1,074 scanline layouts. Native code copies the immediate color bytes from the loaded asset and reproduces the final EDI, arithmetic flags and return. There is no runtime x86 decoder. Entry 183 of the live tile table distinguishes ten overlays that occupy the same address range. Each has 1,293 procedures followed by 34 raw images. The 118 procedures in `SINV.DAT` use a separate range. The coverage inventory counts each procedure in its own module.

The 320 × 200 display uses the 70 Hz host clock. The wait at `004693CE` also needs bit 0 of VGA port 3DAh to change within a frame. The port approximates horizontal blanking. Mouse clipping preserves the original coordinates within panels. The keyboard adapter supplies the extended navigation prefix expected by JA. The Miles adapter delivers the original timer callbacks, mixes unsigned mono PCM including alternating streaming buffers, and selects tracks from the game's XMIDI files. Beat position, device timing, volume changes and FM timbres are approximate. Tests check activity and game outcomes. They do not compare waveforms or test physical sound cards.

## Reproduction

From the repository root on Windows x64, run these commands one at a time.

```powershell
.\build.cmd ja --game "D:\DOS\JA" --test
.\build.cmd ja --game "D:\DOS\JA" --verify --coverage
.\build.cmd ja --game "D:\DOS\JA" --verify
```

The [test suite](../tests/verify.py) copies the resources into isolated directories under `.work/ja/`. It uses a deterministic clock, checks BMP frames and saved fields, and never imports the installation's existing saves. The [reference checker](../tests/paths.py) executes each block with independent native and Unicorn state, comparing the next EIP, registers, defined flags, memory writes and I/O events. It restores interrupt frames and supplies valid divisors where the generic state faults. For each overlaid tileset it reloads the original bytes and invalidates the previous reference translations.

## Saved positions

- The first campaign recruits Gary, saves a named slot, exits to DOS and restarts. The test checks the slot against the game's overnight record and opens it through the calendar. In sector 60 the 103,732-byte quick save reproduces the pre-exit screen in another process. A separate replay takes Gary west to sector 59, fires at a sentry and advances enemy turns until Gary falls.
- The office save includes a 28-byte header, eight 512-byte actor records, sixty 90-byte profiles, sixty 9-byte map records and sixty 177-byte sector records. The first day starts with a 21,896-byte save. After the first debriefing the 39,976-byte record includes sector data. Loading it from a calendar slot restores sector 60 and gives the choice of accepting or declining Elio on day two.
- [Deployment tests](../tests/campaign.py) give the player control of sectors 2–59 in a copy of the calendar save, clear enemy counts, set the garrisons and update the captured sector count. Sector 1 uses a separate all-friendly map. The tests select destinations through the planning screen. The [sector checksums](../tests/sectors.txt) cover the deployment, edge scrolling, overview and recentered view for each sector from 2 through 59 in order.
- [Payroll tests](../tests/outcomes.py) change the balance at offset `50F0` to 594, 595 or 596. A cost of 595 blocks the first deployment and leaves balances of zero and one in the other two day saves.
- The tactical record has a two-byte header and 48 actors. The campaign state starts at offset `A0B2`. The evening cases set the clock at state offset `154` to 18:59, 719 minutes after the start. The victory case begins in sector 1 after the objective, with state byte `122` set to 2 and the dword at `68` cleared. The loss case begins in sector 60 with the plague flag at `AA` set and no surviving trees in the home sector. The game loads these saves normally, resolves the day and plays the appropriate ending. Neither test establishes a continuous playthrough.

## Coverage

**Save-based verification is Complete on Windows x64.** The [game table](../../../README.md) reports the final run. Testing used DOS Ports base `2c8158a10c39b95fcf93ce9d5cc5e2d41052e2f6` and the pinned pcrecomp revision `f682cc3e0baff31f9bbf730afae43e762eef4c7c`. No other host was tested.

| Windows x64 batch | Replays | Gameplay | Eligible | Gameplay coverage |
| --- | ---: | ---: | ---: | ---: |
| Calendar save, cold load and deployment | 3 | 6,763 | 50,915 | 13.28% |
| Quick save, sector survey and combat | 65 | 15,191 | 50,915 | 29.84% |
| Payroll, equipment, debriefing and endings | 78 | 17,151 | 50,915 | 33.69% |
| Unattended startup, squad, overviews and day two | 83 | 20,501 | 50,915 | 40.27% |

The last run reached 14,917 of 37,867 JA blocks, 5,582 of 12,930 tile procedures and 2 of 118 small item procedures. It had zero special entries and zero exclusions. All 50,915 eligible blocks matched x86 reference states, giving 50,915 in the union (100%). This measures individual block comparisons and the observed gameplay paths. It does not establish that every game state works.

The final local evidence is in `.work/ja/coverage-qh12bqih/`. It contains the ordered block inventory, 83 gameplay bitmaps, `probes.tsv`, `summary.csv` and `uncovered.md`. The regular build reproduced the generated files and ordered block list. Across 80 isolated directories per build, 357 frame files, 228 save files including copies, 80 final traces, 73 replay records and 12 temporary sector files matched by SHA-256. `.work/ja/compared.json` records the comparison. The two launcher logs are `final-coverage.log` and `final-release.log`.

### Remaining gameplay gaps

These counts group the 30,414 entries in the final gameplay gap list. Addresses are hexadecimal linear offsets in the named module. All groups remain in the denominator.

| JA range | Missed | Conditions, attempts and limits |
| --- | ---: | --- |
| 400000–4139FF | 3,061 | The tactical loop has separate keyboard, actor, item and path branches at 4040CE, 40701F, 40C8CA and 40FE63. The tests deploy one and two mercenaries, cross a sector boundary, shoot and wait through repeated counterattacks. Further branches depend on obstruction, stance, equipment, wounds and the sequence of AI moves. A change of destination alone cannot recreate those positions. |
| 413A00–417FFF | 370 | Late-hour checks at 413A79 and candidate logic at 414AE9 and 4150E1 depend on team and profile state. The suite includes a refusal, successful hires, a harder start and the last minute of the day. It cannot reproduce every combination of prior service, reputation and contract changes from the new-game roster. |
| 418000–41F34F | 933 | The camera and conversation code at 419A7C, 41AE56 and 41D73E depends on the starting view, specific speakers and available samples. Edge scrolling, Page Down, right-click recentering, Page Up, recruitment and both Elio replies cover common transitions. Some referenced speech directories are absent in this installation. |
| 41F350–427FFF | 618 | The sector and save branches at 41F5BA, 4226FE and 426400 depend on pending objectives and prior sector records. The quick save and day-two calendar case exercise both record formats. More combinations need a history of changed sectors, inhabitants and items that a control flag alone cannot supply. |
| 428000–42FFFF | 990 | Actor selection and item handling at 4282A1, 42B641 and 42D3DE depend on the selected unit, animation state, item and target. The tests cover inventory inspection, moving equipment and firing. Rare interactions need matching equipment, damage and target state at the same time. |
| 430000–439FFF | 2,217 | 43049C, 434BA8, 4363AD and 4383B3 include conditional file removal, roster handling and strategic updates. Calendar and quick loads, payroll checks, army control changes and day two exercise the ordinary cases. Prepared control of an area does not reconstruct the order of raids, losses, guards and previous-day orders. |
| 43A000–447FFF | 2,349 | Planning, finances and inventory include 43DF83, 440CA1, 444440 and 445D6A. Tests check balances one below, at and one above the daily cost, the guide and alternate equipment. The remaining combinations depend on resource production, local workers and accumulated equipment across days. |
| 448000–44FFFF | 772 | Settings and office paths at 4480C5, 4484F2, 44A67E and 44C48E include device-dependent choices and alternative calendar states. The suite changes settings, abandons a session, uses both save menus, exits and restarts. Additional driver configurations and failed writes require changing the environment. |
| 450000–45A63F | 1,516 | File and action helpers at 450C20, 451247, 452371 and 456D24 depend on alternate file locations, item conditions and target attributes. Trying all maps and different squads does not supply missing assets or every combination of actor skills and object state. |
| 45A640–45E197 | 375 | The movie and Miles wrappers at 45B356, 45BB60 and 45CEBF depend on the encoded stream, buffer timing and audio device. Both finales play from the installed data. The missing optional intro and other sound configurations cannot be selected with a save. |
| 45E198–467A97 | 1,973 | 45FC88, 4603E1, 461C6A and 4660B8 include other loss, quest and debriefing paths. The suite tests an ordinary sunset, a tree-loss ending and the victory presentation. Another loss needs the home sector to fall. Individual quests depend on actors, prior decisions and timers that the prepared endings deliberately leave unchanged. |
| 467A98–46993B | 124 | Startup and mouse branches such as 467B98, 4689A2 and 46936C depend on DOS memory, driver responses and event masks. The normal startup, menus and tactical panels use the same flat memory and mouse configuration in every replay. |
| 46993C–477F97 | 2,505 | The conversion tables at 469D3C and actor logic at 46E68D, 46F2DA and 474B7B depend on sample formats and specific actor events. The sector 1 save starts after the final objective. It does not re-enact the encounter or the movement and combat leading to it. |
| 477F98–47C601 | 372 | 47800E, 4785EC and 47B55B cover keyboard states and Watcom services. Named saves, navigation keys and mouse input do not generate every keyboard controller response or file error. |
| 47C602–490282 | 4,775 | The host handles the Miles calls, including 47C602 and 480575. The linked driver paths and Watcom runtime cases at 4884A0 and 48F655 depend on driver installation, interrupts and numerical inputs. The isolated probes exercise these without requiring DOS drivers at runtime. |
| TILES0–9 | 7,348 | The same address, for example 507864, can belong to a different procedure in each overlay. All sixty sector destinations, their terrain, the normal camera, overview and recentering select a subset. Other records need particular tile combinations, visibility, destructible scenery or map contents. A save cannot freely choose the original terrain indices. |
| SINV | 116 | 504580, 5045A0 and 5045E0 are examples of small on-map item drawings. The inventory panel uses different art. Seeing these records requires the corresponding world items in visible cells, including rare drops. Swapping inventory slots and surveying the starting maps do not place them there. |

No shared toolchain change was required. The scanline layouts, overlay discriminator and callback addresses are specific to this release.

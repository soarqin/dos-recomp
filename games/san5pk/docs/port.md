# SAN5PK port notes

## Playing

Start San5pkNative.exe beside the data files. Press Enter during the opening or let it loop.
The main menu offers a new campaign, saved campaigns, officer registration, duels,
treasure registration and conversion of older saves. Left-click to select, right-click
to go back. In the campaign use 功能 to save, load, edit or quit and 休息 to end a turn.
F11 or Alt+Enter toggles fullscreen. Use --licenses for third-party notices.

Keep a separate copy of the writable files. SAVEDATA.S5P holds the Power Up Kit
campaigns. SAVEDATA.S5 is the earlier format. NBDATA.S5 and NIDATA.S5 hold custom
officers and items. MAIN writes ENDDATA.S5 for END. SWAPFILE.S5 is temporary storage.

## Supported input

This is the Traditional Chinese 800×600 version from PLAY586.BAT, with the program
hashes in [generate.py](../generate.py). MAIN.EXE is 825,784 bytes with SHA-256
`1996fad66ebf9d19bf1cd449ffd9c8ebbba1e083bf367b47e28efe6ebfef0ecd`.
The 640×480 SAN5.COM launcher, installers, Windows tools and other revisions are
outside the tested configuration. Always use --game with the original directory.

| Module | Original program | Segment | Role |
| --- | --- | --- | --- |
| 0 | SAN586.COM | 0200 | Shell and INT 65h |
| 1 | TIMERPC.COM | 0300 | PIT and IRQ0 callbacks |
| 2 | TSRMAN.COM | 0390 | INT 2Fh driver registry |
| 3 | BGMSEQ.COM | 0400 | Sequencer |
| 4 | FMOPL2.COM | 0590 | FM sound driver |
| 5 | GRP600C.EXE | 06C0 | Planar video and INT 33h mouse chain |
| 6 | OPEN.EXE | 0D40 | Opening and title |
| 7 | MAIN.EXE | 0D40 | Campaign, editors and battles |
| 8 | END.EXE | 0D40 | Ending and credits |

All nine programs are translated to C before compilation. The shell installs module 2
before module 1. Each child shares the resident drivers. The graphics and process
managers run again on removal and need their saved vectors preserved across EXEC.

The MAIN overlay manager originally enters at relative 1400:0BE5. Static dispatch
starts the CRT at 0D40:1F7C. The 1,021 six-byte INT 3Fh entries point into 47
Microsoft LINK overlays starting at dispatch segment 7000. Only the resident image
occupies guest RAM. The generator resolves table jumps before lifting and stages
inline MSEM87 operands at D000 with a return at offset 8. The verification suite
runs the original 1400:07CA resolver over every entry and compares the overlay
number and offset with the linked jump. Unicorn is used only for tests.

The supplied CDX.EXE exposes the installation directory as a logical CD drive.
The port maps the game's A:, C: and D: names to local files, models the directory
drive's MSCDEX calls and continues at the drive lookup past the unconditional
insert-disc message. It supplies no audio tracks. OPEN, MAIN and END select the
installed FM driver. BGMSEQ keeps the game's timing and reads the original music.
The available TIMB chunks contain OPNA and SSGx data. FMOPL2 expects OPL2, so
the port approximates each four-operator sound with two operators and uses a
sustained voice for SSG parts. Timbre and balance can differ from real hardware.
The suite checks OPL activity and nonzero output. It does not validate PCM
playback, CD audio or waveform accuracy.

## Coverage

Save-based verification is **Complete** on Windows x64. The host build uses
Zig 0.15.2 and pcrecomp `f682cc3e0baff31f9bbf730afae43e762eef4c7c`.
No other operating systems or processor targets were tested.

### Replays and prepared saves

[The smoke test](../tests/smoke.py) checks the opening logo, menu, mouse registration
and FM output. [Full verification](../tests/verify.py) starts Liu Bei in September 196,
writes slot 2 through the menus, launches another process and reloads the saved turn.
Each [additional route](../tests/routes.py) starts from an isolated copy. The tests
check visible results against [reviewed frames](../tests/routes.sha256).

The save is a 12-byte header followed by ten 44,334-byte records. The second record
starts at byte 44,346. For the Xiapi domestic order the suite changes only the
little-endian treasury at record offset 0FA6h. At 99 gold the game reports a shortage.
At 100 and 101 it accepts the command. The regular order also verifies the updated
development, flood control, commerce and defense figures.

The campaign cases cover recruitment decisions, month changes through January 197,
training, transport, redistribution, trade, gifts, sabotage and examples of the
Power Up Kit editors. The Beihai routes deploy three units and branch into manual
movement, delegation and retreat. The menu tests also exercise the 184 and 200
starts, another Power Up Kit scenario, custom registration, duels and a tournament.

[The ending fixtures](../tests/scenarios.py) start at the last September 196 turn.
They rebuild city and serving-officer links from the saved campaign, retaining the
free and hidden officer lists. One save leaves Beihai independent, so the next turn
reaches October. The other gives Liu Bei all 47 cities. Ending that turn triggers
the unification message, writes ENDDATA.S5 and returns zero from MAIN. The original
shell then launches END. The suite checks the historical sequence, officer roll,
campaign statistics, final logo and exit. The fixture starts after territorial expansion.
The survey did not play a campaign from the first turn through every conquest.

### Measurements

| Instrumented run | Gameplay hits | Special hits | DOS comparisons | Union |
| --- | ---: | ---: | ---: | ---: |
| New game, save and reload | 11,360 (17.17%) | 0 | 66,151 | 100% |
| Campaign and battle routes, separate END entry | 27,896 (42.17%) | 3,778 | 66,151 | 100% |
| Editors and both ending fixtures, normal menu loads | 31,898 (48.22%) | 0 | 66,151 | 100% |
| Custom book, name entry and registration save | 32,176 (48.64%) | 0 | 66,151 | 100% |

In the last run, 43 replays started from the shell. All 31,801 DOS comparison paths
passed (286,705 block visits). The inventory contains 66,182 blocks. The 31 exclusions
are 15 earlier/later CPU probe branches in BGMSEQ and 16 hardware-only MSEM87
branches on a 386 without a coprocessor. The comparison checks short paths from
matched states including the register file, defined flags, memory, control flow and
port activity. It cannot establish that every indirect destination has been discovered.

### Release comparison

The final --verify --coverage and --verify runs used separate replay directories.
They agreed on 82 frame hashes, module loads and exits, OPL/PCM counters and peak
level, and the final contents of SAVEDATA.S5P, NBDATA.S5, NIDATA.S5 and ENDDATA.S5.
The book route enters AB with the on-screen keyboard, selects skills and an icon,
backs out with the right mouse button and checks the stored item name. The final
suite uses zero special entries. The 43 ordinary launches use 42 directories
because one pair shares the save across a cold restart.

The local baseline is under `.work/san5pk/coverage-1442rvr7/`. It includes
blocks.txt, 43 replay bitmaps, paths.tsv, blocks.tsv, summary.csv and uncovered.md.
The build logs are .work/releasecov.log and .work/release.log. A new coverage run
creates its own directory and can be compared after checking the block order.

### Gameplay gaps

The remaining 33,975 blocks have DOS comparisons only. The addresses below group
gaps by the programs and routes that use those segments. The full lists, in dispatch
order, are in the local coverage report. A group can include routines shared by
different features.

| Group and representative CS:IP | Replays and limits |
| --- | --- |
| Shell and registry, 0200:0717, 0200:0973, 0390:023B, 0390:03BE | Successful startup, quit, unification and TSR removal use valid IDs and files. Error returns need a failed resize or EXEC, a missing driver or a DOS disk error. A normal save cannot select them. |
| Timer, sequencer and FM, 0300:06A2, 0400:0254, 0590:031E | Timers ran through the opening, duels, battle and full ending. Duplicate installs, unsupported commands and non-OPL branches require a different driver environment or music format. |
| Graphics, 06C0:235A, 06C0:3299, 06C0:4E68 | Tested mouse chaining, opening transitions, portraits, maps, text, icons and duels. The 39-entry service table includes fallbacks for unknown calls. The remaining plane masks, alignments, glyphs and clipping combinations depend on individual images and positions. |
| OPEN and END, 0D40:005D, 0D40:9462, 0D40:018E, 0D40:A070 | The opening was skipped with Enter and separately allowed to repeat. END read all four resources, displayed statistics and quit. Other devices, fault recovery, alternative casts and different campaign statistics are untested. A new opening loop repeats the same input. |
| MAIN runtime, 0D40:2AC7, 110E:0578, 1C87:01AF, 1CF5:0270, 1D37:003C, 1D48:1A2C, 8DFC:0255 | Exercised EMS, software math and the local drive. Rare numeric operands, CD audio, DOS error recovery and the insert-disc dialog do not follow from the tested directory and equipment. The suite rejects any hit on the dialog. |
| Common dispatch and UI, 1FB7:0D9E, 2241:8A6D, 3238:85E5, 422B:108F | Every LINK stub has an independently checked target. The menu paths use only some callbacks, widget layouts, resource formats and input positions. A save cannot independently select a rendering or allocation branch. |
| Scenarios and registration, 7974:1920, 7DFD:1ECF, 9405:2684, BBD9:15EF, BE53:1243, BFFB:1194, C5C7:0452 | Tried different scenario years, rulers and setup screens. Exercised the officer generator, ruler, city and officer editor, and saved a named book with skills and a new icon. Exhausting the roster, name pages, portraits, numeric combinations and historic starts would need separate datasets. The supplied installation already contains Power Up Kit saves. The conversion menu declined to import the older file. |
| Orders and diplomacy, 7269:29C1, 762B:2103, 7C1B:0C34, 823F:1840, 903D:1F4C, C452:0360 | Tested both sides of the 100-gold boundary, searches in two cities, enlistment, advisor responses, trade, gifts, exchange, transport, training and plots. Other choices require eligible prisoners, treaties, special officers or inventory. Changing just the treasury cannot create those relationships. |
| World events, 7000:057D, 7D53:0588, 85C4:2243, 89C7:212B, 8E27:0477, 8E79:0F78, B412:1780, C49D:0972 | Accepted and declined recruitment, advanced from September through the new year and compared 46 and 47 cities. Historical event variants depend on date, survival, prior decisions and AI actions. The prepared endings do not cover a long conquest or alternate successors. |
| Tactics and combat, 172C:0791, 1B41:0A12, 9D0F:0D99, A088:0B25, A8F4:1A95, AC04:0C68, AD85:1B39, B210:03EA, B2A1:08CE, C230:11D4 | Changed deployment and selected movement, delegation and withdrawal at Beihai. Delegated combat ran back to the campaign. Different terrain, defenders, formations, skills and weather require a different army and battle state. Strategic saves precede deployment and do not store each transient hex or AI decision. |
| Duels and tournaments, 99B4:1DFF, B712:057D, B7B2:2BC6 | Tested single combat, group selection and automatic tournament matches. Opponent-specific strikes and tie cases depend on the pairings and evolving combat state. The campaign save cannot resume an individual exchange. |
| Other callbacks, 983D:060E, 990B:02F2, 998A:0294, B3C3:0187, B3F0:00F4 | Tried normal exit, right-click cancellation, both campaign outcomes and repeated menu entry. Some alternate callback paths still lack a known repeatable menu or save trigger. No direct entries were used to count them as gameplay. |

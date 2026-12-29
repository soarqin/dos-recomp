# Theme Hospital port notes

## Original installation

The MZ stub in `HOSPITAL.EXE` loads the Watcom LE program through `DOS4GW.EXE`. The generator requires SHA-256 `c0527f03853a565bc8fa5b134dc6e1bfe0f118cdc5c781cae5268d21a95aa60c`. It relocates the image to 00400000, enters at 0049AA24 and initializes ESP to 005AA8E0. The extender and the sound setup utility are separate programs.

The supplied MAX installation uses `LANGUAGE=ENG` for its localized data and `INSTALL_PATH=D:\HOSP\` for the extra sound and intro resources under `hosp`. Keep that directory in the game folder.

The supplied copy has zero-length files for both intro resolutions and the attract movie in `hosp/INTRO`. The game still checks their names. The menu, map and result animations are separate files in `ANIMS`. `SOUND/DATA/SOUND-0.DAT` contains the PCM effects. `SOUND/MIDI` holds eight XMIDI files. Leave the DOS drive letter in the original configuration unchanged.

## Running the game

Press Space at the title, type a player name and press Enter. Press Space to finish the animated menu. The top section of the skull starts a game. The arrow on the left continues the active hospital. Click the cross in the lower right to close the map or a report. At the top of the hospital view, hold the left button on File, drag over Save or Load, move across to the numbered slot and release. Press F11 or Alt+Enter to toggle fullscreen.

## Translation and host services

- The first LE object is flat code through 004ECE9F. The second is a USE16 stub. The two data objects start at 00500000 and 005B0000. The generator seeds relocated function addresses, compiler frames, the 256 interrupt stubs at 004CA670 and disconnected procedures. It checks inline switch tables up to the C startup jump. CALL 004DA865 passes a table address to the floating-point library.
- The game switches between 320 × 200 VGA and 640 × 480 banked VESA. The host supplies the return frame expected by the mouse callback at 0049B718 and translates absolute SDL coordinates into pixel deltas before confinement. The original code handles cursor drawing, button transitions and the IRQ 1 keyboard handler at 00459E58.
- The original game and Smacker decoder run as compiled blocks. The host replaces Miles device calls, including the 20 Hz callback, wave sample handles, alternating movie buffers and XMIDI playback. Music uses the shared FM synthesizer. Timed volume changes take effect immediately. The DOS installer, real-mode sound drivers, IPX and modem sessions are outside the supported single-player route.
- DOS drive C and the read-only D drive resolve under the executable directory. The write policy allows high scores, player profiles and numbered saves under `SAVE`. A missing compiled target stops execution with its address and caller.

## Reproducing the tests

Use the source checkout and the unmodified MAX installation, including `SAVE/JIN.HDT`, `JIN.H1`, `JIN.H8`, `JIN.H99` and `HISCORE.DAT`. The exact checkpoints depend on these files. Building and playing do not require this specific player. Test directories contain private copies of the resources and saves.

```powershell
.\build.cmd hospital --game "D:\DOS\HOSPITAL" --test
.\build.cmd hospital --game "D:\DOS\HOSPITAL" --verify --coverage
.\build.cmd hospital --game "D:\DOS\HOSPITAL" --verify
```

[The smoke test](../tests/smoke.py) enters JIN, continues from slot 99, saves to slot 2 and loads that slot through File in another process. It checks the 420,314-byte record, the two confirmation frames, the exit tick, PCM mixing and MIDI activity. The [full suite](../tests/verify.py) also checks [captured frame hashes](../tests/frames.txt), the shared desktop tests and, with counters, [compiled block results](../tests/paths.py) against the relocated x86 instructions.

### Save preparation

The [campaign cases](../tests/campaign.py) change records in the isolated copy before startup. Every case enters through the normal executable and menus. Day and zero-based month are bytes 399030 and 399031. The player record begins at 399968. Offsets below are hexadecimal relative to that record.

| Fields | Test conditions |
| --- | --- |
| Cash +35, reputation +C7E | A bank visit starts at −20,001. December 28 failures use −30,000, reputation 120 or ten deaths among fourteen arrivals in separate runs. |
| Cured +1E9, deaths +1EB, arrivals +1ED, successes +1EF | The first quarterly review checks 9, 10 and 11 cures with 14 arrivals. The first case continues in the same hospital. Both other cases receive an offer. |
| Value +1BB, equipment +1BF | December recalculates value at 00437B54. The last hospital needs the equipment total in addition to the current value. |

The career starts with JIN on the first map. Before the March review the test supplies the required financial and treatment results, then accepts the offer and saves the next map in slot 2. Each subsequent process uses that actual record as its Continue slot. A separate replay declines the first offer. The final victory starts on **December 28 of hospital 12** with prepared cash, equipment, reputation and treatment counts. It checks the annual ranking, letter, winning film and credits. The intervening months of patient care are not played out in the promotion sequence.

## Coverage

Save-based verification is **Complete** on Windows x64.

The Windows x64 run used DOS Ports `2c8158a` with this port and the pinned pcrecomp revision `f682cc3e0baff31f9bbf730afae43e762eef4c7c`. The inventory contains 269,184 x86 instructions in 55,653 blocks. All four measured batches matched 55,653 compiled blocks against x86, with no exclusions, no special entries and a union of 100%. Each comparison uses a matching initial state and checks the successor, registers, defined flags, observed writes and I/O. This does not prove correctness for every possible input.

| Retained survey | Gameplay hits | Share |
| --- | ---: | ---: |
| Save and cold reload | 9,596 | 17.24% |
| Existing slots, new hospital, staffing, reports and promotion choices | 16,341 | 29.36% |
| Twelve hospitals, annual failures, tutorial, jukebox and longer clinic run | 18,633 | 33.48% |
| Rooms, pharmacy, queues, loans, clinical decisions and cure thresholds | 20,271 | 36.42% |

The final instrumented run has 40 replays in `.work/hospital/coverage-mocatg2l/`. The ordered `blocks.txt` has SHA-256 `aef791192adbee3227de4fbafb4efb11d48dbe968ae5767f3f33db3fe850c36a`. The same directory contains all 40 bitmaps, `probes.tsv`, `summary.csv` and `uncovered.md`. The log `.work/hospital/baseline.log` records the separate working directories for the frames and saves.

The Release build without counters passed the same 40 replays in fresh directories. The two runs matched byte for byte across 199 frames, 40 traces including audio counts, 11 intermediate campaign saves and all 26 files in the five final save directories. The comparison is in `release-comparison.tsv` inside the retained coverage directory. The regular build log is `.work/hospital/regular.log`.

The original survey used explicit offsets for switch padding. The later review below retains only the two exceptional gaps, the procedure roots and device entry points in the port.

### Later hospital survey and pcrecomp review

The Windows x64 suite now loads the promotion saves for hospitals 3, 6, 7, 9 and 12 through Continue. It restores the original profile, sets July 25 and 275,000 cash and checks staffing, the annual report and six chart selections. The new cases added 236 gameplay hits. The 50 normal replays reached **20,507 / 55,653 (36.85%)** with zero special hits, zero exclusions, 55,653 DOS comparisons and 100% union. Both builds passed and all 247 retained frames matched. Save-based verification is **Complete**. These are prepared starts. They leave other patient, equipment and staff combinations untested.

The [toolchain review](../../../docs/build.md#dos32-reuse-review) found zero fill to a 16-byte boundary at all 19 listed table starts. The shared audit checks every target, accepts isolated Watcom NOPs on request and still rejects malformed gaps. Only 00400003 and 0042FBF9 need explicit exceptions. Expanding the tests before extraction kept the comparison independent of the new routes.

### Remaining gameplay gaps in the original survey

The counts partition the 35,382 missing block heads by linear address. The representative ranges identify the larger gaps within each band. Blocks outside the game code include DOS library implementations that the native device services replace at their entry points.

| Band | Gaps | Examples and limits of normal input |
| --- | ---: | --- |
| 400000–40FFFF | 2,503 | 400C20 and 40A4A0 include alternate startup and progress paths. The installation loads its Chinese resources successfully. File replay, unavailable devices, allocation failures and error exits need other launch or hardware conditions. |
| 410000–42FFFF | 3,632 | 419DEC and 429A8C depend on particular actor, object and room states. The long clinic and pharmacy runs reached arrivals, queues, consultations and a staffed pharmacy. The supplied hospitals lack the full combination of specialist facilities, illness types and staff skills. |
| 430000–43FFFF | 1,963 | 4312F0 and 437CA1 branch on active people and simulation state. Three quarterly cure counts, three failure conditions, annual results and two loan increases followed by a repayment do not create every staff or patient transition. Changing totals alone cannot create linked people and rooms. |
| 440000–45FFFF | 5,030 | 444C68 and 457EC4 have no direct CALL or relocated pointer in this revision. These and related formatting and advice paths include disconnected compiler output. The survey exercised the tutorial, pop-up advice, letters, reports and alternate responses to faxes. Forcing an entry would bypass those callers. |
| 460000–46FFFF | 2,482 | 4623A0–46736E includes modem configuration and shared multiplayer state. The retained saves are single player. They have no peer, synchronized command stream or remote player. |
| 470000–48FFFF | 3,601 | 481910 and 484A68 include event and message handling. The longest replay reaches October after building a pharmacy and hiring a nurse. Certain inspector visits, emergencies, epidemics and their outcomes require a populated late hospital and the matching event, staff, equipment and queue history. The promoted saves start on newly opened maps. |
| 490000–49AA23 | 1,609 | 490B14 and 493452 include alternate UI and profile paths. Both original slots, Continue, new-game setup, a fresh slot, the map and annual boards were exercised. Other transitions depend on a different profile history, pending events or unavailable assets. |
| 49AA24–49FFFF | 701 | 49C2F8 and 49D000 include DOS file error paths and the Bullfrog network library. The MAX files opened locally. Saves cannot enable a network service provider. |
| 4A0000–4AFFFF | 2,834 | 4A0DF0–4A6093 includes the Miles wrappers. Effects, sequences, timers and movie buffers use the host adapter. DOS driver installation and tracing paths are not run by playing another track. |
| 4B0000–4BFFFF | 3,833 | 4B0002–4B9B42 includes session enumeration. 4BBA20 and 4BD560 include driver and interrupt services. Neither a remote session nor real hardware is available through a single-player menu load. |
| 4C0000–4CFFFF | 3,169 | 4C01C0–4C50F6 includes software driver and sequencer internals. 4CAB0D and later C runtime paths include DOS errors and alternate system calls. The suite uses working files and the native mixer. |
| 4D0000–4DB80F | 2,791 | 4D2B0D and 4D8FE0 include low-level communications, exception handling and arithmetic helpers. Valid local saves do not establish a serial connection or induce runtime faults. |
| 4DB810–4ECE9F | 1,234 | 4E6BC0 and 4E9740 include specialized drawing and movie paths. The menu animations, campaign maps, victory and dismissal movies exercise the data present here. The original intro clips are empty. Other codec modes require different frame data. |

Unverified cases include physical audio output and interactive pointer feel on a real display, multiplayer, alternate editions, other platforms and an uninterrupted campaign developed entirely through play. The native startup check used SDL's dummy video and audio drivers alongside the deterministic replay suite.

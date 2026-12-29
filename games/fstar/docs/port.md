# FSTAR port notes

## Playing

Wait for the blue logo. Press Esc during the starry credits to reach the footballer.
The **left** inscription starts a career. Press Enter, type an unaccented pinyin
syllable and press the number shown next to the character you want. For example,
type `li` and press 1. Confirm with Enter. The birthday field takes five characters,
including the slash in `01/01`. Choose a city with the arrow keys and confirm.

At the footballer, press Right and Enter for **Continue**. Pick a slot and press
Enter again. Esc at the title leaves the game. On the city map, click a location
or press Space to select one from a list. Use the arrows and Enter in menus. The
bottom row of the right panel has save, load and quit from left to right. When
quitting, the default answer cancels. Select the second answer to leave. Press
Esc to dismiss the afterword. See [desktop settings](../../../docs/build.md#desktop-settings)
for fullscreen, volume and scaling.

## Installation and translation

The input is the Simplified Chinese installation with `PLAY.COM` and its identical
alias `GO.COM` (SHA-256 prefix `69d9950204f759f3`). The native host supplies the
VESA and sound hardware that `FSCHECK.EXE` tests. It implements the launcher's
normal sequence and exit tests directly. The hardware checker, `UNIVESA.EXE`
and unrelated utilities are outside the translated inventory.

The [generator](../generate.py) verifies the complete SHA-256 of each loaded
image before using its offsets. No binary or save is in the source tree.

| Module | Image | Startup |
| --- | --- | --- |
| 0 | GENIUSBZ.EXE | `gp`, logo in VGA mode 13h |
| 1 | FSTITLE.EXE | `L u`, titles, name entry and saved game selection |
| 2 | FSMAIN.EXE | `L i`, season, city and match play |
| 3 | FSOVER.EXE | Reads the 23-byte exit record, then shows the afterword |
| 4 | GAMEDRV/CTMIDI20.DRV | Creative sequencer, API table at 1D64h |
| 5 | GAMEDRV/AUXDRV10.DRV | Title sound interface |
| 6 | GAMEDRV/AUXDRVP1.DRV | SB Pro interface and timer chain at 0C98h |

Each MZ runs at 0200:0000 with its relocated SS:SP, a fresh PSP at 01F0h
and the original Borland initialization and termination records. The drivers
are single-segment images. Dispatch normalizes the segment for lookup while
preserving the actual load segment for data, far calls and interrupts.
The host uses the shared banked display for 640 × 480 VBE mode 101h. It
provides XMS moves and resizing, the AT refresh toggle, and the original
software floating-point interrupt handlers. The bank's decimal formatter
at 0200:0F95 uses Borland INT 3Eh with a one-byte operand. Its interrupt
return resumes at the NOP at 0F98h. The driver and callback offsets are
specific to these images.

The game opens resources relative to the executable. Only `FSTAR.INI`,
`GAMESAVE/TEMP.DIR` and the twelve slot families A through L are writable.
Keep each slot header together with its STA, LST, QUE and DIR files. This
installation lacks `GAMEDATA/NEW.LST`. The original new-game path proceeds
with the supplied STA and QUE. Empty slot probes can also report missing
files in the trace.

## Verification routes

Use the [root builder](../../../docs/build.md) with `fstar --game "D:\DOS\FSTAR"`.
Run `--test`, then `--verify --coverage` and finally `--verify`. Tests always use
private copies. Full verification uses the supplied Chengdu A slot dated
1996-08-05 (STA SHA-256 prefix `890f2ff1c0245618`). Slot B starts empty in
the copy. Replacing the original A save changes these checkpoints.

- The [smoke replay](../tests/smoke.py) checks the logo, title, name dialog
  and nonzero FM output. The [suite](../tests/verify.py) also lets the credits
  finish without input and creates a Beijing player using the built-in IME.
- The suite loads A, writes all five B files, quits through the menu, sees
  FSOVER return and starts another process to load B. It checks the city
  frame and the saved records. The game normalizes an unused STA entry on
  saving, so the test compares the player name and fields from line 110 on.
- Calendar cases change the date, weekday and display label together, or
  move the birthday to August 6. The next stadium job triggers the match
  preview or the birthday, Christmas or New Year music. Bank cases change
  only the wallet and attempt to deposit 100. The resulting wallet/account
  pairs should be 99/0, 0/100 and 1/100 for 99, 100 and 101 available.
  After the map returns, restart and inspect each saved balance in the player file.
- The long replays start on Monday. Stadium work, rest or library activity
  advances five days. The suite follows the coach and lineup dialogs,
  checks the match or result, and advances to the following week's plan.
  The longest replay lasts 222 seconds on the game clock.
- The second map is a prepared save. Zero-based line 214 of A.STA is the
  long at 4700:0CFF used by 077F:07F3 to choose a location table. Set it to
  zero, keep the rest of the player data, then launch and load A normally.
  This covers club, agency, travel and other city menus. It does not verify
  winning promotion, a transfer or a full professional career.
- Four coverage-only entries start FSOVER after the logo, using a copy of the
  actual exit record. They set the ending selector and the two scores at
  offsets 4, 6 and 8. The checks require OVER1 through OVER4 respectively,
  the final montage and the original exit. These begin at the ending handoff
  and contribute only to special coverage. Ordinary quitting shows the
  afterword without a career ending.

## Coverage

Save-based verification is **Complete** on Windows x64. No other platform was tested. The host was DOS Ports
`ceec679084c049d7c6e0649a370f16fc7723664f` with this port and pinned pcrecomp
`f682cc3e0baff31f9bbf730afae43e762eef4c7c`. See [the image hashes](../generate.py)
for the game revision.

| Pass | Normal replays | Gameplay hits | Gameplay | Special replays | All tests |
| --- | ---: | ---: | ---: | ---: | ---: |
| Initial city, league and calendar | 28 | 14,527 | 45.15% | 4 | 100% |
| Second map, school and deposit limits | 63 | 16,521 | 51.35% | 4 | 100% |
| Match controls, library, account and schedule variants | 72 | 16,799 | 52.21% | 4 | 100% |
| Reload each bank test after all five files close | 75 | 16,799 | 52.21% | 4 | 100% |

In the final run, 24 hardware-only probes were excluded from 32,197 blocks.
Normal gameplay reached 16,799 and special entries reached 2,434, including
the shared logo. The [DOS path checks](../tests/path_cases.py) compared all
32,173 eligible blocks in 14,554 paths and 134,722 visits. The union was
32,173. The final two passes had identical ordered inventories and path
reports. The second pass corrected the bank return from 0200:0F99 to
0200:0F98, so the first inventory differs.

Local evidence is under `.work/fstar/`. The coverage directories in order are
`coverage-6ay868zi`, `coverage-ukpbxjj1`, `coverage-tj5w_lm6` and `coverage-gwljcqmv`.
The last contains the ordered blocks, individual replay bitmaps, path and
block reports, `summary.csv` and `uncovered.md`. See `final-coverage.log` for
the corresponding private run directories.

The regular Release suite passed without counters, followed by another
smoke test. Across 62 shared run directories, 81 frame files, 20 slot B
files, 62 configuration records and 62 final traces matched by SHA-256.
The paired digests are in `checkpoint-pairs.tsv`. Each save/reload pair
uses two fresh processes and one directory, so its trace is from the reload.
Only the instrumented suite runs the full credits, additional control
variants and prepared endings.

### Reading the remaining gaps

The report groups missing **gameplay** hits by module and CS:IP. DOS block
comparisons use synthetic register, memory, stack, interrupt and I/O fixtures,
including valid graphics buffers and a saved timer stack. Those comparisons
do not establish that every career event can be reached.

| Group and sample addresses | What was tried and what remains |
| --- | --- |
| Program startup and C library, modules 0–3 at 0200:006D, 0200:00C3, 0200:026D | Fresh launches, normal returns, empty slots and a second process. Other DOS versions, insufficient conventional memory, failed allocations and I/O errors require a different host or damaged installation. |
| Movie and display, 0 at 0536:00C3, 06FF:00AB, 1 at 0F53:0052, 2 at 3C32:0053, 3 at 09E3:0054 | Played the original logo and credits through and also skipped the credits. Alternative compressed frames, clipping, VESA probes and failures depend on other data or hardware. The host offers 640 × 480 at 8 bits per pixel for the main game. |
| Numeric library, 1 at 1477:0012, 2 at 4060:0012, 3 at 0E29:0012 | Names, dates, bank balances, matches and ending scores exercise the software library. Its general opcode tables include arithmetic, exception and operand combinations absent from these game calculations. The 24 excluded hardware FPU blocks are limited to the startup probes at 0200:0397–03D0. |
| Title and menus, 1 at 0683:010C, 0ADC:000B, 12C6:0020, 2 at 17C9:0021, 384D:0033, 3EE8:0016 | Tested keyboard and mouse selection, IME candidates, slot lists, scrolling, help, diary, schedule, statistics and amount controls. The launcher always supplies its command line. Other item types, string lengths and callback combinations need different populated lists or dialogs. |
| League and international play, 2 at 0C63:001E, 0971:0657, 234D:0001, 24CA:0005 | Tried jobs, training, rest, alternate speeds, ball controls, an action prompt and complete weekend matches. The remaining branches include particular player positions and outcomes and tournament draws. No national-team or World Cup save was supplied. Changing just the date does not create qualifying results, squads or brackets. |
| City events, 2 at 328A:004C, 2874:0003, 2794:0023, 2B86:003A, 30AA:0005, 2E55:0026, 2555:006D | Tried both maps, including school and club choices, family, work, agency, advertising, travel, shopping, gifts, hotel and the football quiz. Later scripts rely on contract, inventory and relationship history across multiple records. The available early save cannot establish those histories. |
| Progression, 2 at 2033:002A, 1DB0:03C5, 3607:0173 | Crossed calendar boundaries, varied the wallet around a deposit and changed the match-week routine. Untested cases include invalid dates, rarer player records and later career state. Forcing unrelated flags or inventing roster records would not demonstrate a valid save. |
| Ending, 3 at 05BC:101C, 05BC:1239 | Normal retirement outcomes need a completed career. Prepared handoffs cover the four presentations separately. The alternate command-line branch requires arguments that PLAY.COM never passes. |
| Audio and memory services, 4 at 6000:00E2, 5 at 6000:0613, 6 at 6000:0615 and the XMS clients at 05C3:0013, 0DAC:0019, 3ABA:001D, 083D:001E | Tested track changes, mixer UI, driver shutdown and banked screen transfers. Unrequested driver functions, other sound boards, absent XMS and device failures are outside the configured machine. Audio assertions check activity, not fidelity to a physical sound card. |

The supplied images use existing pcrecomp loading, decoding and lifting APIs.
The extra jump tables, driver layout and Borland library entry sites are tied to
this revision. No shared toolchain change was made.

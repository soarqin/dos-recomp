# Chinese DOS CD edition

## Original installation

The Chinese DOS release starts directly from `HEROES.EXE`. `INSTALL.EXE` is a separate setup program. The bound DOS/4G loader precedes the nested MZ and Watcom LE program. The generator translates the relocated LE image at 00400000h, starting at 00465670h. The stack starts at 0051D550h. No DOS emulator runs during play.

| Input | SHA-256 |
| --- | --- |
| HEROES.EXE | `f9340223a04ba99209d5431edab022fa5f76fc0e26f2c536668f6d003f47e4d7` |
| CD/HEROES.iso | `38893a188cb6824ff087b8b5d2c86ce8f28ff6fd9b2331cb436ad124f669ce6a` |

Keep `HEROES.CFG`, `DATA`, `MAPS`, a writable `GAMES` folder and `CD/HEROES.iso` beside the desktop executable. The shared ISO reader mounts the primary volume in memory. Allow about 466 MiB for the image alone. The DOS32 host reports one MSCDEX drive, D. The original disc check at 0046400Dh opens `D:\HEROES\SOUND\HEROES01.62S`. The game reads sound and animation files from independent read-only streams. Neither a Windows mount nor copies of the local SOUND and ANIM folders are needed.

Drive C permits game writes to HEROES.CFG, the two DATA score files and DOS save names under GAMES with extensions CGM or GM1 through GM4. Replays use separate directories, with initial settings and scores from the disc.

## Controls

- Press Esc during a movie to skip it. Click the first menu button to start a game or the second to load a save.
- Select a hero and click a destination twice to plot and follow a route. Double-click a castle in the sidebar to enter it.
- Use the hourglass to end the day. Open the disk menu to save or quit. In combat the bottom-left button toggles automatic play.
- F11 or Alt+Enter toggles fullscreen. The port uses the shared [desktop settings](../../../docs/build.md#desktop-settings).

## Translation and host

The generator uses LE fixups, Watcom stack checks and the 256 interrupt stubs at 0048B244h. The call at 0049325Dh leaves an inline powers-of-ten table on the stack for POP EDI. Both Smacker row decoders jump to 16-byte slots selected by a pixel mask. The dispatcher has 39,417 blocks and 166,008 instructions.

The clock routine at 0046D939h needs 16-bit carries across successive ADC and SBB instructions. The shared 32-bit lifter now derives flags at the destination width. The DOS test also feeds an overflowing CX into the clock routine.

HEROES resets the mouse driver before selecting 640 × 480 VESA mode 101h. The host returns motion counts using the game's cursor position and divisor and leaves button callbacks to the DOS32 driver. Desktop and replay use the same 70 Hz virtual clock. The native Miles adapter runs the translated timer callbacks and mixes PCM voices and alternating streaming buffers. It handles the calls from this game and its movie library. The real-mode sound drivers and their stack-switch template are not executed.

## Reproduction

Run from the repository root on Windows x64 with the original installation.

```powershell
.\build.cmd hommcn --game "D:\DOS\HOMMCN" --test
.\build.cmd hommcn --game "D:\DOS\HOMMCN" --verify --coverage
.\build.cmd hommcn --game "D:\DOS\HOMMCN" --verify
```

The smoke test starts a standard game, saves NEWGAME.GM1, quits through the game menu and opens the save in another process. The hero walks to a chest. Verification checks both chest options, the automatic save, AI turns, a month boundary, two local players, scores, alternate map selection, visits, hiring and building a guild at 1,999 and 2,000 gold. It also lets both movies finish, rejects missing and invalid media, and checks the coverage bitmaps for both CD error branches at 0045D7E0h and 0045D800h.

## Prepared positions

All gameplay replays start normally. The suite edits copies of menu-created saves between processes. Each 77,663-byte record contains the 72 × 72 map in column order from 03E6h, heroes at 182-byte intervals and towns at 55-byte intervals. Moving a hero restores the underlying object, detaches the visitor, records the destination object and reveals nearby cells. No direct entry, script replacement or injected running state contributes to gameplay.

In the standard scenario, the prepared victory sequence begins immediately south of yellow's castle with two stacks of 60. Each capture uses ordinary combat and an in-game save. Green and red follow from those saves with the survivor counts and experience carried over. The final replay enters a name on the score table. The loss starts beside a hostile stack after ceding the last castle. Other cases cover retreat, the spell book, curse and a prepared fireball.

The campaign starts with the first ruler. The suite saves and reloads NEWGAME.CGM and uses each SCENWN save written by the game as the input to the next preparation. These checks cover the objectives and transitions. They shorten exploration and army building.

| Scenario | Prepared starting point |
| --- | --- |
| 1 | Outer guard cleared, one step south of the central town. |
| 2 and 4 | Two opponents already eliminated, castle lists transferred, one enemy castle left. |
| 3 | Hero on the buried Eye coordinates from the actual save. Use the adventure menu to dig. |
| 5 | Outside the northeastern target castle with dragons and archers. |
| 6 | Outside the northwestern castle with the defending hero but no reserve stacks. |
| 7 | Outside the southeastern castle with one defending stack remaining. |
| 8 | At (41, 38), one step south of Dragon City. Confirm the attack, win and watch the ending through the king's dialogue. |

## Coverage

### pcrecomp review

The [carry fix](../../../docs/build.md#dos32-reuse-review) replaces generated string substitutions and the local 16-bit CPU adapter. K.K.N.D. needed the same rule. The 43 gameplay bitmaps, 39,417 ordered block keys and DOS probes matched the previous pin on Windows x64. The regular build also passed.

### Original survey

Save-based verification is **Complete** on Windows x64. The project base was `4fbb7629b8509b24395d6c9df085320b165e400b` with pcrecomp `f682cc3e0baff31f9bbf730afae43e762eef4c7c`.

| Normal replays | Gameplay | Special entries | DOS comparisons | Excluded | Eligible | Union |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 10,713 (27.18%) | 0 | 39,417 | 0 | 39,417 | 39,417 (100%) |
| 17 | 16,447 (41.73%) | 0 | 39,417 | 0 | 39,417 | 39,417 (100%) |
| 43 | 18,680 (47.39%) | 0 | 39,417 | 0 | 39,417 | 39,417 (100%) |

The final coverage run is under `.work/hommcn/coverage-u9ckstle/`. It keeps the ordered inventory, 43 gameplay bitmaps, summary, gaps and probe report. The 32-bit reference check runs the actual compiled blocks with synthetic registers and memory, comparing control flow, integer registers, defined status flags, memory writes and I/O events against Unicorn. This measures agreement on the tested states. It does not cover all possible inputs or compare audio output against physical DOS hardware.

The release run without counters passed the same checks. SHA-256 matched for all 118 remaining BMP frames, 10 save files, both score tables and HEROES.CFG between `smoke-fcohuwop` and `smoke-mddu2yb0`. See `checked-files.txt` and `source-sha256.txt` in the coverage directory. Repeated tick numbers in different replays reuse filenames. Each case checks its own frame before the next launch. The desktop code path was also exercised with SDL dummy video and audio through the first menu music read. Physical devices were not tested.

### Remaining gameplay gaps

The following groups account for the 20,737 blocks outside the final gameplay bitmaps. Each row names representative missing addresses in the indicated range. Conditions overlap within the larger groups.

| Linear EIP range | Missing | Examples and limits of the survey |
| --- | ---: | --- |
| 400000–403FFF | 1,082 | 400000, 400D7A, 402945. Startup traps, network and serial transport. Local hot seat was tested. A remote participant, NetBIOS or modem hardware cannot be supplied by loading a position. |
| 404000–40BFFF | 739 | 40663F, 409031. AI resource and movement branches depend on opponents' prior choices. Ordinary turns and a month rollover exercise planning. There is no save point inside the AI turn. |
| 40C000–40FFFF | 325 | 40CA3B, 40EB20. Both score boards, score entry and the treasure position were exercised. Other random placement retries and tie orderings depend on initialization before the first save. |
| 410000–41BFFF | 1,162 | 410283, 419F22. Normal and expert setup, local multiplayer handoff, campaign selection and restores were tried. Session negotiation, cancelled transfers and recovery from failed writes require external conditions. |
| 41C000–423FFF | 379 | 41DCB1, 420D75. Field combat, siege, catapult and movement results vary with obstacle layout and stack order. The game saves before combat, so transient animation branches cannot be restored independently. |
| 424000–42FFFF | 1,310 | 426BCD, 42AEEF. The survey includes guarded encounters, morale, paths, digging and adjacent destinations. Other path costs and chance events depend on map terrain and hidden random state. |
| 430000–437FFF | 1,362 | 431E93, 43622A. Kingdom, puzzle, file and adventure windows were exercised. Map clipping, object details and transient hover combinations are specific to the selected cells and mouse timing. |
| 438000–443FFF | 1,528 | 43B308, 43FAE1. Hiring, spell book, hero records and levelling were exercised. The suite does not enumerate all stack trades, invalid transfers, full inventory combinations and level rolls. |
| 444000–44FFFF | 1,955 | 446403, 44C276. The suite visits mines, a cave, gazebo, hut, graveyard, shrine and obelisk and checks the guild price boundary. Remaining encounters, construction restrictions and building combinations depend on faction and map content. |
| 450000–45AAFF | 1,233 | 451DC6, 4565AA. Automatic play, retreat, victory, defeat, curse, fireball and Dragon City were tested. Other damage templates, spell resistances and targeting errors depend on formations and turn order. |
| 45AB00–464D73 | 1,782 | 45C954, 4617F9. Campaign objectives, victory and defeat movies and local modes were covered. Serial setup, other ruler variants, disc prompts and DOS driver fallback are outside the tested installation and route. |
| 464D74–473201 | 1,483 | 464D98, 46BCDC, 4708FB. Startup, both movies, keyboard, mouse and streaming audio run in the normal suite. Allocation failures, device errors and alternate adapter probes depend on the machine. |
| 473202–481FFF | 2,103 | 473202, 4796E2, 480F22. Host Miles calls, Smacker and Watcom support. The adapter replaces DOS driver calls. The movies on this disc determine compressed-data branches. |
| 482000–493382 | 4,294 | 4820C9, 4860F3, 48B244, 4910BD. Driver internals, library exceptions, floating-point fallbacks and interrupt stubs. Reaching arbitrary vectors or processor faults would require changing the host or entering code directly. |

The survey covers the first ruler's eight objectives from prepared saves. Full campaigns from the opening position, every map and faction, remote multiplayer and other platforms remain untested.

## Generator review

The loader and Watcom discovery already use shared APIs. Movie row alignment, call sites, data addresses and the narrow flag bindings are local to this verified image. No new loader, decoder or CPU implementation was added to the fork.

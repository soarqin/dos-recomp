# DF port notes

## Controls and saves

Wait for the grid of coloured squares after the publisher logo. Use the top number row. The tested DF.EXE accepts three presses of 1 once the grid is ready. At the Initialize menu choose START for a new story or LOAD for saved progress. Keep the default GS music setting for the installed driver. The opening plays for several minutes. Click through the text and select the name on the on-screen keyboard. The right mouse button opens the system menu on the map or backs out of a selection. Left-click a unit to see its phase-specific commands. Move to the edge of the map to scroll.

Keep GAME00.DAT with the assets. DF uses it as a starting record when there are no numbered user saves. Copy GAME01.DAT through GAME16.DAT from an existing installation to transfer progress. Back up any existing destination slots first. The desktop host permits writes only to GAME00.DAT through GAME16.DAT. It reads the modification time for the slot list and uses 1996-01-01 during replays.

## Original installation and translation

PLAY.BAT installs MPU401.COM, starts DF.EXE and executes MPU401.COM /R. The test installation uses the MIDI driver and GAME.INI device 4. SETUP.EXE and the alternate sound drivers are outside this target. DF.LIB contains music and effects. The graphics, maps, event records, fonts and dialogue remain external. The game has no executable overlay dependency in the tested installation.

[generate.py](../generate.py) checks all three program hashes before extraction. The outer loader at 24A5:000E returns to an inner jump at 0400:0000. The inner loader relocates the game to the same entry with SS:SP 5C7B:0080. The image matches the relocated DF.ORI load module except for two bytes at image offsets AEB2h and AEB3h. The port keeps the installed DF.EXE bytes. It uses the MZ relocation table from DF.ORI to identify callbacks and ignores the trailing Borland symbols at runtime.

Borland startup calls six descriptors in DGROUP. The formatter, cleanup and plane-mask operations also call through near pointers. The call at 0400:5F27 uses a stack-built interrupt stub with its vector at BP-12. The graphics library uses last-fit allocations while the C heap grows upward by resizing its PSP block. Preserving live allocations across those resizes keeps the map tiles and menu resources intact.

The COM image at 0300h supplies the timer and INT 60h/61h services. The PIT divisor is 512. Every 128th IRQ chains to BIOS and the game's INT 1Ch clock. The game installs its own IRQ1 handler. After a menu exit, the second COM instance executes in the released game PSP and restores the original vectors. No guest instruction emulator runs in the desktop executable.

## Verification routes

Run both commands from the project root on Windows with the supplied installation. The full suite expects the two specific records identified in [verify.py](../tests/verify.py). Only isolated copies receive input.

```powershell
.\build.cmd df --game "D:\DOS\DF" --verify --coverage
.\build.cmd df --game "D:\DOS\DF" --verify
```

The smoke replay checks the numbered prompt, title, empty-slot fallback and MIDI output. The save replay loads chapter 1 from slot 1, writes slot 2, compares all 32,208 bytes, exits from the system menu and reloads slot 2 in another process. It checks the map and production menu. A separate new game watches the opening and uses the name editor.

The DSV0 header contains the zero-based chapter, turn and phase in little-endian words at offsets 6, 8 and 12. The 96 unit records start at byte 40 with a stride of 292. A 4,096-byte map layer, view origin and event state follow. The DOS reader at 0D3F:0F9F consumes the header in groups of 4, 10 and 26 bytes. The tested records have no checksum.

[Campaign replays](../tests/campaign.py) load prepared slot 1 files through the ordinary menu. Phase 0 starts chapter setup with the initial party. DF reads the level, unit, map and event resources. Phase 12 begins at the chapter conclusion. The prepared ending begins at chapter 13 phase 12, before the final dialogue and world map, and continues through the staff credits and driver removal. The defeat case begins with the first commander's group removed. These checkpoints exercise the transitions independently of a continuous campaign.

The suite also saves initialized chapters 4, 5, 8, 11 and 13 from the system menu. Fresh processes use these rosters for the combat menu, adjacent companion conversations, the enemy turn and fusion. Position exchanges retain the existing unit IDs. Other cases exercise map scrolling, display options, movement, animated and abbreviated fights, a one-HP enemy, item use and transfer, orders and a counterattack. Healing tests compare 29, 30 and 31 MP with the same 30 MP spell and injured target.

## Coverage

Save-based verification is **Complete** on Windows x64. Gameplay reached **71.43%** and all tests reached **100%**.

The initial three Windows x64 replays covered 4,841 of 18,791 blocks
(25.76%). DOS comparisons covered all 18,791. The gameplay gaps include
chapter events at 3147h and 3417h, combat at 2936h and commands at 204Bh.

Adding the thirteen chapter starts and conclusions, opening and name entry,
defeat, production, recruitment, options, movement and combat brought the
39-replay Windows suite to 11,293/18,791 (60.10%). Remaining targets
include companion conversations (2B18:119C), phase progression (1289:0510)
and the later credits (2FC4:008C).

The 66-replay suite reached 12,851 blocks (68.39%) including companion
dialogue, extra orders, enemy turns and the exit after credits. Remaining
phase checks included recruitment at 158C:1E62 and fusion at 158C:27EB.

The 74-replay run covered 13,230 blocks (70.41%). It added saving over
an existing slot, cancelling a load, loading from the map, scrolling in
four directions and resolving production, recruitment and fusion orders.
For each order the suite writes a real save, checks the pending action
and remaining turns at unit offsets F6h/F8h, advances the turn counter
by that duration and loads the resulting record in a new process.
The last additions target arrow-key navigation (1123:01F7), enemy inspection
(204B:0F92) and the item help window (3796:000D).

### Windows x64 results

DOS Ports base ceec679, the Traditional Chinese installation with DF.EXE
SHA-256 `c2629085bccab82b6249adafd7bcd16a175f440deddf80d296f0d0aac153483c`
and pcrecomp `f682cc3e0baff31f9bbf730afae43e762eef4c7c`. The port uses the
existing pin without changes.

The 77 replays cover 13,422 of 18,791 eligible blocks (71.43%). All use
the normal launcher and game menus. There are no special-entry replays
and no excluded blocks. The DOS checker compared all 18,791 blocks in
8,781 paths (83,095 visits), including 5,369 blocks outside the replays.

| Image | Gameplay | Special | DOS comparisons | Union | Eligible |
| --- | ---: | ---: | ---: | ---: | ---: |
| MPU401.COM | 164 | 0 | 215 | 215 | 215 |
| DF.EXE | 13,258 | 0 | 18,576 | 18,576 | 18,576 |
| Total | 13,422 | 0 | 18,791 | 18,791 | 18,791 |

The ordered inventory, per-replay bitmaps, summary.csv, uncovered.md,
paths.tsv and blocks.tsv are in the local `.work/df/coverage-hppf4s9s/`
directory. The SHA-256 of blocks.txt is
`9e4c10fc031dd86453f935236e3329c1887ac0975440eb3cd2c7e561d34202ef`.
[Path fixtures](../tests/path_cases.py) supply valid CRT stack frames,
an isolated 64,000-byte allocation, timer and MIDI divisors, a production
rate, distinct palette intensities and sparse switch key addresses.

The final regular build passed the same suite with counters disabled.
Across 76 fresh directories (one reused for cold reload), all 187 retained
frames, 159 save files and 76 final trace and input pairs were byte-identical.
The local regular-comparison.json records the hashes. The final generator,
test scripts and coverage report were retained before reviewing reuse.
The loader handoffs, table addresses and driver configuration are specific
to this installation. Existing pcrecomp APIs cover the general translation
rules, so the review required no toolchain extraction.

### Gameplay gaps

The addresses below use the loaded segments from blocks.txt. A DOS comparison tests the instructions from a matching state. It does not demonstrate that a player reached that state. The survey stops at reproducible examples of each practical route, with these limits.

| Group and examples | What was tried and what remains |
| --- | --- |
| Audio and resident services, 0300:0254, 0300:04A2, 38F3:0085, 3984:00F9 | Installation, MIDI playback through the opening, all chapters, the credits and /R exercise the configured driver. Other calls depend on different MIDI event encodings, driver error returns or a Sound Blaster voice configuration. The supplied batch file always installs MPU401.COM. The configuration utility and other driver chains are untested. |
| Startup, files and CRT, 0D3F:004C, 0D3F:0E53, 0400:4E3C, 0400:8F2F, 158C:067A, 238F:0021, 2F12:01F1, 2F3B:0008 | Cold launches with and without slot 1, a new file, replacement, menu cancellation, in-game reload and restart cover the normal disk path. File errors, short records, floppy paths, debug output, unusual format strings, time zones and failing allocations need a different environment, invalid files or diagnostics. Valid saves cannot supply those conditions. |
| Graphics, text and input, 0400:1A30, 0F82:001E, 10F9:0020, 1D36:0D44, 1EE5:0E2C, 36BD:0018, 3A59:0590, 3C0E:04C1 | The suite crosses all four screen edges, uses arrow keys, Enter, Space and Escape, enters a name, displays the item tooltip and exercises portraits, fades and combat effects. The remaining branches depend on particular clipping boundaries, plane masks, character forms, cursor updates or missing devices. The original pictures and fonts constrain the combinations. The name editor does not expose every font rendering mode. |
| Menus, unit actions and outcomes, 1289:1DF0, 158C:24EB, 158C:5AD5, 1CD0:0260, 204B:1060, 23A4:1021, 2936:003A | Cases include enemy inspection, an occupied and a vacant squad, the early capsule warning and later fusion, two fight display settings, healing across the MP boundary and the same attack with ordinary and low enemy HP. Other branches require specific item and species compatibility, inventory limits, progression, random outcomes or damage and animation combinations. The two supplied records provide only the opening party and first turn. Replaying initialized later maps does not recreate a veteran roster and its inventory history. |
| Automated turns, 25E3:0042, 265E:03F3, 265E:0877, 265E:1496, 265E:2275 | The tests issue an order, put a monk next to the party, follow its attack and run the chapter 13 enemy turn. Further rescue, retreat, path scoring, item and spell choices depend on simultaneous sight, health, equipment, obstacles and competing targets. Longer input sequences return to the next player menu. No matching mid-battle saves were supplied. |
| Story and map events, 28E4:02AC, 2B18:03E7, 2B18:05C0, 2B18:11B9, 3147:0F1B, 3417:0AE3 | All thirteen chapter introductions and conclusions were loaded. The suite checks companion conversations in six chapters, including all eleven other commander slots on the final map. Chapter-specific conversations, reinforcement triggers and mid-battle scenes require earlier event flags and living units at particular positions. Attempts to approach event squares in chapter 1 also encountered blocked terrain. The supplied progress lacks those intermediate histories. No event scripts or branch outcomes were substituted. |

The verification covers Windows x64 with the supplied Traditional Chinese revision. Other editions, other platforms, a continuous start-to-finish campaign and every possible battle or dialogue outcome remain untested.

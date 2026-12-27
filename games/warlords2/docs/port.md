# Warlords II Chinese 1.03

## Installation and controls

Build ID `warlords2` produces `Warlords2Native.exe` on Windows. Keep the
runtime libraries and original data directories beside the program. Use
`--licenses` to display the bundled notices. The default build leaves the
installation alone. The [desktop settings](../../../docs/build.md#desktop-settings)
apply to the 640 × 480 planar VGA display.

Esc skips the introduction. Use the left mouse button for menu commands.
Drag from the menu heading to an item and release. Right-click a button for
context help. On the title screen the second button opens saved games.
Choose a slot and accept. In play, use the Game menu to save, reload or exit.
The Turn menu or Alt+E hands play to the other factions. New campaigns can take
more than two minutes of game time to finish setting up a large map.

The game uses `SAVE/SAVE0.DAT` through `SAVE/SAVE9.DAT` and the corresponding
`RMAP` slots for random maps. Keep `DATA/SAVEINFO.DAT` and `DATA/MAPINFO.DAT`
with them. The port also allows the original working history, signs, temporary
random map and option files. Use a copy if you want to preserve existing saves.

## Program layout

`PLAY.BAT` installs `W2DRV.COM`, runs `START.EXE`, launches `WARLORD2.EXE`
and unloads the driver. The installer, importer and sound-card setup utilities
are outside the port. The generator checks all three inputs against the
[SHA-256 list](../generate.py) before using their offsets. The main image has
SHA-256 `4a9414aca4705827c223390369334283436625cd9e9ce92f8e546b4011098fff`.

- Unicorn only runs the unpacking stubs during generation and the DOS reference
  paths during verification. The executable dispatches statically lifted C.
  Each program starts at 0600:0000 with PSP 05F0 and its own stack.
- The resident part of the Chinese driver lives at 0100. The installer completes
  the LES instruction at 07F1. Direct calls through the low-memory jump slots
  0224, 0229 and 022E target the corresponding routines in the resident driver.
  They read the original Chinese font files.
- The main MZ ends at file offset 39B40h. VROOMM places the 70 overlays in
  B000–EFFF and F100–FEFF, leaving A000 for the VGA aperture and F000 for BIOS.
  All 957 entries become far jumps before discovery. Disk overlay startup,
  cleanup and cache requests are unnecessary. The game uses the XMS memory
  backend with the shared host move and allocation services.
- The two Borland runtimes use their software floating-point handlers. The
  generator follows the startup records, memory manager tables, graphics
  callbacks, dense switches and key scans with adjacent destination tables.
- INT 66h supplies the digital sample and XMIDI services normally provided
  by DIGPAK and MIDPAK. The host mixes unsigned mono samples with its built-in
  FM MIDI instruments. The bundled `SOUND.DAT` selects SBLASTER and SBFM.
  Other DOS driver combinations and the hardware timbre have not been compared.

## Reproducing the tests

Run the commands from the repository root on Windows x64.

```powershell
.\build.cmd warlords2 --game "D:\DOS\WARLORD2" --test
.\build.cmd warlords2 --game "D:\DOS\WARLORD2" --verify --coverage
.\build.cmd warlords2 --game "D:\DOS\WARLORD2" --verify
```

The full tests use the supplied installation with eight original save slots,
three saved maps, their indexes and the original sound and display options.
They copy the resources to fresh directories under `.work/warlords2/`.
Testing a different set of saves or changed options can invalidate the
checkpoints even with matching executables.

The [smoke replay](../tests/smoke.py) checks the Chinese title, opening the
load dialog, speech and music. [Verification](../tests/verify.py) loads slot 0
on turn 4, saves as `w2` in slot 9, exits with Ctrl+Q and reloads that slot in
a new process. The [survey](../tests/survey.py) also runs the full intro,
starts each regular map and the tutorial, generates and reloads a random
map, and exercises the menu commands, combat, diplomacy and production.
The ending route starts in the supplied `SAVE2.DAT`, uses the resignation
dialog and advances the turn. It checks the original `RESIGNYE.PCK`
congratulations screen and the subsequent screen. It does not play a new
campaign through to conquest.

## Coverage

Save-based verification is **Complete** on Windows x64. The source baseline
was DOS Ports `4fbb7629b8509b24395d6c9df085320b165e400b` with pcrecomp
`f682cc3e0baff31f9bbf730afae43e762eef4c7c`. No toolchain changes were required.

| Program | Gameplay | DOS paths | Eligible |
| --- | ---: | ---: | ---: |
| WARLORD2.EXE and font routines | 19,260 | 31,252 | 31,252 |
| START.EXE and font routines | 1,892 | 4,595 | 4,595 |
| Total | 21,152 (59.01%) | 35,847 | 35,847 |

The first three replays covered 7,009 blocks (19.55%). The survey of the
original saves, scenarios and turn transitions reached 20,141 (56.19%).
The 48-replay suite added retirement, the congratulations screen, random
map save and reload, in-game switching between campaigns, contextual help,
disbanding and additional reports. It reached 21,064 blocks (58.76%).

The final 49 replays add a typed save name, Ctrl+Q and Alt+E. These hit 88
more blocks, with no lost hits. All 47 unchanged replay bitmaps matched.
All start normally. There are no special entries, injected states or edited
save records. Replacing the local key scan with pcrecomp's existing
`blocks16.switch_targets` reproduced every generated source file and the
ordered block inventory byte for byte. Both DOS path reports matched the
previous pass. No change to the fork or pin was needed.

The final coverage and ordinary builds used separate copies of the installation.
All 55 raw frames, save files, current history, signs and traces matched across
48 directories. The save and restart share one directory. The retained
`.work/warlords2/coverage-coeus9gc/` contains the ordered inventory, 49 gameplay
bitmaps, summary, gameplay gaps and both DOS comparison tables. Local logs
are `cov.log`, `plain.log` and `release-check.txt` under `.work/warlords2/`.

The shared checker compared 15,455 paths (135,637 visits) with Unicorn,
including registers, defined flags, control transfers, memory and I/O. The
combined result is 35,847 of 35,847 (100%). The only exclusions are 17
hardware probe blocks per program. The 386-class CPU and INT 11h equipment
word select software arithmetic. The checks use the linked images, including
resolved overlay and driver calls. They do not compare Windows audio or
the entire session with a DOS recording.

### Remaining gameplay gaps

The 14,695 remaining blocks are counted once in the following groups.
Addresses are hexadecimal. Ordinary save loads cannot select different
hardware, and several original routines can only run on errors. Successful
block checks do not establish that every gameplay outcome works.

| Group | Missed | Examples and limits |
| --- | ---: | --- |
| Chinese driver | 174 | 0100:01C1, 0100:0578. The hero and save dialogs exercise keyboard input, including the name w2. The full Chinese candidate, correction and glyph-error paths depend on the input method and font contents. START does not present the same name-entry dialogs. |
| Borland C library | 2,084 | Both 0600:006D and main 0600:2D0B. Ordinary command lines, sound settings and ten save slots exercise a subset of argument processing, stream errors and formatting. Deliberately corrupting files or exhausting the disk would change the test installation. |
| Software floating point | 1,552 | 1C81:0012 and intro 137A:036C. Battle calculations, map generation and both intro routes submit a fixed set of operations. Exceptional operands and unused encodings require direct arithmetic fixtures. |
| Memory managers | 450 | 12F6:013C and intro 123A:0DA1. The port provides XMS. Other backends, handle exhaustion and allocation failure need different hardware or resource limits. |
| Other intro routines | 521 | 0C32:002D, 0D1E:0086, 11B6:0813 in module 1. Tested Esc and uninterrupted playback. Selection of alternate DOS sound devices, palette and resource errors happens before any save load. |
| Other main resident code | 1,373 | 0DC0:0658, 112F:06F0, 1AD7:003E. Commands depend on selection and map state. The verification uses the supplied sound configuration, the selected armies and the original menu options. Device errors and builds with different options are outside these fixtures. |
| Overlay jump slots | 577 | 34D1:0020, 35B8:0039. These five-byte jumps reflect their callers. A save cannot invoke a callback directly. |
| Map and scenario overlays | 844 | B893:072D, BAFB:0D93, C557 and C72A. Tested the tutorial, all five regular maps, random generation and a saved map. Alternate terrain resources, unusual generator retries and broken scenario data are outside these inputs. |
| Menu and state-dependent overlays | 2,554 | B61D, BD2B, BF53, C17B, CDF8, CF99, D2C0 and DB18. Tried the load, order, history, city, hero, production, quest, diplomacy and report commands with the eight saves. Disabled actions require particular owners, items, armies or missions. The supplied saves do not place a party immediately before each such event. |
| Remaining overlay code | 4,566 | B000:002F, C383:0F7D, D727:0575, D880:0C15. The suite covers army selection and movement, combat, city destruction, multi-turn AI play and both retirement choices. Exact battle rolls, alternate alliances, human conquest and all combinations of hero, site and army state have not been verified. Changing isolated bytes in interdependent map, history and army records would not establish a legal position. |

The eight saves come from Erythea and Isladia. A long run from slot 0
leaves the other factions fighting after retirement. Slot 2 starts near the
end of an Erythea game and reaches the congratulations screen without
patches. A full human victory, other DOS revisions and other platforms are untested.

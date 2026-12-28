# 剑芒罗曼史 port notes

## Original installation

`PLAY.BAT` installs `SB220.COM`, runs `GUN'SHIP.EXE` without arguments and removes the driver with `/R`. The SC00 event script runs `GunName.Gzx 1 /Max=6 /C` for name entry. Despite the extension, the editor is an MZ program. Setup, the DOS mouse utility, alternate audio drivers and the third-party trainer interface are outside the port.

[The generator](../generate.py) checks these SHA-256 digests before using the release-specific addresses.

| File | SHA-256 |
| --- | --- |
| `GUN'SHIP.EXE` | `3faf0b65caba3e2d4eec1333d53eae2269093686e16020117cfd46ae7a238819` |
| `SB220.COM` | `c4da0fe6cd67715a4bb21c112a7359d87c9655587905c7f5cf164442fda1e2e7` |
| `GUNNAME.GZX` | `93c05d1447d5e5951a6351e2f8aa9ac3500796408307b00c49fb9d211bedd413` |
| `GAME.INI` | `287b669511eedd7c4318510c109c874b099eab2969cafbb0e3297a96dfc478ca` |

The unpacked EXE and the supplied `.ORI` backup differ at image offsets 413Fh, 4142h and 4143h. The build takes the game from the EXE launched by the batch file. It neither depends on the backup nor applies a patch to it.

## Translation and runtime

- During generation, Unicorn executes the outer loader at `1F29:000E`, the prefix restoration and the inner unpackers. The last loader links relocation sites through the previous word at ES:[DI-1]. The hook at `3E2F:00A6` records 717 fixups. After the final far jump the game starts at `1000:0000` with SS:SP `2B8A:2800`. The 0x2E18E-byte relocated image has SHA-256 `9d8c451da59f1438de65cea2d3c90d2edb9c914fdf11acd436a4f735e13d491c`.
- The generated C dispatchers run all three programs. The COM at `0300:0100` stays resident after INT 21h/31h. IRQ0 invokes the game's INT 60h tick handler. Music uses INT 61h. The game installs its IRQ7 handler at `1AF1:02BC` and mouse callback at `19BA:0A03`. The runtime routes the original INT 68h, F1h–F4h, F6h and FAh–FCh handlers through their guest vectors.
- The title and gameplay call F1h/10h to install IRQ1 at `1038:0B8B` directly in the vector table. F1h/11h restores the BIOS handler. The port feeds the BIOS key buffer while the colour screen is active, then dispatches press and release codes through the installed handler. The name editor loads at `9000:0000`. DOS EXEC supplies the original command tail and the child still calls the parent's services. Exit restores the parent CPU, PSP and disk transfer address and returns the child status through DOS function 4Dh. The sound loader's temporary memory strategy requests use the host's conventional-memory allocator.
- The engine reads the supplied event scripts, maps, graphics, music and effects beside the executable. All translation is static. There is no runtime x86 interpreter. A transfer outside the discovered inventory reports the module and guest address.

## Controls and saves

Use the **1–8** keys above the letters at the colour screen. In this EXE the title is reachable by pressing **1**, then clicking through the logos. The options from top to bottom start a game, load a slot, change the hero's name and play music. Left-click to advance dialogue, pick a destination or choose a command. Right-click on the map or press Escape to open the party menu. Use the mouse for the slot list. In the music player the arrow keys move the highlight and Space starts the selected track. Escape cancels name entry. Its fifth command saves. In battle, click a character for orders or right-click an open tile for turn, retreat and display options. Close the window to quit. F11 and Alt+Enter toggle fullscreen.

The only writable game files are `SAVE/YOHGAS.SV1` through `SAVE/YOHGAS.SV5`. The asset pack seeds each slot from `PRM/YOHGAS.PRM`, identical to the three unused slots in this installation. To continue a DOS game, copy its slot into the new folder after backing up any existing file with that name. The desktop menu uses file modification times. Replays fix the displayed timestamp at 1995-12-22 13:15.

Each 28,659-byte slot is a concatenation of three buffers, described by `1412:1007`. The DOS writer and loader use the records directly without a separate checksum.

| Offset | Size | Contents |
| --- | ---: | --- |
| `0000` | `148B` | Label, party records at 0032h with stride DFh, inventory at 1449h and gold at 1489h |
| `148B` | `553F` | Viewport and map actors starting at relative offset 37h with stride 2A8h |
| `69CA` | `0629` | Script flags, word registers and strings. The current stage is word 1Ah in the array at relative offset 13Bh. |

The [fixture builder](../tests/saves.py) moves the camera, script position and actor coordinates together. Reconstructing the second slot at its original location must reproduce it byte for byte. All modified positions are loaded through the ordinary fifth slot. The verification suite checks the supplied first and second slot hashes in [verify.py](../tests/verify.py). Those two original checkpoints are required only for full verification. Ordinary builds and smoke tests work independently of the player's progress.

## Coverage

Save-based verification is **Complete**.

Windows x64, 2026-12-29. The port was developed against DOS Ports base
`ba7b3e0fbd4e5f7dde34fe8f2975f266fb0312ef` and pcrecomp
`f682cc3e0baff31f9bbf730afae43e762eef4c7c`. The 70 ordinary replays
used the installation above. There were no special entries and no excluded blocks.

| Module | Gameplay | Special | DOS comparisons | Union | Eligible |
| --- | ---: | ---: | ---: | ---: | ---: |
| SB220 | 241 (79.54%) | 0 | 303 | 303 | 303 |
| Gun'sHip | 6,113 (70.11%) | 0 | 8,719 | 8,719 | 8,719 |
| GunName | 268 (87.87%) | 0 | 305 | 305 | 305 |
| Total | 6,622 (71.00%) | 0 | 9,327 | 9,327 (100%) | 9,327 |

The shared checker verified 3,348 DOS paths with 27,647 visits. The inventory
SHA-256 is `de54d017d64f54ee93f1943a029a91727ac8934ecc375eaae529b831067b6b9e`.
The local coverage evidence is in `.work/yohgas/coverage-h880rvjz/`.

The regular build repeated all 70 cases on fresh copies. The ordered
inventories, 85 captured frames and all five slot files in each of the
two replay directories matched byte for byte. The keyboard pass retained
all 6,579 earlier gameplay hits and added 43. A separate launch from a
copy of the staged desktop directory reproduced the four title frames.
The desktop process also ran for four seconds with SDL dummy video and
audio. This was a startup check only. The SHA-256 manifest of the 977
original files was unchanged.

### Reproduction

Use the [Windows launcher](../../../docs/build.md#one-command) from the repository root. Both suites stage resources in new directories under `.work/yohgas/`. The coverage run additionally saves the ordered block inventory, one bitmap per replay and the DOS path reports.

```powershell
.\build.cmd yohgas --game "D:\DOS\YOHGAS" --verify --coverage --package-assets
.\build.cmd yohgas --game "D:\DOS\YOHGAS" --verify
```

### Gameplay evidence

The [smoke test](../tests/smoke.py) checks the intro, title, DOS vectors, FM activity and 19,495 PCM output frames. The save test loads the first slot (拉提村), saves to slot 3, then reloads that file in a new process. The NPC has moved by the time of the new save. The two checkpoints therefore have separate expected frames. The second slot (泉水邊) exercises another tileset, track and party.

The [routes](../tests/routes.py) use the number row, mouse motion, ordinary clicks and held buttons. They check both pages of the music player, name entry with Chinese and Latin characters, cancellation, item use, recovery, reordering, deployment, status, spell lists and committing or refunding experience. The two shops use prepared positions on the road. The weapon upgrade costs 55 GP and the selected purchase costs 1,000 GP. Trials with one coin less, the exact price and one more exercise the affordability check. Selling one medicine changes 200 GP to 210 GP.

- At the spring, the party starts beside the rat encounter at (20,48). The replays select friends and enemies, change movement and text settings, move, reselect, fight, heal, cast spells, revive a fallen mage, use items, end turns repeatedly and retreat. A trained party wins and returns to MAP04.
- The two ending checks **start immediately before the final encounter in MAP44F**. They use the installed second slot as the base, the post-dialogue scene flags, the boss at (18,88) and a party at (18,90). The defeat case keeps the early party. For victory, the prepared party has level 45, enhanced stats and movement, and unlocked spells. The attacks, lightning, enemy turn and last attacks still run through the battle menus.
- With story flag 0282h clear, MAP44_05 leads to END01. With it set, MAP44_06 continues to MAP45. The second replay walks up to the judge, returns to the messenger and the soul, and walks back for MAP45_01 and END02. Each branch checks the distinct ending resources, credits and final Ides logo. These are prepared outcomes. Neither proves an uninterrupted campaign from the start.

[Frame checks](../tests/frames.txt) are regression checks on inspected native frames. The independent [DOS tests](../tests/path_cases.py) compare compiled instructions and original DOS instructions from matching states. The fixtures supply a timer countdown, MIDI timing, an end-of-SysEx marker, font callbacks, a menu selection and action table indices. None of those synthetic states contribute to gameplay.

### Survey history

| Retained cases at each stage | Normal replays | Gameplay | All tests |
| --- | ---: | ---: | ---: |
| Title, save and cold loads | 4 | 2,912 / 8,504 (34.24%) | 100% |
| Same cases with the battle and item callbacks added | 4 | 2,912 / 9,316 (31.26%) | 100% |
| Battles, menus and both endings | 28 | 5,932 / 9,316 (63.68%) | 100% |
| Corrected table, shops, spells and longer combat | 49 | 6,254 / 9,309 (67.18%) | 100% |
| Experience, deployment, inventory and revival | 64 | 6,561 / 9,309 (70.48%) | 100% |
| Enemy inspection, movement cancellation and name editing | 67 | 6,579 / 9,309 (70.67%) | 100% |
| IRQ1, music navigation, editor cancellation and the field menu | 70 | 6,622 / 9,327 (71.00%) | 100% |

The item call at `1412:1D0B` indexes six handlers. The next eight words are offsets of object filenames beginning at `24F2:3C93`. Correcting the table boundary removed seven spurious heads with no gameplay hits. A separate review found the direct IRQ1 vector write at `1038:0B1A`. Including its handler added 18 block heads. No instructions overlap in the final inventory.

### Remaining gameplay gaps

The 2,705 gameplay gaps below all passed DOS comparison. Each segment count is taken from the normal replay bitmaps. Addresses are hexadecimal. Every uncertain branch stays in the denominator.

| Segment | Reason and limits of the survey |
| --- | --- |
| `0300` (62) | The original batch file installs one TSR. The game replaces the driver’s INT 60h IRET at 0184. Alternate installation states, the MIDI stream decoders around 0510 and the SysEx terminator at 0D8C depend on resident state and track contents. The music tests selected both pages. Playing the same tracks longer cannot change their encodings. |
| `1000` (26), `1B37` (1) | Startup checks for a missing mouse (0011), removable media (026B) and failed allocations (1B37:00CE). The original colour routine and its retry were exercised. The normal launcher provides a mouse and enough conventional memory. Even after the credits the game waits on the publisher screen, leaving much of the DOS exit path at 0074 untouched. Closing the desktop window ends the process outside the guest. |
| `1038` (174), `19BA` (60), `1EC6` (81) | System service alternatives, critical error handling at 1038:01FF, unused pointer functions, motion masks at 19BA:0BEC, window redraws and optional input callbacks. Tried menu wrapping, Escape, keyboard selection, cancellations, right-clicks, long holds and repeated movements. Multi-byte keyboard prefixes at 1038:0BAB and 0BEF require raw E0/E1 sequences outside the desktop scan-code mapping. |
| `111A` (311) | The disk service includes directory creation at 069C, alternate drives, volume label checks, allocation failures and optional executable loading. Trials included all five slots, an overwrite, a name-editor child and a fresh reload. The supplied game has a fixed directory layout and does not ask players to manage drives or free space. |
| `1214` (170), `130E` (124) | Graphics and font branches include less common drawing services at 1214:016B and 05BB, layout and scroll handling around 130E:0525 and 0CA0 and resource failures. The opening, shops, battles, name pages and two sets of credits reuse the same installed image formats and fonts. Changing a save cannot supply a different encoding. |
| `1412` (729) | Remaining item and target combinations (0D4C, 2E99), AI and movement branches (1F59, 26C8), effect and stat extremes (3DAA, 4462), script operations (5198) and resource errors (5A4F). The tests varied prices, HP, MP, spells, experience, party order, enemy selection and combat strength. Ten repeated turn requests and the final formation exercised both enemy and player actions. Further cases depend on particular terrain, party histories, script calls or random rolls. There is no verified checkpoint for every intermediate story state. |
| `1ABC` (36), `1AF1` (19), `2162` (1) | Sound driver teardown, allocation and configuration failures, other DMA channels (1AF1:0245 and 0264), and failure to match a track in the 23-entry table at 2162:003E. Both menu pages and story tracks used the fixed SB220 setup. A save does not configure the card or change the track table. |
| `1B61` (525), `1F6C` (349) | Sprite, movement and script services include unselected animation commands (1B61:233E), fallback callbacks, event operations (1F6C:0A92), arithmetic and input polling (1287, 1994). The long route crossed MAP45 in both directions. The remaining commands require specific scripted events or animation streams. Replacing scripts or manufacturing invalid operands would no longer verify a normal save load. |
| `9000` (37) | The editor ran from the title with both character pages, cursor changes, deletion, confirmation and cancellation. Remaining branches include alternate command-line parsing and cursor and keyboard transitions around 03DA and 07B2. SC00 supplies the same arguments on every invocation. |

The tests cover Windows x64 with this release only. Other platforms, other editions, physical DOS hardware, every story choice and every random outcome remain untested.

## Generator review

The saved baseline includes the ordered inventory, replay bitmaps, DOS path
and block reports, generator and test sources. The loader uses pcrecomp's
COM and MZ loaders, relocated pointer iterator, near tables and control-flow
discovery. The extraction stops and relocation hook belong to this exact
wrapper and inner loader. The callback addresses, command counts and data
boundaries describe Gun'sHip. No new general decoding, lifting or CPU
rule was needed. The pcrecomp fork and revision pin are unchanged.

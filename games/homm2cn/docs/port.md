# Heroes of Might and Magic II, Chinese CD edition

## Input

Run the builder with the installed game directory as `--game`. The DOS entry
point is `HEROES2.EXE`. This installation includes The Price of Loyalty.
`EDITOR2.EXE` and `INSTALL.EXE` are separate programs. Only the game is lifted.

| File | SHA-256 |
| --- | --- |
| HEROES2.EXE | `d1d3fa391e165905a51f67e498dacff7f8367b8b455e4623651620f5a39d1a7d` |
| CD/Track01.iso | `c617c047def7d1a5f95542dd1fddfc655a410e71ebca32fc3bba128906997bb1` |

The generator checks both revisions. The bound DOS/4G loader precedes a
Watcom LE image. The relocated code starts at 00400000h and ends just before
004C4CA0h. Data starts at 004D0000h. The entry is 00487474h and the initial
stack is 0050AA70h. Discovery uses fixups, the stack checker at 0048186Ah,
the interrupt stub table at 004BAD92h and game callbacks. The audit checks
switch destinations through the end of the main game code. A local lift
override records the preceding FSTP in the divide helper's x87 save frame.

## Playing

Place the executable, its runtime libraries and `dosports.ini` beside the
installed `DATA`, `MAPS`, `SOUND`, `GAMES`, `CD` and `HEROES2.CFG`.
Keep the CUE sheet and all tracks together. Run `Homm2cnPort.exe` with no
arguments. The port uses the executable's directory even when started from
another working directory.

- The built-in drive mounts `CD/HEROES2.cue` at startup. Track 01 supplies
  read-only ISO 9660 files on DOS drive D. The host checks for
  `HEROES2/ANIM/VOY24.SMK` and the full 43-track layout. The CUE labels
  tracks 02–43 as MP3, but the supplied files contain stereo Vorbis.
- The original code decodes the Smacker movies. The port handles Miles
  timer callbacks, PCM samples, alternating movie audio buffers and Red
  Book playback. Use the supplied CD music configuration. External MIDI
  drivers and remote multiplayer transports are unsupported.
- Press Esc to skip a movie. Left-click to select, right-click for details
  and double-click a destination to move. On the adventure map, E ends a
  turn, S opens the save dialog and K opens the kingdom overview. Click the
  text field before typing a new name. F11 toggles fullscreen.
- Saves go to `GAMES`. The write policy also permits the two high-score
  files in `DATA` and the game settings file. Keep backups of personal saves
  when playing. Replays use separate copies under `.work/homm2cn/`.

## Coverage

The verification suite uses the original `TUTORIAL.GM1` and
`子孙后代.GXC`, the installed settings and the original high-score table.
It requires the supplied versions for reproducible checkpoints. Reference
tests compare generated C pages to x86 instructions in Unicorn, including
registers, defined flags, memory writes and I/O. Faulting reference states
are retried with bounded indices, valid stack frames and nonzero divisors.
The native game does not use Unicorn.

### Retained routes

- Watch the complete four-movie opening through the title screen and check
  audio activity. Check missing CUE and invalid ISO errors separately.
- Load the tutorial through the standard original-map menus. End the day,
  save, restart, reload the changed slot and build in the castle. Inspect
  heroes, towns, resources, the kingdom overview, puzzle and dig response.
- Collect the chest and hire Maximus. The gold fixtures start at 1,499,
  1,500 and 1,501. After collecting 1,000 they straddle the 2,500 cost.
  Check the disabled and enabled purchase states. Build a guild, buy a
  spell book, meet another hero and transfer a troop stack.
- Move existing wandering stacks onto clear grass in copies of the
  tutorial save. Verify automatic victory and defeat, a targeted lightning
  spell, map spells, Dimension Door and the movement requirement for the
  return spell. Both combat results request their original CD tracks.
- Start Broken Alliance, collect resources and end a turn. Load the
  expansion campaign and enter `CAMP2_02.HXC`. Start the original campaign,
  choose Roland and enter `CAMPG01.H2C`. Start two-player hotseat on
  `FULLHSE.MX2`, hand over to green, inspect the hero and settings, and
  verify the multiplayer autosave. Check the high scores and quit through
  the game menu.
- The prepared standard ending starts outside Xabran. The suite repositions
  Gwenneth and increases three troop counts in a tutorial copy. After the
  siege it uses the actual autosave to set up the encounter with Skoran.
  After the level-up and yellow elimination it saves again, positions the
  last opponent at the green castle and restores movement. It then checks
  the final siege, `WIN.SMK`, name entry and the resulting `STANDARD.HS`.
  Every prepared slot loads through the ordinary game menus. No replay
  enters a function directly.

### Results and scope

Save-based verification is **Complete** for the supplied Chinese CD revision
on Windows x64. The coverage and ordinary Release builds passed the same 22
replays and 93 frame checks. The two runs also produced identical final
tutorial saves, hotseat autosaves and standard high scores. The ordered
block inventories match.

The Windows x64 host used project revision
`4fbb7629b8509b24395d6c9df085320b165e400b` as the base and the unchanged
pcrecomp pin `f682cc3e0baff31f9bbf730afae43e762eef4c7c`. The generator
lifted 215,439 instructions. The coverage directory under
`.work/homm2cn/coverage-*/` retains the ordered block map, gameplay bitmaps,
`probes.tsv`, `summary.csv` and `uncovered.md`.

| Measure | Blocks | Share |
| --- | ---: | ---: |
| Gameplay | 21,728 | 43.00% |
| Special entries | 0 | 0% |
| Independent x86 comparisons | 50,531 | 100% |
| Union | 50,531 | 100% |

No exclusions. The comparison covers each discovered block with a matching
input state. It does not imply that every campaign, random event or path
through the game has been played.

### Remaining gameplay gaps

The 28,803 unvisited blocks are grouped by linear address, with exclusive
upper bounds. The examples are addresses in the final uncovered list.

| Range | Missing | Survey and remaining conditions |
| --- | ---: | --- |
| 400000–404000 | 1,019 | The local hotseat route has no remote peers. Remote login, retries and disconnects (401541) need another DOS transport. The trading post (400010) requires a suitable scenario object and resource mix outside the tested town routes. |
| 404000–414000 | 1,329 | End-of-day processing, the campfire, pickups, battle results and siege saves exercise strategic decisions. Other AI choices (40508E) depend on combinations of player strength, destinations and unexplored terrain that the two source slots do not provide. |
| 414000–420000 | 1,401 | The spellbook, campaign choices and player handoff leave spell-list and player-specific cases. Sending a compressed game to another machine (41A623) requires a remote session. |
| 420000–42C000 | 1,462 | Field battles and sieges include archers, flyers, casualties and morale. Other results (425003) require precise stack order, terrain and damage rolls during a fight. A pre-battle save does not retain a live combat round. |
| 42C000–43C000 | 1,687 | Right-click views, map spells, the puzzle and digging cover the visible tutorial region. Other information states (42FBCD) and destination checks (4358E8) depend on fog, ownership, terrain and portals absent from that region. |
| 43C000–454000 | 3,671 | Tested recruitment on both sides of the price, guild construction and hero exchange. Scripted riddles (445273), special shrines and inventory refusals (447770) require matching object indices, scenario text, visits and hero history. Moving a wandering stack does not supply those records. |
| 454000–46C000 | 4,406 | Tested lightning, exploration spells, town and combat outcomes. The remaining spell effects (462F47) and combat evaluation (4678F4) depend on creature immunities, live effects, targeting and tactical AI. The installed slots contain no mid-combat states. |
| 46C000–48186A | 3,798 | Played a standard ending, original and expansion campaign starts, hotseat and the kingdom overview. Serial negotiations (475000) need another device. Later campaign events need consistent completed-map history, awards and carried heroes. The supplied campaign slot is at the second mission. |
| 48186A–493000 | 2,348 | Display, file, text, audio and compression helpers. Packet compression (48C260), allocation failures and alternate encodings depend on remote play, different resources or host failure. |
| 493000–496EF0 | 224 | Opening, campaign and ending movies exercised the disc and local decoder. Other decoder paths (493024) depend on Smacker flags, stream layout or read errors outside the tested movies. |
| 496EF0–4A0804 | 1,151 | Native Miles services handle the game's calls. Original driver management and debug logging need the DOS drivers executing in their original hardware environment. |
| 4A0804–4A8C50 | 1,465 | The menus, ranking entry and adventure windows use specific controls. Other list callbacks (4A255C), clipping paths and input states require different widget layouts or focus transitions that a save cannot preserve. |
| 4A8C50–4C4CA0 | 4,842 | DOS driver internals, Watcom runtime, interrupt stubs and numeric exceptions (4BBF40) depend on backend choice, unusual library arguments and hardware or error conditions. |

Only the current Windows x64 host with Chinese DOS filenames was tested.
The prepared standard ending does not establish completion of the campaigns.
No comparison was made on other platforms, with remote opponents, or with
a different release of the game.

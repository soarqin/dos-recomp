# The Legend of Darkmoon

## Original installation

`INSTALL.BAT` identifies `START.EXE` as the game and `SETUP.EXE` as the
separate configuration utility. This port supports the Traditional Chinese
release of *The Legend of Darkmoon* (隱月傳奇). The [generator](../generate.py)
checks these SHA-256 digests before applying any offsets.

| Input | SHA-256 |
| --- | --- |
| START.EXE | `4c2adfff99fabfbef675d45134613237ef0dd78b0d4c66b5694dc7ef56a0fb45` |
| MGA.OVL | `824e2e348404d262f23eb498c3e0051dde6fa2ef1b3d6159bf9927a3c709e60a` |

The tested `EOSPREFS.DAT` contains three little-endian words (3, 1, 1).
Keep both executables listed above with the data files. The game still
opens them during startup. Keep `CEOB.PAT`, `CHINFONT.COD`, `CHINFONT.FNT`,
the VOC files and the original `LEVELS.TMP` with the saves. Missing
`LEVELS.TMP` can cause an insert-disk prompt during loading.

## Controls

Press Esc during the opening street scene to reach the main menu. Choose
載入舊檔 and the first row to load the supplied party, or 重新建立新隊員 to
create four characters. Click PLAY below the portraits to start.

Click the arrows below the scene to move or turn. Right-click a portrait
to inspect equipment and right-click a held weapon to attack. Use the
lower-right button to camp. 遊戲選項 opens load, save, dismissal and quit.
Enter confirms a save name. Esc exits the final party portrait screen.

## Static translation

The resident MZ enters at 0200:0000 with SS:SP 3CB8:0080 and DGROUP
2DA7. The FBOV directory at file offset 3DE00h describes fifteen nonempty
overlays with 190 jump slots. The generator fixes up the slots and disables
the two disk overlay manager records. Fourteen overlays stay above the
VGA aperture. The voice driver runs at 0100:0000, below the environment
at 0180, so its interrupt handlers are in conventional memory. The Sound
Blaster F2h probe, one-byte DMA test and subsequent speech use IRQ5.

During INT 21h/4B03h the host copies the compiled MGA image to the
paragraph allocated by the game. Its 47 table segment words and one MOV
operand are relocated there. The driver dispatcher keeps the guest CS.
Interrupts, switches, dynamic clipping callbacks, the two mutable startup
instructions and the stack-built INT stub use static translation. Unicorn
is used only by the comparison tests.

The game uses the raw keyboard interrupt for menus and switches to the BIOS
queue during Big5 input. File writes are limited to `EOBDATA0.SAV` through
`EOBDATA5.SAV`, `FINAL.SAV`, `LEVELS.TMP`, `EOB2.TMP` and `EOBBKG.SCR`.
The two editor scratch files preserve the picture behind the input field.

## Reproduction

Use a copy of the original release with the supplied first slot intact
(46,891 bytes, SHA-256 `7a92cc1aa7742f2948842633c76219896a9f7be13ac5d7cdde93f29682a2831f`).
From the project root, run

```powershell
.\build.cmd eob2 --game "D:\DOS\EOB2" --test
.\build.cmd eob2 --game "D:\DOS\EOB2" --verify --coverage
.\build.cmd eob2 --game "D:\DOS\EOB2" --verify
```

The [smoke replay](../tests/smoke.py) saves to slot two, quits and loads
that slot in a new process. The [campaign suite](../tests/verify.py)
restores the first slot and level scratch file before each case. Prepared
saves retain the 20-byte description, six 345-byte character records and
little-endian party state at byte 2090. Level, sublevel, tile and direction
occupy two bytes each. The game loads each save from the title menu.

The two ending cases start from a game-written save on level 16, sublevel
1, tile 497 facing west. They give the front characters +3 swords and set
the first monster record in the level snapshot to the human or dragon form
on tile 496, with one hit point left. The human fight exercises the
transformation. The dragon fight checks `FINAL.SAV`, all twenty EOBF clips,
the last portraits and the return to DOS. These cases do not establish
a continuous playthrough.

## Coverage

Save-based verification is **Complete** on Windows x64.

The Windows x64 run used DOS Ports base `2c8158a10c39b95fcf93ce9d5cc5e2d41052e2f6`
and pcrecomp `f682cc3e0baff31f9bbf730afae43e762eef4c7c`. The initial
two replays covered 4,855 of 17,557 blocks (27.65%). The 43-replay
survey reached 8,480 (48.30%) and exposed the failed speech probe.
Moving the driver below the PSP and following its interrupt handlers
added fourteen blocks to the inventory. Both the introduction and
ending now open all twenty respective clips and produce PCM transfers.

| Module | Normal replays | Gameplay | Special | DOS comparisons | Union | Eligible |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| START and Borland overlays | 10,027 | 59.57% | 0 | 16,833 | 16,833 | 16,833 |
| MGA driver | 519 | 70.33% | 0 | 738 | 738 | 738 |
| Total | 10,546 | 60.02% | 0 | 17,571 | 17,571 | 17,571 |

The 78 replays used normal launches, with no exclusions. DOS checks
compared 7,759 paths (63,440 visits) against the compiled dispatcher.
The union covered 100% of the inventory. The [path fixtures](../tests/path_cases.py)
supply a valid heap resize, callback slots, IRQ chains and return frames.
The ordered block list, bitmaps, `paths.tsv`, `blocks.tsv`, `summary.csv`
and `uncovered.md` are retained locally in
`.work/eob2/coverage-wisdkuto/`.

The regular Release build repeated the suite in fresh directories. All
111 frame checkpoints matched the instrumented run. The 58 retained
frames and all five retained save files, including repeated copies and
`FINAL.SAV`, were byte-identical. The ordered inventory had SHA-256
`7f784bae4afa2a88482859ab5812eb1bfd49c8ef1e86cfc12bebe2ced28cc371`.

### Remaining gameplay gaps

The 7,025 blocks outside normal replays passed only in the DOS comparison
suite. The following groups include representative guest addresses.

| Area | What the replays covered and what remains |
| --- | --- |
| Startup, memory and DOS files (0200:006A, 0200:9F58, 1F0A:08FE, 209E:002B, 215D:006B, 251D:0009, 24FC:007F) | Cold starts, missing save slots, creation, reload and exit use the supplied stack, conventional memory and directory. The host does not swap Borland overlays or emulate a failing disk. Low-memory recovery, alternate drives and critical errors require a different environment. |
| Text input, keyboard and mouse (0200:2000, 0200:2D38, 2316:0061, 25F8:004C, 2624:024A) | The tests switch keyboard handlers, enter names, confirm the original text prompt and navigate menus with keys and clicks. The optional EXTBIG5.COD is absent. The supported keyboard and mouse cannot exercise all composition tables, firmware responses and no-mouse startup. |
| Display, resources and audio (0100:006C, 0200:71DD, 1DF7:0425, 2056:0028, 22D3:000E, 2425:0002, D000:03FB, D000:1EE3) | The two long cinematics, sixteen levels, combat and inventory vary the sprites, clipping, fades and speech lengths. These resources do not use all graphic formats, alignments or sound commands. Only MGA is supplied. The two alternative sound settings exercise the silent and SND paths. PC speaker output is not synthesized. |
| Party creation and transfer (B000:00BC, C0A0:0044, C19E:028A) | The tests create four named characters, change attributes, delete a character and cancel a transfer. The installation contains no original Eye of the Beholder I party file. Import conversion, its class combinations and invalid-party paths remain untested. |
| World and dialogue (18ED:009C, BB23:019B, BCB0:005D, B5AA:00B5, 126F:00D8) | The suite tries both sides of a door, stairs, the forest and temple transitions, a portal, the priests and their dialogue. Additional NPCs, quest items and one-time triggers depend on coherent earlier event flags, script variables and map edits across several levels. A change of tile alone cannot reconstruct that history. |
| Inventory, status and camp (0FFD:009E, 10FC:0006, B32D:002A, BE24:0025, BF68:0073) | The suite covers four and six members, dismissal, dropping items, throwing food, reading stats, scribing, resting, hunger, poison, defeat, ordinary saves and the final export. Rare item restrictions, timed ailments and NPC-specific equipment need matching character and item histories. |
| Combat and magic (0DF1:0060, 1394:001C, 1513:0019, 17BB:0037, 1BA5:0000, 1C8E:0022) | The wolf fight runs for 48 seconds on the replay clock. Prepared spellbooks exercise 13 mage and 11 priest spells, including projectile and target selection. The final fights cover transformation, dragon breath and victory. Higher spell tiers, immunities, saving throws and timed effects depend on enemy, party, positioning and prior casts. The supplied party cannot naturally cast every spell. |
| Cinematics and overlay stubs (B972:0400, B7A4:0238, 2D53:0020, 2D9F:0025) | The tests skip and replay the opening and watch the ending through the last portraits. The remaining entries include alternate playback conditions and unused call slots. Fixed media and a single voice device limit which callbacks can run. |

Only Windows x64 was tested. The tests compare rendered frames, saved
fields, audio activity and DOS execution paths. They do not assess physical
audio hardware, every dialogue branch or every original hardware setting.

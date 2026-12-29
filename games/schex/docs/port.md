# Schwarzschild EX

## Playing

Run `SchexNative.exe` beside the original files. Leave the folder writable for the six save slots and settings. The original DOS batch files and a system-wide CD mount are unnecessary.

- Let the publisher logo play. Right-click during the opening to advance to the title and again to enter the campaign. A new installation without saves goes into the opening dialogue. With saves present, the startup menu offers load and restart.
- Left-click to select a command, confirm or advance dialogue. Right-click on the map to open the command menu. Use the system menu to save, load, change the palette or exit.
- Use **Next Turn** at the bottom of the map and confirm. In battle, choose orders for the individual units, confirm the line-up and select a formation when prompted.
- F11 and Alt+Enter toggle fullscreen. See [desktop settings](../../../docs/build.md#desktop-settings) for volume, scale and aspect ratio.

## Supported installation

This port targets the Chinese release whose `PLAY.BAT` and `GO.BAT` install XHD, CDP, TSR1 and TSR, then run START. [The generator](../generate.py) checks the SHA-256 of all twelve programs plus the CUE and ISO. The extra extensionless `OP` and the font utility `FONCHG.COM` are outside this launch chain. Closing the host discards resident memory, so DOS removal commands and the final switch back to text mode are unnecessary.

Preserve `SETUP.INI` with its original `C:\GAME` data and save paths. The port maps this DOS directory to the executable directory. It uses the two HWAEI font files, `2.FLI`, `CD_TRK.CFG`, `SCHWA.CFG`, the four list files and the `DAT` and `VIS` directories. Keep the child EXEs available for START's file checks. Only `SCHWA.CFG`, two-digit `SCHWA` save names and `TEMP.SAV` are writable by the DOS programs.

### Disc and display

The [mixed-mode reader](../../../common/cd_audio.h) exposes drive D from `CD/schex.cue`. The first file is a 2,048-byte-sector ISO 9660 image. The sheet labels the following files MP3, but `Track02.ogg` through `Track18.ogg` contain stereo Vorbis. With the recorded gaps, the disc spans 200,819 sectors. Track 2 starts at sector 12,949. The port handles CDP's absolute minute/second/frame play requests and Q-channel position queries. The guest selects tracks using `CD_TRK.CFG`.

The 320 × 200 FLI player uses mode 13h. TSR1 switches to 640 × 400 indexed VBE mode 100h. The port maps the window at A000h to one of sixteen 64 KiB banks. MAIN selects its back buffer at bank 8 through INT 10h/4F07h with CX=114 and DX=819. SENTOU uses bank 5 with CX=0 and DX=512. The renderer can now take its height, bank count and display start from the port. The mode 61h defaults remain 480 rows, eight banks and offset zero.

### Translation

| Module | Program | Base segment | Role |
| --- | --- | --- | --- |
| 0 | XHD.COM | 0200 | INT 75h extended-memory service |
| 1 | CDP.COM | 0310 | INT 71h CD requests |
| 2 | TSR1.EXE | 0450 | INT D8h graphics service |
| 3 | TSR.EXE | 06A0 | INT C8h Chinese glyphs and IRQ0 |
| 4 | START.EXE | 0900 | Launch, memory management and child return codes |
| 5 | FLI.EXE | 1000 | Publisher animation |
| 6 | XLD.EXE | 1000 | XMS file cache |
| 7 | OP.EXE | 1000 | Opening and title |
| 8 | MAIN.EXE | 1000 | Star map, commands and campaign events |
| 9 | SENTOU.EXE | 1000 | Tactical combat |
| 10 | INTER.EXE | 1000 | Seven interludes |
| 11 | ED.EXE | 1000 | Ending and credits |

The COM entries begin at offset 0100h, TSR1 at 002Dh and the other MZ images at zero. START keeps its own stack below the child arena. EXEC transfers the command tail and returns the child's status to START. MAIN and SENTOU exchange state through the game's original cache and `TEMP.SAV` protocol. A request for battle returns 50h, a numbered interlude returns 1 through 7, and the ending returns 4Fh.

Discovery follows the Borland startup records, stream and formatting callbacks, mouse and interrupt entries, switch tables and software floating-point handlers. XMS manager calls are synchronous host services. The compiled games use their own instructions for dispatch, game logic, rendering and transitions. Unicorn runs only in the DOS comparisons.

## Reproducing the tests

```powershell
.\build.cmd schex --game "D:\DOS\SCHEX" --test
.\build.cmd schex --game "D:\DOS\SCHEX" --verify --coverage
.\build.cmd schex --game "D:\DOS\SCHEX" --verify
```

The [smoke test](../tests/smoke.py) starts without saves and checks both logos, CD playback and the first campaign dialogue. Full verification needs the [three distinct recorded saves](../tests/controls.py) from slots 1, 4 and 5 and the original menu positions. The supplied slots 2 and 6 duplicate slots 1 and 5. All tests stage their own writable copies under `.work/schex/`. Headless DOS dates are fixed for deterministic menus.

The [save test](../tests/verify.py) loads slot 1, saves to the empty third slot, exits to START, then reloads slot 3 in another process. It compares the save byte for byte and checks that the same map reappears. [Campaign replays](../tests/campaign.py) compare captured 640 × 400 frames with [reviewed hashes](../tests/frames.txt) and check the requested tracks and program transitions.

### Prepared positions

Save edits preserve the fixed-width fields, CRLF lines and 16-bit section totals. Each prepared file enters through the ordinary load menu.

- Slot 1 exercises equipment, command assignments, fleet and system menus, foreign affairs, information and palette changes. The ship purchase cases use 5, 6 and 7 funds for a unit costing 6. The treaty cases use 5,559, 5,560 and 5,561 against a demand of 5,560.
- Slot 4 starts in April 4000. The defense cases select automatic orders or command individual units. The automatic replay returns to the May map. Variants change the chapter, flag 8 and the relevant story counters before the battle. These cover interludes 1, 3, 4, 5 and 6.
- The slot 5 capital scenario restores system 8 to country 2, gives each of the six planets one point of defense and places the first player fleet beside it. Capturing the capital leads to interlude 2.
- The last-system cases start immediately before the assault, derived from slot 5. They activate country 18 with system 63 at (28, 32), set the war and research fields, and place the attacker at (27, 32). The two supporting fleets occupy (28, 30) and (28, 36). The encounter flags trigger interlude 7. With the final flags set, MAIN at 4465:003C counts type 17 ships at the two supporting coordinates. Compare 3,199 and 3,200 ships at 4465:1FF9. The former reports failure. The latter leads to ED, track 18, the credit roll, the final galaxy and exit. The victory test begins with this prepared assault.

## Coverage

Save-based verification is **Complete** on Windows x64. The regular and instrumented builds used separate, fresh copies. SHA-256 checks matched all 81 captured frames, 69 save files across the runs, 35 retained traces, replay inputs and `SCHWA.CFG` files. The coverage directory printed by the builder contains the ordered block inventory, replay bitmaps and DOS comparison reports.

Windows x64, DOS Ports base `ceec679` plus this port, pcrecomp `f682cc3e0baff31f9bbf730afae43e762eef4c7c`. The supported MAIN and SENTOU SHA-256 prefixes are `e942b023140d36e0` and `00cad2d0b11bd5f9`. The CUE and ISO prefixes are `c3482ad7f038e02c` and `4552efca6facea5a`. See [generate.py](../generate.py) for the complete list.

| Windows x64 pass | Ordinary starts | Gameplay | Special starts | DOS comparisons | All tests |
| --- | ---: | ---: | ---: | ---: | ---: |
| New game, save, exit and reload | 3 | 8,244 (17.75%) | 0 | 46,437 | 100% |
| Strategy, combat and first story cases | 31 | 19,650 (42.32%) | 8 | 46,437 | 100% |
| All seven interludes, both final outcomes and CD selection | 35 | 21,904 (47.17%) | 1 | 46,437 | 100% |

The intermediate survey used borrowed child exit codes to exercise the players separately. The final suite removed those entries after the campaign saves reached every player. All 19,650 earlier gameplay hits remained. The single [special audio replay](../tests/media.py) reached 7,461 blocks, all also visited in normal play. The union is 46,437 of 46,437. The [DOS path checker](../../../common/tests/paths.py) compared 19,074 paths and 178,763 block visits with the [port fixtures](../tests/path_cases.py).

The ordered inventory contains 46,471 blocks. Its SHA-256 is `b7347afde9069495b2ce9036d94134a3685d2b50b86dab21759ea9ec2a9f7c2b`. The 34 exclusions are the two copies of the Borland hardware math probes at 1000:03A4 through 1000:03F4. At 1000:0394 the 386 PUSH SP result rules out the 8086 branch. At 1000:039E INT 11h reports no coprocessor. The launcher environment supplies no hardware override. MAIN and SENTOU install their software handlers instead.

### Remaining gaps

The unvisited addresses below are examples from the gameplay report. Except for the hardware probes above, the comparison denominator includes the unvisited branches.

| Area | Representative CS:IP | What the replays covered and what remains |
| --- | --- | --- |
| XHD, CDP and both TSRs | 0200:0B7C, 0310:0439, 0450:003A, 06A0:0010 | Normal installation, cache moves, audio and text rendering run on every boot. Low XMS, missing MSCDEX, duplicate loads, removal arguments and unused driver functions require another environment or launch sequence. |
| START, FLI and XLD | 0900:0067, 131E:058E, 1000:3239 | Both opening paths, child handoffs, cache loading and teardown use the same files. Alternate compressed chunks, option parsing, incomplete reads, low-memory and diagnostic branches depend on other resources or startup parameters. |
| OP, INTER and ED | OP 1BA7:0162, INTER 13BD:06FA, ED 143E:06EF | The long opening reaches the title, the short start skips it, and all seven numbered scenes return to MAIN. ED finishes the credits and exits. The remaining display, input, decompression and alternate driver branches depend on different media, hardware or timing inside a fixed scene. |
| Shared Borland libraries | MAIN 1000:2F5B and 4BF7:1211, SENTOU 1000:30CF and 4221:1211 | Save parsing, formatting and combat use a subset of the runtime. Extra format conversions, error returns, uncommon numerical operands and software math exceptions cannot be selected directly from a save. |
| Campaign and strategy | 3FA8:1BF6, 4308:09D1, 4465:11DF, 46BB:0E5B, 375C:154B, 3972:2324 | Early turns, three positions, alternate chapter states, purchases, sale, diplomacy, assignment and both final strengths cover the main decisions. Other event orders require linked changes to country survival, fleet losses, territorial control, previous dialogue and AI turns. The supplied saves do not preserve those histories. |
| Tactical combat | 1906:252C, 2943:0D44, 1636:0F5A, 2B0D:0709, 34AF:205D | Two consecutive encounters, planetary defense, a capital assault and manual unit orders exercise different formations and damage reports. Remaining combinations involve specific weapon ranges, casualties, AI movements and transient targets inside SENTOU. The campaign slots resume on the map. They do not capture those mid-battle states. |

### Limits

The supplied edition has two mixed-encoding glyph requests in the research and construction panels. The original font TSR at 06A0:0576 computes XMS offsets FE20Eh and 1101DEh for 8140h and 90C7h. A DOS reference run reproduced both offsets. They fall outside its 600 KiB allocation. The host returns the XMS source-offset error and leaves the destination unchanged. A space or unit label can display incorrectly. The purchase and treasury checks still pass.

The 35 normal starts selected 15 audio tracks. The separate audio test changes only the copy of `CD_TRK.CFG` to request tracks 5 and 13 and checks that the map still matches slot 1. The regular build also checks that a missing CUE, a malformed ISO and a missing first audio file report the offending filename before DOS startup.

Other platforms, other CD pressings and uninterrupted play from a new campaign to the credits remain untested.

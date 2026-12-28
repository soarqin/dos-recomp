# Khan3 desktop port

## Original installation

The supported Traditional Chinese DOS release starts with `PLAY.BAT`. The [generator](../generate.py) checks all five SHA-256 digests before using any revision-specific addresses. No unpacker or DOS emulator is needed at runtime.

| Module | DOS program | Entry | Role |
| --- | --- | --- | --- |
| 0 | KOEI.COM | 0200:0100 | EXEC, child status and shutdown |
| 1 | FMDRV.COM | 0300:0100 | Resident INT 66h service, IRQ0 and FM commands |
| 2 | OPEN.EXE | 0900:3BC0 | Opening sequence |
| 3 | MAIN.EXE | 0900:43CE | Scenarios, strategy, tactical combat and saves |
| 4 | END.EXE | 0900:3B44 | Ending sequence |

The MZ images share a load address. The shell and FM driver remain resident. The shell compares MAIN's exit code with 64h at 0200:031B for an ordinary exit and invokes END for zero. The CRT uses stack-built interrupt stubs. The generator translates these calls with the original interrupt argument. MAIN selects its decompressor through DS:2252 and sets callbacks both through relocated tables and paired writes to DGROUP. The four writable glyph operations and MAIN's four NOP/NOT slots at 0900:0CB2 through 0CD0 are translated ahead of time. Unexpected encodings or targets stop execution.

## Controls and files

Press Escape during the opening. The initial logos can finish before the game responds. Click at the input prompt to use the mouse, or press a key for keyboard mode. Left-click menu entries and use the on-screen keypad for amounts. The native host draws the mouse cursor when the game requests it. Enter confirms the highlighted keyboard choice.

Keep the original `.DAT`, `.16P` and `.GK2` files beside the executable. The graphics data, portraits, fonts, music data, officer records and scenario data stay in the user's copy. Only the following DOS names are writable.

- `SAVEDATA.GK2` holds the ordinary saves. Choose 機能 → 保存 and select a slot. Choose 繼續進度 at the main menu to load it.
- `SCENARIO.GK2` holds progress for the world scenario. MAIN opens it for update at 0900:A4BE through 0900:4BC4. Back up both files before playing.

The 156-byte header contains six status bytes and five 30-byte labels. The supplied save file has six 8,080-byte records (48,636 bytes total). The scenario file has five records with an extra six 351-byte sections per record (51,086 bytes total). Keep the existing files even if slots appear empty.

## Coverage

Save-based verification is **Complete** for this revision on Windows x64. The native build targets `x86_64-windows-gnu`. The pcrecomp revision is `f682cc3e0baff31f9bbf730afae43e762eef4c7c`. Reproduce with the [build instructions](../README.md#build) and add `--coverage` to `--verify`. The full survey uses the matching 1195 and 1196 saves and the 1196 world scenario supplied with this installation. The [routes](../tests/routes.py) check these records separately and report skipped cases if a player has replaced them.

| Module | Gameplay | Special entry | DOS comparisons | Union | Eligible |
| --- | ---: | ---: | ---: | ---: | ---: |
| KOEI | 29 | 32 | 63 | 63 | 63 |
| FMDRV | 454 | 360 | 633 | 633 | 633 |
| OPEN | 1,252 | 659 | 2,099 | 2,099 | 2,099 |
| MAIN | 10,900 | 0 | 18,909 | 18,909 | 18,909 |
| END | 0 | 921 | 1,588 | 1,588 | 1,588 |
| Total | 12,635 | 1,972 | 23,292 | 23,292 | 23,292 |

The 68 normal replays reached **54.25%** of the translated inventory. All tests reached **100%**, with zero exclusions. The single special replay adds 924 blocks beyond gameplay. It starts at the shell with FMDRV and OPEN, substitutes MAIN's zero exit status, then plays END from the beginning through the credits and DOS shutdown. It does not establish a campaign victory.

The [DOS path fixtures](../tests/path_cases.py) compare the compiled dispatchers against the relocated instructions using 11,408 paths and 93,058 block visits. Fixtures include the lower display page, relocated command tables and the real return continuations into four fatal-error loops. The checker compares control flow, registers, defined flags, memory and I/O. These comparisons do not measure how often commands are used in gameplay.

### Gameplay evidence

- The [smoke test](../tests/smoke.py) checks the opening logo, FM writes and nonzero output, input selection and the first scenario. The longer opening test lets the story play through to its restart.
- The [save test](../tests/verify.py) starts the Mongols in spring 1184, answers two demands, saves in slot three and exits through the menus. It checks the slot flag, label, payload and adjacent records. A new process reloads that slot and reproduces the original command frame. Further launches cover overwriting, policy, staff, military, domestic, diplomacy, merchant, information and system commands. Some checks stop at a prompt or a refusal.
- The survey also uses two-player setup, keyboard selection, computer play with battles shown and hidden, and a long run through the fall of the last rival in winter 1270 and back to country selection. A player-directed attack on country 2 covers supplies, automatic and manual deployment, marching, delegation and return to the strategic map. The separate 1195 save exercises orders with multiple territories. The 1196 cases include a second world ruler, a world expedition, winter and an observer game through 1204.

The final plain `--verify` run repeated all 68 normal replays in fresh copies. All 87 frame files matched the instrumented build byte for byte. The saved records and traces also matched across the 67 corresponding replay directories. The save test reuses its directory for the cold start. Its final trace records the load. Both builds separately assert the shutdown before reloading.

The baseline under `.work/khan3/coverage-2du8rnew/` retains the ordered block list, replay bitmaps, DOS paths, per-block results, summary, remaining gaps and checkpoint hashes. The game, generated code, release binaries and local test outputs are excluded from version control.

### Remaining gameplay gaps

The 10,657 blocks outside ordinary gameplay remain eligible. Examples below use relocated segment addresses.

| Group | Gaps | Conditions and limits of the survey |
| --- | ---: | --- |
| KOEI | 34 | 0200:021A handles failed children, 0298 handles critical errors and 0385 installs a fallback mouse vector. The verified images load and the host supplies a mouse. The normal exit and the special END return cover separate shell branches. |
| FMDRV | 179 | 0300:010A, 0CB5 and 0ECB include alternate resident entries and sound commands. Opening, campaign, battles, music settings and the ending exercise the supplied streams. A save cannot request an arbitrary driver command. |
| OPEN | 847 | 0900:003E is the break handler and 67BC is the missing-resource spin. The complete loop and early exit leave error, formatting and graphics variants such as 4542 unused. There is no opening save. |
| MAIN 0900 | 1,822 | File failure at 002D, the error loop at 4BBA, carry-over selection at 9DFC and the 1FCD = 8 branch at B3AA require different file or campaign state. The 1184 and 1195 runs, computer unification and loading existing 1196 progress did not reproduce a player-controlled handoff. |
| MAIN 185C | 2,947 | The command dispatcher at 0900:C042 uses DS:584C. Entry 10 reaches E1C6. The submenu dispatch at 185C:5C08 uses DS:82EA, including 5602. The single-territory and multi-territory replays vary target, officer and amount. Unavailable choices and later officer or diplomatic outcomes depend on the current ruler, available units and other countries' responses. |
| MAIN 27DC | 2,776 | The tactical table at DS:ABEC accessed by 27DC:35B6 leads to 90DC and B736. Manual deployment, automatic placement, delegation, movement orders, watching sieges and ending orders leave some negotiation, target and battle-result branches unused. The strategic save precedes deployment and does not preserve a mid-battle command or opponent response. |
| MAIN 3756 | 464 | 27DC:F782 selects callbacks at DS:CEA0 using DS:ACEB. The recorded battles reach 19CE and 25DE but leave 0A88 and 17C0 unused. Replaying different deployments and longer automatic battles cannot directly select a particular internal combat phase. |
| END | 1,588 | The special launch covers 921 blocks. No strategic slot starts at the final world victory. Neither the Mongolia observer campaign nor the world saves provide that transition. |

The suite leaves a continuous player-led world conquest, new scenario export, every succession and combat outcome, physical audio devices and other platforms unverified.

### Generator review

The existing pcrecomp hooks cover relocation, BX switches, stack interrupts and writable opcodes. The additional callback roots depend on the addresses and roles of this revision's DGROUP slots. The paired stores also construct data pointers, so treating them all as executable would introduce invalid targets. The port keeps these choices local. No change to pcrecomp or its pin was needed.

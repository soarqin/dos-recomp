# Great Age port notes

## Original installation

The tested Traditional Chinese edition has five MZ executables and the external Borland EGAVGA.BGI driver. The generator checks all six SHA-256 digests before translating their respective images. SDFA.EXE is PKLITE packed. Unicorn stops at its unpacked Borland entry. The native executable runs the compiled resident timer and INT 66h service, then GRT.EXE, WAR.EXE, SR.EXE and GRTE.EXE in PLAY.BAT order. GRT.GLB and GRT2.GLB use the matching GTB indices. Leave the original graphics, data, sound banks, music and driver beside the executable.

WAR and SR move the linked Graph filter to a paragraph boundary. The graphics driver is allocated on the Pascal heap. Its callback at offset 0010h changes from RET to a far call into the filter. SDFA stays below 0800h across program switches. The introductory and closing programs use doubled mode 13h. The campaign uses two 640 by 350 pages in mode 10h.

## Controls and saves

Use Esc to advance the title, then the number row and Enter. Choose 1 to start a new game or 2 to select a save. The original manual question remains in the game. At the command prompt, 15 opens system options. Select 1 to save, choose a slot and confirm with Y. Return to 15 and select 8 to quit.

Keep both SAVE(n).DT1 (14,683 bytes) and SAVE(n).DT2 (18,291 bytes). The first stores the month at offset 2 and scenario at 3945h. The second holds 39 records of 469 bytes. WAR checks for existing media before writing, even in a vacant slot. The host allows creation at the two save calls only. MEM_WAR.DAT and CONFIG.DAT can also change during play. Verification uses isolated copies and relies on the original July saves supplied with this installation.

## Coverage

Save-based verification is **Complete** on Windows x64. The build uses DOS Ports revision ba7b3e0fbd4e5f7dde34fe8f2975f266fb0312ef with this port added. The pcrecomp revision is f682cc3e0baff31f9bbf730afae43e762eef4c7c. The first full run covered 7,862 of 33,470 eligible blocks (23.49%) in three gameplay replays. It checked title audio and frames, loaded slot 1, saved August to slot 9, exited through both closing programs and opened slot 9 in a new process. The DOS checker compared all 33,470 eligible blocks in 14,949 paths. Eleven blocks in SR's hardware-only x87 detection branch are excluded. The host uses the linked software implementation. There were no special entries. Other platforms are untested.

After setting the BIOS EGA memory field for a 256 KiB card, the province and officer reports display distinct ink and paper colours. A second run expanded coverage to 13,970 gameplay blocks (41.74%) from 44 normal replays. It adds both supplied saves, all three chapters, all fifteen strategic command menus and deployment in Shaanxi. Four special replays covered 2,688 blocks, including shared startup paths. They start after the sound driver, with CONFIG.DAT flags 20h or 40h for SR and 01h or 02h for GRTE. They exercise the post-campaign presentations only. They do not play a campaign to victory or defeat.

The next 98-replay run reached 17,206 gameplay blocks (51.41%). It added independent month, treasury, food, credit and campaign option changes to slot 1 copies. The unmodified saves also drive the sustained campaigns, two-player start, recruitment, production, trade and combat routes. The long inputs run for up to 180 seconds of guest time per process. The low-supply battle reaches the withdrawal prompt after the force runs out of food. The high-supply route lasts through the turn exchanges and returns to the strategic map. The four special entries still covered 2,688 blocks and the DOS union remained 33,470 (100%).

The final instrumented run extended slot 2 to negotiation, delegation, aid and spending decisions. Three more slot 1 copies set Henan's food at 99, 100 and 101. Of 33,481 generated blocks, 33,470 are eligible. The 109 normal replays covered 17,411 (52.02%). Four special entries covered 2,688, including 949 outside normal play. The DOS path comparisons cover all 33,470 for a union of 100%. The remaining 16,059 gameplay gaps include blocks checked only by DOS comparisons or special entries.

The final build without counters reproduced all 112 frame captures and the two slot 9 files byte for byte across 108 fresh directories. The cold restart shares its directory with the preceding save. The four direct entries run only in the instrumented suite. The ordered inventory and both run logs were retained locally.

The verified Windows x64 inventory has SHA-256 `9619ec06c342b5b3135aac6ddd10e65f544633ac8026eadbca14f28705719ace`. The launcher keeps blocks.txt, replay bitmaps, paths.tsv, blocks.tsv, summary.csv and uncovered.md together under the reported `.work/greatage/coverage-*/` directory. Reproduce the instrumented and ordinary checks from the project root with the original installation.

```powershell
.\build.cmd greatage --game "D:\DOS\GREATAGE" --verify --coverage
.\build.cmd greatage --game "D:\DOS\GREATAGE" --verify
```

### Remaining gameplay gaps

The addresses below are guest CS:IP pairs from the gameplay gap inventory. The DOS path suite checks the instruction semantics independently, including the BGI far-call slot, the filter's saved return addresses, Pascal's software floating point and PKWARE buffer copies. Those comparisons cannot certify an entire campaign.

| Program and examples | Conditions and practical limits |
| --- | --- |
| SDFA 0200:006A, 0200:092D, 03B4:0FAD | The normal driver installation, resident services, title, chapters and closing music exercise the available AdLib device. The unvisited startup, formatting and driver branches depend on DOS memory, prior vectors, alternative command tails or instrument events outside the played tracks. A campaign slot cannot change the resident environment. |
| GRT 0800:0CAB, 0B6B:05F2 and GRTE 0800:105C, 0B65:09E5, 0DC8:0E48 | The suite skips the introduction with Esc and also watches the uninterrupted title for 90 seconds. Both GRTE selectors run to exit. Other stream, allocation and decompression cases would require different archives or invalid input. |
| WAR 0800:0761, 0938:0E05, 0B71:2D8E, 2629:0888 and 2763:7404 | All three scenarios, two-player setup, multiple commanders, both July slots and the August reload exercise different news and turn orders. Copies vary the month up to December, reserves and the option byte at 3910h. Additional events depend on a particular history of territorial changes, turn order and random draws. The slot does not restore the instruction inside an ongoing event. |
| WAR 14B9:12DE, 17C1:05A3, 18CF:0287, 195F:0A67 and 1AB7:044E | Trade, disturbances, ceasefire attempts, borrowing and delegation depend on ownership and the commander's location. The second slot changes the home province. The tests include accepting and declining requests, no credit and loan amounts of 0, 5,000 and 5,001. Further negotiations need a different set of relationships and active wars. Changing ownership alone would leave the officer and province lists inconsistent. |
| WAR 1CF6:2683, 222D:14EF, 2763:2BE2 and 5121:0A23 | The routes select each recruitment and reorganisation category, page through reports and exercise both saving and loading. The available commands depend on the officers present, their units, available factories, reserves and the current command budget. Reproducing further cases would require matched officer and unit records and an earlier sequence of orders. The save files do not contain a partially entered order. |
| WAR 3163:08C1, 3232:1DAC, 377B:0AD7, 390B:058D, 3A64:27C7, 421C:14AB, 4597:1395 and 47EF:29F4 | Deployments include the attack on Shaanxi and the second chapter's defensive battle. The long attacks use different supplies, let the computer respond, and continue through the battle report. Further tactics require particular terrain, unit positions, live movement, combat rolls or simultaneous attacks. The campaign menu offers no tactical mid-turn save. |
| WAR 56C6:08BA, 5877:132A, 5A15:03E8, 5A77:00AE and EGAVGA 9000:0778 | The campaign requires a VGA adapter and uses only part of the linked Graph filter, fonts, drawing operations, keyboard library and error handlers. Different adapters, damaged files and memory exhaustion cannot be selected through ordinary campaign input. |
| SR 0800:00B8, 08C4:0A55, 0A6D:0996, 0C03:03D4 and 0C65:226D | The normal quit path skips SR's historical scenes. Both scene selectors were exercised separately after driver startup. Other gaps include floppy retries, unused Graph operations and arithmetic routines linked into Pascal. They require different device, resource or numeric inputs. |

### Limits

Use existing pairs for loading. With this hard-disk installation a missing load slot may produce the original disk prompt. Choose an empty slot only when saving. No full campaign to a historical ending, other platform or subjective sound comparison is claimed.

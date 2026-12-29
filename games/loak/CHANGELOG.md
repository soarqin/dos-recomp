# Changelog

## [20261229]

### Changed

- Restored the recorded replay timer and added prepared intermission routes through both discs.

## [20261227]

### Changed

- Game files and replays now use the shared game directory. File lookup handles DOS filename casing and mixed path separators.
- Switched to the shared DOS/4GW build targets.

## [20261220]

### Fixed

- Discard queued sound data when a stream ends and reset the playback position when replacing a WAV effect.

- Preserve disc two in western campaign autosaves so the correct data and music load after a restart. Report an invalid disc without waiting for a manual swap.

### Added

- Follow the stage 102 battle back to town.
- Extend seven menu-loaded battles through more turns, confirmations and campaign outcomes.
- Statically recompile the DOS/4GW release of Lords of Ancient Kingdom 1.2b with two-disc playback, mouse and keyboard input, save support and desktop verification.
- Verify 168 menu replays and compare all 67,337 generated blocks with DOS x86 instructions on Windows x64.

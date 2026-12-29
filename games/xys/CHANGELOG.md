# Changelog

## Unreleased

### Changed

- Restored the recorded duel timer and added late objective handlers to the save survey.

## [20261227]

### Changed

- Game files and replays now use the shared game directory. File lookup handles DOS filename casing and mixed path separators.

## [20261220]

### Fixed

- Reset the playback position when replacing a WAV effect so a shorter sample cannot inherit an offset beyond its end.

### Added

- Check the counterattack save after an extended four-direction duel.
- Extend enemy turns and alternate commands during the scripted duel.
- Static compilation of the DOS/4G CD edition of Xuan Yuan Sheng Zhan Lu.
- VBE graphics, keyboard and mouse controls, WAV effects, CD music and native save slots.
- Gameplay replays and individual block comparisons against DOS instructions on Windows x64.

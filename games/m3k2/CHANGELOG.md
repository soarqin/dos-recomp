# Changelog

## Unreleased

- Use the shared generator cleanup when switching between 1.02 and 1.07. Empty placeholder pages are no longer needed.

## [20261227]

### Changed

- Game files and replays now use the shared game directory. File lookup handles DOS filename casing and mixed path separators.

## [20261220]

### Added

- Extend the five CPU-controlled campaigns that reach later board and duel decisions in 1.07.
- Static compilation of the 1.07 and 1.02 DOS/4GW executables.
- Banked VESA display using DOS32 logical scanlines, mouse and keyboard input, XMIDI music, digital effects and original save files.
- Save-based regression coverage for all four scenarios, city management, strategy cards, battles and endings, with independent instruction comparisons for both revisions.

# Hiōden II changelog

## [Unreleased]

- Fixed short New Game clicks and Escape taps during the story through shared host timing. Added a [window input regression](docs/port.md#short-clicks-and-escape).

## [20261227]

### Added

- Added resource staging for WebAssembly, Android and iOS builds with `--package-assets`.

## [20261219]

- Restore battle sounds with Y13 selected. The resident HIOSYS driver now receives the Sound Blaster detection and playback interrupts.

## 2026-12-19

- Added a [DOS Ports](../../README.md) desktop build for the Traditional Chinese release. It compiles the resident loader, main game, opening, ending and story player.
- Added save and reload checks, campaign transitions, combat and party replays, and original DOS instruction comparisons. See the [verification notes](docs/port.md#coverage).

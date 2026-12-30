# DOS Ports changelog

This log covers the build system, project architecture and shared code in `common/`.
The [game table](README.md#description) links to each port's own changelog.

## [Unreleased]

### Fixed

- Kept short keyboard presses and mouse clicks visible between guest polls. Live input preserves click coordinates, combines consecutive pointer motion and releases held controls on focus loss. Added [input checks for new ports](docs/adding-a-game.md#check-keyboard-and-mouse-input).

## [0.2.1] - 2026-12-29

### Added

- Added 17 games to the desktop builder, bringing the total to 74. New titles include Theme Hospital, Jagged Alliance, K.K.N.D., Eye of the Beholder II and III, and the CD editions of The Legend of Heroes I and II.

### Fixed

- Removed obsolete DOS/4GW code pages after successful generation, including when switching between the two M3K2 revisions.
- Replay restarts now require fresh trace and coverage files. Coverage reports reject runs with no eligible blocks.
- Packaged builds now include FSTAR and Great Age resources. Resource copies resolve nested DOS paths case-insensitively and skip directory links.

### Changed

- DOS/4GW ports now share dispatcher declarations, the native probe and the Unicorn comparison loop. Games retain their own hardware overrides, fixtures and comparison rules.
- Registered verification programs with the CMake target `dos_verify` so generators no longer need to repeat the target lists.
- Grouped the game table by company and series. Coverage reports now finish with both percentages and the remaining verification steps for new ports.
- Updated pcrecomp to share width-aware carry flags and switch table alignment checks. Kept the recorded timer byte order for affected DOS32 replays.

## [0.2.0] - 2026-12-27

- Expanded the desktop builder from 43 to 57 games, including Heroes of Might and Magic I and II, SimCity 2000 and Warlords II.
- Added shared WebAssembly, Android and iOS builds, game-specific resource staging and private writable game directories. Angel II now uses new save locations on the web and iOS. Existing saves are not migrated automatically.
- Fixed DOS/4GW file lookup on case-sensitive systems, including mixed directory separators, and supplied the missing non-Windows mixer primitives for Dynasty.
- Updated pcrecomp for shared 16-bit switch discovery and migrated DOS/4GW dispatchers to its default interrupt vector lookup.
- Added an optional row address hook for planar VGA output. GIN3SP uses it to display the scrolling credits across a split screen.

## [0.1.1] - 2026-12-21

- Fixed a startup error when uv uses a custom default package index. The desktop builder and command-line launcher now recognize the PyPI packages in `uv.lock` without requiring a lockfile update.

## [0.1.0] - 2026-12-20

### Build and packaging

- Added a desktop builder ZIP for all ports. The Windows and macOS launchers open a build window with Chinese game titles, a folder picker, target selection and a live build log.
- Pinned Python, CMake, Ninja and Zig for portable builds. The launcher downloads tools and dependencies into `.work/` and keeps separate output directories for each host, target and build type.
- Added cross-compilation for Windows, Linux and macOS. Desktop builds stage the runtime libraries and default settings alongside the executable.
- Made verification targets opt-in. The full source tree provides smoke tests, verification and coverage reporting.

### Architecture

- Split game-specific extraction and runtime hooks from shared translation, CMake targets, SDL services and replay tools.
- Unified generation and compilation around a single pinned pcrecomp checkout. The bootstrap updates clean checkouts while protecting local changes and unpublished commits.
- Added shared code generation for segmented DOS images and a paged dispatcher for 32-bit DOS/4GW programs.

### Shared runtime

- Added BIOS keyboard and mouse services, timers, EMS and XMS support, and shared handling for resident drivers.
- Added read-only ISO 9660 access, mixed-mode CUE discs with Ogg Vorbis audio and automatic disc switching.
- Added desktop settings for fullscreen, scaling, 4:3 display, GLSL shaders and volume in `dosports.ini`. Preserved DOS cursor positions across SDL mouse events and viewport changes.
- Added Sound Blaster PCM and ADPCM playback, OPL3 synthesis and a separate built-in General MIDI instrument bank. Corrected DMA masking and buffer limits during playback.

### Verification

- Added isolated replays and comparisons against original DOS execution. Coverage reports separate normal gameplay from the combined results of replays, special entry points and DOS path comparisons.

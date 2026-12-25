# Dart (运镖天下)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles 運鏢天下之四大鏢局 from `DART0.EXE`. It runs the four campaigns with 640 × 480 graphics, mouse and keyboard controls, music, sound effects and the original five save slots. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

From the project root, run

```powershell
.\build.cmd dart --game "D:\DOS\DART" --test
```

Copy `DartPort.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` from `.work/dart/win-amd64/x86_64-windows-gnu/release/bin/` into a private writable copy of the game. Launch `DartPort.exe` there. See [build and test](../../docs/build.md) for other options.

## CREDIT

- Original DOS game and T-Time publisher sequence by their respective authors.
- pcrecomp, Capstone, Unicorn, SDL3 and the [shared dependencies](../../README.md#credit).

## LICENSE

The port uses the [project MIT license](../../LICENSE). The original game files remain the property of their rights holders. Do not redistribute game data or generated binaries. Run `DartPort.exe --licenses` to view dependency notices.

# 甲A风云

## Description

[DOS Ports](../../README.md) statically translates the DOS football management game, including its animated opening and resident FM driver. See the [port notes](docs/port.md) for controls, supported files and verification, and the [changelog](CHANGELOG.md) for changes.

## Build

Run from the project root on Windows x64.

```powershell
.\build.cmd fc96 --game "D:\DOS\FC96" --test
```

Copy `Fc96Native.exe`, `SDL3.dll` and `nuked_opl3.dll` from `.work/fc96/win-amd64/x86_64-windows-gnu/release/bin/` into a writable copy of the game with the six `GAME*` directories. Keep existing saves backed up.

## CREDIT

The original game and its assets belong to their respective owners. See the [DOS Ports credits](../../README.md#credit) for the translation and runtime projects.

## LICENSE

The [MIT license](../../LICENSE) covers the port code. Game data is not included. Run `Fc96Native.exe --licenses` for third-party notices.

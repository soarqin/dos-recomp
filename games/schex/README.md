# Schwarzschild EX (铁锁的星群)

## Description

[DOS Ports](../../README.md) statically translates the Chinese CD edition, including its resident drivers, strategy and combat programs, movies and credits. The desktop executable reads the game files and mounts the mixed-mode disc itself. See the [changelog](CHANGELOG.md) and the [controls, supported files and verification notes](docs/port.md).

## Build

From the repository root, run

```powershell
.\build.cmd schex --game "D:\DOS\SCHEX"
```

On Windows x64, copy `SchexNative.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` from `.work/schex/win-amd64/x86_64-windows-gnu/release/bin/` to a writable copy of the game. Leave `CD/schex.cue`, `CD/schex.iso` and all 17 Ogg tracks together. Run `SchexNative.exe` there.

## CREDIT

Kogado Studio developed the game. This edition opens with Hwaei International's logo. See the [DOS Ports credits](../../README.md#credit) for tools and libraries.

## LICENSE

The port code uses the [MIT license](../../LICENSE). Rights to the original game and its media remain with their owners. Run `SchexNative.exe --licenses` for third-party notices.

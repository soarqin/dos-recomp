# K.K.N.D. (绝地风暴中文版)

## Description

This [DOS Ports](../../README.md) port recompiles the Chinese DOS CD release of Krush, Kill 'n' Destroy. It runs the two single-player campaigns at 640 × 480 with the original Chinese interface, mission briefings, movies, music and sound effects. See the [changelog](CHANGELOG.md) and [controls and verification notes](docs/port.md).

## Build

From the repository root, run

```powershell
.\build.cmd kknd --game "D:\DOS\KKND" --package-assets --test
```

Use the [project prerequisites](../../README.md#build) and the installed game directory containing `KKND.EXE`, `LEVELS`, `KKND.CFG`, `KKND.SVE`, `SERIAL.CFG`, `UNITS.CFG` and `CD/kknd.iso`. The port mounts the ISO read-only as DOS drive D. No system disc mount is needed.

For a private Windows x64 copy, put the contents of `.work/kknd/generated/assets/` in a writable folder. Add `KkndPort.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` from `.work/kknd/win-amd64/x86_64-windows-gnu/release/bin/`. Start `KkndPort.exe` there. Keep the game folder outside the generated directory so rebuilding cannot replace your saves.

## CREDIT

Original game by Beam Software. See the [project credits](../../README.md#credit) for the tools and runtime libraries.

## LICENSE

The [MIT license](../../LICENSE) covers the port. Game files belong to their respective owners. Do not distribute game assets or generated binaries. Run `KkndPort.exe --licenses` to view dependency notices.

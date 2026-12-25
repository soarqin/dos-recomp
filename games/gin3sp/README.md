# Legend of the Galactic Heroes III SP (银河英雄传说 III SP)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS edition. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

From the project root in PowerShell run

```powershell
.\build.cmd gin3sp --game "D:\DOS\GIN3SP"
```

On Windows x64 the program is in `.work/gin3sp/win-amd64/x86_64-windows-gnu/release/bin/`. Place `Gin3spNative.exe`, `SDL3.dll` and `nuked_opl3.dll` beside a writable copy of the original files. Use `Gin3spNative.exe --licenses` to view dependency notices. See [build options](../../docs/build.md) for settings and tests.

## CREDIT

Original game by Bothtec and Quest, based on Yoshiki Tanaka's novels. The port uses pcrecomp, SDL3 and Nuked-OPL3. Unicorn runs the DOS loaders during generation and supplies reference results for tests.

## LICENSE

The port code uses the [MIT license](../../LICENSE). Original game content belongs to its respective rights holders.

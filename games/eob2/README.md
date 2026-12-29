# Eye of the Beholder II (魔眼杀机2中文版)

## Description

This [DOS Ports](../../README.md) port statically recompiles the Traditional Chinese DOS edition of The Legend of Darkmoon. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

From the repository root, run

```powershell
.\build.cmd eob2 --game "D:\DOS\EOB2"
```

Copy `Eob2Native.exe`, its DLLs and `dosports.ini` from `.work/eob2/win-amd64/x86_64-windows-gnu/release/bin/` to a writable copy of the game directory.

## CREDIT

Original game by Westwood Associates and Strategic Simulations, Inc. The port uses pcrecomp, SDL3 and the [shared runtime](../../README.md#credit).

## LICENSE

The [project license](../../LICENSE) covers the port code. Original game content belongs to its rights holders. Run `Eob2Native.exe --licenses` to read dependency notices.

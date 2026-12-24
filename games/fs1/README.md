# Farland Story (古大陆物语)

## Description

This [DOS Ports](../../README.md) port builds the Traditional Chinese DOS edition of Farland Story from the original installation. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Run from the repository root in PowerShell with your own game directory.

```powershell
.\build.cmd fs1 --game "D:\DOS\FS1" --test
```

The Windows build writes `FS1Native.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` to `.work/fs1/win-amd64/x86_64-windows-gnu/release/bin/`. To play, put these files in a writable copy of the DOS installation and launch `FS1Native.exe`. Keep `SAVEFS.IDX` and all 15 `SAVE??.DAT` files together. See [controls and verification](docs/port.md).

## CREDIT

TGL developed the original game. See [DOS Ports credits](../../README.md#credit) for pcrecomp and the desktop dependencies.

## LICENSE

The port code uses the [MIT license](../../LICENSE). Game content belongs to the original rights holders. Run `FS1Native.exe --licenses` for dependency notices.

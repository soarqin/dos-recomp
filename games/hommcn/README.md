# Heroes of Might and Magic (魔法门之英雄无敌中文版)

## Description

This [DOS Ports](../../README.md) port statically translates the Chinese DOS CD edition of Heroes of Might and Magic. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

From the project root run

```powershell
.\build.cmd hommcn --game "D:\DOS\HOMMCN" --test
```

Copy `HommCN.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` from `.work/hommcn/win-amd64/x86_64-windows-gnu/release/bin/` to a private writable copy of the installation. Keep `CD/HEROES.iso` in place. Launch `HommCN.exe` there. The game mounts the image internally as drive D.

## CREDIT

- Original game by New World Computing.
- pcrecomp, Capstone, Unicorn, SDL3 and the [shared dependencies](../../README.md#credit).

## LICENSE

The port uses the [project MIT license](../../LICENSE). The game belongs to its rights holders. Do not redistribute game files or generated binaries. Run `HommCN.exe --licenses` for dependency notices.

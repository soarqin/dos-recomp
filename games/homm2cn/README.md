# Heroes of Might and Magic II (魔法门之英雄无敌2中文版)

## Description

This [DOS Ports](../../README.md) target translates the 32-bit game in HEROES2.EXE into native code. It uses the original Chinese resources, CD image and audio tracks. See the [port notes](docs/port.md) and [changelog](CHANGELOG.md).

## Build

From the repository root on Windows, run

```powershell
.\build.cmd homm2cn --game "D:\DOS\HOMM2CN" --test
```

Keep `HEROES2.cue`, `Track01.iso` and `Track02.ogg` through `Track43.ogg` together in `CD` beside the installed data directories. The port mounts the disc automatically. See [Build and test](../../docs/build.md) for installation and verification. Run `Homm2cnPort.exe --licenses` to view third-party notices.

## CREDIT

The original game and artwork belong to their respective owners. The port uses pcrecomp, SDL3, stb_vorbis and the [shared dependencies](../../README.md#credit).

## LICENSE

The port code uses the [MIT License](../../LICENSE). Game data and generated code are excluded from the repository.

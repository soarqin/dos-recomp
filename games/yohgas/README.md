# 剑芒罗曼史

## Description

This [DOS Ports](../../README.md) port statically recompiles the Traditional Chinese DOS edition, its resident Sound Blaster driver and the name editor. The desktop executable uses SDL3 for 640 × 400 video, keyboard and mouse input, and sound. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

From the repository root on Windows, run

```powershell
.\build.cmd yohgas --game "D:\DOS\YOHGAS" --package-assets --test
```

Copy the contents of `.work/yohgas/generated/assets/` into a new writable folder. Add `YohgasNative.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` from `.work/yohgas/win-amd64/x86_64-windows-gnu/release/bin/`. Start `YohgasNative.exe`. Use the number row at the colour prompt and the mouse at the title. See [controls and saves](docs/port.md#controls-and-saves) before moving existing slots.

## CREDIT

- The original publisher screen credits Tan Ton Information. The original game credits appear in both endings.
- pcrecomp loads and lifts the DOS code. Unicorn runs the build-time unpacking routines and the reference comparisons.
- See [DOS Ports credits](../../README.md#credit) for the display and audio libraries.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). The original game and its assets belong to their respective rights holders. Run `YohgasNative.exe --licenses` for third-party notices.

# Legends of Valour (勇士传奇中文版)

## Description

This [DOS Ports](../../README.md) port translates the Traditional Chinese release of Legends of Valour, its title sequence, character designer and sound drivers. See the [changelog](CHANGELOG.md) and [controls and saves](docs/port.md#controls-and-saves).

## Build

From the repository root on Windows, run

```powershell
.\build.cmd lov --game "D:\DOS\LOV" --package-assets --test
```

Copy the contents of `.work/lov/generated/assets/` to a fresh writable directory. Add `LovNative.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` from `.work/lov/win-amd64/x86_64-windows-gnu/release/bin/`. Leave `TITLE.EXE` in place for the original resource check. Launch **LovNative.exe**. Press Esc during the intro to go to the menu.

## CREDIT

- The title sequence credits Synthetic Dimensions and shows the Soft-World logo. The game's information screen credits Kevin Bulmer and Ian Downend.
- pcrecomp translates the programs. Unicorn runs the unpackers and DOS reference tests.
- See [project credits](../../README.md#credit) for the display and audio libraries.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). The original programs and resources belong to their respective rights holders. Run `LovNative.exe --licenses` for third-party notices.

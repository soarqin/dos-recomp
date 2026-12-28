# 大时代的故事

## Description

[DOS Ports](../../README.md) statically translates the programs in the DOS edition's `PLAY.BAT` and the Borland graphics driver. Supply the original game files, including `CONFIG.DAT`, the graphics and sound resources and the campaign data. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

From the project root, run

```powershell
.\build.cmd greatage --game "D:\DOS\GREATAGE" --test
```

Copy `GreatAgeNative.exe`, `SDL3.dll` and `nuked_opl3.dll` from `.work/greatage/win-amd64/x86_64-windows-gnu/release/bin/` to a writable copy of the game. Back up both files of each save before replacing a slot.

## CREDIT

The game and its resources belong to their original creators. The port uses pcrecomp for translation and Unicorn for extraction and DOS comparisons. See the [DOS Ports credits](../../README.md#credit).

## LICENSE

The port code uses the [project MIT license](../../LICENSE). No rights to the original game or data are granted. Run `GreatAgeNative.exe --licenses` to view dependency notices.

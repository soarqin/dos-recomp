# Eye of the Beholder III (魔眼杀机3中文版)

## Description

[DOS Ports](../../README.md) builds the Chinese DOS edition from your installation. Keep the game files, including the `CHARGEN` and `SAVEGAME` directories. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Run from the repository root.

```powershell
.\build.cmd eob3 --game "D:\DOS\EOB3"
```

Copy `Eob3Native.exe`, `SDL3.dll` and `nuked_opl3.dll` together into a writable copy of the game.

## CREDIT

The original game belongs to its creators and rights holders. The port uses pcrecomp for static translation and Unicorn for extraction and testing. See the [project credits](../../README.md#credit).

## LICENSE

The port uses the [MIT license](../../LICENSE). This grants no rights to the game data. Run `Eob3Native.exe --licenses` for third-party notices.

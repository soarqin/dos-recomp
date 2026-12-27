# SimCity 2000 (模拟城市 2000 中文版)

## Description

This [DOS Ports](../../README.md) target statically recompiles the Chinese DOS edition from `SC2000.EXE`. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md#coverage) for the tested revision and limitations.

## Build

From the project root on Windows x64, run

```powershell
.\build.cmd simcity2000 --game "D:\DOS\SIMCITY2" --test
```

Run `SimCity2000Port.exe` with the runtime DLLs and `dosports.ini` from `.work/simcity2000/win-amd64/x86_64-windows-gnu/release/bin/` alongside the original assets in a private writable copy. See [build options](../../docs/build.md).

## CREDIT

Maxis and the original localization team created the game. This port uses pcrecomp, SDL3 and the [shared dependencies](../../README.md#credit).

## LICENSE

The port uses the [MIT license](../../LICENSE). The original game belongs to its rights holders. Do not redistribute game data or generated binaries. Use `SimCity2000Port.exe --licenses` for dependency notices.

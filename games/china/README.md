# China (中国)

## Description

This [DOS Ports](../../README.md) port builds a native version of 中國 2.0 from the original DOS/4GW program. It runs the 640 × 480 strategy game, including historical and random starts, with mouse input, keyboard controls, XMIDI music, PCM effects and the ten original save slots. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

From the project root run

```powershell
.\build.cmd china --game "D:\DOS\CHINA" --test
```

Copy `ChinaPort.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` from `.work/china/win-amd64/x86_64-windows-gnu/release/bin/` to a writable copy of the game. Run `ChinaPort.exe` there.

## CREDIT

Original DOS game by 世紀縱橫. The port uses pcrecomp, SDL3, Capstone, Unicorn and the [shared dependencies](../../README.md#credit).

## LICENSE

The [project MIT license](../../LICENSE) covers the port. The original game belongs to its rights holders. Do not redistribute game data or generated binaries. Run `ChinaPort.exe --licenses` for dependency notices.

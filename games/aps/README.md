# 殖民计划

## Description

This [DOS Ports](../../README.md) port statically recompiles the Traditional Chinese DOS/4GW game from `APS0.EXE`. It runs on the DOS Ports desktop host with 640 by 480 VESA graphics, keyboard and mouse input, music and digital effects. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

From the repository root on Windows, run

```powershell
.\build.cmd aps --game "D:\DOS\APS" --test
```

Keep `ApsPort.exe`, the runtime libraries and `dosports.ini` beside a copy of the original resources, including the `HUP` directory. Run `ApsPort.exe --licenses` to read the notices. See the [build guide](../../docs/build.md).

## CREDIT

T-Time created the original game. pcrecomp translates its Watcom LE image. SDL3 supplies the desktop display and input. Unicorn runs x86 reference tests.

## LICENSE

See the [project license](../../LICENSE). Original game data is not included.

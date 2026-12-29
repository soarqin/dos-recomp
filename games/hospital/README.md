# Theme Hospital (主题医院中文版)

## Description

This [DOS Ports](../../README.md) target statically translates the Chinese DOS release of Theme Hospital v3 into native code. It uses the original menus, simulation, Chinese fonts, graphics, sound banks and save files. See the [port notes](docs/port.md) and [changelog](CHANGELOG.md).

## Build

Run this command from the repository root on Windows.

```powershell
.\build.cmd hospital --game "D:\DOS\HOSPITAL"
```

Put `HospitalPort.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` beside `HOSPITAL.CFG` in a copy of the game. Keep the original folder structure, including `hosp` and `SAVE`. See [Build and test](../../docs/build.md) for installation and verification. Run `HospitalPort.exe --licenses` for third-party notices.

Enter the name of an existing player to resume a hospital. The supplied campaign uses `JIN`. Hold the left mouse button and drag through the File menu to select a save slot.

## CREDIT

Bullfrog Productions developed Theme Hospital. This port uses pcrecomp, SDL3 and the [shared dependencies](../../README.md#credit).

## LICENSE

The port code uses the [MIT License](../../LICENSE). The original game and resources belong to their respective rights holders.

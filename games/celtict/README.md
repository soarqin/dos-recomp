# Celtic Tales (魔眼邪神)

## Description

This [DOS Ports](../../README.md) port statically translates the DOS release of Celtic Tales. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Run from the repository root with the original directory containing KOEI.BAT and XM.

```powershell
.\build.cmd celtict --game "D:\DOS\celtict" --test
```

On Windows x64, copy `CelticTales.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` from `.work/celtict/win-amd64/x86_64-windows-gnu/release/bin/` to a writable directory. Put a copy of the original `XM` folder beside them. See [build options](../../docs/build.md).

## CREDIT

KOEI created Celtic Tales. The port uses pcrecomp, SDL3 and Nuked-OPL3. Unicorn provides the DOS reference for block tests.

## LICENSE

The port code uses the [MIT License](../../LICENSE). Original content belongs to its rights holders. Run `CelticTales.exe --licenses` for third-party notices.

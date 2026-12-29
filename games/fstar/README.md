# FSTAR (中国球王)

## Description

This [DOS Ports](../../README.md) port statically translates the Simplified Chinese DOS football career game from your installation. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

From the repository root in PowerShell, run

```powershell
.\build.cmd fstar --game "D:\DOS\FSTAR" --test
```

The Windows x64 build appears in `.work/fstar/win-amd64/x86_64-windows-gnu/release/bin/`. Copy `FStarNative.exe`, the [runtime libraries](../../docs/build.md#audio-and-midi) and `dosports.ini` into a writable copy of the game folder. Keep the original assets and saves beside the executable.

## CREDIT

Original game by the developers credited in the opening and afterword of FSTAR. The port uses pcrecomp for translation, SDL3 for desktop integration and Unicorn for reference tests.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). Original game data is not included. Run `FStarNative.exe --licenses` for dependency notices.

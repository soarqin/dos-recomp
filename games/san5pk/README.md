# Romance of the Three Kingdoms V with Power Up Kit (三国志 V 威力加强版)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS release of 三國志 V 威力加強版. It follows the 800×600 startup path selected by `PLAY586.BAT`. See the [changelog](CHANGELOG.md) and [controls, supported release and tests](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). Run from the repository root in PowerShell.

```powershell
$game = Read-Host "Original SAN5PK directory"
.\build.cmd san5pk --game "$game" --verify --package-assets
```

Copy `San5pkNative.exe` and the [runtime DLLs](../../docs/build.md#audio-and-midi) from `.work/san5pk/win-amd64/x86_64-windows-gnu/release/bin/` into a writable directory. Add the contents of `.work/san5pk/generated/assets/` and copies of `NBDATA.S5`, `NIDATA.S5`, `SAVEDATA.S5`, `SAVEDATA.S5P`, `ENDDATA.S5` and `SWAPFILE.S5` from the game. See [build options](../../docs/build.md) for testing and installation.

## CREDIT

- Original game by KOEI.
- pcrecomp provides the DOS loader, decoder, lifter and CPU helpers. SDL3 handles desktop input and video. Nuked-OPL3 synthesizes FM audio. The DOS reference tests use Unicorn.

## LICENSE

The port code uses the project [MIT License](../../LICENSE). Original game content belongs to its rights holders. Run `San5pkNative.exe --licenses` to view dependency notices.

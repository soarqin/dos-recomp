# Dragon Slayer: The Legend of Heroes (英雄传说 I)

## Description

This [DOS Ports](../../README.md) port statically recompiles the Traditional Chinese ED1 CD release, including its resident sound drivers, map events, battles and ending programs. See the [changelog](CHANGELOG.md) and [controls, media and verification notes](docs/port.md).

## Build

Use the [project prerequisites](../../README.md#build). From PowerShell at the repository root run

```powershell
.\build.cmd ed1 --game "D:\DOS\ED1" --test
```

Copy `Ed1Native.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` from `.work/ed1/win-amd64/x86_64-windows-gnu/release/bin/` into a writable copy of the game with its `CD` and `EFFECT` directories. Launch `Ed1Native.exe`. The game mounts `CD/ed1.cue` internally. See [build options](../../docs/build.md).

## CREDIT

Original game by Nihon Falcom. Traditional Chinese DOS edition by Tan Ton Nerw Information. The port uses pcrecomp, SDL3 and stb_vorbis. The tests use Unicorn as a DOS reference.

## LICENSE

The [MIT license](../../LICENSE) covers the port. The game, artwork and audio belong to their respective owners. Run `Ed1Native.exe --licenses` for dependency notices.

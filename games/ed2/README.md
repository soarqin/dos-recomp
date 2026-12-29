# The Legend of Heroes II (英雄传说 II)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS CD release. The game runs the original menu, opening, scripts and sound drivers. It mounts `CD/ED2.cue` and plays the original Ogg Vorbis tracks alongside Sound Blaster effects. See the [changelog](CHANGELOG.md) and [controls, disc layout and test coverage](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). Run these commands in PowerShell from the repository root.

```powershell
$game = Read-Host "Original ED2 directory"
.\build.cmd ed2 --game "$game" --package-assets --verify
```

Copy the contents of `.work/ed2/generated/assets/` into a writable play directory. Place `Ed2Native.exe`, `SDL3.dll` and `nuked_opl3.dll` from `.work/ed2/win-amd64/x86_64-windows-gnu/release/bin/` there and launch `Ed2Native.exe`. The asset package starts with an empty `SAVE` directory. See [build options](../../docs/build.md).

## CREDIT

- Original game by Nihon Falcom. Traditional Chinese DOS release by Tan Ton Nerw Information.
- pcrecomp translates the DOS programs. SDL3 provides graphics, keyboard input and audio. [stb_vorbis](https://github.com/nothings/stb) by Sean Barrett decodes the CD music. Unicorn runs DOS reference routines during verification.

## LICENSE

Port code uses the [project MIT license](../../LICENSE). The game and its music belong to their respective rights holders. Run `Ed2Native.exe --licenses` for dependency notices.

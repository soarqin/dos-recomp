# Anvil of Dawn (黎明之砧中文版)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Chinese CD release of Anvil of Dawn. It uses the original 320 × 200 display, Chinese font, mouse and keyboard controls, digital audio and MIDI resources. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Use the [project prerequisites](../../README.md#build) and a complete installation with `ANVIL.EXE`, `CD/AOD.iso` and a configured `HMISET.CFG`. From the repository root, run

```powershell
.\build.cmd anvilcn --game "D:\DOS\ANVILCN" --package-assets --test
```

Copy the contents of `.work/anvilcn/generated/assets/` into a private writable directory. On Windows x64, add `AnvilCNPort.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` from `.work/anvilcn/win-amd64/x86_64-windows-gnu/release/bin/`. Launch `AnvilCNPort.exe` there. It mounts `CD/AOD.iso` read-only as DOS drive D automatically. The packaged assets start with empty save slots and default options.

## CREDIT

Original game by DreamForge Intertainment. See the [project credits](../../README.md#credit) for pcrecomp, SDL and the audio libraries.

## LICENSE

The [MIT license](../../LICENSE) covers the port. Original data belongs to its respective owners. Do not distribute game files or generated binaries. Run `AnvilCNPort.exe --licenses` for dependency notices.

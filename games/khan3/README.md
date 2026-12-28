# Genghis Khan III (成吉思汗3 元朝秘史)

## Description

This [DOS Ports](../../README.md) port builds a native executable from the Chinese DOS release. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Run from the project root in PowerShell with the [desktop builder](../../docs/build.md).

```powershell
.\build.cmd khan3 --game "D:\DOS\KHAN3" --verify
```

On Windows x64 the output is in `.work/khan3/win-amd64/x86_64-windows-gnu/release/bin/`. Place `Khan3Native.exe` and the libraries named in `audio-libraries.txt` in a writable copy of the game. Back up your saves first.

## CREDIT

KOEI developed the game. [pcrecomp](https://github.com/soarqin/pcrecomp) translates DOS code. SDL3 handles display and input, Nuked-OPL3 provides FM synthesis and Unicorn checks reference paths.

## LICENSE

The port code uses the [MIT License](../../LICENSE). Game content belongs to its rights holders. Run `Khan3Native.exe --licenses` for third-party notices.

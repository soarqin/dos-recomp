# Macross (超时空要塞)

## Description

This [DOS Ports](../../README.md) target recompiles the Traditional Chinese DOS release of Macross: Skull Leader. It plays the Family Soft introduction and starts version 1.06 of the game. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md) for controls and verification limits.

## Build

From the repository root on Windows, use the [desktop builder](../../docs/build.md).

```powershell
.\build.cmd macross --game "D:\DOS\MACROSS" --test
```

The executable is in `.work/macross/win-amd64/x86_64-windows-gnu/release/bin/`. Run `MacrossNative.exe` with the libraries in `audio-libraries.txt` beside the original resources in a writable copy. Keep the original `CTMIDI16.DRV` configuration and back up the saves. After the title finishes drawing, left-click to open the menu.

## CREDIT

The original credits identify Family Soft, Big West and the Chinese PC edition by Hwaei. [pcrecomp](https://github.com/soarqin/pcrecomp) provides the EXEPACK loader, disassembler and lifter. SDL3 provides display, input and audio. The shared audio host uses Nuked-OPL3 and the Fat Man instrument bank. Unicorn runs DOS comparisons during testing.

## LICENSE

The port uses the project [MIT License](../../LICENSE). The original programs and resources belong to their respective owners. Run `MacrossNative.exe --licenses` for dependency notices.

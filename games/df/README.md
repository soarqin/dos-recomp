# 新世纪兴亡史

## Description

This [DOS Ports](../../README.md) port translates the Traditional Chinese DOS game and its MPU-401 driver for native execution. It uses SDL3 for 640 × 400 video, keyboard and mouse input and audio. See the [changelog](CHANGELOG.md) and [controls, revision and test results](docs/port.md).

## Build

From the repository root on Windows, run

```powershell
.\build.cmd df --game "D:\DOS\DF" --package-assets --test
```

Copy the contents of `.work/df/generated/assets/` to a fresh writable folder. Add `DfNative.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` from `.work/df/win-amd64/x86_64-windows-gnu/release/bin/`. Run `DfNative.exe`. The first numbered prompt takes three digits from the keyboard. See [controls and saves](docs/port.md#controls-and-saves) for moving existing progress.

## CREDIT

- The DOS release displays the Tan Ton and Fuga System logos. The game credits appear at the end of chapter 13.
- pcrecomp translates the guest instructions. Unicorn runs the loaders during generation and the DOS reference paths in coverage tests.
- See the [project credits](../../README.md#credit) for the display and audio libraries.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). The original game and its assets belong to their rights holders. Run `DfNative.exe --licenses` for third-party notices.

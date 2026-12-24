# Farland Story II (古大陸物語 II)

## Description

This [DOS Ports](../../README.md) port statically recompiles the Traditional Chinese floppy edition of Farland Story II. It runs the original field and battle code with SDL3 video, mouse input, Chinese text, FM music and Sound Blaster effects. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Follow the [build guide](../../docs/build.md) and run this command from the repository root.

```powershell
.\build.cmd fs2 --game "D:\DOS\FS2" --package-assets
```

Copy the contents of `.work/fs2/generated/assets/` to a new writable play directory. Add `Fs2Native.exe`, `SDL3.dll` and `nuked_opl3.dll` from the reported Windows output directory. Run `Fs2Native.exe`. Keep this directory separate from the original installation to preserve both sets of saves.

The [replay suite](docs/port.md#coverage) uses the supplied Stage 1 and Stage 4 saves. See the [controls](docs/port.md#controls) for loading and saving.

## CREDIT

- Original game and Traditional Chinese edition by TGL and Unalis.
- Creative Technology supplied the original CTMIDI driver.
- See [DOS Ports credits](../../README.md#credit) for pcrecomp, SDL3 and other dependencies.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). The original game and driver remain the property of their rights holders. Run `Fs2Native.exe --licenses` for dependency notices.

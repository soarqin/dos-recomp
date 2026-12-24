# Farland Story V (古大陸物語 5)

## Description

This [DOS Ports](../../README.md) port statically recompiles the Traditional Chinese CD edition of Farland Story V. It runs the original launcher, menu and five game programs with SDL3 video, mouse input, CD audio and Sound Blaster effects. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Follow the [build guide](../../docs/build.md) and run the following from the repository root.

```powershell
.\build.cmd fs5 --game "D:\DOS\FS5" --package-assets
```

Copy `.work/fs5/generated/assets/` to a separate writable folder. Add `Fs5Native.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` from the reported Windows output directory. Run `Fs5Native.exe` there. Keep the `img` subfolder with the CUE and BIN.

Choose CD for the original disc soundtrack. See [controls](docs/port.md#controls) for starting, loading and saving. The [verification suite](docs/port.md#coverage) requires the supplied Stage 1 autosave and Sound Blaster settings.

## CREDIT

- Original game by TGL.
- See [DOS Ports credits](../../README.md#credit) for pcrecomp, SDL3 and other dependencies.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). The game and disc remain the property of their rights holders. Run `Fs5Native.exe --licenses` for notices.

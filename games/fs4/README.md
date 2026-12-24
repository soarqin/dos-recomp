# Farland Story IV (古大陸物語 IV)

## Description

This [DOS Ports](../../README.md) port statically recompiles the Traditional Chinese CD edition of Farland Story IV. It runs the launcher, opening, tactical battles and both endings with SDL3 video, mouse input, Sound Blaster effects and CD music. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Follow the [build guide](../../docs/build.md) and run this command from the repository root.

```powershell
.\build.cmd fs4 --game "D:\DOS\FS4" --package-assets
```

Copy the contents of `.work/fs4/generated/assets/` to a new writable play directory. Add `Fs4Native.exe`, `SDL3.dll` and `nuked_opl3.dll` from the reported Windows output directory. Run `Fs4Native.exe`. Keep this directory separate from the original installation to preserve both sets of saves.

See [controls and replay requirements](docs/port.md#controls). Use the supplied CD folder and retain the save index with the slot files.

## CREDIT

- Original game and Traditional Chinese edition by TGL.
- See [DOS Ports credits](../../README.md#credit) for pcrecomp, SDL3 and other dependencies.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). The original game and resources remain the property of their rights holders. Run `Fs4Native.exe --licenses` for dependency notices.

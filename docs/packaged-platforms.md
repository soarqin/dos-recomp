# WebAssembly, Android and iOS

Use a full source checkout and your own supported DOS installation. Generated packages contain game code, resources and possibly existing game state. Keep them private. All ports use the shared projects below. See [Angel II](../games/angel2/docs/platforms.md) for its resource list and save locations.

## Prepare the resources

Run the launcher on the build host. The example uses Richman 3. Substitute the build ID from the [game table](../README.md#description) and the original installation path. On Windows use `build.cmd` instead of `./build.sh`.

```sh
./build.sh rich3 --game /path/to/RICH3 --generate-only --package-assets
```

Each generator selects resources for its game. The build writes a fresh tree in `.work/rich3/generated/assets`, including a directory and file inventory named `dosports.lst`. In the parent directory, `target.txt` gives the CMake target and `title.txt` gives the browser title and Android label. Use the target name in place of `Rich3Native` below. Run one build at a time per checkout.

When changing the game installation, stage it again and rebuild. A package can include initial save indexes, working files and configuration. On mobile the first launch seeds missing files in the app's writable directory. Existing files are preserved across launches and app updates. A CD edition needs room for the package and the writable copy. Back up saves before replacing the data or removing an app.

## WebAssembly

With Emscripten, CMake and Ninja on PATH, run from the project root.

```sh
emcmake cmake -S . -B .work/rich3/web -G Ninja -DDOS_GAME=rich3 -DCMAKE_BUILD_TYPE=Release
cmake --build .work/rich3/web --target Rich3Native --parallel 8
python -m http.server 8000 --bind 127.0.0.1 --directory .work/rich3/web/bin
```

Open `http://127.0.0.1:8000/Rich3Native.html`. Keep the HTML, JS, Wasm and data files together. Large CD images need sufficient browser memory. The shell loads assets under `/game` and restores the game's IndexedDB files before starting. Keep the same browser profile and origin to resume. Clearing site storage deletes saved state. DOS/4GW uses the smaller guest memory layout and Asyncify so the guest can yield to browser events.

## Android

Use Android Studio or Gradle 8.13 with JDK 21, SDK 35, NDK 28.2.13676358 and SDK CMake 3.31.6. Set `ANDROID_HOME` and `JAVA_HOME` for the command line.

```sh
gradle -p common/android -Pgame=rich3 assembleDebug
```

The default APK in `.work/rich3/android/build/outputs/apk/debug/` contains arm64-v8a and x86_64 libraries. The application ID is `org.dosports.rich3`. In Android Studio, open `common/android` and pass the `game` Gradle property for the staged game, for example through `ORG_GRADLE_PROJECT_game` in the environment used to launch the IDE.

For regression testing, a debug build accepts the boolean activity extra `replay`. Put `replay.txt` and the matching save in the isolated app files directory before launching. The activity supplies the same `--replay` argument as desktop builds. Release builds ignore the extra.

## iOS

Use a Mac with Xcode and an installed simulator runtime. For an unsigned Apple Silicon simulator build, run

```sh
cmake -S . -B .work/rich3/ios -G Xcode -DDOS_GAME=rich3 \
  -DCMAKE_SYSTEM_NAME=iOS -DCMAKE_OSX_SYSROOT=iphonesimulator \
  -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=15.0
cmake --build .work/rich3/ios --config Release --target Rich3Native -- \
  -sdk iphonesimulator CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY=""
```

The app is in `.work/rich3/ios/bin/Release/`. The Xcode build preserves the directory structure under `assets` in the bundle. Saves live in the game's SDL preferences directory. Use a separate `iphoneos` build with your own signing team for a physical device.

## Check a port

Run the desktop [short test](build.md#one-command) on an isolated copy. For cross-platform verification, choose a small set of normal menu loads from the game's tests. Compare the frame files and save bytes with the desktop reference. A successful resource inventory or link alone does not establish gameplay compatibility.

# Angel II on desktop, web and mobile

[Project](../../../README.md) · [Game](../README.md) · [Changes](../CHANGELOG.md) · [Controls](playing.md) · [Test coverage](testing.md)

Run the [portable launcher](../../../README.md#build) from the repository root. Use a copy of the supported DOS release for playing. The build reads the original files in place. The generated programs contain game code, and the web and mobile packages also contain game resources. Keep these builds private.

## Linux and WSL

Use a glibc x86-64 or Arm64 Linux host. The portable build includes SDL with display and audio backends. Interactive runs need a working desktop session such as WSLg. Headless replays work without a running display server.

```sh
./build.sh angel2 --game /mnt/d/DOS/ANGEL2 --verify
```

The x86-64 output is `.work/angel2/linux-x86_64/x86_64-linux-gnu/release/bin/Angel2`. Copy it and the [runtime libraries](../../../docs/build.md#audio-and-midi) alongside the original SWF files in a writable play directory. The program looks up DOS filenames without regard to case. Avoid duplicate names that differ only by case. When using WSL, start the program inside Ubuntu.

## Prepare packaged resources

Angel II uses the [shared web and mobile projects](../../../docs/packaged-platforms.md). Stage the resources again when upgrading from the dedicated projects. Replace `/path/to/ANGEL2` with your game directory. On Windows, use `.\build.cmd` in place of `./build.sh`.

```sh
./build.sh angel2 --game /path/to/ANGEL2 --generate-only --package-assets
```

The staging directory `.work/angel2/generated/assets/` contains the 16 named SWF resources, `SET.TXT` and their inventory, `dosports.lst`. A missing configuration defaults to Y13. The packager excludes DOS saves and unrelated files. Use `angel2` as the game ID and `Angel2` as the CMake target. Rerun this step when changing game data.

## WebAssembly

Use the Emscripten SDK with `emcc`, `emcmake` and Node on PATH. The packaging step uses Emscripten for the HTML shell, virtual filesystem and persistent saves. To reuse the launcher's CMake, Ninja and Python, add the host's virtual environment to PATH after staging the assets. On Windows, run `$env:PATH = "$PWD\.work\tools\windows-x86_64\venv\Scripts;$env:PATH"`. For Linux x86-64, run `export PATH="$PWD/.work/tools/x86_64-unknown-linux-gnu/venv/bin:$PATH"`. In PowerShell, if the SDK activation script only adds the SDK root, prepend `$env:EMSDK/upstream/emscripten` to PATH. The build uses the same CPM source of SDL as desktop builds.

```sh
emcmake cmake -S . -B .work/angel2/web -G Ninja -DDOS_GAME=angel2 -DCMAKE_BUILD_TYPE=Release
cmake --build .work/angel2/web --parallel 8 --target Angel2
python -m http.server 8000 --bind 127.0.0.1 --directory .work/angel2/web/bin
```

Open [Angel2.html](http://127.0.0.1:8000/Angel2.html). Keep the HTML, JS, WASM and data files together. Click or tap to enable browser audio. The shared page restores files from the original `/saves` IndexedDB store into `/game` before startup. Use the same browser profile, protocol, hostname and port to resume. Clearing site data removes saves. See the [browser replay test](testing.md#browser-replay).

## Android

Open `common/android` in Android Studio with `ORG_GRADLE_PROJECT_game=angel2` set in the environment, or run Gradle from the repository root. See the [Android prerequisites](../../../docs/packaged-platforms.md#android).

```sh
gradle -p common/android -Pgame=angel2 assembleDebug
```

The APK at `.work/angel2/android/build/outputs/apk/debug/DOSPorts-debug.apk` includes `arm64-v8a` and `x86_64`. The application ID remains `org.dosports.angel2`. Update the app with the same signing key to retain saves in its internal files directory. Uninstalling the app or clearing its data removes them.

## macOS

Run the same launcher on a Mac or [cross-compile](../../../docs/build.md#desktop-targets) from Windows or Linux.

```sh
./build.sh angel2 --game /path/to/ANGEL2 --verify
```

The Apple Silicon executable is `.work/angel2/darwin-arm64/aarch64-macos/release/bin/Angel2`. Keep it and the [runtime libraries](../../../docs/build.md#audio-and-midi) alongside the SWF files in a writable play directory. As on Linux, the test suite uses private copies.

## iOS

Use full Xcode with the iOS SDK and an installed simulator runtime. Prepare the resources above on the Mac. For an Apple Silicon simulator build, run

```sh
cmake -S . -B .work/angel2/ios -G Xcode -DDOS_GAME=angel2 \
  -DCMAKE_SYSTEM_NAME=iOS -DCMAKE_OSX_SYSROOT=iphonesimulator \
  -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=15.0
cmake --build .work/angel2/ios --config Release --target Angel2 -- \
  -sdk iphonesimulator CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY=""
```

The simulator app is `.work/angel2/ios/bin/Release/Angel2.app`. Reconfigure existing Xcode projects to use the shared [Info.plist template](../../../common/ios/Info.plist.in) and [scene delegate](../../../common/ios/SceneDelegate.m). The bundle ID remains `org.dosports.angel2`.

The first launch copies missing resources into `Library/Application Support/DOSPorts/Angel2` inside the app container, preserving existing saves. For hardware, use a separate `iphoneos` build and sign with your own team.

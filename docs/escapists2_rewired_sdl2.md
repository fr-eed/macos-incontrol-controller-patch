# The Escapists 2: Rewired SDL2

Game uses Rewired 1.0.0.112.U5, Unity 5.5.0f3, x86_64.

## Paths

App: `~/Library/Application Support/Steam/steamapps/common/The Escapists 2/TheEscapists2.app`

- Rewired config: `Contents/Resources/Data/StreamingAssets/OSX/AssetBundles/rewiredinputsettings`
- SDL lib: `Contents/Frameworks/MonoEmbedRuntime/osx/`

## Var

In `rewiredinputsettings`, MonoBehaviour with `_userData`, field `_userData.configVars.osx_primaryInputSource`:

- `0` Native (default)
- `10` SDL2
- `100` Unity

## SDL lib names

Rewired calls `[DllImport("SDL2")]`
Mono searches `Contents/Frameworks/MonoEmbedRuntime/osx/` for:

- `SDL2`
- `libSDL2.dylib`
- `libSDL2.so`
- `libSDL2.bundle`
- `SDL2.dylib`
- `SDL2.so`

`libSDL2.dylib` works. Must be x86_64

## SDL3 workaround

sdl2-compat loads `libSDL3.dylib` next to itself (`@loader_path`).

SDL3 built from source links `@rpath/libswiftCoreMedia.dylib`, so it needs rpath `/usr/lib/swift`.

Works with Dualsense and Steam Input controller

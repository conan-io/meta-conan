# Example: building an application with Conan and the Yocto SDK

A small C++ application cross-compiled with the Conan client and profiles shipped in the Yocto SDK. It shows the three ways a project gets its dependencies:

| Dependency | Comes from | Runs on |
|---|---|---|
| `fmt`, `flatbuffers` | Conan, built for the device | The device |
| `flatc` (flatbuffers compiler) | Conan tool requirement, built for your machine | Your machine, at build time |
| `zlib` | The Yocto image, already in the SDK sysroot | The device |

The application creates a FlatBuffers message, compresses and decompresses it with zlib and prints the result with fmt.

The [weekly SDK workflow](../../.github/workflows/yocto-sdk.yml) builds and runs this example on every supported Yocto release.

## Prepare the SDK

Add to your `local.conf`:

```
IMAGE_CLASSES += "conan-sdk"
TOOLCHAIN_TARGET_TASK:append = " zlib-dev"
```

The second line adds the zlib headers to the SDK. Use the same mechanism for any other library of your image that the application uses.

Build and install the SDK:

```
bitbake core-image-minimal -c populate_sdk
./tmp/deploy/sdk/<sdk-installer>.sh -d ~/sdk
```

## Build the application

```
source ~/sdk/environment-setup-<target>
cd meta-conan/tests/sdk-app
conan install . -pr:h "$CONAN_YOCTO_HOST_PROFILE" -pr:b "$CONAN_YOCTO_BUILD_PROFILE" --build=missing
cmake --preset conan-release
cmake --build --preset conan-release
```

`conan install` downloads or builds the Conan dependencies for your device and generates the CMake files. CMake then finds the Conan packages and the zlib of the SDK sysroot with plain `find_package()` calls.

## Run it

Copy `build/Release/sdk_app` to the device and run it, or run it on your machine with the QEMU user mode emulator included in the SDK. For a 64 bit ARM target:

```
qemu-aarch64 -L "$OECORE_TARGET_SYSROOT" build/Release/sdk_app
```

```
sdk-app OK: monster Orc with hp 80, zlib 1.3.1 (32 -> 31 bytes)
```

## Files

- [conanfile.txt](conanfile.txt): Conan dependencies and the CMake generators.
- [CMakeLists.txt](CMakeLists.txt): finds the dependencies, generates the FlatBuffers header with `flatc` and links the application.
- [monster.fbs](monster.fbs): FlatBuffers schema.
- [main.cpp](main.cpp): the application.

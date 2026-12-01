# Example: building an application with Conan and the Yocto SDK

A small C++ application cross-compiled with the Conan client and profiles shipped in the Yocto SDK. It shows the three ways a project gets its dependencies:

| Dependency | Comes from | Runs on |
|---|---|---|
| `fmt`, `flatbuffers` | Conan, built for the device | The device |
| `flatc` (flatbuffers compiler) | Conan tool requirement, built for your machine | Your machine, at build time |
| `zlib` | The Yocto image, already in the SDK sysroot | The device |

The application creates a FlatBuffers message, compresses and decompresses it with zlib and prints the result with fmt.

The [examples workflow](../../.github/workflows/examples.yml) runs the same two commands shown below.

## Run the example

[setup.py](../setup.py) creates a Wrynose build in the current directory with meta-conan and the [local.conf](local.conf) of this example. Then [build.py](build.py) runs the example from the build environment:

```
python3 meta-conan/examples/setup.py sdk
source bitbake-builds/poky-wrynose/build/init-build-env
python3 meta-conan/examples/sdk/build.py
```

To use your own build instead, add meta-conan to it and the contents of [local.conf](local.conf) to its `conf/local.conf`. That enables Conan in the SDK and adds the zlib headers to it. Add any other library of your image that the application uses the same way. It also selects `qemuarm64` when your build does not set a `MACHINE`.

## What the script does

It builds the SDK and installs it in `sdk` inside the build directory:

```
bitbake core-image-minimal -c populate_sdk
tmp/deploy/sdk/<sdk-installer>.sh -y -d sdk
```

It builds the application with the usual Conan and CMake commands, using the profiles of the SDK:

```
source sdk/environment-setup-<target>
conan install . -pr:h "$CONAN_YOCTO_HOST_PROFILE" -pr:b "$CONAN_YOCTO_BUILD_PROFILE" --build=missing
cmake --preset conan-release
cmake --build --preset conan-release
```

`conan install` downloads or builds the Conan dependencies for your device and generates the CMake files. CMake then finds the Conan packages and the zlib of the SDK sysroot with plain `find_package()` calls.

It runs the application with the QEMU user mode emulator included in the SDK:

```
qemu-$OECORE_TARGET_ARCH -L "$OECORE_TARGET_SYSROOT" build/Release/sdk_app
sdk-app OK: monster Orc with hp 80, zlib 1.3.2 (32 -> 31 bytes)
```

Finally it checks that the application ran and that it links against the zlib of the SDK sysroot. You can also copy `build/Release/sdk_app` to the device and run it there.

## Files

- [local.conf](local.conf): Yocto configuration for the SDK.
- [build.py](build.py): builds the SDK, builds and runs the application with it and checks the result.
- [conanfile.txt](conanfile.txt): Conan dependencies and the CMake generators.
- [CMakeLists.txt](CMakeLists.txt): finds the dependencies, generates the FlatBuffers header with `flatc` and links the application.
- [monster.fbs](monster.fbs): FlatBuffers schema.
- [main.cpp](main.cpp): the application.

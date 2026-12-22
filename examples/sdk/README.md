# Example: building an application with Conan and the Yocto SDK

A small C++ application cross-compiled with the Conan client and profiles shipped in the Yocto SDK. It creates a FlatBuffers message, compresses and decompresses it with zlib and prints the result with fmt. The [guide](../../docs/sdk.md) explains the steps and where each dependency comes from.

The [examples workflow](../../.github/workflows/examples.yml) runs the same commands shown below.

## Run the example

You need a Linux host. On Windows, use WSL2. [setup.py](../setup.py) creates a Wrynose build in the current directory with meta-conan and the [local.conf](local.conf) of this example. Then [build.py](build.py) runs the example from the build environment:

```
python3 meta-conan/examples/setup.py sdk
source bitbake-builds/poky-wrynose/build/init-build-env
python3 meta-conan/examples/sdk/build.py
```

To use your own build instead, add meta-conan to it and the contents of [local.conf](local.conf) to its `conf/local.conf`. It also selects `qemuarm64` when your build does not set a `MACHINE`.

## What the script does

1. Builds the SDK and installs it in the `sdk` folder of the build directory. It deletes an existing `sdk` folder first.
2. Builds the application with the SDK, with the commands of the [guide](../../docs/sdk.md#steps).
3. Runs the application with the QEMU user mode emulator included in the SDK:

   ```
   qemu-$OECORE_TARGET_ARCH -L "$OECORE_TARGET_SYSROOT" build/Release/sdk_app
   sdk-app OK: monster Orc with hp 80, zlib 1.3.2 (32 -> 31 bytes)
   ```

4. Checks that the application ran and that it links against the zlib of the SDK sysroot.

You can also copy `build/Release/sdk_app` to the device and run it there.

## Files

- [local.conf](local.conf): Yocto configuration for the SDK.
- [build.py](build.py): builds the SDK, builds and runs the application with it and checks the result.
- [conanfile.txt](conanfile.txt): Conan dependencies and the CMake generators.
- [CMakeLists.txt](CMakeLists.txt): finds the dependencies, generates the FlatBuffers header with `flatc` and links the application.
- [monster.fbs](monster.fbs): FlatBuffers schema.
- [main.cpp](main.cpp): the application.

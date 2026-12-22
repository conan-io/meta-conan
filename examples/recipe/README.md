# Example: a Yocto recipe that gets its dependencies from Conan

A bitbake recipe for a small C++ application whose sources declare their dependencies in a `conanfile.txt`. The application is the same as in the [sdk](../sdk) example: it creates a FlatBuffers message, compresses and decompresses it with zlib and prints the result with fmt. The [guide](../../docs/recipe.md) explains how the recipe works and where each dependency comes from.

The [examples workflow](../../.github/workflows/examples.yml) runs the same commands shown below.

## Run the example

You need a Linux host. On Windows, use WSL2. [setup.py](../setup.py) creates a Wrynose build in the current directory with meta-conan and the [local.conf](local.conf) of this example. Then [build.py](build.py) runs the example from the build environment:

```
python3 meta-conan/examples/setup.py recipe
source bitbake-builds/poky-wrynose/build/init-build-env
python3 meta-conan/examples/recipe/build.py
```

To use your own build instead, add meta-conan to it and the contents of [local.conf](local.conf) to its `conf/local.conf`. That adds the recipe of this example to the build. It also selects `qemuarm64` when your build does not set a `MACHINE`.

## What the script does

1. Builds the recipe, [conan-example_1.0.bb](conan-example_1.0.bb), with `bitbake conan-example`.
2. The recipe runs the installed application with QEMU user mode emulation, which prints:

   ```
   conan-example OK: monster Orc with hp 80, zlib 1.3.2 (32 -> 31 bytes)
   ```

3. Checks that the application ran, that the `conan-example` package contains it and that there were no license warnings.

## Files

- [local.conf](local.conf): Yocto configuration that adds the recipe to the build.
- [build.py](build.py): builds the recipe and checks the result.
- [conan-example_1.0.bb](conan-example_1.0.bb): the recipe. It also runs the application with QEMU to check the example.
- [conan-example/conanfile.txt](conan-example/conanfile.txt): Conan dependencies and the CMake generators.
- [conan-example/conan.lock](conan-example/conan.lock): versions and revisions of the Conan dependencies.
- [conan-example/CMakeLists.txt](conan-example/CMakeLists.txt): finds the dependencies, generates the FlatBuffers header with `flatc`, links and installs the application.
- [conan-example/monster.fbs](conan-example/monster.fbs): FlatBuffers schema.
- [conan-example/main.cpp](conan-example/main.cpp): the application.

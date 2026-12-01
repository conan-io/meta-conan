# Example: a Yocto recipe that gets its dependencies from Conan

A bitbake recipe for a small C++ application whose sources declare their dependencies in a `conanfile.txt`. Bitbake fetches, builds, installs and packages the application as usual, and Conan provides the dependencies of the conanfile:

| Dependency | Comes from | Runs on |
|---|---|---|
| `fmt`, `flatbuffers` | Conan, built from source for the device | The device |
| `flatc` (flatbuffers compiler) | Conan tool requirement, built from source for the build machine | The build machine, at build time |
| `zlib` | The zlib recipe of Yocto, in `DEPENDS` | The device |

The application is the same as in the [sdk](../sdk) example. It creates a FlatBuffers message, compresses and decompresses it with zlib and prints the result with fmt.

The [examples workflow](../../.github/workflows/examples.yml) runs the same two commands shown below.

## Run the example

[setup.py](../setup.py) creates a Wrynose build in the current directory with meta-conan and the [local.conf](local.conf) of this example. Then [build.py](build.py) runs the example from the build environment:

```
python3 meta-conan/examples/setup.py recipe
source bitbake-builds/poky-wrynose/build/init-build-env
python3 meta-conan/examples/recipe/build.py
```

To use your own build instead, add meta-conan to it and the contents of [local.conf](local.conf) to its `conf/local.conf`. That adds the recipe of this example to the build. It also selects `qemuarm64` when your build does not set a `MACHINE`.

## The recipe

[conan-example_1.0.bb](conan-example_1.0.bb) is a regular CMake recipe that also inherits `conan`:

```
DEPENDS = "zlib"

inherit cmake conan
```

`conan.bbclass` adds two tasks before `do_configure`:

- `do_conan_fetch` downloads the Conan recipes and the sources of the dependencies, pinned by [conan.lock](conan-example/conan.lock), and saves them in `DL_DIR/conan` together with `flatc`, which it builds for the build machine. It is the only task that accesses the network, and it does nothing when the archive is already there.
- `do_conan_install` restores the archive in a Conan cache inside `WORKDIR`, builds `fmt` and `flatbuffers` from source with the toolchain and the sysroot of the recipe, and generates the CMake toolchain and config files.

`do_configure` then runs CMake with the Conan toolchain, which chains the toolchain of the recipe. CMake finds the Conan packages and the zlib of the recipe sysroot with plain `find_package()` calls.

LICENSE lists the licenses of the application and of the Conan dependencies it links statically. `do_conan_install` warns when a Conan dependency has a license that LICENSE does not list.

To update the dependencies, change the conanfile and create the lockfile again with `conan lock create`.

## What the script does

It builds the recipe:

```
bitbake conan-example
```

The recipe also runs the installed application with QEMU user mode emulation, which prints:

```
conan-example OK: monster Orc with hp 80, zlib 1.3.2 (32 -> 31 bytes)
```

Finally the script checks that the application ran, that the `conan-example` package contains it and that there were no license warnings. Add `conan-example` to `IMAGE_INSTALL` to install the application into an image.

## Files

- [local.conf](local.conf): Yocto configuration that adds the recipe to the build.
- [build.py](build.py): builds the recipe and checks the result.
- [conan-example_1.0.bb](conan-example_1.0.bb): the recipe. It also runs the application with QEMU to check the example.
- [conan-example/conanfile.txt](conan-example/conanfile.txt): Conan dependencies and the CMake generators.
- [conan-example/conan.lock](conan-example/conan.lock): versions and revisions of the Conan dependencies.
- [conan-example/CMakeLists.txt](conan-example/CMakeLists.txt): finds the dependencies, generates the FlatBuffers header with `flatc`, links and installs the application.
- [conan-example/monster.fbs](conan-example/monster.fbs): FlatBuffers schema.
- [conan-example/main.cpp](conan-example/main.cpp): the application.

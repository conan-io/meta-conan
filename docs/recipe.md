# Build your app in a Yocto recipe

## Problem and solution

**Problem:** your app must be built as part of the image: offline, reusing libraries from Yocto (such as zlib), and with license checks like any other bitbake recipe. Its sources already declare their dependencies in a conanfile.

**Solution:** inherit `conan` in the bitbake recipe of the app. Conan provides the dependencies of the conanfile within the Yocto build, and the bitbake recipe packages the app like any other.

![Inside bitbake, the conan.bbclass tasks run in order: do_conan_fetch, do_conan_install and do_configure. Only do_conan_fetch accesses the network, where it gets the dependencies and prebuilt binaries from the Conan remote. Your layer provides conan-example.bb, conanfile.txt and conan.lock, and the Yocto layers provide zlib. The build process produces a Linux image with the app.](recipe_diagram.webp)

## Who and where

The image builder, inside bitbake.

## What you need

- A CMake project whose sources have a `conanfile.txt` or `conanfile.py` with the `CMakeDeps` and `CMakeToolchain` generators.
- A Conan lockfile (`conan.lock`), recommended so that every build gets the same dependencies. See [Pin the dependencies](#pin-the-dependencies).

## Steps

1. Write a bitbake recipe for your CMake project that inherits `conan`, in a layer of your build, for example `conan-example_1.0.bb`. `conan.bbclass` inherits `cmake` too, so listing it, as here, is optional:

   ```
   LICENSE = "MIT & Apache-2.0"
   LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/MIT;md5=0835ade698e0bcf8506ecda2f7b4f302"
   DEPENDS = "zlib"

   SRC_URI = "\
       file://conanfile.txt \
       file://conan.lock \
       file://CMakeLists.txt \
       file://main.cpp \
   "
   # The files of SRC_URI are unpacked directly into UNPACKDIR
   S = "${@d.getVar('UNPACKDIR') or d.getVar('WORKDIR')}"

   inherit cmake conan
   ```

2. Build it, with the recipe name, which is the file name without the version (`conan-example` here):

   ```
   bitbake conan-example
   ```

3. Add the recipe to `IMAGE_INSTALL` to install the app into an image.

## Result

Your app, built from your existing conanfile, is packaged by the bitbake recipe like any other app and can go into an image.

You do not write a bitbake recipe for each Conan dependency. Most Conan recipes build static libraries by default, so the Conan dependencies are linked into the application. When a Conan dependency is shared, for example with `CONAN_OPTIONS = "fmt/*:shared=True"`, `do_install` also installs its shared library and those of its dependencies into `CONAN_RUNTIME_LIBDIR`, and the application finds them through its RPATH. These libraries are private to the application, so other recipes do not depend on them. The libraries from Yocto, such as zlib, are shared as usual, and bitbake adds their packages to the runtime dependencies of the application.

## How it works

`conan.bbclass` adds two tasks before `do_configure`.

**`do_conan_fetch`** is the only task that accesses the network.

- It downloads the Conan recipes, the sources of the dependencies and the prebuilt binaries of the remotes that match the host profile into `DL_DIR/conan`.
- It builds the tool requirements for the machine running bitbake, because some of them download binaries when they build (the cmake recipe of ConanCenter, for example).
- It saves everything in one archive in `DL_DIR/conan`. The name includes a hash of the conanfile, the lockfile, the profile inputs, the architecture of the build machine and its GCC version. When the archive already exists, the task does nothing.
- With `BB_NO_NETWORK = "1"` and no archive, the task fails. Run `bitbake -c conan_fetch <recipe>` once with network access to fill `DL_DIR`.

**`do_conan_install`** works without network access.

- It restores the archive in a Conan cache inside `WORKDIR`. Each bitbake recipe has its own cache.
- It builds the dependencies without a prebuilt binary from source, with the toolchain and the sysroot of the bitbake recipe.
- It generates the CMake toolchain and config files.

`do_configure` then runs CMake with the Conan toolchain, which chains the CMake toolchain of the recipe. CMake finds both the Conan packages and the libraries of the recipe sysroot with `find_package()`.

## Use Yocto libraries instead of Conan ones

Put the Yocto recipe in `DEPENDS` and, if the conanfile also requires that library, tell Conan it comes from Yocto:

```
DEPENDS = "zlib"
CONAN_PLATFORM_REQUIRES = "zlib/1.3.1"
```

The version must be the one of the Yocto recipe. Use `CONAN_PLATFORM_TOOL_REQUIRES` for build tools that a native recipe provides, for example `cmake/3.31.6`. In the [example](../examples/recipe), `zlib` is in `DEPENDS` and CMake finds it in the recipe sysroot.

## Pin the dependencies

Create the lockfile from the conanfile with `conan lock create`, as the [example](../examples/recipe) does, and store it next to the conanfile. The Conan documentation describes the arguments.

The recipe uses `${S}/conan.lock` when it exists, so add `file://conan.lock` to `SRC_URI`. To update the dependencies, change the conanfile and create the lockfile again. Without a lockfile, `do_conan_fetch` warns that the versions depend on when they are fetched.

## Licenses

`LICENSE` must list the app and the Conan dependencies it links statically or installs as shared libraries. `do_conan_install` warns when a Conan dependency has a license that `LICENSE` does not list.

## Remotes and authentication

Prebuilt binaries come from the remotes in `CONAN_REMOTES`. ConanCenter is included unless you set `CONAN_REMOTES` yourself. To add your own remote, or to authenticate against it, see [Remotes and authentication](variables.md#remotes-and-authentication).

## Packaging

The class keeps the paths of the Conan cache out of the binaries. The sources of the dependencies go into the `-src` package of the recipe.

## Troubleshooting

- **"conan install did not generate conan_toolchain.cmake".** Add the `CMakeDeps` and `CMakeToolchain` generators to the conanfile.
- **"The Conan dependencies of ... are not in ... and BB_NO_NETWORK is set".** Run `do_conan_fetch` with network access first.
- **"LICENSE does not list ...".** Add the license of that Conan dependency to `LICENSE`.
- **The recipe is skipped at parse time.** `CONAN_REMOTE_NAME` and `CONAN_REMOTE_URL` must have the same number of entries.
- **A shared Conan library is installed twice.** The class installs the shared libraries of the Conan dependencies into `CONAN_RUNTIME_LIBDIR`. Remove the rules of the CMake project that install them too.

## Example

[examples/recipe](../examples/recipe) is a complete recipe for a small C++ app. It gets `fmt` and `flatbuffers` from Conan, builds `flatc` for the build machine and takes `zlib` from Yocto. The recipe also runs the installed app with QEMU to check the result.

## See also

- [Variables reference](variables.md)
- [Cross-compile with the SDK](sdk.md), to develop the same app on your own machine

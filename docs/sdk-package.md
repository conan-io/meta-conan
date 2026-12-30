# SDK as a Conan package

## Problem and solution

**Problem:** every app developer needs the SDK. You have to hand them the installer, and they have to install it, source it and keep it up to date.

**Solution:** `populate_sdk` also puts the SDK installer in a Conan package. Developers use it through a host profile, and Conan installs the SDK in its cache.

## Who and where

| Step | Who | Where |
|---|---|---|
| Build the SDK and its package | Image builder | Inside bitbake |
| Publish the package and the profile | Image builder | A machine with Conan, outside bitbake |
| Build the app | App developer | Their own machine, outside bitbake |

## What you need

- A Yocto build with meta-conan added (see [Adding the layer](../README.md#adding-the-layer)).
- A Conan remote that both sides can reach.
- App developers need a Linux machine with the architecture of the SDK (`SDKMACHINE`, for example `x86_64`), with Conan, `python3`, `xz`, `file` and `xargs`.

## Why the installer and not the installed SDK

The installer writes the installation directory into the scripts, symlinks and binaries of the SDK. A copy of an installed SDK, for example of `/opt/poky`, does not work from another directory. The package holds the installer, and each machine runs it in its own Conan cache.

## Create the package

1. Enable the package in `local.conf`:

   ```
   IMAGE_CLASSES += "conan-sdk"
   CONAN_SDK_PACKAGE = "1"
   ```

2. Build the SDK:

   ```
   bitbake <image> -c populate_sdk
   ```

   Besides the installer, `tmp/deploy/sdk/` has:

   | File | Contents |
   |---|---|
   | `<sdk-installer>.conan.tgz` | The Conan package with the installer, saved with `conan cache save` |
   | `<sdk-installer>.conan-profile` | The host profile that requires the package |

   The reference of the package is `yocto-sdk-<machine>-<image>/<SDK_VERSION>`. See [the variables](variables.md#sdk-package).

3. Publish the package:

   ```
   conan cache restore <sdk-installer>.conan.tgz
   conan upload -r <remote> "yocto-sdk-<machine>-<image>/<version>"
   ```

4. Publish the profile. Copy it to the `profiles` folder of a git repository, for example as `profiles/yocto-<machine>`, so developers can install it with [`conan config install`](https://docs.conan.io/2/reference/commands/config.html).

## The host profile

The [host profile inside the SDK](sdk.md#the-two-profiles) cannot be used with the package: it reads variables of the environment script when Conan loads it, before the package provides them. The generated profile has the same settings and requires the package:

```ini
[settings]
os=Linux
arch=armv8
compiler=gcc
compiler.version=15
compiler.libcxx=libstdc++11
compiler.cppstd=gnu17
build_type=Release

[tool_requires]
yocto-sdk-qemuarm64-core-image-minimal/6.0.5
[conf]
tools.build.cross_building:cross_build=True
tools.build.cross_building:can_run=False
```

The package provides the sysroot, the environment of the SDK and its CMake toolchain.

## Use the package

The app developer does not need Yocto, meta-conan or the installer:

```
conan remote add <remote> <url>
conan config install <git-url-of-the-profiles>
conan profile detect --exist-ok
```

Check the setup by building a library for the device:

```
conan install --requires=zlib/1.4 -pr:h yocto-<machine> -pr:b default --build=missing
```

The first time, Conan downloads the SDK package and installs the SDK in the cache.

To build an app with a conanfile that uses the `CMakeDeps` and `CMakeToolchain` generators and `cmake_layout`:

```
conan install . -pr:h yocto-<machine> -pr:b default --build=missing
source build/Release/generators/conanbuild.sh
cmake --preset conan-release
cmake --build --preset conan-release
```

`conanbuild.sh` replaces the environment script of the SDK.

## Limits

- The SDK only runs on Linux, on the architecture it was built for.
- SDKs with more than one target (multilib) are not supported.
- The path of the Conan cache cannot contain spaces.
- The package ID of a binary does not depend on the SDK. Conan reuses binaries built with one SDK when you change to another one with the same settings.
- The [`finalize()`](https://docs.conan.io/2/reference/conanfile/methods/finalize.html) method is experimental in Conan. Use Conan 2.36.0 or newer, which runs it again after a failed installation.

## See also

- [Cross-compile with the SDK](sdk.md), to install the SDK by hand
- [SDK to image](sdk-to-image.md), to install the packages you build into the image

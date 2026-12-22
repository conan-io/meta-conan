# Cross-compile with the SDK

## Problem and solution

**Problem:** your app declares its dependencies in a conanfile and you want to cross-compile it for a Yocto device on your own machine, without learning Yocto.

**Solution:** the SDK provides the toolchain, the device sysroot and the Conan profiles. You use the usual Conan and CMake commands.

![The image builder enables conan-sdk in local.conf inside bitbake and builds the SDK installer with populate_sdk. The app developer installs the SDK on their own machine, outside bitbake, and cross-compiles the project with the Conan client and the host and build profiles to get a binary for the device. Dependencies come from the Conan remote.](sdk_diagram.webp)

## Who and where

| Step | Who | Where |
|---|---|---|
| Enable Conan in the SDK and build it | Image builder | Inside bitbake |
| Install the SDK and build the app | App developer | Their own machine, outside bitbake |

## What you need

- A Yocto build with meta-conan added (see [Adding the layer](../README.md#adding-the-layer)).
- An app with a conanfile (`conanfile.txt` or `conanfile.py`) and, for the commands below, the `CMakeDeps` and `CMakeToolchain` generators.

## Steps

1. **Image builder:** enable Conan in the SDK of your images in `local.conf`:

   ```
   IMAGE_CLASSES += "conan-sdk"
   ```

2. **Image builder:** build the SDK. The app developer installs it:

   ```
   bitbake <image> -c populate_sdk
   ./tmp/deploy/sdk/<sdk-installer>.sh
   ```

3. **App developer:** build the project with the SDK:

   ```
   source <sdk-dir>/environment-setup-<target>
   conan install . -pr:h "$CONAN_YOCTO_HOST_PROFILE" -pr:b "$CONAN_YOCTO_BUILD_PROFILE" --build=missing
   cmake --preset conan-release
   cmake --build --preset conan-release
   ```

## Result

A binary for the device in your build folder. You can copy it to the device, or run it with the QEMU user mode emulator included in the SDK, as [the example](../examples/sdk) does.

## What the SDK contains

`conan-sdk.bbclass` adds the Conan client to the part of the SDK that runs on your machine, and generates the profiles for your image.

### The two profiles

Sourcing the SDK environment script exports their paths:

- **Host profile** (`CONAN_YOCTO_HOST_PROFILE`): your device.
  - Architecture and compiler settings come from the image configuration. See [Settings of the host profile](variables.md#settings-of-the-host-profile).
  - The sysroot is the target sysroot of the SDK, so CMake finds the libraries already in the sysroot with `find_package()`. You can mix Conan packages with libraries from your image.
  - Conan always treats the build as a cross-build and does not run the binaries it builds, even when the device has the same architecture as your machine.
  - When the SDK ships the CMake toolchain of Yocto, the Conan toolchain chains it.
  - The package IDs include `CONAN_TARGET_ID`, which identifies the tuning, the distribution and the C library of the image. Binaries built for another target, or outside Yocto, do not match. See [Package IDs of the target](variables.md#package-ids-of-the-target).
- **Build profile** (`CONAN_YOCTO_BUILD_PROFILE`): the machine running the SDK.
  - Tools your build needs, such as code generators, are built to run there. The compiler is detected when Conan loads the profile.
  - The variables of the cross environment (`CC`, `CXX`, `CFLAGS`, `PKG_CONFIG_*` and others) are unset for these builds, so they do not leak into tools built for your machine.
  - These tools keep the usual package IDs, so they can use the prebuilt binaries of your remotes and the binaries already in your Conan cache.

The profiles resolve their paths from variables of the environment script when Conan loads them, so the SDK can be installed anywhere.

## Where each dependency comes from

[examples/sdk](../examples/sdk) shows the three sources a project can use:

| Dependency | Comes from | Runs on |
|---|---|---|
| `fmt`, `flatbuffers` | Conan, built for the device | The device |
| `flatc` (flatbuffers compiler) | Conan tool requirement, built for your machine | Your machine, at build time |
| `zlib` | The Yocto image, already in the SDK sysroot | The device |

A library of the image is only in the SDK sysroot when its development package is part of the SDK. The example adds the zlib headers in `local.conf`:

```
TOOLCHAIN_TARGET_TASK:append = " zlib-dev"
```

Add any other library of your image that the app uses in the same way.

## Limits

- GCC toolchains and CMake projects are the tested combination.
- The host profile uses `compiler=gcc`. Other compilers are not generated.

## Troubleshooting

- **`CONAN_YOCTO_HOST_PROFILE` is empty.** The environment script only exports it when the SDK has a profile for the target you sourced. Check that you sourced `environment-setup-<target>` and that the SDK was built with `IMAGE_CLASSES += "conan-sdk"`.
- **`populate_sdk` stops with "no Conan 'arch' mapping".** The layer could not derive the Conan architecture from the machine tuning. Set `CONAN_ARCH` to a value from Conan's `settings.yml`.
- **`populate_sdk` stops with "cannot derive the GCC major version".** Set `CONAN_COMPILER_VERSION`.
- **CMake does not find a library of the image.** Its development package is not in the SDK sysroot. Add it to `TOOLCHAIN_TARGET_TASK`, as above.

## Example

[examples/sdk](../examples/sdk) builds the SDK, builds an app with it and runs the app with QEMU. It covers building with the SDK only. It does not package, upload or install into an image. For that, see [SDK to image](sdk-to-image.md).

## See also

- [Variables reference](variables.md)
- [Build your app in a Yocto recipe](recipe.md), to build the same app as part of an image

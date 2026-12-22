# Install Conan packages into an image

## Problem and solution

**Problem:** a package is already published in a Conan remote and you want it in the image without writing a bitbake recipe for it and for each of its dependencies.

**Solution:** set `CONAN_PKG` to its reference in a single bitbake recipe without sources. The package and all its Conan dependencies end up in the image.

![Inside bitbake, a recipe in your layer sets CONAN_PKG to conan-mosquitto, and conan.bbclass from the meta-conan layer gets the package and its dependencies from the Conan remote, while the Yocto layers provide openssl. The build process produces a Linux image with the executables in /usr/local/bin, the shared libraries in /usr/local/lib and a linker file in /etc/ld.so.conf.d.](image_diagram.webp)

## Who and where

The image builder, inside bitbake.

## What you need

- A reference to the package, such as `mosquitto/2.0.18`.
- A remote that has the package, unless it is on ConanCenter, which the layer uses by default. See [Remotes and authentication](variables.md#remotes-and-authentication).

## Steps

1. Write a bitbake recipe without sources that sets `CONAN_PKG`, in a layer of your build. Name the file after the package, for example `conan-mosquitto_2.0.18.bb`. The recipe name is the file name without the version, `conan-mosquitto` here:

   ```
   LICENSE = "EPL-2.0 & MIT"
   LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/EPL-2.0;md5=2dd765ca47a05140be15ebafddbeadfe \
                       file://${COMMON_LICENSE_DIR}/MIT;md5=0835ade698e0bcf8506ecda2f7b4f302"

   CONAN_PKG = "mosquitto/2.0.18"
   CONAN_OPTIONS = "*:shared=True mosquitto/*:clients=True"

   inherit conan
   ```

2. Add the recipe to `IMAGE_INSTALL`, for example in `local.conf`:

   ```
   IMAGE_INSTALL:append = " conan-mosquitto"
   ```

3. Build the image:

   ```
   bitbake <image>
   ```

## Result

The package and its dependencies are installed in the image.

## What gets installed

A bitbake recipe that sets `CONAN_PKG` has no sources, and `do_configure` and `do_compile` do nothing. The class generates a conanfile that requires the references in `CONAN_PKG`, deploys the packages and all their Conan dependencies, and installs from them:

- The executables (the `bin` folder of each package) into `bindir`.
- The shared libraries (the `lib` folder of each package) into `libdir`. The unversioned `.so` symbolic links that are only for linking are not installed.
- An `/etc/ld.so.conf.d/<recipe-name>.conf` file for the dynamic linker, so the executables find the libraries. It exists because the install prefix is not `/usr`.

The prefix is `/usr/local` by default. Change it with `CONAN_PKG_PREFIX`.

Other folders of the packages, such as headers or static libraries, are not copied. Because only shared libraries are installed, `CONAN_OPTIONS` defaults to `*:shared=True` with `CONAN_PKG`.

`CONAN_PKG` takes one or more references separated by spaces. One bitbake recipe covers the whole dependency graph of those references.

## Settings, options and prebuilt binaries

Conan reuses a prebuilt binary from the remote when the settings, the options and `CONAN_TARGET_ID` match. `CONAN_TARGET_ID` identifies the tuning, the distribution and the C library of the image, so binaries that were not built for the same Yocto target do not match. Both come from the image configuration. See [Settings of the host profile](variables.md#settings-of-the-host-profile) and [Package IDs of the target](variables.md#package-ids-of-the-target).

If no binary matches, the default `CONAN_BUILD_POLICY = "missing"` builds the package from source with the toolchain of Yocto. Set `CONAN_BUILD_POLICY = "*"` to build every package from source.

Tools for the build machine keep the usual package IDs, so they can use the prebuilt binaries of the remote.

## Use Yocto libraries instead of Conan ones

To have a single copy of a library in the image, tell Conan that Yocto provides it and add the Yocto recipe to `DEPENDS`:

```
CONAN_PLATFORM_REQUIRES = "openssl/3.5.9"
DEPENDS = "openssl"
```

The version must be the one of the Yocto recipe. [The example](../examples/deploy) does this for openssl. For build tools, use `CONAN_PLATFORM_TOOL_REQUIRES`, as the [variables reference](variables.md#recipes-and-images) describes.

## Pin the dependencies

Add a lockfile to `SRC_URI` as `file://conan.lock`:

```
SRC_URI = "file://conan.lock"
```

With `CONAN_PKG` the recipe looks for `conan.lock` in the unpacked sources. Create the lockfile with `conan lock create`, as the example does. To update the dependencies, create the lockfile again. Without a lockfile, `do_conan_fetch` warns that the versions depend on when they are fetched.

## Licenses

`LICENSE` must list the licenses of the package and of its dependencies. The build warns when a Conan dependency has a license that `LICENSE` does not list.

## Build without network access

`do_conan_fetch` is the only task that accesses the network. It saves the packages in `DL_DIR/conan`, and the rest of the build works without network access. With `BB_NO_NETWORK = "1"`, run `bitbake -c conan_fetch <recipe>` once with network access first. See [How it works](recipe.md#how-it-works).

## Troubleshooting

- **"LICENSE does not list ...".** Add the license that the warning names to `LICENSE`.
- **A library is missing in the image.** Only shared libraries and executables are installed. Check that `CONAN_OPTIONS` builds the package as shared.
- **An unexpected package is built from source.** No prebuilt binary matched the settings, the options and `CONAN_TARGET_ID`. See [Settings, options and prebuilt binaries](#settings-options-and-prebuilt-binaries).
- **The recipe is skipped at parse time.** `CONAN_REMOTE_NAME` and `CONAN_REMOTE_URL` must have the same number of entries.

## Example

[examples/deploy](../examples/deploy) installs the Mosquitto MQTT clients from `mosquitto/2.0.18` into an image, with the openssl of Yocto instead of the one of Conan. It builds a recipe, runs a client with QEMU, and builds `core-image-minimal` with the package.

## See also

- [SDK to image](sdk-to-image.md), to build the package with the SDK and upload it first
- [Variables reference](variables.md)

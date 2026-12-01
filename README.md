# meta-conan

[![Yocto Layer Validation](https://github.com/conan-io/meta-conan/actions/workflows/yocto-validation.yml/badge.svg)](https://github.com/conan-io/meta-conan/actions/workflows/yocto-validation.yml)

A Yocto layer that brings the [Conan](https://conan.io) C/C++ package manager to the Yocto Project.

There are three ways to use it:

- **In the SDK**: build a Yocto SDK with this layer and it comes with Conan ready to cross-compile for your device. Install the SDK, source its environment and use `conan install` as you do on your desktop.
- **In recipes**: a bitbake recipe builds sources that declare their dependencies in a conanfile, and Conan builds those dependencies within the Yocto build.
- **In images**: a bitbake recipe without sources installs Conan packages, such as `mosquitto/2.0.18`, into an image.

## Supported releases

| Yocto release | Conan |
|---|---|
| Scarthgap (5.0) | 2.34.0 |
| Wrynose (6.0) | 2.34.0 |

## Adding the layer

The layer needs [openembedded-core](https://git.openembedded.org/openembedded-core) plus meta-oe and meta-python from [meta-openembedded](https://git.openembedded.org/meta-openembedded):

```
bitbake-layers add-layer ../meta-openembedded/meta-oe
bitbake-layers add-layer ../meta-openembedded/meta-python
bitbake-layers add-layer ../meta-conan
```

## Using Conan with the Yocto SDK

**Use case:** *Laura writes the app of an industrial panel. Her conanfile asks for `fmt`, `spdlog` and `protobuf`, and she has never touched Yocto. Marcos, who builds the images, gives her an SDK. She installs it, runs `conan install` as on her PC, and gets an ARM binary to try on the board in minutes.*

1. Enable Conan in the SDK of your images in `local.conf`:

   ```
   IMAGE_CLASSES += "conan-sdk"
   ```

2. Build and install the SDK:

   ```
   bitbake <image> -c populate_sdk
   ./tmp/deploy/sdk/<sdk-installer>.sh
   ```

3. Build your project with the SDK:

   ```
   source <sdk-dir>/environment-setup-<target>
   conan install . -pr:h "$CONAN_YOCTO_HOST_PROFILE" -pr:b "$CONAN_YOCTO_BUILD_PROFILE" --build=missing
   cmake --preset conan-release
   cmake --build --preset conan-release
   ```

[examples/sdk](examples/sdk) is a complete example that mixes Conan packages, a Conan build tool and a library from the Yocto image.

The SDK provides two Conan profiles:

- **Host profile** (`CONAN_YOCTO_HOST_PROFILE`): your device. Architecture, compiler and sysroot come from the image, and CMake finds the libraries already in the Yocto sysroot, so you can mix Conan packages with libraries from your image.
- **Build profile** (`CONAN_YOCTO_BUILD_PROFILE`): the machine running the SDK. Tools your build needs, such as code generators, are built to run there.

The settings in the host profile can be changed from the image configuration:

| Variable | Default |
|---|---|
| `CONAN_ARCH` | Derived from the machine tuning |
| `CONAN_COMPILER_VERSION` | GCC major version of the image |
| `CONAN_COMPILER_LIBCXX` | `libstdc++11` |
| `CONAN_COMPILER_CPPSTD` | `gnu17` |
| `CONAN_BUILD_TYPE` | `Release` |

The integration is tested with GCC toolchains and CMake projects.

## Using Conan in a recipe

**Use case:** *Laura's app is ready for release, and Marcos has to put it in the production image. He writes a short recipe that inherits `conan` and uses her conanfile as it is. The build works offline, takes openssl from Yocto and checks the licenses, like any other recipe.*

Inherit `conan` in a CMake recipe whose sources have a `conanfile.txt` or `conanfile.py` with the `CMakeDeps` and `CMakeToolchain` generators. `conan.bbclass` also inherits `cmake`.

```
LICENSE = "MIT & Apache-2.0"
DEPENDS = "zlib"

inherit cmake conan
```

`do_conan_fetch` downloads the Conan recipes and the sources of the dependencies into `DL_DIR`. It also builds the tool requirements for the machine running bitbake, because some of them download binaries when they build. It is the only task that accesses the network. It also downloads the prebuilt binaries of the remotes that match the host profile. `do_conan_install` builds the other dependencies from source with the toolchain and the sysroot of the recipe, without network access. CMake then finds both the Conan packages and the libraries of the recipe sysroot with `find_package()`.

[examples/recipe](examples/recipe) is a complete example.

## Installing Conan packages into an image

**Use case:** *Another team publishes a computer vision library as a Conan package in their Artifactory. Marcos wants it in the image without writing a recipe for its build. He sets `CONAN_PKG` to its reference, and the package and its dependencies end up in the image.*

A recipe that sets `CONAN_PKG` has no sources. It installs the executables and the shared libraries of the Conan packages, with their dependencies:

```
LICENSE = "EPL-2.0 & MIT"

CONAN_PKG = "mosquitto/2.0.18"
CONAN_OPTIONS = "*:shared=True mosquitto/*:clients=True"

inherit conan
```

Add the recipe to `IMAGE_INSTALL` to install the package into an image. [examples/deploy](examples/deploy) is a complete example, which also uses the openssl of Yocto instead of the one of Conan.

This is the recipe format of earlier versions of `conan.bbclass`, and it keeps their variables: `CONAN_REMOTE_NAME`, `CONAN_REMOTE_URL`, `CONAN_CONFIG_URL`, `CONAN_PROFILE_HOST_OPTIONS`, `CONAN_BUILD_POLICY`, `CONAN_EXTRA_CONFIG`, `CONAN_SETTINGS_BUILD_TYPE`, `CONAN_SETTINGS_COMPILER_CPPSTD`, `CONAN_SETTINGS_COMPILER_LIBCXX`, `CONAN_LOGIN_USERNAME` and `CONAN_PASSWORD`. Compared with them:

- The network access moves from `do_configure` and `do_compile` to `do_conan_fetch`, so builds without network work once the downloads are in `DL_DIR`.
- The tools for the build machine build from source, even with prebuilt binaries in your remotes. Their package IDs include `user.meta_conan:context`, which keeps them apart from the packages of a device with the same architecture and compiler as the build machine.
- Each recipe has its own Conan cache in `WORKDIR`, instead of a cache shared by all recipes in `TMPDIR`.
- The `ld.so.conf.d` file is named after the recipe, so several recipes can be installed into the same image.
- The class no longer sets `PV` and `LICENSE`. They come from the recipe, as for any other recipe.

The earlier class remains in the [conan2/scarthgap](https://github.com/conan-io/meta-conan/tree/conan2/scarthgap) branch.

## Variables

The host profile uses the same settings as the SDK, so the variables of the SDK section apply too. `do_conan_install` warns when a Conan dependency has a license that `LICENSE` does not list.

| Variable | Default |
|---|---|
| `CONAN_PKG` | Empty. Conan references to install without sources |
| `CONAN_PKG_PREFIX` | `/usr/local`. Installation prefix of `CONAN_PKG` |
| `CONAN_CONANFILE_DIR` | `${S}` |
| `CONAN_LOCKFILE` | `${S}/conan.lock`, or the `conan.lock` of `SRC_URI` with `CONAN_PKG`. Recommended, so that every build gets the same dependencies. With `CONAN_PKG`, add it to `SRC_URI` as `file://conan.lock` |
| `CONAN_REMOTES` | `conancenter=https://center2.conan.io`, after the remotes of `CONAN_REMOTE_NAME` and `CONAN_REMOTE_URL` |
| `CONAN_CONFIG_URL` | Empty. Configuration installed with `conan config install` before fetching |
| `CONAN_BUILD_POLICY` | `missing`. Value of `conan install --build`. A prebuilt binary matches when the settings and options match, even if it was not built with Yocto. Set `*` to build every package with the toolchain of Yocto |
| `CONAN_OPTIONS` | `*:shared=True` with `CONAN_PKG`, otherwise empty. `CONAN_PROFILE_HOST_OPTIONS` sets it too |
| `CONAN_EXTRA_CONFIG` | Empty. Extra lines for the `[conf]` section of the host profile |
| `CONAN_PLATFORM_REQUIRES` | Empty. Conan references that Yocto recipes provide instead of Conan, e.g. `zlib/1.3.1`. Add those recipes to `DEPENDS` |
| `CONAN_PLATFORM_TOOL_REQUIRES` | Empty. The same for build tools, e.g. `cmake/3.31.6` |
| `CONAN_JOBS` | The jobs of `PARALLEL_MAKE` |

`do_conan_fetch` passes `CONAN_LOGIN_USERNAME` and `CONAN_PASSWORD` to Conan when a remote needs authentication. They do not change the task signatures.

## Contributing

Please submit patches with GitHub pull requests. See [.github/CI.md](.github/CI.md) to run the CI checks locally.

## Maintainers

The [Conan](https://conan.io) team, info@conan.io. See [SECURITY.md](SECURITY.md) to report a vulnerability.

## License

[MIT](LICENSE.md)

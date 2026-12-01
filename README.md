# meta-conan

[![Yocto Layer Validation](https://github.com/conan-io/meta-conan/actions/workflows/yocto-validation.yml/badge.svg)](https://github.com/conan-io/meta-conan/actions/workflows/yocto-validation.yml)

A Yocto layer that brings the [Conan](https://conan.io) C/C++ package manager to the Yocto Project.

Build a Yocto SDK with this layer and it comes with Conan ready to cross-compile for your device. Install the SDK, source its environment and use `conan install` as you do on your desktop.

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

## Deploying Conan packages into an image (legacy)

`conan.bbclass` installs the libraries and executables of a Conan package into an image. It needs network access during the build.

```
inherit conan

DESCRIPTION = "An open source MQTT broker"
LICENSE = "EPL-1.0"

CONAN_PKG = "mosquitto/2.0.18"
```

## Contributing

Please submit patches with GitHub pull requests. See [.github/CI.md](.github/CI.md) to run the CI checks locally.

## Maintainers

The [Conan](https://conan.io) team, info@conan.io. See [SECURITY.md](SECURITY.md) to report a vulnerability.

## License

[MIT](LICENSE.md)

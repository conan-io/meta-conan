# meta-conan

[![Yocto Layer Validation](https://github.com/conan-io/meta-conan/actions/workflows/yocto-validation.yml/badge.svg)](https://github.com/conan-io/meta-conan/actions/workflows/yocto-validation.yml)

A Yocto layer that brings the [Conan](https://conan.io) C/C++ package manager to the Yocto Project.

## Which way do you need?

The layer offers three ways to use Conan. Find your problem, then follow the guide.

The documentation says *bitbake recipe* for the `.bb` files that build the components of a Yocto image, and *Conan recipe* for the `conanfile.py` files that tell Conan how to build a package.

### Cross-compile your app on your own machine

**Problem:** your app declares its dependencies in a conanfile and you want to cross-compile it for the device, without learning Yocto.

**Solution:** the image builder adds Conan to the SDK. You build with the usual Conan and CMake commands, outside bitbake.

```
# local.conf, image builder
IMAGE_CLASSES += "conan-sdk"

# app developer, after sourcing the SDK environment script
conan install . -pr:h "$CONAN_YOCTO_HOST_PROFILE" -pr:b "$CONAN_YOCTO_BUILD_PROFILE" --build=missing
```

Guide: [Cross-compile with the SDK](docs/sdk.md)

To hand the SDK to developers through a Conan remote, see [SDK as a Conan package](docs/sdk-package.md).

### Build your app as part of the image

**Problem:** your app must be built by bitbake: offline, reusing Yocto libraries such as zlib, with license checks like any other bitbake recipe.

**Solution:** inherit `conan` in the bitbake recipe of your app. Conan provides the dependencies declared in your conanfile within the Yocto build.

```
inherit cmake conan
```

Guide: [Build your app in a Yocto recipe](docs/recipe.md)

### Install a published Conan package into the image

**Problem:** a package is already in a Conan remote and you want it in the image, without writing a bitbake recipe for it and for each of its dependencies.

**Solution:** set its reference in a single bitbake recipe without sources. The package and all its Conan dependencies are installed.

```
CONAN_PKG = "mosquitto/2.0.18"
inherit conan
```

Guide: [Install Conan packages into an image](docs/image.md)

You can also build a package with the SDK, upload it to a remote and install it into the image. See [SDK to image](docs/sdk-to-image.md).

### Host and build profiles

Conan uses two profiles, and the guides refer to them often:

- **Host profile**: describes the device you are building for.
- **Build profile**: describes the machine that runs the build, which is where build tools such as code generators run.

Every way has a runnable example. See [examples](examples/README.md).

## Supported releases

| Yocto release | Conan |
|---|---|
| Scarthgap (5.0) | 2.34.0 |
| Wrynose (6.0) | 2.34.0 |

The integration is tested with GCC toolchains and CMake projects.

### Branches

Use `main` for every release in the table above. `LAYERSERIES_COMPAT` in [conf/layer.conf](conf/layer.conf) and the CI cover the same releases.

The other branches hold earlier versions of the layer. They are not maintained and receive no fixes:

| Branch | Contents |
|---|---|
| `conan2/scarthgap` | Previous `conan.bbclass` with Conan 2.12. See [the migration guide](docs/migration.md). |
| `master`, `kirkstone`, `dunfell` | First Conan 2 version of the class, with Conan 2.0.11. |
| `honister`, `hardknott`, `zeus`, `warrior`, `thud` | Conan 1 versions of the class. |

## Adding the layer

The layer needs [openembedded-core](https://git.openembedded.org/openembedded-core) plus meta-oe and meta-python from [meta-openembedded](https://git.openembedded.org/meta-openembedded):

```
bitbake-layers add-layer ../meta-openembedded/meta-oe
bitbake-layers add-layer ../meta-openembedded/meta-python
bitbake-layers add-layer ../meta-conan
```

## Reference

- [Variables reference](docs/variables.md)
- [Migrating from the previous `conan.bbclass`](docs/migration.md)

## Contributing

Please submit patches with GitHub pull requests. See [.github/CI.md](.github/CI.md) to run the CI checks locally.

## Maintainers

The [Conan](https://conan.io) team, info@conan.io. See [SECURITY.md](SECURITY.md) to report a vulnerability.

## License

[MIT](LICENSE.md)

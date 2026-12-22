# meta-conan

[![Yocto Layer Validation](https://github.com/conan-io/meta-conan/actions/workflows/yocto-validation.yml/badge.svg)](https://github.com/conan-io/meta-conan/actions/workflows/yocto-validation.yml)

A Yocto layer that brings the [Conan](https://conan.io) C/C++ package manager to the Yocto Project.

## Which way do you need?

The layer offers three ways to use Conan. Pick the one that matches what you want to do, then follow its guide:

| Way | Use it when... | Who, where | You get |
|---|---|---|---|
| [**Cross-compile with the SDK**](docs/sdk.md) | Your app declares its dependencies in a conanfile and you want to cross-compile it for the device without learning Yocto | The image builder produces the SDK. The app developer uses it on their own machine, outside bitbake | A binary for the device |
| [**Build your app in a Yocto recipe**](docs/recipe.md) | Your app must be built as part of the image: offline, reusing Yocto libraries (e.g. zlib), with license checks like any other recipe | Image builder, inside bitbake | Your app in the image, built from your existing conanfile |
| [**Install Conan packages into an image**](docs/image.md) | A package is already published in a Conan remote and you want it in the image without writing a recipe to build it | Image builder, inside bitbake | The package and its dependencies in the image |

The first way can be combined with the third: build a package with the SDK, upload it to a remote and install it into the image. See [SDK to image](docs/sdk-to-image.md).

Conan uses two profiles, and the guides refer to them often:

- **Host profile**: describes the device you are building for.
- **Build profile**: describes the machine that runs the build, which is where build tools such as code generators run.

Every way has a runnable example in [examples](examples).

## Supported releases

| Yocto release | Conan |
|---|---|
| Scarthgap (5.0) | 2.34.0 |
| Wrynose (6.0) | 2.34.0 |

The integration is tested with GCC toolchains and CMake projects.

## Adding the layer

The layer needs [openembedded-core](https://git.openembedded.org/openembedded-core) plus meta-oe and meta-python from [meta-openembedded](https://git.openembedded.org/meta-openembedded):

```
bitbake-layers add-layer ../meta-openembedded/meta-oe
bitbake-layers add-layer ../meta-openembedded/meta-python
bitbake-layers add-layer ../meta-conan
```

## Documentation

- [Cross-compile with the SDK](docs/sdk.md)
- [Build your app in a Yocto recipe](docs/recipe.md)
- [Install Conan packages into an image](docs/image.md)
- [SDK to image: build with the SDK, upload, install](docs/sdk-to-image.md)
- [Variables reference](docs/variables.md)
- [Migrating from the previous `conan.bbclass`](docs/migration.md)

## Contributing

Please submit patches with GitHub pull requests. See [.github/CI.md](.github/CI.md) to run the CI checks locally.

## Maintainers

The [Conan](https://conan.io) team, info@conan.io. See [SECURITY.md](SECURITY.md) to report a vulnerability.

## License

[MIT](LICENSE.md)

# Continuous integration

Two workflows validate the layer:

| Workflow | When | What |
|---|---|---|
| [yocto-validation.yml](workflows/yocto-validation.yml) | Every push and pull request, and weekly | On every supported release, parses all recipes, builds `python3-conan-native`, validates the generated SDK profiles for several machines and resolves the `populate_sdk` dependencies |
| [yocto-sdk.yml](workflows/yocto-sdk.yml) | Weekly and on demand | Builds and installs a real Wrynose SDK for `qemuarm64` and uses it to build and run [tests/sdk-app](../tests/sdk-app) |

Both use [scripts/yocto_ci.py](scripts/yocto_ci.py), which runs the same steps locally and in GitHub Actions. It only needs Python 3 and the [host packages required by Yocto](https://docs.yoctoproject.org/ref-manual/system-requirements.html#required-packages-for-the-build-host). [actions/prepare-yocto-host](actions/prepare-yocto-host/action.yml) installs them on the runners.

## Running the checks locally

```
python3 .github/scripts/yocto_ci.py <release> <workdir> setup-build parse-recipes build-conan-native check-sdk-profiles check-sdk-deps
python3 .github/scripts/yocto_ci.py <release> <workdir> setup-build build-sdk test-sdk-app
python3 .github/scripts/yocto_ci.py --help
```

`<workdir>` holds the layers, the build directory, the downloads and the sstate cache, so later runs reuse them.

The build uses the poky distro with the [Yocto Project sstate mirror](https://docs.yoctoproject.org/dev-manual/poky-manual-setup.html#building-your-image) and hash equivalence server, so most of the toolchain is downloaded instead of built. bitbake needs the `websockets` Python module (`python3-websockets` on Ubuntu) to reach the hash equivalence server.

## SDK test project

`test-sdk-app` builds the example in [tests/sdk-app](../tests/sdk-app) with the installed SDK, runs it with QEMU and checks that it is an AArch64 binary linked against the zlib of the SDK sysroot.

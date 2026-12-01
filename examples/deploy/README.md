# Example: installing a Conan package into an image

A bitbake recipe without sources that installs the Eclipse Mosquitto MQTT clients from the Conan package `mosquitto/2.0.18`, and an image that contains it:

| Dependency | Comes from | Runs on |
|---|---|---|
| `mosquitto` and `cjson` | Conan, built from source for the device | The device |
| `cmake` 3 (mosquitto needs CMake older than 4) | Conan tool requirement for the build machine | The build machine, at build time |
| `openssl` | The openssl recipe of Yocto, in `DEPENDS` | The device |

The [examples workflow](../../.github/workflows/examples.yml) runs the same two commands shown below.

## Run the example

[setup.py](../setup.py) creates a Wrynose build in the current directory with meta-conan and the [local.conf](local.conf) of this example. Then [build.py](build.py) runs the example from the build environment:

```
python3 meta-conan/examples/setup.py deploy
source bitbake-builds/poky-wrynose/build/init-build-env
python3 meta-conan/examples/deploy/build.py
```

To use your own build instead, add meta-conan to it and the contents of [local.conf](local.conf) to its `conf/local.conf`. That adds the recipe of this example to the build and its package to the images. It also selects `qemuarm64` when your build does not set a `MACHINE`.

## The recipe

[conan-mosquitto_2.0.18.bb](conan-mosquitto_2.0.18.bb) has the format of the recipes of earlier versions of `conan.bbclass`, plus the openssl of Yocto and a lockfile:

```
LICENSE = "EPL-2.0 & MIT"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/EPL-2.0;md5=2dd765ca47a05140be15ebafddbeadfe \
                    file://${COMMON_LICENSE_DIR}/MIT;md5=0835ade698e0bcf8506ecda2f7b4f302"

CONAN_PKG = "mosquitto/2.0.18"
CONAN_OPTIONS = "*:shared=True mosquitto/*:clients=True"
CONAN_PLATFORM_REQUIRES = "openssl/3.5.9"
DEPENDS = "openssl"

SRC_URI = "file://conan.lock"

inherit conan
```

- `CONAN_PKG` selects the Conan package. `conan.bbclass` builds it and its dependencies, and installs their executables and shared libraries under `/usr/local`, with an `/etc/ld.so.conf.d` file for the dynamic linker.
- `CONAN_OPTIONS` builds shared libraries, which is also the default with `CONAN_PKG`, and enables the clients, which the Conan recipe of mosquitto disables by default.
- `LICENSE` lists the licenses of mosquitto and cJSON. The build warns when a Conan package has a license that `LICENSE` does not list.
- `CONAN_PLATFORM_REQUIRES` tells Conan that openssl comes from Yocto, so the image has a single openssl. The version is the one of the openssl recipe of Wrynose.
- [conan.lock](conan-mosquitto/conan.lock) pins the revisions of the Conan recipes. Create it again with `conan lock create` to update them.

As in the [recipe](../recipe) example, `do_conan_fetch` is the only task that accesses the network. It also builds cmake for the build machine, because the cmake recipe of ConanCenter downloads the binaries of Kitware when it builds.

## What the script does

It builds the recipe, which also runs a mosquitto client with QEMU user mode emulation:

```
bitbake conan-mosquitto
mosquitto_pub version 2.0.18 running on libmosquitto 2.0.18.
```

It builds an image with the package:

```
bitbake core-image-minimal
```

Finally it checks that the client ran, that the package contains the executables, the mosquitto and cJSON libraries and the `ld.so.conf.d` file but not openssl, that there were no license warnings and that the image contains the package.

## Files

- [local.conf](local.conf): Yocto configuration that adds the recipe to the build and its package to the images.
- [build.py](build.py): builds the recipe and the image and checks the result.
- [conan-mosquitto_2.0.18.bb](conan-mosquitto_2.0.18.bb): the recipe. It also runs a mosquitto client with QEMU to check the example.
- [conan-mosquitto/conan.lock](conan-mosquitto/conan.lock): revisions of the Conan recipes.

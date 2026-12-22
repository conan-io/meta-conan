# Example: installing a Conan package into an image

A bitbake recipe without sources that installs the Eclipse Mosquitto MQTT clients from the Conan package `mosquitto/2.0.18`, and an image that contains it. The recipe uses the openssl of Yocto instead of the one of Conan. The [guide](../../docs/image.md) explains how the recipe works.

The [examples workflow](../../.github/workflows/examples.yml) runs the same commands shown below.

## Run the example

You need a Linux host. On Windows, use WSL2. [setup.py](../setup.py) creates a Wrynose build in the current directory with meta-conan and the [local.conf](local.conf) of this example. Then [build.py](build.py) runs the example from the build environment:

```
python3 meta-conan/examples/setup.py deploy
source bitbake-builds/poky-wrynose/build/init-build-env
python3 meta-conan/examples/deploy/build.py
```

To use your own build instead, add meta-conan to it and the contents of [local.conf](local.conf) to its `conf/local.conf`. That adds the recipe of this example to the build and its package to the images. It also selects `qemuarm64` when your build does not set a `MACHINE`.

## About the recipe

[conan-mosquitto_2.0.18.bb](conan-mosquitto_2.0.18.bb) has these settings that are specific to this example:

- `CONAN_OPTIONS` enables the clients, which the Conan recipe of mosquitto disables by default.
- `CONAN_PLATFORM_REQUIRES` uses the version of the openssl recipe of Wrynose.
- `LICENSE` lists the licenses of mosquitto and cJSON.
- The build also builds cmake 3 for the build machine, because mosquitto needs a CMake older than 4.

## What the script does

1. Builds the recipe, which also runs a mosquitto client with QEMU user mode emulation:

   ```
   bitbake conan-mosquitto
   mosquitto_pub version 2.0.18 running on libmosquitto 2.0.18.
   ```

2. Builds an image with the package:

   ```
   bitbake core-image-minimal
   ```

3. Checks that the client ran, that the package contains the executables, the mosquitto and cJSON libraries and the `ld.so.conf.d` file but not openssl, that there were no license warnings and that the image contains the package.

## Files

- [local.conf](local.conf): Yocto configuration that adds the recipe to the build and its package to the images.
- [build.py](build.py): builds the recipe and the image and checks the result.
- [conan-mosquitto_2.0.18.bb](conan-mosquitto_2.0.18.bb): the recipe. It also runs a mosquitto client with QEMU to check the example.
- [conan-mosquitto/conan.lock](conan-mosquitto/conan.lock): revisions of the Conan recipes.

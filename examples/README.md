# Examples

One runnable example for each way to use the layer. Each directory has its own README that explains it.

| Way | Example | What it does |
|---|---|---|
| [Cross-compile with the SDK](../docs/sdk.md) | [sdk](sdk) | Builds the SDK, cross-compiles a C++ app with it and runs the app with QEMU |
| [Build your app in a Yocto recipe](../docs/recipe.md) | [recipe](recipe) | Builds the same app in a recipe, with `fmt` and `flatbuffers` from Conan and `zlib` from Yocto |
| [Install Conan packages into an image](../docs/image.md) | [deploy](deploy) | Installs the Mosquitto MQTT clients from `mosquitto/2.0.18` into `core-image-minimal` |

## Run an example

The examples need a Linux host. On Windows, use WSL2. [setup.py](setup.py) creates a Wrynose build in the current directory with meta-conan and the `local.conf` of the example. Then `build.py` runs the example from the build environment:

```
python3 meta-conan/examples/setup.py <example>
source bitbake-builds/poky-wrynose/build/init-build-env
python3 meta-conan/examples/<example>/build.py
```

To use your own build instead, add meta-conan to it and the contents of the example's `local.conf` to your `conf/local.conf`.

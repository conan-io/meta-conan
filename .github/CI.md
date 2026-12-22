# Continuous integration

| Workflow | When | What |
|---|---|---|
| [yocto-validation.yml](workflows/yocto-validation.yml) | Weekly, on demand, and on pushes to main and pull requests against main that change the classes, recipes, configuration, tests or the CI of the layer. Documentation changes do not run it | On every supported release, runs `yocto-check-layer` and the meta-conan tests with `oe-selftest` |
| [examples.yml](workflows/examples.yml) | Weekly and on demand | Runs every example of [examples](../examples) on Wrynose |

The workflows run the same commands as a developer would. Each release is set up the way its quick build guide describes ([Scarthgap](https://docs.yoctoproject.org/scarthgap/brief-yoctoprojectqs/index.html), [Wrynose](https://docs.yoctoproject.org/wrynose/brief-yoctoprojectqs/index.html)), with the Yocto Project sstate mirror enabled. [actions/prepare-yocto-host](actions/prepare-yocto-host/action.yml) installs the host packages.

## Tests

The tests live in [lib/oeqa/selftest/cases/conan.py](../lib/oeqa/selftest/cases/conan.py). They check that the recipes parse without warnings, that the native Conan client runs, that the SDK profiles are correct for several machines, that the SDK environment script exports them and that the SDK dependencies resolve. For `conan.bbclass`, they check the recipe profiles for two machines, that a recipe and the SDK add the same `CONAN_TARGET_ID` to the package IDs, and the glibc version and the empty value that the [variables reference](../docs/variables.md#package-ids-of-the-target) describes. They build the recipe of [examples/recipe](../examples/recipe), and build a recipe in the format of earlier versions of the class that installs zlib with `CONAN_PKG`. To run them, add meta-conan, meta-oe and meta-python to a build and run:

```
oe-selftest -r conan
```

## Examples

Each directory in [examples](../examples) is a self-contained use case:

- `README.md` explains the steps to users.
- `local.conf` holds the lines a user adds to their build, including the machine.
- `build.py` runs the steps of the README and checks the result. It runs from a sourced build environment, so a developer runs the same thing as CI.

`examples.yml` runs one job per directory. Each job creates the build with [examples/setup.py](../examples/setup.py) and runs the `build.py` of the example, the same commands a developer runs locally. To add an example, add a directory with these files.

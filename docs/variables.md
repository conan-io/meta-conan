# Variables reference

Variables for the [SDK](sdk.md), [recipes](recipe.md) and [images](image.md). The host profile uses the same settings in all three.

## Settings of the host profile

These variables are defined in `conan-profile.bbclass`. Set them in `local.conf` or in the image configuration to change the settings of the host profile, for the SDK and for recipes.

| Variable | Default |
|---|---|
| `CONAN_ARCH` | Derived from the machine tuning |
| `CONAN_COMPILER_VERSION` | GCC major version of the image |
| `CONAN_COMPILER_LIBCXX` | `libstdc++11` |
| `CONAN_COMPILER_CPPSTD` | `gnu17` |
| `CONAN_BUILD_TYPE` | `Release` |

`os` is always `Linux` and `compiler` is always `gcc`.

If `CONAN_ARCH` or `CONAN_COMPILER_VERSION` cannot be derived, the build stops and asks you to set it.

Recipes still use the names `CONAN_SETTINGS_BUILD_TYPE`, `CONAN_SETTINGS_COMPILER_CPPSTD` and `CONAN_SETTINGS_COMPILER_LIBCXX` of earlier versions of the class as defaults.

## SDK package

Defined in `conan-sdk.bbclass`. See [SDK as a Conan package](sdk-package.md).

| Variable | Default |
|---|---|
| `CONAN_SDK_PACKAGE` | `0`. Set `1` to package the SDK installer as a Conan package |
| `CONAN_SDK_PACKAGE_NAME` | `yocto-sdk-<machine>-<image>` |
| `CONAN_SDK_PACKAGE_VERSION` | `${SDK_VERSION}` |
| `CONAN_SDK_PACKAGE_RECIPE` | `files/conan-sdk-package/conanfile.py` of meta-conan |

## Recipes and images

Defined in `conan.bbclass`. `do_conan_install` warns when a Conan dependency has a license that `LICENSE` does not list.

| Variable | Default |
|---|---|
| `CONAN_PKG` | Empty. Conan references to install without sources |
| `CONAN_PKG_PREFIX` | `/usr/local`. Installation prefix of `CONAN_PKG` |
| `CONAN_CONANFILE_DIR` | `${S}` |
| `CONAN_RUNTIME_LIBDIR` | `${libdir}/${BPN}`. Installation folder of the shared libraries of the Conan dependencies of a recipe with a conanfile. The libraries in it are private to the recipe, so use a folder only for them |
| `CONAN_LOCKFILE` | `${S}/conan.lock`, or the `conan.lock` of `SRC_URI` with `CONAN_PKG`. Recommended, so that every build gets the same dependencies. With `CONAN_PKG`, add it to `SRC_URI` as `file://conan.lock` |
| `CONAN_CONFIG_URL` | Empty. Configuration installed with `conan config install` before fetching |
| `CONAN_BUILD_POLICY` | `missing`. Value of `conan install --build`. A prebuilt binary matches when the settings and options match, even if it was not built with Yocto. Set `*` to build every package with the toolchain of Yocto |
| `CONAN_OPTIONS` | `*:shared=True` with `CONAN_PKG`, otherwise empty. `CONAN_PROFILE_HOST_OPTIONS` sets it too |
| `CONAN_EXTRA_CONFIG` | Empty. Extra lines for the `[conf]` section of the host profile |
| `CONAN_PLATFORM_REQUIRES` | Empty. Conan references that bitbake recipes provide instead of Conan, e.g. `zlib/1.3.1`. Add those bitbake recipes to `DEPENDS` |
| `CONAN_PLATFORM_TOOL_REQUIRES` | Empty. The same for build tools, e.g. `cmake/3.31.6` |
| `CONAN_JOBS` | The jobs of `PARALLEL_MAKE` |

## Remotes and authentication

| Variable | Meaning |
|---|---|
| `CONAN_REMOTES` | Remotes as `name=url` pairs, separated by spaces. The default is the remotes of `CONAN_REMOTE_NAME` and `CONAN_REMOTE_URL`, followed by `conancenter=https://center2.conan.io`. If you set it yourself, add `conancenter` to keep ConanCenter |
| `CONAN_REMOTE_NAME`, `CONAN_REMOTE_URL` | Names and URLs of remotes, as in earlier versions of the class. They must have the same number of entries, or the recipe is skipped. These remotes come first in `CONAN_REMOTES` |
| `CONAN_LOGIN_USERNAME`, `CONAN_PASSWORD` | Passed to Conan by `do_conan_fetch` when a remote needs authentication. They do not change the task signatures. Do not commit the password |

## Where things are

| Location | Contents |
|---|---|
| `${DL_DIR}/conan` | The archive of each recipe's dependencies, written by `do_conan_fetch` |
| `${WORKDIR}/conan-home` | The Conan cache of the recipe, restored from the archive |
| `${WORKDIR}/conan-profiles` | The generated host and build profiles |
| `${WORKDIR}/conan` | Output of `conan install`: generators, deployed packages and the dependency graph |

To read the generated profiles, use `bitbake-getvar`: `CONAN_SDK_HOST_PROFILE` and `CONAN_SDK_BUILD_PROFILE` for the SDK, and `CONAN_HOST_PROFILE` and `CONAN_BUILD_PROFILE` for recipes.

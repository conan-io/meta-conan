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
| `CONAN_TARGET_ID` | `${TUNE_PKGARCH}${TARGET_VENDOR}-${TARGET_OS}`. Not a setting, but part of the package IDs. See [Package IDs of the target](#package-ids-of-the-target) |

`os` is always `Linux` and `compiler` is always `gcc`.

If `CONAN_ARCH` or `CONAN_COMPILER_VERSION` cannot be derived, the build stops and asks you to set it.

Recipes still use the names `CONAN_SETTINGS_BUILD_TYPE`, `CONAN_SETTINGS_COMPILER_CPPSTD` and `CONAN_SETTINGS_COMPILER_LIBCXX` of earlier versions of the class as defaults.

## Package IDs of the target

Conan reuses a binary whenever its package ID matches, and the package ID comes from the settings and options. The settings do not describe everything that makes a binary for your device different from a binary for another Linux system with the same architecture and compiler: the tuning of the image, its C library and its distribution. Without anything else, a package built for an x86_64 board would have the same package ID as the same package built on your PC, or for another board with a different tuning. Conan would take one for the other, and the result would fail with errors such as `Illegal instruction` or `version 'GLIBC_2.39' not found`.

The host profile adds `user.meta_conan:target_id` to the package IDs. Its value is `CONAN_TARGET_ID`, which defaults to the name Yocto gives to the binaries that several machines can share: the tuning, the vendor of the distribution and the operating system with its C library. The environment script of the SDK has the same name after `environment-setup-`:

| Machine | `CONAN_TARGET_ID` |
|---|---|
| `qemuarm64` | `cortexa57-poky-linux` |
| `qemux86-64` | `core2-64-poky-linux` |
| `qemux86-64` with musl | `core2-64-poky-linux-musl` |

The SDK and the bitbake recipes use the same value, so a bitbake recipe for the same machine can reuse the binaries built with the SDK. See [SDK to image](sdk-to-image.md). As a result:

- Packages for the device only take prebuilt binaries from the remotes when they were built with the same `CONAN_TARGET_ID`. The other packages build from source with the toolchain of Yocto.
- Packages for the build machine, such as code generators, keep the usual package IDs. They can use the prebuilt binaries of the remotes and the binaries already in the Conan cache.

To use another value, set `CONAN_TARGET_ID` in `local.conf` or in the image configuration. An SDK user can also change it for one command without rebuilding the SDK, with `-c:h user.meta_conan:target_id=<value>` on the `conan install` command line. An empty `CONAN_TARGET_ID` leaves the package IDs as Conan computes them, so prebuilt binaries match whenever the settings and options match, even if they were not built with Yocto.

### Adding the glibc version

The default value does not include the version of glibc. Two images with the same tuning, distribution and GCC major version but different glibc versions share package IDs, for example images of two Yocto releases that use the same GCC major version. A binary built against the newer glibc can fail on the image with the older one. If you keep binaries of several Yocto releases in the same Conan cache or remote, add the glibc version of the image in `local.conf` or in the image configuration:

```
CONAN_TARGET_ID:append = "-glibc${@d.getVar('GLIBCVERSION').replace('%', '')}"
```

`GLIBCVERSION` is the glibc version that the default toolchain of openembedded-core selects, such as `2.39%` on Scarthgap. With it, the value becomes `cortexa57-poky-linux-glibc2.39`. Images with musl or with an external toolchain may not set `GLIBCVERSION`. In that case, set `CONAN_TARGET_ID` to a value of your own.

## Recipes and images

Defined in `conan.bbclass`. `do_conan_install` warns when a Conan dependency has a license that `LICENSE` does not list.

| Variable | Default |
|---|---|
| `CONAN_PKG` | Empty. Conan references to install without sources |
| `CONAN_PKG_PREFIX` | `/usr/local`. Installation prefix of `CONAN_PKG` |
| `CONAN_CONANFILE_DIR` | `${S}` |
| `CONAN_LOCKFILE` | `${S}/conan.lock`, or the `conan.lock` of `SRC_URI` with `CONAN_PKG`. Recommended, so that every build gets the same dependencies. With `CONAN_PKG`, add it to `SRC_URI` as `file://conan.lock` |
| `CONAN_CONFIG_URL` | Empty. Configuration installed with `conan config install` before fetching |
| `CONAN_BUILD_POLICY` | `missing`. Value of `conan install --build`. A prebuilt binary matches when the settings, the options and `CONAN_TARGET_ID` match. Set `*` to build every package with the toolchain of Yocto |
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

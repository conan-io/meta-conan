# Migrating from the previous `conan.bbclass`

The earlier version of `conan.bbclass` remains in the [conan2/scarthgap](https://github.com/conan-io/meta-conan/tree/conan2/scarthgap) branch. It only supported bitbake recipes that set `CONAN_PKG`. Those bitbake recipes use mostly the same variables with the new class, but check the changes below before you move them.

## Changes that can need an edit in your bitbake recipe

- **`LICENSE` and `PV`.** The class no longer sets `LICENSE = "MIT"` and `PV = "0.3.0"`. Set `LICENSE` in the bitbake recipe, as for any other bitbake recipe. `PV` comes from the file name of the bitbake recipe.
- **`DEBUG_BUILD`.** It no longer selects a `Debug` build. Set `CONAN_BUILD_TYPE = "Debug"` instead.
- **Removed variables.** `CONAN_LOGLEVEL`, `CONAN_EXTRA_CFLAGS`, `CONAN_EXTRA_CXXFLAGS`, `CONAN_CONF_SOURCES_DOWNLOAD_CACHE`, `CONAN_PROFILE_BUILD_PATH`, `CONAN_PROFILE_HOST_PATH` and `CLEAN_CONAN_CACHE` no longer have an effect. The compilers and flags come from the task environment of the recipe. Use `CONAN_EXTRA_CONFIG` for other `[conf]` lines of the host profile.
- **What is installed.** The class installs the executables from the `bin` folder and the shared libraries from the `lib` folder of each package. The earlier version moved every `.so*` file it found in the deployed packages, so libraries in subfolders of `lib` are no longer installed, and neither are the unversioned `.so` links that are only for linking.
- **Architecture of 32-bit ARM.** The earlier version always used `armv7hf` for `arm`. The new class chooses `armv7hf`, `armv7`, `armv6`, `armv5hf`, `armv5el` or `armv4` from the tune of the machine, so the Conan `arch` can differ and a prebuilt binary may no longer match. Set `CONAN_ARCH` to keep the earlier value.
- **Authentication.** The earlier version logged in to every remote of `CONAN_REMOTE_NAME` and stopped when `CONAN_LOGIN_USERNAME` or `CONAN_PASSWORD` was not set. The new class passes the credentials to Conan through the environment when `CONAN_LOGIN_USERNAME` is set, and does not check them.

## Changes in behavior

- The network access moves from `do_configure` and `do_compile` to `do_conan_fetch`, so builds without network work once the downloads are in `DL_DIR`.
- The earlier version ran `conan install --update` on every build. The new class fetches once and reuses the archive in `DL_DIR` while the conanfile, the lockfile and the profile inputs stay the same. To refresh the packages, change one of them or delete the archive.
- `do_conan_fetch` warns when the bitbake recipe has no lockfile. See [Pin the dependencies](image.md#pin-the-dependencies).
- The package IDs of the dependencies include `CONAN_TARGET_ID`, so prebuilt binaries that were not built for the same Yocto target, such as those of ConanCenter, no longer match and build from source. Set `CONAN_TARGET_ID = ""` to match them by settings and options as before. The tools for the build machine keep the usual package IDs. See [Package IDs of the target](variables.md#package-ids-of-the-target).
- Each bitbake recipe has its own Conan cache in `WORKDIR`, instead of a cache shared by all of them in `TMPDIR`.
- The `ld.so.conf.d` file is named after the bitbake recipe instead of `conan.conf`, so several of them can be installed into the same image.

## Variable names

The class still accepts the names of earlier versions:

- `CONAN_REMOTE_NAME` and `CONAN_REMOTE_URL`, which come first in `CONAN_REMOTES`.
- `CONAN_SETTINGS_BUILD_TYPE`, `CONAN_SETTINGS_COMPILER_CPPSTD` and `CONAN_SETTINGS_COMPILER_LIBCXX`, used as defaults for `CONAN_BUILD_TYPE`, `CONAN_COMPILER_CPPSTD` and `CONAN_COMPILER_LIBCXX`.
- `CONAN_PROFILE_HOST_OPTIONS`, used as the default for `CONAN_OPTIONS`.

See the [Variables reference](variables.md).

# Migrating from the previous `conan.bbclass`

The earlier version of `conan.bbclass` remains in the [conan2/scarthgap](https://github.com/conan-io/meta-conan/tree/conan2/scarthgap) branch.

Recipes written for earlier versions of `conan.bbclass` keep working. Compared with them:

- The network access moves from `do_configure` and `do_compile` to `do_conan_fetch`, so builds without network work once the downloads are in `DL_DIR`.
- The tools for the build machine build from source, even with prebuilt binaries in your remotes. Their package IDs include `user.meta_conan:context`, which keeps them apart from the packages of a device with the same architecture and compiler as the build machine.
- Each recipe has its own Conan cache in `WORKDIR`, instead of a cache shared by all recipes in `TMPDIR`.
- The `ld.so.conf.d` file is named after the recipe, so several recipes can be installed into the same image.
- The class no longer sets `PV` and `LICENSE`. They come from the recipe, as for any other recipe.

## Variable names

The class still accepts the names of earlier versions:

- `CONAN_REMOTE_NAME` and `CONAN_REMOTE_URL`, which come first in `CONAN_REMOTES`.
- `CONAN_SETTINGS_BUILD_TYPE`, `CONAN_SETTINGS_COMPILER_CPPSTD` and `CONAN_SETTINGS_COMPILER_LIBCXX`, used as defaults for `CONAN_BUILD_TYPE`, `CONAN_COMPILER_CPPSTD` and `CONAN_COMPILER_LIBCXX`.
- `CONAN_PROFILE_HOST_OPTIONS`, used as the default for `CONAN_OPTIONS`.

See the [Variables reference](variables.md).

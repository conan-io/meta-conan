# SDK as a Conan package

## Problem and solution

**Problem:** every app developer needs the SDK. You have to hand them the installer, and they have to install it, source it and keep it up to date.

**Solution:** put the SDK installer in a Conan package and upload it to a Conan remote. Developers add it to their host profile, and Conan downloads and installs it in its cache.

## Who and where

| Step | Who | Where |
|---|---|---|
| Build the SDK | Image builder | Inside bitbake |
| Create and upload the SDK package | Image builder | A Linux machine with Conan, outside bitbake |
| Build the app | App developer | Their own machine, outside bitbake |

## What you need

- An SDK installer built from a Yocto build with meta-conan. See [steps 1 and 2 of the SDK guide](sdk.md#steps).
- A Conan remote that both sides can reach.
- A Linux machine with the architecture of the SDK (`SDKMACHINE`, for example `x86_64`), both to create the package and to use it. It needs Conan, `python3`, `xz`, `file` and `xargs`.

## Why the installer and not the installed SDK

The installer writes the installation directory into the scripts, symlinks and binaries of the SDK. A copy of an installed SDK, for example of `/opt/poky`, does not work from another directory. The package holds the installer, and each machine runs it in its own Conan cache.

## Create the package

1. Create a folder with the installer and the `conanfile.py` below:

   ```
   yocto-sdk/
   ├── conanfile.py
   └── <sdk-installer>.sh
   ```

   The installer is in `tmp/deploy/sdk/` of your Yocto build. Keep only one installer in the folder.

2. Write `conanfile.py`. Set `name` after your machine and `version` after your distribution:

   ```python
   import glob
   import os
   from io import StringIO

   from conan import ConanFile
   from conan.tools.files import copy


   class YoctoSdkConan(ConanFile):
       name = "yocto-sdk-qemuarm64"
       version = "6.0.5"
       package_type = "application"
       # The machine that runs the SDK
       settings = "os", "arch"
       exports_sources = "*-toolchain-*.sh"

       def package(self):
           copy(self, "*-toolchain-*.sh", self.source_folder, self.package_folder)

       def finalize(self):
           # Runs on each machine, so the SDK is installed with the paths of its cache
           installer = glob.glob(os.path.join(self.immutable_package_folder, "*.sh"))[0]
           self.run(f'sh "{installer}" -y -d "{self.package_folder}"')

       def package_info(self):
           self.cpp_info.includedirs = []
           self.cpp_info.libdirs = []
           self.cpp_info.bindirs = []

           env = self._sdk_environment()
           # PATH: add the directories of the SDK, keep the ones of the developer
           paths = [p for p in env.pop("PATH").split(":") if p.startswith(self.package_folder)]
           for path in reversed(paths):
               self.buildenv_info.prepend_path("PATH", path)
           for name, value in env.items():
               self.buildenv_info.define(name, value)

           self.conf_info.define("tools.build:sysroot", env["OECORE_TARGET_SYSROOT"])
           self.conf_info.define("tools.cmake.cmaketoolchain:user_toolchain",
                                 [env["OECORE_NATIVE_SYSROOT"] + "/usr/share/cmake/OEToolchainConfig.cmake"])

       def _sdk_environment(self):
           """Variables exported by the environment-setup script of the SDK."""
           script = glob.glob(os.path.join(self.package_folder, "environment-setup-*"))[0]
           output = StringIO()
           # Source the script in an empty shell and print the resulting variables
           self.run(f"env -i PATH=/usr/bin:/bin sh -c '. {script} && env'",
                    stdout=output, env=None, quiet=True)
           env = dict(line.split("=", 1) for line in output.getvalue().splitlines() if "=" in line)
           for name in ("PWD", "SHLVL", "_"):
               env.pop(name, None)
           return env
   ```

3. Create the package and upload it:

   ```
   conan create . --build-require
   conan upload -r <remote> "yocto-sdk-qemuarm64/6.0.5"
   ```

   `conan create` also installs the SDK in your cache, so an installer that fails is found before the upload.

## Share the host profile

The [host profile of the SDK](sdk.md#the-two-profiles) cannot be used here: it reads variables of the environment script when Conan loads it, before the package provides them. Write a profile that requires the package instead, for example `profiles/yocto-qemuarm64`:

```ini
[settings]
os=Linux
arch=armv8
compiler=gcc
compiler.version=15
compiler.libcxx=libstdc++11
compiler.cppstd=gnu17
build_type=Release

[tool_requires]
yocto-sdk-qemuarm64/6.0.5

[conf]
tools.build.cross_building:cross_build=True
tools.build.cross_building:can_run=False
# Separates the binaries built with different SDKs
user.yocto:sdk=qemuarm64-6.0.5
tools.info.package_id:confs=["user.yocto:sdk"]
```

Copy the `[settings]` section from the profile in `$CONAN_YOCTO_HOST_PROFILE` of an installed SDK.

Conan does not include the content of the SDK in the package ID of the binaries built with it. Change the value of `user.yocto:sdk` when you publish an SDK with different content.

Put the `profiles` folder in a git repository, so developers can install it with [`conan config install`](https://docs.conan.io/2/reference/commands/config.html).

## Use the package

The app developer does not need Yocto, meta-conan or the installer:

```
conan remote add <remote> <url>
conan config install <git-url-of-the-profiles>
conan profile detect --exist-ok
```

Check the setup by building a library for the device:

```
conan install --requires=zlib/1.4 -pr:h yocto-qemuarm64 -pr:b default --build=missing
```

The first time, Conan downloads the SDK package and installs the SDK in the cache.

To build an app with a conanfile that uses the `CMakeDeps` and `CMakeToolchain` generators and `cmake_layout`:

```
conan install . -pr:h yocto-qemuarm64 -pr:b default --build=missing
source build/Release/generators/conanbuild.sh
cmake --preset conan-release
cmake --build --preset conan-release
```

`conanbuild.sh` replaces the environment script of the SDK.

## Limits

- The SDK only runs on Linux, on the architecture it was built for.
- The path of the Conan cache cannot contain spaces.
- The [`finalize()`](https://docs.conan.io/2/reference/conanfile/methods/finalize.html) method is experimental in Conan. Use Conan 2.36.0 or newer, which runs it again after a failed installation.
- Tested with an SDK of `core-image-minimal` for `raspberrypi0-2w-64` (Yocto 6.0.5, GCC 15), building `zlib/1.4`.

## See also

- [Cross-compile with the SDK](sdk.md), to install the SDK by hand
- [SDK to image](sdk-to-image.md), to install the packages you build into the image

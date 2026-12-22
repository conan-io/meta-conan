# SDK to image: build with the SDK, upload, install

## Problem and solution

**Problem:** you built a Conan package with the SDK and you want the Yocto build to install it into the image without building it again.

**Solution:** upload the package to a Conan remote, then install it into the image with `CONAN_PKG`.

## Who and where

| Step | Who | Where |
|---|---|---|
| 1. Build the package | App developer | Their machine, with the SDK |
| 2. Upload it | App developer | Their machine, to a Conan remote |
| 3. Install it into the image | Image builder | Inside bitbake |

## What you need

- An SDK built from the same image configuration as the image that will install the package. See [Keep the settings and options equal](#keep-the-settings-and-options-equal).
- A Conan remote that both sides can reach.
- The package, with a `conanfile.py` that Conan can build and package.

## Steps

1. **Build the package with the SDK:**

   ```
   source <sdk-dir>/environment-setup-<target>
   conan create . -pr:h "$CONAN_YOCTO_HOST_PROFILE" -pr:b "$CONAN_YOCTO_BUILD_PROFILE" -o "*:shared=True" --build=missing
   ```

2. **Upload it to the remote:**

   ```
   conan upload -r <remote> "<name>/<version>"
   ```

3. **Write the recipe** in your own layer, in a file named `<recipe-name>_<version>.bb`:

   ```
   LICENSE = "<license of the package and its dependencies>"
   LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/<license>;md5=<md5 of the license file>"

   CONAN_PKG = "<name>/<version>"

   inherit conan
   ```

4. **Configure the image build** in `local.conf`:

   ```
   IMAGE_INSTALL:append = " <recipe-name>"
   CONAN_REMOTES = "<remote>=<url> conancenter=https://center2.conan.io"
   # if the remote needs authentication
   CONAN_LOGIN_USERNAME = "<user>"
   CONAN_PASSWORD = "<password, do not commit>"
   ```

   Do not commit the password. `CONAN_LOGIN_USERNAME` and `CONAN_PASSWORD` do not change the task signatures.

5. **Build the image:**

   ```
   bitbake <image>
   ```

## Keep the settings and options equal

Conan reuses a binary when its settings, its options and `CONAN_TARGET_ID` match those of the build. If they differ, the default `CONAN_BUILD_POLICY = "missing"` does not fail: it builds the package from source in Yocto.

How the settings and options of both sides are chosen:

- **Settings.** The SDK host profile and the recipe host profile take their settings from the same variables (`CONAN_ARCH`, `CONAN_COMPILER_VERSION`, `CONAN_COMPILER_LIBCXX`, `CONAN_COMPILER_CPPSTD`, `CONAN_BUILD_TYPE`). If the SDK and the image are built from the same configuration, they are equal. If you set one of these variables for one build only, they differ.
- **Target ID.** Both host profiles add `CONAN_TARGET_ID` to the package IDs. Its default comes from the tuning, the distribution and the C library, so it is equal when the SDK and the image are built for the same machine. If you set `CONAN_TARGET_ID`, for example to add the glibc version, set it for both builds. See [Package IDs of the target](variables.md#package-ids-of-the-target).
- **Options.** With `CONAN_PKG`, `CONAN_OPTIONS` defaults to `*:shared=True`, which is the option used in step 1. If you pass other options in step 1, set `CONAN_OPTIONS` to the same options.

## Check that the binary was reused

`do_conan_fetch` downloads the binaries that match the profile from the remote, and `do_conan_install` builds only the packages that are not in its cache. If the log of `do_conan_install` shows your package being built, no binary matched. Compare the settings and options of both sides.

## Dependencies of the package

The dependencies of the package are resolved by Conan on both sides. Pin them with a lockfile (`file://conan.lock` in `SRC_URI`) if you want the image build to use the same versions every time.

## See also

- [Cross-compile with the SDK](sdk.md)
- [Install Conan packages into an image](image.md)
- [Variables reference](variables.md)

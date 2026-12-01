#!/usr/bin/env python3
"""Build a Yocto SDK with Conan, use it to build the example application, run the application
with the QEMU user mode emulator of the SDK and check the result.

Run it from a build environment (source oe-init-build-env) that has meta-conan and the lines
of local.conf. CI runs exactly this script.
"""

import os
import subprocess
import sys
from pathlib import Path

EXAMPLE = Path(__file__).resolve().parent


def run(command, env_setup=None):
    """Run a shell command, after sourcing the SDK environment when given, and return its output."""
    print("+", command, flush=True)
    if env_setup:
        command = f". {env_setup} && {command}"
    proc = subprocess.run(command, shell=True, executable="/bin/bash", text=True, stdout=subprocess.PIPE)
    print(proc.stdout, end="", flush=True)
    if proc.returncode:
        sys.exit(proc.returncode)
    return proc.stdout


def main():
    if "BUILDDIR" not in os.environ:
        sys.exit("Source the oe-init-build-env script of your Yocto build first")
    builddir = Path(os.environ["BUILDDIR"])
    sdk = builddir / "sdk"

    run("bitbake core-image-minimal -c populate_sdk")
    installer = max(builddir.glob("tmp/deploy/sdk/*-toolchain-*.sh"), key=lambda p: p.stat().st_mtime)
    run(f"rm -rf {sdk} && sh {installer} -y -d {sdk}")
    env_setup = next(sdk.glob("environment-setup-*"))

    os.chdir(EXAMPLE)
    # flatbuffers is always built from source so that flatc also exercises the build profile
    run('conan install . -pr:h "$CONAN_YOCTO_HOST_PROFILE" -pr:b "$CONAN_YOCTO_BUILD_PROFILE" '
        '--build=missing --build="flatbuffers/*"', env_setup)
    run("cmake --preset conan-release", env_setup)
    run("cmake --build --preset conan-release", env_setup)
    output = run('qemu-$OECORE_TARGET_ARCH -L "$OECORE_TARGET_SYSROOT" build/Release/sdk_app', env_setup)

    sysroot = run('echo "$OECORE_TARGET_SYSROOT"', env_setup).strip()
    cache = (EXAMPLE / "build" / "Release" / "CMakeCache.txt").read_text()
    zlib = next(l.split("=", 1)[1] for l in cache.splitlines() if l.startswith("ZLIB_LIBRARY_RELEASE:"))
    if "sdk-app OK" not in output:
        sys.exit("The application did not run")
    if not zlib.startswith(sysroot):
        sys.exit(f"zlib does not come from the SDK sysroot: {zlib}")
    print(f"OK: the application ran and links against {zlib}")


if __name__ == "__main__":
    main()

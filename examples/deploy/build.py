#!/usr/bin/env python3
"""Build the recipe that installs mosquitto from Conan, build an image with it and check the result.
The recipe runs a mosquitto client with QEMU user mode emulation as part of its build.

Run it from a build environment (source oe-init-build-env) that has meta-conan and the lines
of local.conf. CI runs exactly this script.
"""

import os
import subprocess
import sys
from pathlib import Path


def run(command):
    """Run a shell command and return its output."""
    print("+", command, flush=True)
    proc = subprocess.run(command, shell=True, executable="/bin/bash", text=True, stdout=subprocess.PIPE)
    print(proc.stdout, end="", flush=True)
    if proc.returncode:
        sys.exit(proc.returncode)
    return proc.stdout


def main():
    if "BUILDDIR" not in os.environ:
        sys.exit("Source the oe-init-build-env script of your Yocto build first")

    output = run("bitbake conan-mosquitto")
    files = run("oe-pkgdata-util list-pkg-files conan-mosquitto")
    run("bitbake core-image-minimal")
    deploy = run("bitbake-getvar -r core-image-minimal --value DEPLOY_DIR_IMAGE").strip()
    manifest = next(Path(deploy).glob("core-image-minimal-*.manifest")).read_text()

    if "mosquitto_pub version 2.0.18" not in output:
        sys.exit("mosquitto_pub did not run")
    for path in ("/usr/local/bin/mosquitto_pub", "/usr/local/lib/libmosquitto.so.1", "/usr/local/lib/libcjson.so.1", "/etc/ld.so.conf.d/conan-mosquitto.conf"):
        if path not in files:
            sys.exit(f"The conan-mosquitto package does not contain {path}")
    if "libssl" in files:
        sys.exit("The conan-mosquitto package contains openssl, which should come from Yocto")
    if "LICENSE does not list" in output:
        sys.exit("LICENSE of the recipe does not match the licenses of its Conan packages")
    if "conan-mosquitto " not in manifest:
        sys.exit("core-image-minimal does not contain conan-mosquitto")
    print("OK: mosquitto from Conan ran, uses the openssl of Yocto and is in the image")


if __name__ == "__main__":
    main()

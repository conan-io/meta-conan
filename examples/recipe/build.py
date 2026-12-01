#!/usr/bin/env python3
"""Build the example recipe, which gets its dependencies from Conan, and check the result.
The recipe runs the application with QEMU user mode emulation as part of its build.

Run it from a build environment (source oe-init-build-env) that has meta-conan and the lines
of local.conf. CI runs exactly this script.
"""

import os
import subprocess
import sys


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

    output = run("bitbake conan-example")
    files = run("oe-pkgdata-util list-pkg-files conan-example")

    if "conan-example OK" not in output:
        sys.exit("The application did not run")
    if "/usr/bin/conan-example" not in files:
        sys.exit("The conan-example package does not contain the application")
    if "LICENSE does not list" in output:
        sys.exit("LICENSE of the recipe does not match the licenses of its Conan dependencies")
    print("OK: the recipe built the application with its Conan dependencies and the application ran")


if __name__ == "__main__":
    main()

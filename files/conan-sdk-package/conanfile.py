# Conan recipe that distributes a Yocto SDK: the package holds the SDK installer.
#
# conan-sdk.bbclass exports it with the installer when CONAN_SDK_PACKAGE = "1".
# The name and version are given to conan export-pkg.
#
# GitHub Repository: https://github.com/conan-io/meta-conan

import glob
import os
from io import StringIO

from conan import ConanFile
from conan.errors import ConanException
from conan.tools.files import copy

required_conan_version = ">=2.7.0"


class YoctoSdkConan(ConanFile):
    package_type = "application"
    settings = "os", "arch"

    def package(self):
        copy(self, "*-toolchain-*.sh", self.source_folder, self.package_folder)

    def finalize(self):
        # The installer writes the installation directory into the files of the SDK,
        # so it runs on each machine, in the cache of that machine
        installer = glob.glob(os.path.join(self.immutable_package_folder, "*.sh"))[0]
        self.run(f'sh "{installer}" -y -d "{self.package_folder}"', env=None)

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
        toolchain = env["OECORE_NATIVE_SYSROOT"] + "/usr/share/cmake/OEToolchainConfig.cmake"
        if os.path.exists(toolchain):
            self.conf_info.define("tools.cmake.cmaketoolchain:user_toolchain", [toolchain])

    def _sdk_environment(self):
        """Variables exported by the environment-setup script of the SDK."""
        scripts = []
        for path in glob.glob(os.path.join(self.package_folder, "environment-setup-*")):
            with open(path) as f:
                if "OECORE_NATIVE_SYSROOT=" in f.read():
                    scripts.append(path)
        if len(scripts) != 1:
            raise ConanException(f"Expected one environment-setup script in the SDK, found {len(scripts)}")

        output = StringIO()
        # Source the script in an empty shell and print the resulting variables
        self.run(f"env -i PATH=/usr/bin:/bin sh -c '. {scripts[0]} && env'",
                 stdout=output, env=None, quiet=True)
        env = dict(line.split("=", 1) for line in output.getvalue().splitlines() if "=" in line)
        for name in ("PWD", "SHLVL", "_"):
            env.pop(name, None)
        return env

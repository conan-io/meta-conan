import json
import os
import subprocess
import tempfile

from oeqa.selftest.case import OESelftestTestCase
from oeqa.utils.commands import bitbake, get_bb_var, runCmd

# Machines used to validate the generated SDK profiles, with the expected Conan arch
MACHINES = {
    "qemux86-64": "x86_64",
    "qemuarm64": "armv8",
    "qemuarm": "armv7hf",
    "qemuarmv5": "armv5el",
    "qemux86": "x86",
    "qemuriscv64": "riscv64",
}


def getvar(var, recipe="core-image-minimal"):
    return runCmd(f"bitbake-getvar -r {recipe} --value {var}", stderr=subprocess.PIPE).output


class ConanTests(OESelftestTestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        bitbake("python3-conan-native")
        bitbake("python3-conan-native -c addto_recipe_sysroot")
        sysroot = get_bb_var("STAGING_DIR_NATIVE", "python3-conan-native")
        cls.conan_env = dict(os.environ, PATH=f"{sysroot}/usr/bin/python3-native:{sysroot}/usr/bin:{os.environ['PATH']}")

    def conan(self, args, **env):
        return runCmd(f"conan {args}", env=dict(self.conan_env, **env), stderr=subprocess.PIPE).output

    def test_parse_without_warnings(self):
        output = bitbake("-p").output
        issues = [l for l in output.splitlines() if l.startswith(("WARNING:", "ERROR:")) and "conan" in l]
        self.assertEqual(issues, [])

    def test_conan_native_version(self):
        pv = get_bb_var("PV", "python3-conan-native")
        self.assertEqual(self.conan("--version"), f"Conan version {pv}")

    def test_sdk_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            native, sysroot, home = f"{tmp}/native", f"{tmp}/sysroot", f"{tmp}/conan-home"
            toolchain = f"{native}/usr/share/cmake/OEToolchainConfig.cmake"
            os.makedirs(os.path.dirname(toolchain))
            os.makedirs(sysroot)
            open(toolchain, "w").close()
            env = {
                "CONAN_HOME": home,
                "OECORE_NATIVE_SYSROOT": native,
                "OECORE_TARGET_SYSROOT": sysroot,
                # Must not reach packages built for the build machine
                "CC": "target-cc-from-sdk-environment",
            }
            for machine, arch in MACHINES.items():
                with self.subTest(machine=machine):
                    self.write_config(f'MACHINE = "{machine}"\nIMAGE_CLASSES += "conan-sdk"')
                    for name, var in (("host", "CONAN_SDK_HOST_PROFILE"), ("build", "CONAN_SDK_BUILD_PROFILE")):
                        with open(f"{tmp}/{name}", "w") as f:
                            f.write(getvar(var) + "\n")
                    profile = json.loads(self.conan(f"profile show -pr:h {tmp}/host -pr:b {tmp}/build --format=json", **env))
                    host, build = profile["host"], profile["build"]
                    self.assertEqual(host["settings"].get("arch"), arch)
                    self.assertEqual(host["conf"].get("tools.build:sysroot"), sysroot)
                    self.assertEqual(host["conf"].get("tools.build.cross_building:cross_build"), True)
                    self.assertEqual(host["conf"].get("tools.cmake.cmaketoolchain:user_toolchain"), [toolchain])
                    self.assertEqual(build["settings"].get("compiler"), "gcc")
                    self.assertIn("CC=!", build["build_env"].replace(" ", ""))

    def test_sdk_env_script(self):
        self.write_config('IMAGE_CLASSES += "conan-sdk"')
        with tempfile.TemporaryDirectory() as native:
            profiles = f"{native}/usr/share/conan/profiles"
            os.makedirs(profiles)
            for name in ("foo-oe-linux", "build"):
                open(f"{profiles}/{name}", "w").close()
            with open(f"{native}/conan.sh", "w") as f:
                f.write(getvar("CONAN_SDK_ENV_SCRIPT"))
            shown = runCmd(f'. {native}/conan.sh && echo "$CONAN_YOCTO_HOST_PROFILE:$CONAN_YOCTO_BUILD_PROFILE"',
                           executable="/bin/bash", env={"OECORE_NATIVE_SYSROOT": native, "TARGET_PREFIX": "foo-oe-linux-"}).output
            self.assertEqual(shown, f"{profiles}/foo-oe-linux:{profiles}/build")

    def test_sdk_dependencies(self):
        self.write_config('MACHINE = "qemuarm64"\nIMAGE_CLASSES += "conan-sdk"')
        bitbake("core-image-minimal -c populate_sdk -n")

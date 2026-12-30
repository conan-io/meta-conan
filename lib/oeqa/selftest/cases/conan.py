import json
import os
import shutil
import subprocess
import tempfile

import bb.tinfoil
from oeqa.selftest.case import OESelftestTestCase
from oeqa.utils.commands import bitbake, get_bb_var, get_bb_vars, runCmd

LAYER = os.path.abspath(os.path.join(os.path.dirname(__file__), *[os.pardir] * 4))
# Recipe of examples/recipe, which builds against Conan dependencies
EXAMPLE_RECIPE = f'BBFILES += "{LAYER}/examples/recipe/*.bb"'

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
    # Not bitbake-getvar, because its stdout can mix bitbake messages with the value
    with bb.tinfoil.Tinfoil() as tinfoil:
        tinfoil.prepare(quiet=2)
        return tinfoil.parse_recipe(recipe).getVar(var) or ""


class ConanTests(OESelftestTestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        bitbake("python3-conan-native")
        bitbake("python3-conan-native -c addto_recipe_sysroot")
        sysroot = get_bb_var("STAGING_DIR_NATIVE", "python3-conan-native")
        cls.conan_env = dict(os.environ, PATH=f"{sysroot}/usr/bin/python3-native:{sysroot}/usr/bin:{os.environ['PATH']}")

    def conan(self, args, **env):
        result = runCmd(f"conan {args}", env=dict(self.conan_env, **env), stderr=subprocess.PIPE, ignore_status=True)
        self.assertEqual(result.status, 0, f"conan {args} failed:\n{result.output}\n{result.error}")
        return result.output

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

    def test_sdk_package(self):
        self.write_config('MACHINE = "qemuarm64"\nIMAGE_CLASSES += "conan-sdk"\nCONAN_SDK_PACKAGE = "1"')
        bitbake("core-image-minimal -c populate_sdk -n")
        name = getvar("CONAN_SDK_PACKAGE_NAME")
        version = getvar("CONAN_SDK_PACKAGE_VERSION")
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(f"{tmp}/source")
            os.makedirs(f"{tmp}/app")
            shutil.copy(f"{LAYER}/files/conan-sdk-package/conanfile.py", f"{tmp}/source")
            # A fake installer: the package only needs the environment-setup script it writes
            with open(f"{tmp}/source/sdk-toolchain-installer.sh", "w") as f:
                f.write('echo "export OECORE_NATIVE_SYSROOT=$3/native" > "$3/environment-setup-fake"\n'
                        'echo "export OECORE_TARGET_SYSROOT=$3/target" >> "$3/environment-setup-fake"\n')
            with open(f"{tmp}/build", "w") as f:
                f.write("[settings]\nos=Linux\narch={{ detect_api.detect_arch() }}\n")
            with open(f"{tmp}/host", "w") as f:
                f.write(getvar("CONAN_SDK_PACKAGE_PROFILE") + "\n")
            open(f"{tmp}/app/conanfile.txt", "w").close()

            self.conan(f"export-pkg {tmp}/source --name={name} --version={version} "
                       f"-pr:h {tmp}/build -pr:b {tmp}/build --no-remote", CONAN_HOME=f"{tmp}/builder")
            self.conan(f'cache save "{name}/{version}:*" --file {tmp}/sdk.tgz', CONAN_HOME=f"{tmp}/builder")
            self.conan(f"cache restore {tmp}/sdk.tgz", CONAN_HOME=f"{tmp}/developer")
            self.conan(f"install {tmp}/app -pr:h {tmp}/host -pr:b {tmp}/build --no-remote "
                       f"-g VirtualBuildEnv -of {tmp}/out", CONAN_HOME=f"{tmp}/developer")

            env = runCmd(f'. {tmp}/out/conanbuild.sh && echo "$OECORE_TARGET_SYSROOT"', executable="/bin/bash").output
            self.assertTrue(env.startswith(f"{tmp}/developer/") and env.endswith("/target"), env)

    def test_recipe_profiles(self):
        # test_sdk_profiles covers the arch mapping of every machine
        with tempfile.TemporaryDirectory() as tmp:
            for machine, arch in (("qemux86-64", "x86_64"), ("qemuarm64", "armv8")):
                with self.subTest(machine=machine):
                    self.write_config(f'MACHINE = "{machine}"\n{EXAMPLE_RECIPE}\n'
                                      'CONAN_PLATFORM_REQUIRES:pn-conan-example = "zlib/1.3.1"\n'
                                      'CONAN_PLATFORM_TOOL_REQUIRES:pn-conan-example = "cmake/3.31.6"')
                    for name, var in (("host", "CONAN_HOST_PROFILE"), ("build", "CONAN_BUILD_PROFILE")):
                        with open(f"{tmp}/{name}", "w") as f:
                            f.write(getvar(var, "conan-example") + "\n")
                    profile = json.loads(self.conan(f"profile show -pr:h {tmp}/host -pr:b {tmp}/build --format=json",
                                                    CONAN_HOME=f"{tmp}/conan-home"))
                    host, build = profile["host"], profile["build"]
                    sysroot = host["conf"].get("tools.build:sysroot")
                    workdir = os.path.dirname(sysroot)
                    self.assertEqual(host["settings"].get("arch"), arch)
                    self.assertTrue(sysroot.endswith("/conan-example/1.0/recipe-sysroot"), sysroot)
                    self.assertEqual(host["conf"].get("tools.cmake.cmaketoolchain:user_toolchain"), [f"{workdir}/toolchain.cmake"])
                    self.assertEqual(host["platform_requires"], ["zlib/1.3.1"])
                    self.assertEqual(build["platform_tool_requires"], ["cmake/3.31.6"])
                    self.assertEqual(build["settings"].get("compiler"), "gcc")
                    self.assertIn("CC=!", build["build_env"].replace(" ", ""))

    def test_pkg_build(self):
        # A recipe in the format of earlier versions of conan.bbclass
        recipes = os.path.join(self.builddir, "conan-test-recipes")
        os.makedirs(recipes, exist_ok=True)
        with open(os.path.join(recipes, "conan-zlib_1.3.1.bb"), "w") as f:
            f.write('inherit conan\nLICENSE = "Zlib"\nCONAN_PKG = "zlib/1.3.1"\n'
                    'CONAN_REMOTE_NAME = "mirror"\nCONAN_REMOTE_URL = "https://center2.conan.io"\n')
        self.write_config(f'BBFILES += "{recipes}/*.bb"')
        self.assertIn("*:shared=True", getvar("CONAN_HOST_PROFILE", "conan-zlib"))
        self.assertEqual(getvar("CONAN_REMOTES", "conan-zlib").split(),
                         ["mirror=https://center2.conan.io", "conancenter=https://center2.conan.io"])
        output = bitbake("conan-zlib").output
        files = runCmd("oe-pkgdata-util list-pkg-files conan-zlib").output
        self.assertIn("/usr/local/lib/libz.so.1", files)
        self.assertIn("/etc/ld.so.conf.d/conan-zlib.conf", files)
        self.assertNotIn("LICENSE does not list", output)

    def test_license_names(self):
        # The test writes the dependency graph, because the packages of ConanCenter can change their license
        recipes = os.path.join(self.builddir, "conan-test-recipes")
        graph_dir = os.path.join(recipes, "graph")
        os.makedirs(graph_dir, exist_ok=True)
        node = {"ref": "foo/1.0", "recipe": "Downloaded", "context": "host", "license": "LGPL-3.0"}
        with open(os.path.join(graph_dir, "graph.json"), "w") as f:
            json.dump({"graph": {"nodes": {"1": node}}}, f)
        with open(os.path.join(recipes, "conan-licenses_1.0.bb"), "w") as f:
            f.write('inherit conan\nLICENSE = "MIT"\nCONAN_PKG = "foo/1.0"\n'
                    f'CONAN_OUTPUT_DIR = "{graph_dir}"\n'
                    'do_check_licenses() {\n\t:\n}\n'
                    'do_check_licenses[prefuncs] += "conan_check_licenses"\n'
                    'do_check_licenses[nostamp] = "1"\n'
                    'addtask check_licenses\n')
        config = f'BBFILES += "{recipes}/*.bb"\n'
        # Yocto uses LGPL-3.0-only for the LGPL-3.0 of the Conan package
        self.write_config(config + 'LICENSE:pn-conan-licenses = "LGPL-3.0-only"')
        self.assertNotIn("LICENSE does not list", bitbake("conan-licenses -c check_licenses").output)
        self.write_config(config)
        self.assertIn("LICENSE does not list LGPL-3.0-only, the license of the Conan dependencies foo/1.0",
                      bitbake("conan-licenses -c check_licenses").output)

    def test_recipe_build(self):
        # The recipe runs the application with QEMU user mode emulation
        self.write_config(EXAMPLE_RECIPE)
        output = bitbake("conan-example").output
        self.assertIn("conan-example OK", output)
        self.assertNotIn("LICENSE does not list", output)
        # The Conan dependencies are static and linked into the application
        files = runCmd("oe-pkgdata-util list-pkg-files conan-example").output
        self.assertNotIn(get_bb_var("CONAN_RUNTIME_LIBDIR", "conan-example"), files)

    def test_recipe_build_shared(self):
        # Only fmt, because the shared flatbuffers has another CMake target name
        self.write_config(f'{EXAMPLE_RECIPE}\nCONAN_OPTIONS:pn-conan-example = "fmt/*:shared=True"')
        output = bitbake("conan-example").output
        self.assertIn("conan-example OK", output)
        self.assertNotIn("QA Issue", output)
        # D, because do_run_example needs do_install while sstate may skip do_package
        bbvars = get_bb_vars(["CONAN_RUNTIME_LIBDIR", "D", "PKGDATA_DIR", "bindir"], "conan-example")
        libdir = bbvars["CONAN_RUNTIME_LIBDIR"]
        files = runCmd("oe-pkgdata-util list-pkg-files conan-example").output
        self.assertRegex(files, rf"{libdir}/libfmt\.so\.\d+\n")
        self.assertNotRegex(files, rf"{libdir}/libfmt\.so\n")
        self.assertNotIn("libflatbuffers", files)
        dynamic = runCmd(f"readelf -d {bbvars['D']}{bbvars['bindir']}/conan-example").output
        self.assertRegex(dynamic, rf"\((RPATH|RUNPATH)\).*\[{libdir}\]")
        # Private to the application, so no other recipe gets them as shlib providers
        providers = os.path.join(bbvars["PKGDATA_DIR"], "shlibs2", "conan-example.list")
        if os.path.exists(providers):
            with open(providers) as f:
                self.assertNotIn("libfmt", f.read())

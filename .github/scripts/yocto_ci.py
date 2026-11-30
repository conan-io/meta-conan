#!/usr/bin/env python3
"""Minimal validation of meta-conan against a Yocto LTS release.

Runs the same checks locally and in GitHub Actions:

    .github/scripts/yocto_ci.py scarthgap /path/to/workdir setup-build parse-recipes build-conan-native check-sdk-profiles check-sdk-deps
"""

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

LAYER = Path(__file__).resolve().parents[2]

# Yocto release -> bitbake branch
RELEASES = {
    "scarthgap": "2.8",
    "wrynose": "2.18",
}

# Machines used to validate the generated SDK profiles, with the expected Conan arch
MACHINES = {
    "qemux86-64": "x86_64",
    "qemuarm64": "armv8",
    "qemuarm": "armv7hf",
    "qemuarmv5": "armv5el",
    "qemux86": "x86",
    "qemuriscv64": "riscv64",
}

IMAGE = "core-image-minimal"

# Real cross-build target for the SDK tests, so target binaries cannot run on the build machine
SDK_MACHINE = "qemuarm64"


class Build:
    def __init__(self, release, workdir):
        self.release = release
        self.workdir = workdir.resolve()
        self.layers = self.workdir / "layers"
        self.builddir = self.workdir / "build"
        self.native_sysroot = None

    def run(self, *command, capture=False, merge_stderr=False, env=None):
        """Run a command inside the BitBake build environment, echoing and optionally capturing stdout."""
        init = self.layers / "openembedded-core" / "oe-init-build-env"
        script = f". {shlex.quote(str(init))} {shlex.quote(str(self.builddir))} > /dev/null && exec {shlex.join(command)}"
        cmd = ["bash", "-c", script]
        if env:
            cmd = ["env"] + [f"{k}={v}" for k, v in env.items()] + cmd
        print("+", shlex.join(command), flush=True)
        if not capture:
            subprocess.run(cmd, check=True)
            return None
        stderr = subprocess.STDOUT if merge_stderr else None
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=stderr, text=True)
        lines = []
        for line in proc.stdout:
            sys.stdout.write(line)
            lines.append(line)
        if proc.wait():
            raise subprocess.CalledProcessError(proc.returncode, command)
        return "".join(lines)

    def getvar(self, var, recipe=IMAGE, machine=None):
        env = {"MACHINE": machine} if machine else None
        return self.run("bitbake-getvar", "-r", recipe, "--value", var, capture=True, env=env)

    def conan(self, *args, env=None):
        """Run the Conan client built by python3-conan-native and return its stdout."""
        if not self.native_sysroot:
            self.native_sysroot = self.getvar("STAGING_DIR_NATIVE", recipe="python3-conan-native").strip()
        sysroot = self.native_sysroot
        path = f"{sysroot}/usr/bin/python3-native:{sysroot}/usr/bin:{os.environ['PATH']}"
        print("+ conan", shlex.join(args), flush=True)
        return subprocess.run([f"{sysroot}/usr/bin/conan", *args], env=dict(os.environ, PATH=path, **(env or {})),
                              check=True, stdout=subprocess.PIPE, text=True).stdout


def conan_version():
    recipe = next(LAYER.glob("recipes-devtools/python3-conan_*.bb"))
    return recipe.stem.split("_", 1)[1]


def step_setup_build(build):
    """Clone the layers and create a poky build directory that uses the Yocto Project sstate mirror."""
    repos = {
        "openembedded-core": ("https://git.openembedded.org/openembedded-core", build.release),
        "bitbake": ("https://git.openembedded.org/bitbake", RELEASES[build.release]),
        "meta-yocto": ("https://git.yoctoproject.org/meta-yocto", build.release),
        "meta-openembedded": ("https://git.openembedded.org/meta-openembedded", build.release),
    }
    for name, (url, branch) in repos.items():
        dest = build.layers / name
        if not dest.exists():
            subprocess.run(["git", "clone", "-q", "--depth", "1", "-b", branch, url, str(dest)], check=True)
    build.run("true")
    (build.builddir / "conf" / "auto.conf").write_text(
        'DISTRO = "poky"\n'
        f'DL_DIR = "{build.workdir}/downloads"\n'
        f'SSTATE_DIR = "{build.workdir}/sstate-cache"\n'
        'BB_HASHSERVE_DB_DIR = "${SSTATE_DIR}"\n'
        'BB_HASHSERVE_UPSTREAM = "wss://hashserv.yoctoproject.org/ws"\n'
        # sstate.yoctoproject.org challenges the browser User-Agent sent by the Scarthgap bitbake
        'SSTATE_MIRRORS ?= "file://.* https://cdn.jsdelivr.net/yocto/sstate/all/PATH;downloadfilename=PATH"\n'
        'INHERIT += "rm_work"\n'
        'IMAGE_CLASSES += "conan-sdk"\n'
        # Yocto provided library consumed by the SDK test project
        'TOOLCHAIN_TARGET_TASK:append = " zlib-dev"\n'
    )
    for layer in ("meta-yocto/meta-poky", "meta-openembedded/meta-oe", "meta-openembedded/meta-python"):
        build.run("bitbake-layers", "add-layer", str(build.layers / layer))
    build.run("bitbake-layers", "add-layer", str(LAYER))
    build.run("bitbake-layers", "show-layers")


def step_parse_recipes(build):
    """Parse all recipes, failing on any warning or error that mentions meta-conan."""
    log = build.run("bitbake", "-p", capture=True, merge_stderr=True)
    (build.workdir / "parse.log").write_text(log)
    issues = [l for l in log.splitlines() if l.startswith(("WARNING:", "ERROR:")) and "conan" in l]
    if issues:
        sys.exit("meta-conan produced parse issues:\n" + "\n".join(issues))


def step_build_conan_native(build):
    """Build python3-conan-native and check the version of the installed client."""
    build.run("bitbake", "python3-conan-native")
    build.run("bitbake", "python3-conan-native", "-c", "addto_recipe_sysroot")
    actual = build.conan("--version").strip()
    expected = f"Conan version {conan_version()}"
    print(actual)
    if actual != expected:
        sys.exit(f"Expected '{expected}'")


def step_check_sdk_profiles(build):
    """Render the SDK profiles for several machines and validate them with the native client."""
    out = build.workdir / "profiles"
    native, sysroot, home = out / "native", out / "sysroot", out / "conan-home"
    toolchain = native / "usr/share/cmake/OEToolchainConfig.cmake"
    toolchain.parent.mkdir(parents=True, exist_ok=True)
    sysroot.mkdir(exist_ok=True)
    toolchain.touch()

    build_profile = out / "build"
    build_profile.write_text(build.getvar("CONAN_SDK_BUILD_PROFILE"))
    for machine, arch in MACHINES.items():
        host_profile = out / machine
        host_profile.write_text(build.getvar("CONAN_SDK_HOST_PROFILE", machine=machine))
        env = {
            "CONAN_HOME": str(home),
            "OECORE_NATIVE_SYSROOT": str(native),
            "OECORE_TARGET_SYSROOT": str(sysroot),
            # Must not reach packages built for the build machine
            "CC": "target-cc-from-sdk-environment",
        }
        shown = build.conan("profile", "show", "-pr:h", str(host_profile), "-pr:b", str(build_profile),
                            "--format=json", env=env)
        profile = json.loads(shown)
        host, build_ctx = profile["host"], profile["build"]
        checks = {
            "host arch": (host["settings"].get("arch"), arch),
            "host sysroot": (host["conf"].get("tools.build:sysroot"), str(sysroot)),
            "host cross_build": (host["conf"].get("tools.build.cross_building:cross_build"), True),
            "host user_toolchain": (host["conf"].get("tools.cmake.cmaketoolchain:user_toolchain"), [str(toolchain)]),
            "build compiler": (build_ctx["settings"].get("compiler"), "gcc"),
            "build unsets CC": ("CC=!" in build_ctx["build_env"].replace(" ", ""), True),
        }
        failed = {k: v for k, v in checks.items() if v[0] != v[1]}
        if failed:
            sys.exit(f"{machine}: unexpected profile values (actual, expected): {failed}")
        print(f"{machine}: OK {host['settings']}")

    # The environment-setup.d script must expose the profiles matching the sourced target
    profiles = native / "usr/share/conan/profiles"
    profiles.mkdir(parents=True, exist_ok=True)
    (profiles / "foo-oe-linux").touch()
    (profiles / "build").touch()
    env_script = out / "conan.sh"
    env_script.write_text(build.getvar("CONAN_SDK_ENV_SCRIPT"))
    shown = subprocess.run(
        ["bash", "-c", f'. "{env_script}" && echo "$CONAN_YOCTO_HOST_PROFILE:$CONAN_YOCTO_BUILD_PROFILE"'],
        env={"OECORE_NATIVE_SYSROOT": str(native), "TARGET_PREFIX": "foo-oe-linux-"},
        check=True, capture_output=True, text=True).stdout.strip()
    expected = f"{profiles}/foo-oe-linux:{profiles}/build"
    if shown != expected:
        sys.exit(f"environment-setup.d script exported '{shown}', expected '{expected}'")
    print("environment-setup.d script: OK")


def step_check_sdk_deps(build):
    """Resolve the populate_sdk task graph (dry run) to check the nativesdk dependencies."""
    build.run("bitbake", "-n", IMAGE, "-c", "populate_sdk", env={"MACHINE": SDK_MACHINE})


def step_build_sdk(build):
    """Build the SDK for qemuarm64 and install it in <workdir>/sdk."""
    build.run("bitbake", IMAGE, "-c", "populate_sdk", env={"MACHINE": SDK_MACHINE})
    installers = sorted(build.builddir.glob("tmp*/deploy/sdk/*-toolchain-*.sh"), key=lambda p: p.stat().st_mtime)
    if not installers:
        sys.exit("No SDK installer found in deploy/sdk")
    sdk = build.workdir / "sdk"
    subprocess.run(["rm", "-rf", str(sdk)], check=True)
    subprocess.run(["sh", str(installers[-1]), "-y", "-d", str(sdk)], check=True)


def step_test_sdk_app(build):
    """Build tests/sdk-app with the installed SDK and run it with qemu user mode."""
    env_setup = next((build.workdir / "sdk").glob("environment-setup-*"))
    project = build.workdir / "sdk-app"
    shutil.rmtree(project, ignore_errors=True)
    shutil.copytree(LAYER / "tests" / "sdk-app", project)
    binary = project / "build" / "Release" / "sdk_app"
    script = f"""
        . "{env_setup}"
        set -ex
        export CONAN_HOME="{build.workdir}/sdk-conan-home"
        case "$(command -v conan)" in
            "$OECORE_NATIVE_SYSROOT"/*) ;;
            *) echo "conan does not come from the SDK" >&2; exit 1 ;;
        esac
        cd "{project}"
        # flatbuffers is always built from source so flatc also exercises the build profile
        conan install . -pr:h "$CONAN_YOCTO_HOST_PROFILE" -pr:b "$CONAN_YOCTO_BUILD_PROFILE" \\
            --build=missing --build="flatbuffers/*"
        . build/Release/generators/conanbuild.sh
        cmake --preset conan-release
        cmake --build --preset conan-release
        qemu-aarch64 -L "$OECORE_TARGET_SYSROOT" "{binary}"
        echo "TARGET_SYSROOT=$OECORE_TARGET_SYSROOT"
    """
    print("+ build and run tests/sdk-app", flush=True)
    proc = subprocess.run(["bash", "-c", script], stdout=subprocess.PIPE, text=True)
    sys.stdout.write(proc.stdout)
    if proc.returncode:
        sys.exit("tests/sdk-app failed")

    sysroot = proc.stdout.rsplit("TARGET_SYSROOT=", 1)[1].strip()
    cache = (binary.parent / "CMakeCache.txt").read_text()
    zlib = next((l.split("=", 1)[1] for l in cache.splitlines() if l.startswith("ZLIB_LIBRARY_RELEASE:")), "")
    with open(binary, "rb") as f:
        header = f.read(20)
    checks = {
        "app output": ("sdk-app OK" in proc.stdout, True),
        # e_machine 183 is EM_AARCH64
        "app ELF machine": (int.from_bytes(header[18:20], "little"), 183),
        "zlib from the SDK sysroot": (zlib.startswith(sysroot), True),
    }
    failed = {k: v for k, v in checks.items() if v[0] != v[1]}
    if failed:
        sys.exit(f"tests/sdk-app: unexpected results (actual, expected): {failed} zlib={zlib}")
    print(f"tests/sdk-app: OK (zlib {zlib})")


STEPS = {name[len("step_"):].replace("_", "-"): func for name, func in globals().items() if name.startswith("step_")}


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="steps:\n" + "\n".join(f"  {k:20} {f.__doc__}" for k, f in STEPS.items()))
    parser.add_argument("release", choices=RELEASES)
    parser.add_argument("workdir", type=Path)
    parser.add_argument("steps", nargs="+", choices=STEPS, metavar="step")
    args = parser.parse_args()

    build = Build(args.release, args.workdir)
    for step in args.steps:
        print(f"=== {args.release}: {step}", flush=True)
        STEPS[step](build)


if __name__ == "__main__":
    main()

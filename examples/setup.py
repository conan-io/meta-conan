#!/usr/bin/env python3
"""Create a Yocto build for an example, the same way CI does.

    python3 meta-conan/examples/setup.py <example> [<workdir>]

Sets up a Wrynose poky build with the Yocto Project sstate mirror in <workdir> (the current
directory by default), adds meta-oe, meta-python and meta-conan, and includes the local.conf
of the example. Steps already done are skipped, so it can also prepare an existing workdir.
"""

import argparse
import subprocess
import sys
from pathlib import Path

LAYER = Path(__file__).resolve().parents[1]
EXAMPLES = sorted(p.name for p in (LAYER / "examples").iterdir() if p.is_dir())


def run(command, cwd):
    print("+", command, flush=True)
    if subprocess.run(command, shell=True, executable="/bin/bash", cwd=cwd).returncode:
        sys.exit(f"Failed: {command}")


def main():
    if sys.platform != "linux":
        sys.exit("Yocto builds need a Linux host. On Windows, run this script inside WSL2.")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("example", choices=EXAMPLES)
    parser.add_argument("workdir", type=Path, nargs="?", default=Path.cwd())
    args = parser.parse_args()
    work = args.workdir.resolve()
    work.mkdir(parents=True, exist_ok=True)
    init = work / "bitbake-builds/poky-wrynose/build/init-build-env"

    # https://docs.yoctoproject.org/wrynose/brief-yoctoprojectqs/index.html
    # The machine comes from the local.conf of the example.
    if not (work / "bitbake").exists():
        run("git clone --depth 1 -b 2.18 https://git.openembedded.org/bitbake", work)
    if not init.exists():
        run(f"./bitbake/bin/bitbake-setup --setting default top-dir-prefix {work} "
            "init --non-interactive --skip-selection machine poky-wrynose poky-with-sstate distro/poky", work)
    if not (work / "meta-openembedded").exists():
        run("git clone --depth 1 -b wrynose https://git.openembedded.org/meta-openembedded", work)

    run(f"source {init} && bitbake-layers add-layer {work}/meta-openembedded/meta-oe "
        f"{work}/meta-openembedded/meta-python {LAYER}", work)
    local_conf = init.parent / "conf/local.conf"
    require = f"require {LAYER}/examples/{args.example}/local.conf\n"
    if require not in local_conf.read_text():
        print(f"+ echo '{require.strip()}' >> {local_conf}", flush=True)
        with open(local_conf, "a") as f:
            f.write(require)

    print(f"\nRun the example with:\n\n  source {init}\n  python3 {LAYER}/examples/{args.example}/build.py")


if __name__ == "__main__":
    main()

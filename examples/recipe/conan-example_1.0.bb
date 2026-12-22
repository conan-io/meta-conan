SUMMARY = "Example application that gets fmt and flatbuffers from Conan and zlib from Yocto"
# The application, fmt (MIT) and flatbuffers (Apache-2.0), which are linked statically
LICENSE = "MIT & Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/MIT;md5=0835ade698e0bcf8506ecda2f7b4f302"

SRC_URI = "\
    file://conanfile.txt \
    file://conan.lock \
    file://CMakeLists.txt \
    file://main.cpp \
    file://monster.fbs \
"
S = "${@d.getVar('UNPACKDIR') or d.getVar('WORKDIR')}"

# Provided by Yocto, not by Conan
DEPENDS = "zlib"

inherit cmake conan qemu

# Runs the installed application with QEMU user mode emulation to check the example
python do_run_example() {
    import subprocess
    sysroot = d.getVar("RECIPE_SYSROOT")
    libdirs = [d.expand("${D}${CONAN_RUNTIME_LIBDIR}"), sysroot + d.getVar("libdir"), sysroot + d.getVar("base_libdir")]
    cmd = qemu_wrapper_cmdline(d, sysroot, libdirs) + " " + d.expand("${D}${bindir}/conan-example")
    output = subprocess.run(cmd, shell=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            env={"PATH": d.getVar("PATH")}).stdout
    bb.plain(output.strip())
    if "conan-example OK" not in output:
        bb.fatal("conan-example did not run")
}
do_run_example[depends] += "qemu-native:do_populate_sysroot"
addtask run_example after do_install before do_build

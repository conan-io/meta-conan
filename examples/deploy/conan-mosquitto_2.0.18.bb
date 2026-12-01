SUMMARY = "Eclipse Mosquitto MQTT clients, installed from Conan"
# Mosquitto and its cJSON dependency
LICENSE = "EPL-2.0 & MIT"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/EPL-2.0;md5=2dd765ca47a05140be15ebafddbeadfe \
                    file://${COMMON_LICENSE_DIR}/MIT;md5=0835ade698e0bcf8506ecda2f7b4f302"

CONAN_PKG = "mosquitto/2.0.18"
CONAN_OPTIONS = "*:shared=True mosquitto/*:clients=True"
# Version of the openssl recipe of Yocto, which replaces the openssl of Conan
CONAN_PLATFORM_REQUIRES = "openssl/3.5.9"
DEPENDS = "openssl"

SRC_URI = "file://conan.lock"

inherit conan qemu

# Runs an installed client with QEMU user mode emulation to check the example
python do_run_example() {
    import subprocess
    sysroot = d.getVar("RECIPE_SYSROOT")
    libdirs = [d.expand("${D}${libdir}"), sysroot + d.expand("${base_prefix}/usr/lib"), sysroot + d.getVar("base_libdir")]
    cmd = qemu_wrapper_cmdline(d, sysroot, libdirs) + " " + d.expand("${D}${bindir}/mosquitto_pub --help")
    output = subprocess.run(cmd, shell=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            env={"PATH": d.getVar("PATH")}).stdout
    version = [line for line in output.splitlines() if line.startswith("mosquitto_pub version 2.0.18")]
    if not version:
        bb.fatal("mosquitto_pub did not run:\n" + output)
    bb.plain(version[0])
}
do_run_example[depends] += "qemu-native:do_populate_sysroot"
addtask run_example after do_install before do_build

# conan-profile.bbclass
#
# Translates the Yocto target configuration into Conan profile settings.
# Shared by the classes that generate Conan profiles (conan-sdk).
#
# GitHub Repository: https://github.com/conan-io/meta-conan

CONAN_ARCH ?= "${@conan_arch(d)}"
CONAN_COMPILER_VERSION ?= "${@conan_gcc_version(d)}"
CONAN_COMPILER_LIBCXX ?= "libstdc++11"
CONAN_COMPILER_CPPSTD ?= "gnu17"
CONAN_BUILD_TYPE ?= "Release"

def conan_arch(d):
    """Conan 'arch' setting for TARGET_ARCH, or an empty string if there is no mapping."""
    import re
    arch = d.getVar("TARGET_ARCH")
    # CPU specific tunes (e.g. cortexa15) only expose the architecture level (armv7ve)
    # through the override that the oe-core tune files add to MACHINEOVERRIDES.
    tune = (d.getVar("TUNE_FEATURES") or "").split() + (d.getVar("MACHINEOVERRIDES") or "").split(":")
    direct = {
        "aarch64": "armv8",
        "x86_64": "x86_64",
        "riscv32": "riscv32",
        "riscv64": "riscv64",
        "powerpc": "ppc32",
        "powerpc64": "ppc64",
        "powerpc64le": "ppc64le",
        "mips": "mips",
        "mips64": "mips64",
    }
    if arch in direct:
        return direct[arch]
    if re.match(r"i[3-6]86$", arch):
        return "x86"
    if arch == "arm":
        hard = "callconvention-hard" in tune
        if any(t.startswith(("armv7", "armv8")) for t in tune):
            return "armv7hf" if hard else "armv7"
        if any(t.startswith("armv6") for t in tune):
            return "armv6"
        if any(t.startswith("armv5") for t in tune):
            return "armv5hf" if hard else "armv5el"
        if any(t.startswith("armv4") for t in tune):
            return "armv4"
    return ""

def conan_gcc_version(d):
    """Major version of the GCC toolchain selected by GCCVERSION (e.g. '13.%' -> '13')."""
    import re
    match = re.search(r"(\d+)", d.getVar("GCCVERSION") or "")
    return match.group(1) if match else ""

def conan_profile_settings(d):
    """[settings] section of a Conan host profile for the current target."""
    settings = [
        ("os", "Linux"),
        ("arch", d.getVar("CONAN_ARCH")),
        ("compiler", "gcc"),
        ("compiler.version", d.getVar("CONAN_COMPILER_VERSION")),
        ("compiler.libcxx", d.getVar("CONAN_COMPILER_LIBCXX")),
        ("compiler.cppstd", d.getVar("CONAN_COMPILER_CPPSTD")),
        ("build_type", d.getVar("CONAN_BUILD_TYPE")),
    ]
    return "[settings]\n" + "".join("%s=%s\n" % (k, v) for k, v in settings if v)

def conan_check_profile_settings(d):
    if not d.getVar("CONAN_ARCH"):
        bb.fatal("meta-conan: no Conan 'arch' mapping for TARGET_ARCH '%s' (TUNE_FEATURES '%s'). "
                 "Set CONAN_ARCH to a value from Conan's settings.yml."
                 % (d.getVar("TARGET_ARCH"), d.getVar("TUNE_FEATURES")))
    if not d.getVar("CONAN_COMPILER_VERSION"):
        bb.fatal("meta-conan: cannot derive the GCC major version from GCCVERSION '%s'. "
                 "Set CONAN_COMPILER_VERSION." % d.getVar("GCCVERSION"))

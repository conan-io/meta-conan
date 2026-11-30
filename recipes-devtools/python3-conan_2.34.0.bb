SUMMARY = "Conan C/C++ package manager"
HOMEPAGE = "https://conan.io"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://LICENSE.md;md5=1e486b3d16485847635c786d2b7bd32a"

SRC_URI[sha256sum] = "9c65681300550638be20a25908673b8683533e8fc2dbbdac38ea0d9642a8124d"

inherit pypi python_setuptools_build_meta

# python3-modules because Conan and the recipes it runs use a wide part of the
# standard library (sqlite3, tarfile, zipfile, ssl, xml...).
RDEPENDS:${PN} = "\
    python3-colorama \
    python3-distro \
    python3-fasteners \
    python3-jinja2 \
    python3-modules \
    python3-patch-ng \
    python3-pyyaml \
    python3-requests \
    python3-urllib3 \
"

BBCLASSEXTEND = "native nativesdk"

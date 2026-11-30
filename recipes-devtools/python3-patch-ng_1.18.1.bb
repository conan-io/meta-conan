SUMMARY = "Library to parse and apply unified diffs"
HOMEPAGE = "https://github.com/conan-io/python-patch-ng"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://setup.py;beginline=67;endline=67;md5=e0cee1d4846adf8bd48d77481828c537"

SRC_URI[sha256sum] = "52fd46ee46f6c8667692682c1fd7134edc65a2d2d084ebec1d295a6087fc0291"

inherit pypi python_setuptools_build_meta

BBCLASSEXTEND = "native nativesdk"

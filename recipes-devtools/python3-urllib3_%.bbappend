# Scarthgap pulls in the optional pyOpenSSL support of urllib3, which needs Rust
# through python3-cryptography. Conan only uses the ssl module of Python.
RDEPENDS:${PN}:remove:class-native = "python3-cryptography python3-pyopenssl"
RDEPENDS:${PN}:remove:class-nativesdk = "python3-cryptography python3-pyopenssl"

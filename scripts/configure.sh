#!/bin/sh
# configure.sh RUST_SRC: write RUST_SRC/bootstrap.toml for building Rust for
# (and on) Mac OS X 10.5 PowerPC from a modern Mac.
#   HOST_LLVM_CONFIG  llvm-config from build-llvm-for-rustc.sh (required)
#   PPC_CC, PPC_CXX   C/C++ cross compilers for powerpc-apple-darwin9 with the
#                     10.5 SDK and GCC 15's libstdc++ (the Darwin PowerPC
#                     clang; see llvm-darwin-ppc's ppc-darwin/ wrappers)
#   BUILD_TRIPLE      default aarch64-apple-darwin
set -e
R=${1:?Rust source directory}
: "${HOST_LLVM_CONFIG:?}" "${PPC_CC:?}" "${PPC_CXX:?}"
B=${BUILD_TRIPLE:-aarch64-apple-darwin}
HERE=$(cd "$(dirname "$0")" && pwd)
cat > "$R/bootstrap.toml" <<T
# Rust for powerpc-apple-darwin (Mac OS X 10.5 PowerPC).
change-id = "ignore"
profile = "dist"

[llvm]
download-ci-llvm = false
link-shared = true

[build]
build = "$B"
host = ["$B", "powerpc-apple-darwin"]
target = ["$B", "powerpc-apple-darwin"]
docs = false
extended = false
locked-deps = true
vendor = true

[rust]
channel = "stable"
deny-warnings = false
download-rustc = false
llvm-tools = false

[target.$B]
llvm-config = "$HOST_LLVM_CONFIG"

[target.powerpc-apple-darwin]
llvm-config = "$HERE/ppc-llvm-config"
linker = "$HERE/ppc-remote-cc"
cc = "$PPC_CC"
cxx = "$PPC_CXX"
ar = "/usr/bin/ar"
ranlib = "/usr/bin/ranlib"
T
echo "wrote $R/bootstrap.toml"

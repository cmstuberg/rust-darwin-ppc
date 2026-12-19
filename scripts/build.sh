#!/bin/sh
# build.sh RUST_SRC: cross-build std, rustc and cargo for powerpc-apple-darwin.
# Needs PPC_LINK_HOST (ssh host of the PowerPC Mac), and for cargo a local copy
# of the PowerPC Mac's MacPorts OpenSSL 3 and libcurl (PPC_DEPS, with include/
# and lib/), since openssl-sys and curl-sys look for them at build time.
set -e
R=${1:?Rust source directory}
: "${PPC_LINK_HOST:?}"
export PPC_LINK_HOST
export POWERPC_APPLE_DARWIN_OPENSSL_LIB_DIR=${PPC_DEPS:?}/lib
export POWERPC_APPLE_DARWIN_OPENSSL_INCLUDE_DIR=$PPC_DEPS/include
# libgit2: size_t is unsigned long on 32-bit PowerPC Darwin, its overflow
# helpers pass unsigned int pointers (same size)
export CFLAGS_powerpc_apple_darwin="-Wno-error=incompatible-pointer-types"
cd "$R"
python3 x.py build --stage 2 compiler/rustc library src/tools/cargo \
  --host powerpc-apple-darwin --target powerpc-apple-darwin
echo "rustc: build/powerpc-apple-darwin/stage2/bin/rustc"
echo "std:   build/*/stage1/lib/rustlib/powerpc-apple-darwin"
echo "cargo: build/*/stage2-tools/powerpc-apple-darwin/release/cargo"

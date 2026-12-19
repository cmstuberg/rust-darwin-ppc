#!/bin/sh
# build-llvm-for-rustc.sh LLVM_SRC PREFIX: build the Darwin PowerPC LLVM fork
# (github.com/cmstuberg/llvm-project, branch darwin-ppc-22) for the build Mac,
# as rustc's own LLVM: host target + PowerPC, shared libLLVM, with llvm-config.
set -e
SRC=${1:?LLVM source (llvm-project checkout)}; PREFIX=${2:?install prefix}
B=${BUILD_DIR:-$PWD/build-rustllvm}
HOST_TARGET=${HOST_TARGET:-AArch64}     # X86 on an Intel Mac
cmake -G Ninja -S "$SRC/llvm" -B "$B" \
  -DCMAKE_BUILD_TYPE=Release -DLLVM_ENABLE_ASSERTIONS=OFF \
  -DLLVM_TARGETS_TO_BUILD="$HOST_TARGET;PowerPC" -DLLVM_ENABLE_PROJECTS="" \
  -DLLVM_BUILD_LLVM_DYLIB=ON -DLLVM_LINK_LLVM_DYLIB=ON \
  -DLLVM_INCLUDE_TESTS=OFF -DLLVM_INCLUDE_BENCHMARKS=OFF -DLLVM_INCLUDE_EXAMPLES=OFF \
  -DLLVM_ENABLE_ZLIB=OFF -DLLVM_ENABLE_ZSTD=OFF -DLLVM_ENABLE_LIBXML2=OFF \
  -DLLVM_INSTALL_UTILS=ON -DCMAKE_INSTALL_PREFIX="$PREFIX"
ninja -C "$B" install
# Bootstrap wipes the stage sysroots, so give libLLVM an absolute install name
# instead of LLVM's @rpath one (re-sign: arm64 binaries must stay signed).
L="$PREFIX/lib/libLLVM.dylib"
install_name_tool -id "$L" "$L"
codesign -f -s - "$L" 2>/dev/null || true
"$PREFIX/bin/llvm-config" --version --targets-built --shared-mode

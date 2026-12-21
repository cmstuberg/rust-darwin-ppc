#!/bin/sh
# package-release.sh RUST_SRC BUILD: cut rust-VERSION-darwin9-ppc.tar.xz, the
# /opt/local tree of rustc, rustdoc, cargo and the powerpc-apple-darwin
# standard library that the ppc-ports rust and cargo ports install.
# Runs x.py dist here, then finishes on the PowerPC Mac (PPC_LINK_HOST), whose
# install_name_tool can edit PowerPC binaries: rustc loads libLLVM from the
# llvm-22 port by path. Leaves the archive in ~/rust-release there.
set -e
R=$(cd "${1:?Rust source}" && pwd); BUILD=${2:?build number, e.g. 1}
: "${PPC_LINK_HOST:?}"
V=$(cut -d" " -f1 "$R/version")
cd "$R"
python3 x.py dist rustc rust-std cargo --host powerpc-apple-darwin --target powerpc-apple-darwin
W=$(mktemp -d); mkdir -p "$W/x" "$W/stage"
for c in rustc rust-std cargo; do
  tar xJf "build/dist/$c-$V-powerpc-apple-darwin.tar.xz" -C "$W/x"
  sh "$W/x/$c-$V-powerpc-apple-darwin/install.sh" --prefix=/opt/local --destdir="$W/stage" --disable-ldconfig > /dev/null
done
S=$W/stage/opt/local
# lib/ also holds the proc macros rustc was built with; rustc does not load them
for f in "$S"/lib/lib*.dylib; do case $f in */librustc_driver-*) ;; *) rm "$f" ;; esac; done
rm -f "$S/lib/rustlib/install.log" "$S/lib/rustlib/uninstall.sh"
mkdir -p "$S/lib/rustlib/powerpc-apple-darwin/bin"
ln -sf /opt/local/libexec/llvm-22/bin/llvm-objcopy "$S/lib/rustlib/powerpc-apple-darwin/bin/rust-objcopy"
D=rust-release/stage-$V
ssh "$PPC_LINK_HOST" "mkdir -p rust-release && rm -rf $D"
rsync -a --timeout=300 --rsync-path=/usr/bin/rsync "$W/stage/" "$PPC_LINK_HOST:$D/"
ssh "$PPC_LINK_HOST" sh -s <<EOS
set -e
cd $D/opt/local
for f in bin/rustc bin/rustdoc lib/librustc_driver-*.dylib; do
  /usr/bin/install_name_tool -change @rpath/libLLVM.dylib /opt/local/libexec/llvm-22/lib/libLLVM.dylib \$f
done
cd ../..
/usr/bin/gnutar --owner=0 --group=0 -cf - opt | /opt/local/bin/xz -6 > ../rust-$V-darwin9-ppc.tar.xz
cd .. && f=rust-$V-darwin9-ppc.tar.xz
echo "\$f size=\$(stat -f %z \$f) sha256=\$(shasum -a 256 \$f | cut -c1-64) rmd160=\$(/opt/local/bin/openssl dgst -rmd160 \$f | sed 's/.*= //')"
EOS
rm -rf "$W"

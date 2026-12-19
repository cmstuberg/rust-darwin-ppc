# rust-darwin-ppc

Rust for **Mac OS X 10.5 Leopard on PowerPC** (G4 and G5): a new
`powerpc-apple-darwin` target, and `rustc` and `cargo` that run on the PowerPC
Mac itself.

| Rust | Patches | State |
|---|---|---|
| 1.94.1 | `patches/rust-1.94.1/` (13) | std, rustc and cargo build and run on a G5 (10.5.8) |

Rust's code generation comes from LLVM, whose 32-bit PowerPC Darwin support was
removed upstream years ago. It is back in the Darwin PowerPC LLVM fork
([llvm-darwin-ppc](https://github.com/cmstuberg/llvm-darwin-ppc)), which this
builds on (LLVM 22).

## What works

Tested on a Power Mac G5 running 10.5.8:

- **Cross-compiled programs**: threads and channels, `HashMap`, panics caught
  with `catch_unwind` (unwinding), `i128`, floating point, files, time.
- **rustc on the G5**: `rustc -O hello.rs` compiles that program natively
  (about 20 s).
- **cargo on the G5**: crates.io over HTTPS, and
  `cargo install --locked ripgrep --version 14.1.1` builds a working `rg` in
  about 7 minutes.

## The patches

| | |
|---|---|
| 0001 | `rustc_target`: the `powerpc-apple-darwin` target. Plain 32-bit PowerPC CPU, 10.5 minimum deployment target, no thread-local variables (TLV is 10.7+; std uses pthread keys), 32-bit atomics. |
| 0002 | `rustc_codegen_ssa`: PowerPC Mach-O linking: the `ppc` arch name for ld64, Mach-O relocations for the exported-symbols helper, no `LC_BUILD_VERSION` (ld64-97 predates it). |
| 0003 | `object` (vendored): big-endian Mach-O relocations were encoded with the symbol number shifted the wrong way. |
| 0004 | `libc` (vendored): `mcontext_t` for PowerPC Apple, from the 10.5 SDK. |
| 0005 | std, unwind: Mach thread port as thread id (no `pthread_threadid_np`), pthread parker (no libdispatch), `/dev/urandom` (no `CCRandomGenerateBytes`), unwinder from `libgcc_s` (not yet in libSystem on 10.5). |
| 0006 | `ar_archive_writer` (vendored): the Darwin archive symbol table was always little-endian; ld64 on 10.5 needs it big-endian for PowerPC objects. |
| 0007 | `psm` (vendored): Mach-O assembly for 32-bit PowerPC (rustc's stack growth). |
| 0008 | `objc2`, `objc2-encode` (vendored): `long double` is 16 bytes; struct returns use the `_stret` message sends. |
| 0009 | `ctrlc` (vendored): no libdispatch on 10.5, use the generic unix code. |
| 0010 | rustc on a PowerPC host: crate metadata lives in `__DATA,__rustc`, because **ld64-97 silently drops sections whose names start with a dot** (`.rustc`); `rustc_llvm` links GCC's libstdc++. |
| 0011 | The target links MacPorts' legacy-support (libc functions newer than 10.5: `openat`, `strnlen`, `posix_memalign`, ...); the SDK is `/Developer/SDKs/MacOSX10.5.sdk` (10.5's `xcrun` has no `--show-sdk-path`). |
| 0012 | std: `realpath(path, NULL)` only allocates from 10.6, and `fs::copy` must not use `fclonefileat` or copyfile state queries on 10.5. |
| 0013 | cargo's dependencies: libgit2 does TLS through OpenSSL (its SecureTransport code needs 10.8), `os_info` asks `sw_vers` instead of Foundation, curl's static constructor (ld64-97 rejects a named symbol in `__mod_init_func`), no Time Machine exclusion key (10.6+). |

Patches to vendored crates update their `.cargo-checksum.json`.

## Building

Everything is cross-built on a modern Mac; links run on the PowerPC Mac over
ssh (there is no PowerPC Mach-O linker for modern macOS).

On the PowerPC Mac: MacPorts with `gcc15`, `legacy-support`, `curl`,
`openssl3`, and `llvm-22` from the [ppc-ports](https://github.com/cmstuberg/ppc-ports)
overlay.

On the build Mac:

1. Build rustc's LLVM from the fork (branch `darwin-ppc-22`):
   `scripts/build-llvm-for-rustc.sh ~/src/llvm-project ~/rustllvm-22`
2. Copy the PowerPC Mac's `/opt/local/libexec/llvm-22/include` and
   `lib/libLLVM.dylib` (as `libLLVM-22.dylib`) to `~/ppc-llvm-22`, and its
   OpenSSL 3 headers and libraries plus MacPorts' `libcurl` to a directory with
   `include/` and `lib/` (`PPC_DEPS`).
3. Extract `rustc-1.94.1-src.tar.xz` under your home directory and apply the
   series: `cd rustc-1.94.1-src && git init -q && git add -A && git commit -qm base && git am /path/to/patches/rust-1.94.1/*.patch`
4. `HOST_LLVM_CONFIG=~/rustllvm-22/bin/llvm-config PPC_CC=... PPC_CXX=... scripts/configure.sh rustc-1.94.1-src`
   (`PPC_CC`/`PPC_CXX`: the Darwin PowerPC clang with the 10.5 SDK and GCC 15's
   libstdc++, see llvm-darwin-ppc)
5. `PPC_LINK_HOST=your-ppc-mac PPC_DEPS=~/ppc-deps scripts/build.sh rustc-1.94.1-src`

`ppc-remote-cc` is the linker for the PowerPC target: it copies the link's
inputs to the PowerPC Mac (`PPC_LINK_MIRROR`, default `/tmp/ppc-rmirror`), links
there with `gcc-mp-15`, and copies the output back. `ppc-llvm-config` answers
rustc's `llvm-config` questions for the PowerPC Mac's LLVM.

## Installing on the PowerPC Mac (by hand, for now)

Copy `build/powerpc-apple-darwin/stage2` (rustc and its libraries) to a
prefix, add the target libraries from
`build/<build>/stage1/lib/rustlib/powerpc-apple-darwin` and `cargo`, then link
`<prefix>/lib/libLLVM.dylib` to `/opt/local/libexec/llvm-22/lib/libLLVM.dylib`
and `<prefix>/lib/rustlib/powerpc-apple-darwin/bin/rust-objcopy` to the
llvm-22 port's `llvm-objcopy`. MacPorts ports are next.

## Notes

- Rust 1.94.1 is what the build Mac could bootstrap from; crates are moving to
  newer Rust (ripgrep 16 needs 1.96). The same changes are meant to move to
  newer releases.
- Programs link MacPorts' `libgcc_s` and legacy-support. Cargo uses MacPorts'
  libcurl (the 10.5 system one is 7.16) and OpenSSL 3.

## Licence

Rust is dual-licensed under the MIT and Apache-2.0 licences (`LICENSE-MIT`,
`LICENSE-APACHE`); the patches and scripts here are offered under the same terms.

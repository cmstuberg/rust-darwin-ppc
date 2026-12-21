# rust-darwin-ppc

Rust for **Mac OS X 10.5 Leopard on PowerPC** (G4 and G5): a new
`powerpc-apple-darwin` target, and `rustc` and `cargo` that run on the PowerPC
Mac itself.

| Rust | Patches | Release | State |
|---|---|---|---|
| 1.100.1 | `patches/rust-1.100.1/` (6) | `rust-1.100.1-ppc1` | std, rustc and cargo build and run on a G5 (10.5.8) |
| 1.94.1 | `patches/rust-1.94.1/` (13) | `rust-1.94.1-ppc1` | same; superseded |

Install with MacPorts through the [ppc-ports](https://github.com/cmstuberg/ppc-ports)
overlay: `sudo port install rust cargo`.

Rust's code generation comes from LLVM, whose 32-bit PowerPC Darwin support was
removed upstream years ago. It is back in the Darwin PowerPC LLVM fork
([llvm-darwin-ppc](https://github.com/cmstuberg/llvm-darwin-ppc)), which this
builds on (LLVM 22).

## What works

Tested on a Power Mac G5 running 10.5.8:

- **Programs**: threads and channels, `HashMap`, panics caught with
  `catch_unwind` (unwinding), `i128`, floating point, files, time.
- **rustc on the G5**: compiles natively (a small program in about 20 s).
- **cargo on the G5**: crates.io over HTTPS; `cargo install ripgrep` builds a
  working `rg` (14.1.1 in about 7 minutes).

## The libc crate

Crates from crates.io bring their own `libc`, and upstream `libc` does not know
this target: since about 0.2.17x its macOS code needs a machine context type
for each architecture, and has none for 32-bit PowerPC. Crates that use such a
`libc` fail with ``cannot find type `mcontext_t` ``. The fix is a few lines
(see `scripts/vendor-fixes.py`); until upstream has it, a patched `libc` is
substituted with a cargo `[patch]`.

## The patches (1.100.1)

| | |
|---|---|
| 0001 | `rustc_target`: the `powerpc-apple-darwin` target. Plain 32-bit PowerPC CPU, 10.5 minimum deployment target, no thread-local variables (TLV is 10.7+; std uses pthread keys), 32-bit atomics, links MacPorts' legacy-support (libc functions newer than 10.5). |
| 0002 | `rustc_codegen_ssa`: PowerPC Mach-O linking (`ppc` for ld64, Mach-O relocations for the exported-symbols helper, no `LC_BUILD_VERSION`), crate metadata in `__DATA,__rustc` because **ld64-97 silently drops sections whose names start with a dot**, and the 10.5 SDK path (10.5's `xcrun` has no `--show-sdk-path`). |
| 0003 | std, unwind: Mach thread port as thread id, pthread parker (no libdispatch), `/dev/urandom` (no `CCRandomGenerateBytes`), unwinder from `libgcc_s`, `realpath` into a buffer (NULL allocates only from 10.6), the generic `fs::copy` (no `fclonefileat` or copyfile state queries). |
| 0004 | Building a PowerPC-hosted rustc from a modern Mac: `rustc_llvm` links GCC's libstdc++ and keeps the libstdc++ ABI flag; a cross-compiled host with its own runnable `llvm-config` uses it; the new target is listed as missing from stage0. |
| 0005 | cargo: no Time Machine exclusion key on 10.5 (`CFURLSetResourcePropertyForKey` is 10.6+). |
| 0006 | Vendored crates, as made by `scripts/vendor-fixes.py`: `object` (big-endian Mach-O relocations were encoded wrong), `ar_archive_writer` (big-endian archive symbol table), `libc` (PowerPC machine context), `psm` (Mach-O PowerPC assembly), `objc2`/`objc2-encode` (`_stret` sends, 16-byte `long double`), `ctrlc` (no libdispatch), `curl` (no named constructor symbol), `libgit2-sys` (TLS via OpenSSL), `os_info` (`sw_vers`), `cargo-util`. |

## Building

Everything is cross-built on a modern Mac; links run on the PowerPC Mac over
ssh (there is no PowerPC Mach-O linker for modern macOS).

On the PowerPC Mac: MacPorts with `gcc15`, `legacy-support`, `curl`,
`openssl3`, and `llvm-22` from ppc-ports.

On the build Mac:

1. Build rustc's LLVM from the fork (branch `darwin-ppc-22`):
   `scripts/build-llvm-for-rustc.sh ~/src/llvm-project ~/rustllvm-22`
2. Copy the PowerPC Mac's `/opt/local/libexec/llvm-22/include` and
   `lib/libLLVM.dylib` (as `libLLVM-22.dylib`) to `~/ppc-llvm-22`
   (`PPC_LLVM_LOCAL_COPY`), and its OpenSSL 3 headers and libraries plus
   MacPorts' `libcurl` to a directory with `include/` and `lib/` (`PPC_DEPS`).
3. Extract `rustc-1.100.1-src.tar.xz` under your home directory and apply the
   series: `git init -q && git add -A && git commit -qm base && git am patches/rust-1.100.1/*.patch`
4. `HOST_LLVM_CONFIG=~/rustllvm-22/bin/llvm-config PPC_CC=... PPC_CXX=... scripts/configure.sh rustc-1.100.1-src`
   (`PPC_CC`/`PPC_CXX`: the Darwin PowerPC clang with the 10.5 SDK and GCC 15's
   libstdc++, see llvm-darwin-ppc)
5. `PPC_LINK_HOST=your-ppc-mac PPC_DEPS=... scripts/build.sh rustc-1.100.1-src`
6. `PPC_LINK_HOST=your-ppc-mac scripts/package-release.sh rustc-1.100.1-src 1`
   cuts the release archive (on the PowerPC Mac, in `~/rust-release`).

`ppc-remote-cc` is the linker for the PowerPC target: it copies the link's
inputs to the PowerPC Mac (`PPC_LINK_MIRROR`, default `/tmp/ppc-rmirror`), links
there with `gcc-mp-15`, and copies the output back. `ppc-llvm-config` answers
rustc's `llvm-config` questions for the PowerPC Mac's LLVM.

### A newer Rust

Apply 0001-0005 (most hunks carry over; fix the rest by hand), then run
`scripts/vendor-fixes.py rustc-X.Y.Z-src`: it applies the vendored-crate fixes
to every crate version the release ships, updates their checksums, and reports
anything it could not place.

## Licence

Rust is dual-licensed under the MIT and Apache-2.0 licences (`LICENSE-MIT`,
`LICENSE-APACHE`); the patches and scripts here are offered under the same terms.

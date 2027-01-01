# rust-darwin-ppc

Rust for **Mac OS X 10.5 Leopard on PowerPC** (G4 and G5): a new
`powerpc-apple-darwin` target, and `rustc` and `cargo` that run on the PowerPC
Mac itself.

| Rust | Patches | Release | State |
|---|---|---|---|
| 1.100.1 | `patches/rust-1.100.1/` (15) | `rust-1.100.1-ppc7` | std, rustc and cargo build and run on a G5 (10.5.8); C ABI as GCC's |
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
  working `rg` (16.0.0 in about 7 minutes).
- **C interoperability**: calls between Rust and C built by GCC 15, with
  structs passed and returned by value both ways, and `repr(C)` sizes and
  offsets, match GCC on Mac OS X; alignments match clang's (so bindgen's layout
  tests pass). Not handled: the power alignment rule in unions.
- **64-bit atomics** (`AtomicU64`, since build 5): 32-bit PowerPC has no 64-bit
  atomic instructions, so they are calls into GCC 15's `libatomic`, which uses a
  lock: correct within a program, not lock-free (so not for signal handlers or
  memory shared between processes). Many crates take `AtomicU64` for granted.
- **`bool` in C**: C's `bool` is 4 bytes on PowerPC Mac OS X, Rust's is 1, so a
  `repr(C)` struct with `bool` fields has two layouts. The ppc-ports `cargo`
  compiles crates' C code with GCC's `-mone-byte-bool`, so it matches Rust.
- **C++ built by GCC**: Rust programs link GCC 15's `libgcc_s.1.1` (emulated
  thread-local storage) and `libatomic`, so crates that link MacPorts' LLVM or
  MLIR statically (`llvm-sys`, `mlir-sys`) work: the Vx compiler builds and
  runs its programs.

## Crates that need a fix: rustc-ppc-fixup

Some common crates do not know this target yet. Upstream `libc` has no machine
context type for 32-bit PowerPC Mac OS X (since about 0.2.17x its macOS code
needs one per architecture: ``cannot find type `mcontext_t` ``. Upstream
declined it, rust-lang/libc#5863: libc only supports targets rustc has), `psm` has no Mach-O assembly for it, a few crates
call APIs newer than 10.5, and `cc` (with `mlir-sys` and `tblgen`) would link
C++ against libc++, which 10.5 does not have (its C++ runtime is GCC's libstdc++),
and `native-tls` would use Security framework calls from 10.6 and later (on
PowerPC it takes its OpenSSL backend, as on other Unixes). Others: `objc` 0.2
(no PowerPC message sends), `core-graphics-types`, `serial2`, `sysinfo`, `fsevent-sys`.

`scripts/rustc-ppc-fixup` holds those fixes, each behind
`cfg(target_arch = "powerpc")`, and applies them two ways:

- as cargo's `RUSTC_WRAPPER` (the ppc-ports `cargo` sets it): before rustc
  compiles one of these crates, or its build script, the fix is made to that
  copy of the crate in place (crates.io, vendored or git), and rustc runs
  unchanged. Lock files are left alone, so `--frozen` and vendored builds work.
- `rustc-ppc-fixup --fix-vendor DIR`: fixes every crate under a `vendor/`
  directory, such as a Rust source tree's.

It is Perl, so it runs with Leopard's own `/usr/bin/perl` (5.8.8). Fixes that
change a crate's dependencies (such as native-tls's) only count before cargo
reads the manifests: the ppc-ports `cargo` runs `--fix-vendor` over vendored and
already-extracted crates first.

## The patches (1.100.1)

| | |
|---|---|
| 0001 | `rustc_target`: the `powerpc-apple-darwin` target. Plain 32-bit PowerPC CPU, 10.5 minimum deployment target, no thread-local variables (TLV is 10.7+; std uses pthread keys), 32-bit atomics, links MacPorts' legacy-support (libc functions newer than 10.5). |
| 0002 | `rustc_codegen_ssa`: PowerPC Mach-O linking (`ppc` for ld64, Mach-O relocations for the exported-symbols helper, no `LC_BUILD_VERSION`), crate metadata in `__DATA,__rustc` because **ld64-97 silently drops sections whose names start with a dot**, and the 10.5 SDK path (10.5's `xcrun` has no `--show-sdk-path`). |
| 0003 | std, unwind: Mach thread port as thread id, pthread parker (no libdispatch), `/dev/urandom` (no `CCRandomGenerateBytes`), unwinder from `libgcc_s`, `realpath` into a buffer (NULL allocates only from 10.6), the generic `fs::copy` (no `fclonefileat` or copyfile state queries). |
| 0004 | Building a PowerPC-hosted rustc from a modern Mac: `rustc_llvm` links GCC's libstdc++ and keeps the libstdc++ ABI flag; a cross-compiled host with its own runnable `llvm-config` uses it; the new target is listed as missing from stage0. |
| 0005 | cargo: no Time Machine exclusion key on 10.5 (`CFURLSetResourcePropertyForKey` is 10.6+). |
| 0006 | Vendored crates, as made by `scripts/vendor-fixes.py` (since replaced by `rustc-ppc-fixup --fix-vendor`): `object` (big-endian Mach-O relocations were encoded wrong), `ar_archive_writer` (big-endian archive symbol table), `libc` (PowerPC machine context), `psm` (Mach-O PowerPC assembly), `objc2`/`objc2-encode` (`_stret` sends, 16-byte `long double`), `ctrlc` (no libdispatch), `curl` (no named constructor symbol), `libgit2-sys` (TLS via OpenSSL), `os_info` (`sw_vers`), `cargo-util`. |
| 0007 | Rust programs unwind with Mac OS X 10.5's own `/usr/lib/libgcc_s.1.dylib`, linked by path: `-lgcc_s.1` found GCC 15's newer one first, whose unwinder crashed taking backtraces. |
| 0008 | The Mac OS X C ABI: aggregates are passed by value (in GPRs, then the parameter area) instead of the 32-bit SysV pointer to a copy; `repr(C)` structs follow the power alignment rule (`TargetDataLayout::power_alignment`); `-Ldir`/`-Fdir` as one argument, which ld64-97 needs through Apple's GCC 4.0. |
| 0009 | Vendored crates refreshed with `rustc-ppc-fixup --fix-vendor` (`psm` assembly that Leopard's own assembler takes too). |
| 0010 | The power alignment rule as clang models it: such a struct keeps alignment 4 and has its size rounded up to 8 (GCC's sizes and offsets, clang's alignment); arrays of them carry it too. Replaces 0008's 8-byte alignment. |
| 0011 | Link GCC 15's `libgcc_s.1.1` and `libatomic` after the system's `libgcc_s` (no unwinder in either). |
| 0012 | 64-bit atomics through `libatomic` (`max_atomic_width` 64). |
| 0014 | Frameworks that 10.5 keeps inside an umbrella (CoreGraphics, CoreText, ImageIO in ApplicationServices; CFNetwork, LaunchServices in CoreServices; HIToolbox in Carbon) are linked through the umbrella, which Leopard's ld64 requires. |
| 0015 | cargo: `cargo run` on 10.5, which refuses `exec` in a process with more than one thread: the program runs as a child and cargo leaves with its status. |
| 0013 | Unwind with MacPorts' `libunwind` instead of 0007's system `libgcc_s`: a `DYLD_LIBRARY_PATH` holding GCC's libraries (some MacPorts ports set one) swaps the system `libgcc_s` for GCC 15's by file name, whose unwinder crashes on Rust frames. |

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
6. `PPC_LINK_HOST=your-ppc-mac scripts/package-release.sh rustc-1.100.1-src 7`
   cuts the release archive (on the PowerPC Mac, in `~/rust-release`).

`ppc-remote-cc` is the linker for the PowerPC target: it copies the link's
inputs to the PowerPC Mac (`PPC_LINK_MIRROR`, default `/tmp/ppc-rmirror`), links
there with `gcc-mp-15`, and copies the output back. `ppc-llvm-config` answers
rustc's `llvm-config` questions for the PowerPC Mac's LLVM.

### A newer Rust

Apply 0001-0005, 0008 and 0010-0015 (most hunks carry over; fix the rest by hand),
then run `scripts/rustc-ppc-fixup --fix-vendor rustc-X.Y.Z-src/vendor`: it
applies the crate fixes to every crate version the release ships, updates their
checksums, and lists what it changed (`CARGO_PPC_FIXUP_VERBOSE=1` also names
fixes that no longer find their place, often because a crate no longer needs
them).

## Licence

Rust is dual-licensed under the MIT and Apache-2.0 licences (`LICENSE-MIT`,
`LICENSE-APACHE`); the patches and scripts here are offered under the same terms.

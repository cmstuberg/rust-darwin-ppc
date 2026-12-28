# Pull request to rust-lang/libc

Branch: `cmstuberg:apple-powerpc-mcontext` (commit 9005813), base `rust-lang/libc:main`.

**Title:** apple: add `mcontext_t` for 32-bit PowerPC

**Body:**

## Description

Adds the machine context definitions for 32-bit PowerPC on Apple platforms (Mac OS X 10.5 Leopard, `powerpc-apple-darwin`), from XNU's 10.5.8 headers ([`bsd/ppc/_structs.h`](https://github.com/apple-oss-distributions/xnu/blob/xnu-1228.15.4/bsd/ppc/_structs.h), [`osfmk/mach/ppc/_structs.h`](https://github.com/apple-oss-distributions/xnu/blob/xnu-1228.15.4/osfmk/mach/ppc/_structs.h)).

Without them the crate does not build for that target: `ucontext_t` refers to `mcontext_t`, which `machine/_mcontext.rs` defines only for x86 and ARM (``cannot find type `mcontext_t` in this scope``).

The floating-point registers are `u64` bit patterns rather than `f64`, so the structs stay `Eq`/`Hash` under `extra_traits`.

`powerpc-apple-darwin` is not a rustc target upstream; it is maintained out of tree in https://github.com/cmstuberg/rust-darwin-ppc (LLVM's PowerPC Darwin support restored in https://github.com/cmstuberg/llvm-darwin-ppc). Everything here is behind `target_arch = "powerpc"` on Apple, so no existing target changes.

## Checklist

- [ ] Relevant tests in `libc-test/semver` have been updated — not done: `apple.txt` is shared by all Apple targets, and these types exist only on PowerPC. Happy to add them somewhere arch-specific if there is a preferred place.
- [x] Commit messages permalink to headers for added or changed API
- [x] Placeholder or unstable values like `*LAST` or `*MAX` have the standard doc comment (none added)
- [ ] Tested locally (`cargo test -p libc-test --target mytarget`) — not run (the target is out of tree). Tested on a Power Mac G5 with Mac OS X 10.5.8 instead: std, rustc and cargo for `powerpc-apple-darwin` build against this, and crates using it (ripgrep 16) build and run there.

@rustbot label +stable-nominated

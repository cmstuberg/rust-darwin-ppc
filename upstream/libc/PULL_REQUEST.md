# Pull request to rust-lang/libc (draft, not submitted)

**Title:** apple: add `mcontext_t` for 32-bit PowerPC

**Base:** `main` (then backport to `libc-0.2`)

**Body:**

This adds the machine context definitions for 32-bit PowerPC on Apple
platforms (Mac OS X 10.5 Leopard, `powerpc-apple-darwin`), taken from the
Mac OS X 10.5 SDK (`ppc/_structs.h`, `mach/ppc/_structs.h`).

Without them, the crate fails to build for that target: `ucontext_t` refers to
`mcontext_t`, which `machine/_mcontext.rs` only defines for x86 and ARM
(`cannot find type mcontext_t in this scope`).

- `__darwin_ppc_exception_state`, `__darwin_ppc_thread_state`,
  `__darwin_ppc_float_state`, `__darwin_ppc_vector_state` and
  `__darwin_mcontext`, with `mcontext_t = *mut __darwin_mcontext`, as in the
  SDK's UNIX03 (`__DARWIN_UNIX03`) definitions.
- The floating-point registers are kept as `u64` bit patterns rather than
  `f64`, so the structs stay `Eq`/`Hash` under `extra_traits`.

`powerpc-apple-darwin` is not a target in rustc itself: it lives out of tree
(https://github.com/cmstuberg/rust-darwin-ppc, with LLVM's PowerPC Darwin
support restored in https://github.com/cmstuberg/llvm-darwin-ppc). Everything
is behind `target_arch = "powerpc"` on Apple, so no existing target changes.
Tested on a Power Mac G5 with Mac OS X 10.5.8: std, rustc and cargo, and crates
using this libc (ripgrep 16) build and run.

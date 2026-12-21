#include "psm.h"
/* 32-bit PowerPC, Mach-O (Mac OS X 10.5). Same code as powerpc32.s; Darwin's
   ABI also passes arguments in 3-6 and keeps the back chain at 0(1). */

.text
.globl _rust_psm_stack_direction
.p2align 2
_rust_psm_stack_direction:
/* extern "C" fn() -> u8 */
.cfi_startproc
    li 3, STACK_DIRECTION_DESCENDING
    blr
.cfi_endproc


.globl _rust_psm_stack_pointer
.p2align 2
_rust_psm_stack_pointer:
/* extern "C" fn() -> *mut u8 */
.cfi_startproc
    mr 3, 1
    blr
.cfi_endproc


.globl _rust_psm_replace_stack
.p2align 2
_rust_psm_replace_stack:
/* extern "C" fn(3: usize, 4: extern "C" fn(usize), 5: *mut u8) */
.cfi_startproc
    addi 5, 5, -16
    mr 1, 5
    mtctr 4
    bctr
.cfi_endproc


.globl _rust_psm_on_stack
.p2align 2
_rust_psm_on_stack:
/* extern "C" fn(3: usize, 4: usize, 5: extern "C" fn(usize, usize), 6: *mut u8) */
.cfi_startproc
    mflr 0
    stw 0, -24(6)
    sub 6, 6, 1
    addi 6, 6, -32
    stwux 1, 1, 6
    .cfi_def_cfa 1, 32
    .cfi_offset 1, -32
    .cfi_offset 65, -24
    mtctr 5
    bctrl
    lwz 0, 8(1)
    mtlr 0
    .cfi_restore 65
    lwz 1, 0(1)
    .cfi_restore 1
    blr
.cfi_endproc

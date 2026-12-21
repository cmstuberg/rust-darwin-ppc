#!/usr/bin/env python3
"""vendor-fixes.py RUST_SRC: apply the Mac OS X 10.5 PowerPC fixes to the vendored
crates of a Rust source tree, in every version present, and update their
.cargo-checksum.json. Reports what it changed, and what no longer needs it.
(Cargo never rebuilds an edited vendored crate in an existing build directory:
apply this before the first build, or delete that crate's build artifacts.)"""
import glob, hashlib, json, os, sys

V = os.path.join(sys.argv[1], "vendor")
changed = {}

def edit(crate_dir, rel, old, new, required=True):
    p = os.path.join(crate_dir, rel)
    if not os.path.exists(p):
        return False
    s = open(p).read()
    if new in s:                          # already applied: keep its checksum current
        changed.setdefault(crate_dir, set()).add(rel)
        return False
    if s.count(old) != 1:
        if required:
            print("  ?? %s: pattern not found in %s" % (os.path.basename(crate_dir), rel))
        return False
    open(p, "w").write(s.replace(old, new))
    changed.setdefault(crate_dir, set()).add(rel)
    return True

def write(crate_dir, rel, text):
    p = os.path.join(crate_dir, rel)
    if os.path.exists(p) and open(p).read() == text:
        changed.setdefault(crate_dir, set()).add(rel)
        return
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write(text)
    changed.setdefault(crate_dir, set()).add(rel)

def crates(pattern):
    return sorted(glob.glob(os.path.join(V, pattern)))

# object: big-endian Mach-O relocations had r_symbolnum shifted the wrong way
for d in crates("object-0.*"):
    edit(d, "src/macho.rs", "                self.r_symbolnum >> 8\n",
         "                (self.r_symbolnum & 0x00ff_ffff) << 8\n")

# libc: mcontext_t for 32-bit PowerPC Apple (10.5 SDK layout)
PPC_MCONTEXT = '''//! Header: `ppc/_structs.h` and `mach/ppc/_structs.h` (Mac OS X 10.5 SDK, 32-bit)

s! {
    pub struct __darwin_ppc_exception_state {
        pub __dar: crate::c_ulong,
        pub __dsisr: crate::c_ulong,
        pub __exception: crate::c_ulong,
        pub __pad0: crate::c_ulong,
        pub __pad1: [crate::c_ulong; 4],
    }

    pub struct __darwin_ppc_thread_state {
        pub __srr0: crate::c_uint,
        pub __srr1: crate::c_uint,
        pub __r: [crate::c_uint; 32],
        pub __cr: crate::c_uint,
        pub __xer: crate::c_uint,
        pub __lr: crate::c_uint,
        pub __ctr: crate::c_uint,
        pub __mq: crate::c_uint,
        pub __vrsave: crate::c_uint,
    }

    pub struct __darwin_ppc_float_state {
        /// The 32 FPRs as raw IEEE 754 bit patterns (keeps the struct `Eq`/`Hash`).
        pub __fpregs: [u64; 32],
        pub __fpscr_pad: crate::c_uint,
        pub __fpscr: crate::c_uint,
    }

    pub struct __darwin_ppc_vector_state {
        pub __save_vr: [[crate::c_ulong; 4]; 32],
        pub __save_vscr: [crate::c_ulong; 4],
        pub __save_pad5: [crate::c_uint; 4],
        pub __save_vrvalid: crate::c_uint,
        pub __save_pad6: [crate::c_uint; 7],
    }

    pub struct __darwin_mcontext {
        pub __es: __darwin_ppc_exception_state,
        pub __ss: __darwin_ppc_thread_state,
        pub __fs: __darwin_ppc_float_state,
        pub __vs: __darwin_ppc_vector_state,
    }
}

pub type mcontext_t = *mut __darwin_mcontext;
'''
for d in crates("libc-0.2.*"):
    if not os.path.isdir(os.path.join(d, "src/new/apple/xnu")):
        continue
    edit(d, "src/new/apple/xnu/mod.rs", "pub(crate) mod mach;",
         '/// Directory: `ppc/` (Mac OS X 10.5 and earlier)\n#[cfg(target_arch = "powerpc")]\n'
         'pub(crate) mod ppc {\n    pub(crate) mod _mcontext;\n}\n\npub(crate) mod mach;')
    edit(d, "src/new/apple/xnu/machine/_mcontext.rs",
         '        pub use crate::arm::_mcontext::*;\n    } else {',
         '        pub use crate::arm::_mcontext::*;\n    } else if #[cfg(target_arch = "powerpc")] {\n'
         '        pub use crate::ppc::_mcontext::*;\n    } else {')
    write(d, "src/new/apple/xnu/ppc/_mcontext.rs", PPC_MCONTEXT)

# ar_archive_writer: big-endian BSD symbol table for big-endian Mach-O members
for d in crates("ar_archive_writer-*"):
    rel = "src/archive_writer.rs"
    edit(d, rel, "use crate::math_extras::align_to_power_of2;\n",
         "use crate::math_extras::align_to_power_of2;\n\nthread_local! {\n"
         "    /// The BSD/Darwin symbol table is little-endian on today's Macs, but an\n"
         "    /// archive of big-endian (PowerPC) Mach-O objects needs it big-endian, as\n"
         "    /// Apple's ranlib writes it and ld64 on Mac OS X 10.5 reads it.\n"
         "    static BSD_BIG_ENDIAN: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };\n}\n\n"
         "struct BsdEndianGuard;\nimpl Drop for BsdEndianGuard {\n    fn drop(&mut self) {\n"
         "        BSD_BIG_ENDIAN.with(|c| c.set(false));\n    }\n}\n\n"
         "fn bsd_little_endian(kind: ArchiveKind) -> bool {\n"
         "    is_bsd_like(kind) && !BSD_BIG_ENDIAN.with(|c| c.get())\n}\n")
    edit(d, rel, "        w.write_all(&if is_bsd_like(kind) {\n            u64::to_le_bytes(val)",
         "        w.write_all(&if bsd_little_endian(kind) {\n            u64::to_le_bytes(val)")
    edit(d, rel, "        w.write_all(&if is_bsd_like(kind) {\n            u32::to_le_bytes(u32::try_from(val).unwrap())",
         "        w.write_all(&if bsd_little_endian(kind) {\n            u32::to_le_bytes(u32::try_from(val).unwrap())")
    edit(d, rel, '        "Only the gnu format has a thin mode"\n    );\n',
         '        "Only the gnu format has a thin mode"\n    );\n\n'
         "    let big_endian_macho = is_darwin(kind)\n        && new_members.iter().any(|m| {\n"
         "            let b = (*m.buf).as_ref();\n"
         "            b.starts_with(&[0xFE, 0xED, 0xFA, 0xCE]) || b.starts_with(&[0xFE, 0xED, 0xFA, 0xCF])\n"
         "        });\n    BSD_BIG_ENDIAN.with(|c| c.set(big_endian_macho));\n"
         "    let _bsd_endian_guard = BsdEndianGuard;\n")

# psm: Mach-O assembly for 32-bit PowerPC
PSM_ASM = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "psm-powerpc32_darwin.s")).read()
for d in crates("psm-0.1.*"):
    write(d, "src/arch/powerpc32_darwin.s", PSM_ASM)
    edit(d, "build.rs", '        ("powerpc", _, _, _) => Some(("src/arch/powerpc32.s", true)),',
         '        ("powerpc", _, "macos", _) => Some(("src/arch/powerpc32_darwin.s", true)),\n'
         '        ("powerpc", _, _, _) => Some(("src/arch/powerpc32.s", true)),')

# objc2-encode: long double is 16 bytes (IBM double-double) on PowerPC Darwin
for d in crates("objc2-encode-*"):
    edit(d, "src/helper.rs",
         '                all(target_arch = "aarch64", not(target_vendor = "apple")),\n            ))]\n            Self::LongDouble => Some(16),',
         '                all(target_arch = "aarch64", not(target_vendor = "apple")),\n'
         '                // PowerPC Mac OS X: 128-bit IBM double-double.\n'
         '                all(target_arch = "powerpc", target_vendor = "apple"),\n            ))]\n            Self::LongDouble => Some(16),')

# objc2: struct returns use the _stret sends on PowerPC Darwin
STRET = '''    #[cfg(target_arch = "powerpc")]
    /// 32-bit PowerPC Darwin returns every aggregate through a hidden pointer
    /// (stret); scalars, including `long long` and floating point, come back
    /// in registers.
    unsafe impl<T: EncodeReturn> MsgSendFn for T {
        const MSG_SEND: Imp = {
            if let Encoding::Struct(..) | Encoding::Union(..) | Encoding::Array(..) =
                T::ENCODING_RETURN
            {
                ffi::objc_msgSend_stret
            } else {
                ffi::objc_msgSend
            }
        };
        const MSG_SEND_SUPER: Imp = {
            if let Encoding::Struct(..) | Encoding::Union(..) | Encoding::Array(..) =
                T::ENCODING_RETURN
            {
                ffi::objc_msgSendSuper_stret
            } else {
                ffi::objc_msgSendSuper
            }
        };
    }

'''
for d in crates("objc2-0.*"):
    edit(d, "src/runtime/message_receiver.rs",
         '    #[cfg(target_arch = "x86_64")]\n    /// If the size of an object is larger than two eightbytes, it has class',
         STRET + '    #[cfg(target_arch = "x86_64")]\n    /// If the size of an object is larger than two eightbytes, it has class')

# ctrlc: no libdispatch on 10.5 PowerPC, use the generic unix implementation
for d in crates("ctrlc-3.*"):
    edit(d, "Cargo.toml", "[target.'cfg(target_vendor = \"apple\")'.dependencies.dispatch2]",
         "[target.'cfg(all(target_vendor = \"apple\", not(target_arch = \"powerpc\")))'.dependencies.dispatch2]")
    p = os.path.join(d, "src/platform/unix/mod.rs")
    s = open(p).read()
    t = s.replace('#[cfg(not(target_vendor = "apple"))]', '#[cfg(not(all(target_vendor = "apple", not(target_arch = "powerpc"))))]') \
         .replace('#[cfg(target_vendor = "apple")]', '#[cfg(all(target_vendor = "apple", not(target_arch = "powerpc")))]')
    if t != s:
        open(p, "w").write(t)
    if "not(target_arch = \"powerpc\")" in t:
        changed.setdefault(d, set()).update({"src/platform/unix/mod.rs", "Cargo.toml"})

# curl: ld64-97 rejects a named symbol in a constructor section; init on first use
for d in crates("curl-0.4.*"):
    edit(d, "src/lib.rs", '#[cfg_attr(target_os = "macos", link_section = "__DATA,__mod_init_func")]',
         '#[cfg_attr(all(target_os = "macos", not(target_arch = "powerpc")), link_section = "__DATA,__mod_init_func")]\n'
         '// (Mac OS X 10.5 PowerPC: ld64-97 rejects a named symbol in a constructor\n'
         '// section, so there it is a plain static and `init` runs on first use.)')

# libgit2-sys: TLS through OpenSSL on PowerPC (its SecureTransport code needs 10.8)
for d in crates("libgit2-sys-*"):
    edit(d, "build.rs", '        } else if target.contains("apple") {\n            features.push_str("#define GIT_SECURE_TRANSPORT 1\\n");',
         '        } else if target.contains("apple") && !target.starts_with("powerpc") {\n'
         '            // (Mac OS X 10.5 PowerPC lacks the SecureTransport API libgit2 uses,\n'
         '            // 10.8+: it takes the OpenSSL path below.)\n'
         '            features.push_str("#define GIT_SECURE_TRANSPORT 1\\n");')

# os_info: no Foundation on 10.5 (10.10+ API, 10.7 runtime calls): sw_vers
for d in crates("os_info-3.*"):
    if "objc2-foundation" not in open(os.path.join(d, "Cargo.toml")).read():
        continue
    edit(d, "Cargo.toml", "[target.'cfg(target_os = \"macos\")'.dependencies.objc2-foundation]",
         "[target.'cfg(all(target_os = \"macos\", not(target_arch = \"powerpc\")))'.dependencies.objc2-foundation]")
    edit(d, "src/macos/mod.rs", "#[allow(unsafe_code)]\nfn product_version_from_file() -> Option<String> {",
         "// Mac OS X 10.5 (PowerPC) lacks the Foundation API used here (10.10+) and the\n"
         "// Objective-C runtime calls objc2 makes (10.7+): it asks `sw_vers` instead.\n"
         "#[cfg(not(target_arch = \"powerpc\"))]\n#[allow(unsafe_code)]\nfn product_version_from_file() -> Option<String> {")
    edit(d, "src/macos/mod.rs", "fn product_version() -> Option<String> {\n    if let Some(version) = product_version_from_file() {",
         "fn product_version() -> Option<String> {\n    #[cfg(not(target_arch = \"powerpc\"))]\n    if let Some(version) = product_version_from_file() {")

# cargo-util (vendored copy): no CFURLSetResourcePropertyForKey (10.6+)
for d in crates("cargo-util-0.*"):
    p = os.path.join(d, "src/paths.rs"); s = open(p).read()
    for fn in ("exclude_from_time_machine_and_cloud_sync", "exclude_from_time_machine"):
        o1 = '#[cfg(not(target_os = "macos"))]\nfn %s(_: &Path) {}' % fn
        if o1 in s:
            s = s.replace(o1, '// Mac OS X 10.5 (PowerPC) has no CFURLSetResourcePropertyForKey (10.6+).\n'
                              '#[cfg(not(all(target_os = "macos", not(target_arch = "powerpc"))))]\nfn %s(_: &Path) {}' % fn)
            s = s.replace('#[cfg(target_os = "macos")]\n/// Marks files', '#[cfg(all(target_os = "macos", not(target_arch = "powerpc")))]\n/// Marks files')
            open(p, "w").write(s)
            break
    if 'not(target_arch = "powerpc")' in s:
        changed.setdefault(d, set()).add("src/paths.rs")

for d, rels in sorted(changed.items()):
    cj = os.path.join(d, ".cargo-checksum.json")
    if os.path.exists(cj):              # vendored copies carry checksums; crates.io sources do not
        j = json.load(open(cj))
        for rel in rels:
            j["files"][rel] = hashlib.sha256(open(os.path.join(d, rel), "rb").read()).hexdigest()
        json.dump(j, open(cj, "w"))
    print("patched %-32s %s" % (os.path.basename(d), " ".join(sorted(rels))))

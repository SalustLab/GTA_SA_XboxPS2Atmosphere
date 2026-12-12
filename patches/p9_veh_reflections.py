"""P9 hybrid vehicle reflections. Keep Xbox camera-space mapping and use PS2 material lighting."""
import hashlib
import struct
import sys
from pathlib import Path

from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from keystone import KS_ARCH_X86, KS_MODE_32, Ks

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from rev0_map import A, SHA1, XBE, XBES, offset, write_json  # noqa: E402

VA_SPEC_BLOCK = A(0x169059)
VA_SPEC_END = A(0x169083)
VA_ENV1_TFAC = A(0x1691B8)
VA_ENV1_TFAC_END = A(0x1691D7)
VA_ENV2_START = A(0x169432)
VA_ENV2_END = A(0x1695BD)

VA_SPEC_OFF_GLOBAL = A(0x3CA35C)
VA_VEH3_HANDLE = A(0x5F296C)
VA_ONE_F = A(0x39087C)

# NV2A VSH diffuse*0.5 instruction w2 VAs (veh3 ins 15, veh4 ins 19, veh5 ins 15)
VSH_DIFF_W2 = (
    (0x3CA8A4 + 8, "veh3 ins 15 diffuse scale c[32].z -> c[32].y (0.5 -> 1.0)"),
    (0x3CAB0C + 8, "veh4 ins 19 diffuse scale c[32].z -> c[32].y (0.5 -> 1.0)"),
    (0x3CAD84 + 8, "veh5 ins 15 diffuse scale c[32].z -> c[32].y (0.5 -> 1.0)"),
)
W2_ORIG = 0x45541800             # b_swz = 0xAA (zzzz)
W2_NEW = 0x44AA1800              # b_swz = 0x55 (yyyy)

K_ENV = 1.5                      # PS2 192/128
K_SPEC = 0.75 / (0.7 * 0.5)      # ~2.142857f -> c14(0.7) * 0.5 * K_SPEC = 0.75 * spec * lightmult

# Allowed x86 mnemonics (pure scalar SSE + standard x86, XeFu-safe)
ALLOWED_MNEMONICS = {
    "mov", "movzx", "xor", "push", "pop", "call", "jmp", "je", "jne", "ja", "jle",
    "test", "cmp", "ret", "nop",
    "movss", "mulss", "cvtsi2ss", "cvttss2si", "comiss", "movaps", "xorps",
}


def read(xbe, va, n):
    start = offset(xbe, va, n)
    return xbe[start:start + n]


def shader_word(xbe, va):
    # The swizzle has no direct xref. Check the surrounding NV2A instructions
    # against Rev 1 at the displacement of the mapped material global.
    target = VA_SPEC_OFF_GLOBAL + (va - 0x3CA35C)
    reference = read(XBES["rev1"].read_bytes(), va - 40, 80)
    assert xbe.count(reference) == 1 and read(xbe, target - 40, 80) == reference
    return target


def asm(src, va):
    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    enc, _ = ks.asm(src, va)
    return bytes(enc)


def verify_stock(xbe):
    assert hashlib.sha1(xbe).hexdigest() == SHA1, "unexpected default.xbe SHA1"
    cs = Cs(CS_ARCH_X86, CS_MODE_32)

    # Verify spec block 0x169059..0x169083
    ins = list(cs.disasm(read(xbe, VA_SPEC_BLOCK, VA_SPEC_END - VA_SPEC_BLOCK), VA_SPEC_BLOCK))
    assert sum(i.size for i in ins) == VA_SPEC_END - VA_SPEC_BLOCK
    assert ins[0].mnemonic == "movss" and "ebp - 0x10" in ins[0].op_str
    assert any(i.mnemonic == "mov" and f"{VA_VEH3_HANDLE:#x}" in i.op_str for i in ins)

    # Verify env1 tfactor block 0x1691b8..0x1691d7
    ins = list(cs.disasm(read(xbe, VA_ENV1_TFAC, VA_ENV1_TFAC_END - VA_ENV1_TFAC), VA_ENV1_TFAC))
    assert sum(i.size for i in ins) == VA_ENV1_TFAC_END - VA_ENV1_TFAC
    assert ins[0].mnemonic == "movss" and "ebp - 0x10" in ins[0].op_str
    assert any(i.mnemonic == "mulss" and f"{A(0x391114):#x}" in i.op_str for i in ins)

    # Verify env2 block 0x169432..0x1695bd
    ins = list(cs.disasm(read(xbe, VA_ENV2_START, VA_ENV2_END - VA_ENV2_START), VA_ENV2_START))
    assert sum(i.size for i in ins) == VA_ENV2_END - VA_ENV2_START
    assert ins[0].mnemonic == "movss" and "ebp - 0x10" in ins[0].op_str
    assert any(i.mnemonic == "mulss" and f"{A(0x390de0):#x}" in i.op_str for i in ins)

    # Verify veh3/4/5 diffuse*0.5 w2 dwords
    for va, _ in VSH_DIFF_W2:
        w2, = struct.unpack("<I", read(xbe, shader_word(xbe, va), 4))
        assert w2 == W2_ORIG, f"{va:#x}: got {w2:#x}, expected {W2_ORIG:#x}"


def build(xbe):
    verify_stock(xbe)

    redir = asm(f"mov byte ptr [ebp - 2], 0; jmp {VA_ENV1_TFAC:#x}", VA_ENV2_START)
    assert len(redir) == 9, len(redir)

    # Align constants to 4 bytes after redir
    pos = VA_ENV2_START + len(redir)
    pad0 = (4 - (pos & 3)) & 3
    data_va = pos + pad0

    va_k_env = data_va
    va_k_spec = data_va + 4
    const_blob = struct.pack("<2f", K_ENV, K_SPEC)
    va_h_env = data_va + len(const_blob)
    h_env = asm(
        f"movzx eax, byte ptr [esi + 4];"
        f"cvtsi2ss xmm0, eax;"
        f"mulss xmm0, dword ptr [ebp - 0x10];"
        f"mulss xmm0, dword ptr [{va_k_env:#x}];"
        f"cvttss2si eax, xmm0;"
        f"cmp eax, 0xff;"
        f"jle env_ok;"
        f"mov eax, 0xff;"
        f"env_ok: ret",
        va_h_env,
    )

    va_h_spec = va_h_env + len(h_env)
    h_spec = asm(
        f"mov eax, dword ptr [{VA_SPEC_OFF_GLOBAL:#x}];"
        f"mov eax, dword ptr [edi + eax];"
        f"test eax, eax;"
        f"je no_spec;"
        f"movss xmm0, dword ptr [eax];"
        f"mulss xmm0, dword ptr [ebp - 0x10];"
        f"mulss xmm0, dword ptr [{va_k_spec:#x}];"
        f"movss xmm1, dword ptr [{VA_ONE_F:#x}];"
        f"comiss xmm1, xmm0;"
        f"ja store_spec;"
        f"movaps xmm0, xmm1;"
        f"jmp store_spec;"
        f"no_spec: xorps xmm0, xmm0;"
        f"store_spec: movss dword ptr [ebp - 0x18], xmm0;"
        f"mov ecx, dword ptr [{VA_VEH3_HANDLE:#x}];"
        f"xor eax, eax;"
        f"ret",
        va_h_spec,
    )

    cave_body = redir + (b"\x90" * pad0) + const_blob + h_env + h_spec
    cave_room = VA_ENV2_END - VA_ENV2_START
    assert len(cave_body) <= cave_room, (len(cave_body), cave_room)
    cave_full = cave_body + b"\x90" * (cave_room - len(cave_body))

    # Build hook patches
    spec_hook = asm(f"call {va_h_spec:#x}", VA_SPEC_BLOCK)
    spec_hook += b"\x90" * ((VA_SPEC_END - VA_SPEC_BLOCK) - len(spec_hook))

    env1_hook = asm(f"pop ecx; pop ecx; call {va_h_env:#x}", VA_ENV1_TFAC)
    env1_hook += b"\x90" * ((VA_ENV1_TFAC_END - VA_ENV1_TFAC) - len(env1_hook))

    patches = []

    def add_patch(va, new_bytes, note):
        orig = read(xbe, va, len(new_bytes))
        patches.append({
            "va": f"{va:#x}",
            "orig_sha1": hashlib.sha1(orig).hexdigest(),
            "new": new_bytes.hex(),
            "note": note,
        })

    add_patch(VA_SPEC_BLOCK, spec_hook, "Per-material specData->specularity calibrated to PS2 0.75*spec*lightmult")
    add_patch(VA_ENV1_TFAC, env1_hook, "Per-material envData->shininess (1.5*shininess*lightmult) for EnvMap1/2")
    add_patch(VA_ENV2_START, cave_full, "EnvMap2 additive reuse (MULTIPLYADD) + scalar-SSE reflection helpers")

    for va, note in VSH_DIFF_W2:
        add_patch(shader_word(xbe, va), struct.pack("<I", W2_NEW), note)

    # Return metadata for selftest verification too
    code_regions = [
        ("env2_redir", VA_ENV2_START, redir),
        ("h_env", va_h_env, h_env),
        ("h_spec", va_h_spec, h_spec),
        ("spec_hook", VA_SPEC_BLOCK, spec_hook),
        ("env1_hook", VA_ENV1_TFAC, env1_hook),
    ]
    doc = {
        "name": "P9 Hybrid vehicle reflections",
        "patches": patches,
    }
    return doc, code_regions


def audit_code_regions(code_regions):
    cs = Cs(CS_ARCH_X86, CS_MODE_32)
    cs.detail = True
    for name, va, blob in code_regions:
        # EU Rev 1 references 0x5f29cc. Only an opcode can be INT3.
        ins = list(cs.disasm(blob, va))
        assert all(i.mnemonic != "int3" for i in ins)
        assert sum(i.size for i in ins) == len(blob), f"{name}: incomplete disassembly"
        for i in ins:
            _, writes = i.regs_access()
            assert not {"ebx", "ebp", "edi", "esi", "edx"} & {i.reg_name(r) for r in writes}
            if name.startswith("h_"):
                assert "ecx" not in i.op_str or name == "h_spec" and i.mnemonic == "mov"
            assert i.mnemonic in ALLOWED_MNEMONICS, f"{name} @ {i.address:#x}: disallowed mnemonic {i.mnemonic} {i.op_str}"
            assert "xmm2" not in i.op_str, f"{name} @ {i.address:#x}: forbidden xmm2 in {i.mnemonic} {i.op_str}"


def main():
    doc, regions = build(XBE.read_bytes())
    audit_code_regions(regions)
    if "--selftest" in sys.argv:
        print(f"P9 OK ({len(doc['patches'])} edits)")
    else:
        print(write_json(__file__, doc))


if __name__ == "__main__":
    main()

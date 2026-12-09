"""P4 v2 - PS2 building lighting (PLAN §9 P4, H5; findings 2026-09-24 "Phase 5", "P4 v2 step 1/2", 2026-12-07 "Xbox 360 XeFu").

Xbox building vertex shaders (decoded, blobs 0x3C9B18..0x3CA270):
  DN blobs 0x3C9B18/0x3C9C00/0x3C9DA8/0x3C9E90:  oD0.rgb = (night*c23.x + day*c23.y)*c20 + c15*c21
  other 4 building blobs:                         oD0.rgb = prelight*c20 + c15*c21        (no c23)
  c20 = matCol*surfDiff, c21 = matCol*surfAmb, c15 = ambient light (<= 1), c23 = (b, 1-b) with b = DN balance.
PS2 fit (Grove St sweeps, PS2 display chain removed with ps2disp.disp):
  PS2 ~ G*day*(1-b) + N*night*b + KA*ambient   (KA/G ~ 2: SkyGfx's x255/128 ambient times a common ~0.9)

P4 v2 edits, all in place (pure scalar SSE — movss/comiss/mulss/subss/movaps only, no packed SSE, xmm2, or int3:
eliminated the Xbox 360 XeFu crash on the Ryder cutscene at RwFrameGetLTM 0x299EB0 with 1.0f [C];
packed SSE translation in XeFu is the leading hypothesis [S], not isolated individually by ablation):
  c15 (ambient) - the three 86-byte clamp blocks: c15 = min(pAmbient, 1) * (KA, KA, KA, 1)   (w kept: vehicles read c15.w)
    0x166D91  setup 0x166C70 (building DN pipe, VS [0x5F291C])                   -> always; tail holds (N, G, KA)
    0x167700  setup 0x1675DF (building DN pipe 0x53F20096, VS [0x5F2928])        -> always; tail holds c23 scalar helper
    0x16A30A  setup 0x16A1E5, shared with the vehicle/unlit pipes (VS [0x5F2960], [0x5F2984])
              -> only when RW's current VS [0x3D4750] is a building one ([0x5F2934] / [0x5F2940])
  c23 (DN weights) - 0x166E4C / 0x1677BB (41 B each): c23 = (b, 1-b, 0, 0) * (N, G, 0, 0). Only the DN blobs read c23.
A VS operand edit is not possible: each blob's `mov r, c[15]` shares its operand C with a paired ILU `mov oT0, ...`.
Not reproduced: PS2 overbright (the VS output still clamps at 1); G on the 4 non-DN building blobs (needs c20,
whose per-material upload 0x166EE3 is shared with vehicles).
# ponytail: non-DN buildings keep prelight x1; gate c20 on [0x3D4750] if a scene shows the residual.

Usage: py patches/p4_building_ambient.py [--selftest]      -> writes patches/p4_building_ambient.json
"""
import hashlib
import struct
import sys
from pathlib import Path

from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from keystone import KS_ARCH_X86, KS_MODE_32, Ks

G, N, KA = 0.91, 0.80, 1.80                     # findings "P4 v2 step 2"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from rev0_map import XBE, A, write_json  # noqa: E402  (--rev0|--eu1|--eu0: Rev 1 VAs below are mapped)
P_AMBIENT, RW_CUR_VS = A(0x5F4BFC), A(0x3D4750)
BUILDING_VS_SHARED = (A(0x5F2934), A(0x5F2940))      # handles that reach the shared setup 0x16A1E5 from building pipes
BLOCKS = ((A(0x166D91), A(0x166DE7), "+ 0x54", False),   # (start, end, c15 stack disp, shared -> check the VS)
          (A(0x167700), A(0x167756), "+ 0x54", False),
          (A(0x16A30A), A(0x16A360), "- 0x20", True))
C23 = ((A(0x166E4C), A(0x3C9B10)), (A(0x1677BB), A(0x3C9DA4)))    # (site, DN balance global); 41 B, ends at the upload call
C23_LEN = 41
K_N = BLOCKS[0][1] - 12                          # scalar constants (N, G, KA) in the tail of block 0x166D91
K_G = K_N + 4
K_KA = K_N + 8
C23_HELPER = BLOCKS[1][1] - 34                   # 34 B scalar c23 helper in the tail of block 0x167700


def text(xbe, va, n):
    return xbe[va - 0x10000:va - 0x10000 + n]


def stock_ok(xbe, start, end, disp_str):
    """The stock block: mov ecx,[pAmbient]; 4x (movss xmm0,[ecx+0x18+4k]; comiss xmm4,xmm0; movss [slot+4k],xmm0; ja; movss [slot+4k],xmm4)."""
    ins = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(text(xbe, start, end - start), start))
    assert sum(i.size for i in ins) == end - start and len(ins) == 21, hex(start)
    assert (ins[0].mnemonic, ins[0].op_str) == ("mov", f"ecx, dword ptr [{P_AMBIENT:#x}]"), ins[0].op_str
    base = int(disp_str.split()[-1], 16) * (-1 if "-" in disp_str else 1)
    for k in range(4):
        ld, cmp, st, ja, st1 = ins[1 + 5 * k:6 + 5 * k]
        disp = lambda d: f"ebp {'+' if d >= 0 else '-'} {abs(d):#x}"
        assert ld.op_str == f"xmm0, dword ptr [ecx + {0x18 + 4 * k:#x}]" and cmp.op_str == "xmm4, xmm0", hex(ld.address)
        assert st.op_str == f"dword ptr [{disp(base + 4 * k)}], xmm0" and ja.mnemonic == "ja", hex(st.address)
        assert st1.op_str == f"dword ptr [{disp(base + 4 * k)}], xmm4", hex(st1.address)
    nxt = next(Cs(CS_ARCH_X86, CS_MODE_32).disasm(text(xbe, end, 3), end))
    assert (nxt.mnemonic, nxt.op_str) == ("mov", "eax, dword ptr [eax + 4]"), nxt.op_str   # eax = pDirect, kept


def c23_stock_ok(xbe, site, bal):
    """movss xmm0,[bal]; push 0x77; movaps xmm1,xmm4; subss xmm1,xmm0; lea edx,[ebp+0x28]; pop ecx;
    movss [ebp+0x28..0x34], xmm0/xmm1/xmm7/xmm7; then call 0x35D0A0 (SetVertexShaderConstant c23). xmm7 = 0, xmm4 = (1,0,0,0)."""
    ops = [(i.mnemonic, i.op_str) for i in Cs(CS_ARCH_X86, CS_MODE_32).disasm(text(xbe, site, C23_LEN + 5), site)]
    assert ops == [("movss", f"xmm0, dword ptr [{bal:#x}]"), ("push", "0x77"), ("movaps", "xmm1, xmm4"),
                   ("subss", "xmm1, xmm0"), ("lea", "edx, [ebp + 0x28]"), ("pop", "ecx"),
                   ("movss", "dword ptr [ebp + 0x28], xmm0"), ("movss", "dword ptr [ebp + 0x2c], xmm1"),
                   ("movss", "dword ptr [ebp + 0x30], xmm7"), ("movss", "dword ptr [ebp + 0x34], xmm7"),
                   ("call", f"{A(0x35D0A0):#x}")], (hex(site), ops)


def asm(src, va):
    return bytes(Ks(KS_ARCH_X86, KS_MODE_32).asm(src, va)[0])


def build_c23_helper():
    """Shared scalar c23 helper (34 B): xmm0 = b -> [ebp+0x28] = b*N, [ebp+0x2c] = (1-b)*G."""
    src = (f"movaps xmm1, xmm4; subss xmm1, xmm0;"
           f"mulss xmm0, dword ptr [{K_N:#x}]; mulss xmm1, dword ptr [{K_G:#x}];"
           f"movss dword ptr [ebp + 0x28], xmm0; movss dword ptr [ebp + 0x2c], xmm1; ret")
    code = asm(src, C23_HELPER)
    assert len(code) == BLOCKS[1][1] - C23_HELPER, (len(code), BLOCKS[1][1] - C23_HELPER)
    return code


def build(start, end, disp_str, shared):
    if not shared:
        src = (f"mov ecx, dword ptr [{P_AMBIENT:#x}]; xor edx, edx;"
               f"loop_ch: movss xmm0, dword ptr [ecx + edx + 0x18]; comiss xmm4, xmm0; ja clamped; movaps xmm0, xmm4;"
               f"clamped: cmp dl, 12; je store_ch; mulss xmm0, dword ptr [{K_KA:#x}];"
               f"store_ch: movss dword ptr [ebp + edx {disp_str}], xmm0; add edx, 4; cmp dl, 16; jb loop_ch;"
               f"jmp {end:#x}")
    else:
        src = (f"xor ecx, ecx; mov edx, dword ptr [{RW_CUR_VS:#x}];"
               f"cmp edx, dword ptr [{BUILDING_VS_SHARED[0]:#x}]; je is_bldg;"
               f"cmp edx, dword ptr [{BUILDING_VS_SHARED[1]:#x}]; jne not_bldg;"
               f"is_bldg: inc ecx;"
               f"not_bldg: push ecx; mov ecx, dword ptr [{P_AMBIENT:#x}]; xor edx, edx;"
               f"loop_ch: movss xmm0, dword ptr [ecx + edx + 0x18]; comiss xmm4, xmm0; ja clamped; movaps xmm0, xmm4;"
               f"clamped: cmp byte ptr [esp], 0; je store_ch; cmp dl, 12; je store_ch;"
               f"mulss xmm0, dword ptr [{K_KA:#x}];"
               f"store_ch: movss dword ptr [ebp + edx {disp_str}], xmm0; add edx, 4; cmp dl, 16; jb loop_ch;"
               f"pop ecx; jmp {end:#x}")
    code = asm(src, start)
    tail = b""
    if start == BLOCKS[0][0]:
        tail = struct.pack("<3f", N, G, KA)
    elif start == BLOCKS[1][0]:
        tail = build_c23_helper()
    room = (end - start) - len(tail)
    assert len(code) <= room, (hex(start), len(code), room)
    return code + b"\x90" * (room - len(code)) + tail


def build_c23(site, bal):
    src = (f"movss xmm0, dword ptr [{bal:#x}]; call {C23_HELPER:#x};"
           f"movss dword ptr [ebp + 0x30], xmm7; movss dword ptr [ebp + 0x34], xmm7;"
           f"push 0x77; pop ecx; lea edx, [ebp + 0x28]")
    code = asm(src, site)
    assert len(code) <= C23_LEN, (hex(site), len(code))
    return code + b"\x90" * (C23_LEN - len(code))                  # falls through into the upload call


def patches(xbe):
    out = []
    for start, end, disp_str, shared in BLOCKS:
        stock_ok(xbe, start, end, disp_str)
        extra = ""
        if start == BLOCKS[0][0]:
            extra = f"; scalar constants (N,G,KA) at {K_N:#x}"
        elif start == BLOCKS[1][0]:
            extra = f"; scalar c23 helper at {C23_HELPER:#x}"
        out.append({"va": hex(start), "orig_sha1": hashlib.sha1(text(xbe, start, end - start)).hexdigest(),
                    "len": end - start, "new": build(start, end, disp_str, shared).hex(),
                    "note": f"c15 = min(pAmbient,1)*({KA},{KA},{KA},1) (scalar SSE){' if RW VS is a building one' if shared else ''}{extra}"})
    for site, bal in C23:
        c23_stock_ok(xbe, site, bal)
        out.append({"va": hex(site), "orig_sha1": hashlib.sha1(text(xbe, site, C23_LEN)).hexdigest(),
                    "len": C23_LEN, "new": build_c23(site, bal).hex(), "note": f"c23 = (b,1-b,0,0)*({N},{G},0,0) (scalar SSE)"})
    return out


def model(b, day, night, amb):
    """What the patched DN building VS computes (before the [0,1] clamp): numpy-free scalar reference."""
    c23 = (b * N, (1 - b) * G)
    return night * c23[0] + day * c23[1] + min(amb, 1) * KA


def selftest():
    xbe = XBE.read_bytes()
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    es = patches(xbe)
    # Whitelist of allowed instructions (pure scalar SSE + integer control flow + NOP; no packed SSE or int3)
    allowed_block = {"mov", "xor", "cmp", "inc", "add", "push", "pop", "je", "jne", "ja", "jb", "jmp", "nop",
                     "movss", "comiss", "mulss", "movaps"}
    allowed_helper = {"movaps", "subss", "mulss", "movss", "ret"}
    allowed_c23 = {"movss", "call", "push", "pop", "lea", "nop"}
    preserved_regs = ("eax", "ebx", "esi", "edi", "ebp", "xmm5", "xmm6", "xmm7")

    def dst_op(op_str):
        return op_str.split(", ")[0] if op_str else ""

    for (start, end, disp_str, shared), e in zip(BLOCKS, es):
        new = bytes.fromhex(e["new"])
        if start == BLOCKS[0][0]:
            code = new[:K_N - start]
        elif start == BLOCKS[1][0]:
            code = new[:C23_HELPER - start]
        else:
            code = new
        ins = list(md.disasm(code, start))
        assert sum(i.size for i in ins) == len(code), hex(start)
        ops = [(i.mnemonic, i.op_str) for i in ins]
        assert all(m in allowed_block for m, _ in ops), (hex(start), [m for m, _ in ops if m not in allowed_block])
        assert not any("xmm2" in o for _, o in ops), "xmm2 must stay untouched (XeFu compat)"
        assert ("jmp", f"{end:#x}") in ops
        assert ("mulss", f"xmm0, dword ptr [{K_KA:#x}]") in ops
        assert not any((m != "comiss" and dst_op(o) == "xmm4") or dst_op(o) in preserved_regs
                       for m, o in ops), "live regs (eax/ebx/esi/edi/ebp/xmm4-xmm7) must survive"
        assert (("mov", f"edx, dword ptr [{RW_CUR_VS:#x}]") in ops) == shared
        if shared:
            assert ("push", "ecx") in ops and ("pop", "ecx") in ops
    k = bytes.fromhex(es[0]["new"])[K_N - BLOCKS[0][0]:]
    assert struct.unpack("<3f", k) == struct.unpack("<3f", struct.pack("<3f", N, G, KA))
    helper = bytes.fromhex(es[1]["new"])[C23_HELPER - BLOCKS[1][0]:]
    h_ins = list(md.disasm(helper, C23_HELPER))
    assert sum(i.size for i in h_ins) == len(helper) and h_ins[-1].mnemonic == "ret"
    h_ops = [(i.mnemonic, i.op_str) for i in h_ins]
    assert all(m in allowed_helper for m, _ in h_ops), [m for m, _ in h_ops if m not in allowed_helper]
    assert not any("xmm2" in o for _, o in h_ops), "xmm2 must stay untouched in helper"
    assert not any(dst_op(o) in ("xmm4",) + preserved_regs for _, o in h_ops), "helper must preserve live regs"
    for (site, bal), e in zip(C23, es[3:]):
        new = bytes.fromhex(e["new"])
        c23_ins = list(md.disasm(new, site))
        assert sum(i.size for i in c23_ins) == C23_LEN, hex(site)
        ops = [(i.mnemonic, i.op_str) for i in c23_ins]
        assert ops[-1] == ("nop", ""), hex(site)
        assert all(m in allowed_c23 for m, _ in ops), (hex(site), [m for m, _ in ops if m not in allowed_c23])
        assert not any("xmm2" in o for _, o in ops)
        assert ("call", f"{C23_HELPER:#x}") in ops
        assert ("push", "0x77") in ops and ("lea", "edx, [ebp + 0x28]") in ops and ("pop", "ecx") in ops
        assert not any(dst_op(o) in ("xmm4",) + preserved_regs for _, o in ops), "live regs must survive c23"
        assert next(md.disasm(text(xbe, site + C23_LEN, 5), site + C23_LEN)).op_str == f"{A(0x35D0A0):#x}"
    # model: noon (b 0) day-only, night (b 1) night-only, ambient clamp
    assert abs(model(0, 0.5, 0.3, 0) - 0.5 * G) < 1e-9 and abs(model(1, 0.5, 0.3, 0) - 0.3 * N) < 1e-9
    assert abs(model(0, 0, 0, 2.0) - KA) < 1e-9
    print("p4_building_ambient selftest OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
        sys.exit()
    out = {"name": f"P4 v2 PS2 building lighting (c23 x (N {N}, G {G}), c15 x KA {KA}; scalar SSE for XeFu)", "patches": patches(XBE.read_bytes())}
    path = write_json(__file__, out)
    print(f"{len(out['patches'])} blocks; wrote {path.name}")

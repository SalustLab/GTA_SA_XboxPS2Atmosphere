"""P2 - PS2 colour formula, two LINEAR draws from the same framebuffer copy.

  out = clip(fb(+0.25)*2c1) + clip(fb(+0.50)*2c2) * a2

Each offset is absolute in both axes, in texels of the copy raster. Each
draw shifts a fresh stack copy of the quad. The stock blur pass is disabled
and its 504 bytes hold ColourFilter. P6b, P2c and P2b share the old tail.

Usage: py patches/p2_filterblur.py [--selftest]      -> writes patches/p2_filterblur.json
"""
import hashlib
import json
import sys
from pathlib import Path

from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from keystone import KS_ARCH_X86, KS_MODE_32, Ks

sys.path.insert(0, str(Path(__file__).parent))
from p1_colourfilter import BLUR_ENABLE, START as FILTER, XBE, build  # noqa: E402
from rev0_map import SHA1, SUFFIX, A, offset, write_json  # noqa: E402  (p1 put tools/ on sys.path)

CAVE, CAVE_END = A(0x24ECAA), A(0x24EEA2)        # Xbox blur pass, ret at 0x24EEA1
BLUR_CALL = A(0x24CC89)                       # call 0x24ECAA, the only reference to the cave [C]


def patches(xbe):
    assert hashlib.sha1(xbe).hexdigest() == SHA1
    md = Cs(CS_ARCH_X86, CS_MODE_32)

    def at(va, n):
        start = offset(xbe, va, n)
        return xbe[start:start + n]

    def ops(va, n):
        return [(i.mnemonic, i.op_str) for i in md.disasm(at(va, n), va)]

    assert ops(BLUR_CALL, 5) == [("call", hex(CAVE))]
    assert ops(FILTER, 5) == [("push", "ebp"), ("mov", "ebp, esp"), ("push", "ebx"), ("push", "esi")]
    assert CAVE_END - CAVE == 504
    stock = ops(CAVE, 504)
    assert stock[:4] == [("push", "ebp"), ("mov", "ebp, esp"), ("sub", "esp, 0x28"),
                         ("cmp", f"byte ptr [{BLUR_ENABLE:#x}], 0")]
    assert stock[-3:] == [("pop", "edi"), ("leave", ""), ("ret", "")]
    body, _ = build(blur=True, start=CAVE, end=CAVE_END)
    jmp = bytes(Ks(KS_ARCH_X86, KS_MODE_32).asm(f"jmp {CAVE:#x}", FILTER)[0])
    assert len(jmp) == 5 and next(md.disasm(jmp, FILTER)).op_str == hex(CAVE)
    out = []
    for va, new, note in ((FILTER, jmp, "CPostEffects::ColourFilter -> new body in the cave"),
                          (BLUR_CALL, b"\x90" * 5, "Xbox blur pass call -> NOP (cave reused)"),
                          (CAVE, body, "ColourFilter PS2 formula + LINEAR at +0.25 and +0.50 texel on both axes")):
        orig = at(va, len(new))
        out.append({"va": hex(va), "orig_sha1": hashlib.sha1(orig).hexdigest(), "len": len(orig),
                    "new": new.hex(), "note": note})
    return out, body


def selftest():
    body, _ = build(blur=True, start=CAVE, end=CAVE_END)
    if XBE.exists():
        entries, generated = patches(XBE.read_bytes())
        assert generated == body and entries[1]["new"] == "90" * 5
    assert len(body) == CAVE_END - CAVE == 504
    code = body.rstrip(b"\x90")
    ins = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(code, CAVE))
    assert sum(i.size for i in ins) == len(code)
    ops = [f"{i.mnemonic} {i.op_str}".strip() for i in ins]
    states = [(ops[j-1], ops[j-2]) for j, op in enumerate(ops) if op == "call edi"]
    assert [value for key, value in states if key == "push 9"] == ["push 2", "push 2"], "LINEAR throughout"
    assert [value for key, value in states if key in ("push 0xa", "push 0xb")] == [
        "push 2", "push 1", "push 5", "push 2", "push 5", "push 6"]
    assert "int3" not in ops and not any("xmm" in op for op in ops)
    colour = f"mov dword ptr [{A(0x36BBF8):#x}], "
    assert [op for op in ops if op.startswith(colour)] == [colour + "5", colour + "4"]
    assert ops.count(f"or dword ptr [{A(0x36E280):#x}], 0x800") == 2
    assert states[-6:] == [("push 9", "push 2"), ("push 6", "push ebx"), ("push 8", "push ebx"),
                           ("push ebx", "push 0"), ("push 0xa", "push 5"), ("push 0xb", "push 6")]
    assert ops[:5] == ["push ebp", "mov ebp, esp", "push ebx", "push esi", "push edi"]
    end = ops.index("ret") + 1
    assert ops[end-5:end] == ["pop edi", "pop esi", "pop ebx", "pop ebp", "ret"]
    calls = [j for j in range(end) if ops[j].startswith("call 0x")]
    assert [ops[j-1] for j in calls] == ["push 4", "push 2"], "absolute 1/4 and 1/2 texel"
    assert all(ops[j] == f"call {ins[end].address:#x}" for j in calls)
    # Both calls copy the original quad, shift four UV pairs and draw from ESP.
    draw = ops.index("ret 4") + 1
    pack = ops.index("movzx edx, dl")
    assert ops[end] == f"call {ins[pack].address:#x}"
    assert ops[draw:pack] == ["push 6", f"push {A(0x3CE82C):#x}", "push 4", "push eax", "push 3",
                              f"call dword ptr [{A(0x75DE94):#x}]", "add esp, 0x14", "ret"]
    assert ops[end+1:draw-1] == [
        f"mov eax, dword ptr [{A(0x5F4B28):#x}]", "mov ecx, dword ptr [esp + 4]", "mov edx, ecx",
        "imul ecx, dword ptr [eax + 0xc]", "imul edx, dword ptr [eax + 0x10]",
        "push edx", "push ecx", "sub esp, 0x70", "push edi", f"mov esi, {A(0x5C7318):#x}",
        "lea edi, [esp + 4]", "push 0x1c", "pop ecx", "rep movsd dword ptr es:[edi], dword ptr [esi]",
        "pop edi", "fld1", "fidiv dword ptr [esp + 0x74]", "fld1", "fidiv dword ptr [esp + 0x70]",
        "mov eax, esp", "push 4", "pop ecx",
        "fld dword ptr [eax + 0x14]", "fadd st(1)", "fstp dword ptr [eax + 0x14]",
        "fld dword ptr [eax + 0x18]", "fadd st(2)", "fstp dword ptr [eax + 0x18]",
        "add eax, 0x1c", f"loop {ins[ops.index('fld dword ptr [eax + 0x14]')].address:#x}",
        "fstp st(0)", "fstp st(0)", "mov eax, esp", f"call {ins[draw].address:#x}",
        "add esp, 0x78"]
    p1 = json.loads(Path(__file__).with_name(f"p1_colourfilter{SUFFIX}.json").read_text())["patches"][0]["new"]
    assert build()[0].hex() == p1, "blur=False must keep the v0.1 P1 bytes"
    print("p2_filterblur selftest OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
        sys.exit()
    entries, body = patches(XBE.read_bytes())
    out = {"name": "P2 ColourFilter PS2 formula + blur (supersedes P1; apply with P5, not with P1)", "patches": entries}
    path = write_json(__file__, out)
    print(f"{len(body.rstrip(bytes([0x90])))} code bytes / {len(body)}; wrote {path.name}")

"""P17 - skip rider shadow submissions while the Xbox keeps the shadow map updated."""
import hashlib
import sys
from pathlib import Path

from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from keystone import KS_ARCH_X86, KS_MODE_32, Ks

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from rev0_map import A, SHA1, SUFFIX, XBE, offset, write_json  # noqa: E402
from xbe_patch import apply, load_entries  # noqa: E402

TYPE_BRANCH, START, LIMIT, EXIT = map(A, (0x251BA2, 0x251BB9, 0x251C22, 0x251E15))
MATRIX, POSITION, RANGE_SQ, BONE = map(A, (0x6C44E4, 0x6C44D4, 0x73B2F8, 0x1762D2))


def read(xbe, va, n):
    pos = offset(xbe, va, n)
    return xbe[pos:pos + n]


def decode(va, data):
    ins = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(data, va))
    if not ins or sum(i.size for i in ins) != len(data):
        raise ValueError(f"bad instruction boundary at {va:#x}")
    return {i.address: f"{i.mnemonic} {i.op_str}".strip() for i in ins}


def build(stock):
    if hashlib.sha1(stock).hexdigest() != SHA1:
        raise ValueError("wrong stock XBE")
    start = TYPE_BRANCH - 5
    old = decode(start, read(stock, start, LIMIT + 22 - start))
    epilogue = list(decode(EXIT, read(stock, EXIT, 5)).values())
    if (list(old.values())[:4] != ["and al, 7", "cmp al, 3", "movsd dword ptr es:[edi], dword ptr [esi]",
                                  f"jne {START:#x}"]
            or old.get(START - 11) != f"call {BONE:#x}"
            or old.get(START - 3) != "mov edx, dword ptr [ebp + 8]"
            or old.get(START) != f"mov eax, dword ptr [{MATRIX:#x}]"
            or old.get(START + 7) != f"mov ecx, {POSITION:#x}"
            or old.get(LIMIT - 4) != "addss xmm0, xmm1"
            or old.get(LIMIT) != f"movss xmm1, dword ptr [{RANGE_SQ:#x}]"
            or old.get(LIMIT + 16) != f"jbe {EXIT:#x}"
            or epilogue != ["pop edi", "pop esi", "pop ebx", "leave", "ret"]):
        raise ValueError("unexpected shadow submission path")

    # Only type 3 falls through after the bone lookup. The PS2 permits states
    # 58 and 61 even with the in-vehicle bit set. A dismounted ped may still
    # point to the previous vehicle. Keep quads and all other classes intact.
    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    code = bytes(ks.asm(f"""
        test byte ptr [edx + 0x46d], 1
        jz camera
        mov eax, [edx + 0x530]
        cmp eax, 58
        je camera
        cmp eax, 61
        je camera
        mov eax, [edx + 0x58c]
        test eax, eax
        jz camera
        mov eax, [eax + 0x594]
        sub eax, 9
        cmp eax, 1
        jbe {EXIT:#x}
    camera:
        mov eax, [{MATRIX:#x}]
        test eax, eax
        jz fallback
        add eax, 0x30
        jmp ready
    fallback:
        mov eax, {POSITION:#x}
    ready:
        movss xmm0, [ebp - 0x14]
        subss xmm0, [eax + 4]
        mulss xmm0, xmm0
        movss xmm1, [ebp - 0x18]
        subss xmm1, [eax]
        mulss xmm1, xmm1
        addss xmm0, xmm1
    """, START)[0])
    # Reuse the camera position for both factors of each square. The stock
    # range comparison consumes XMM0 and overwrites XMM1 and [ebp + 8].
    camera, = [va for va, op in decode(START, code).items() if op == old[START]]
    branch = bytes(ks.asm(f"jne {camera:#x}", TYPE_BRANCH)[0])
    if len(branch) != 2 or len(code) > LIMIT - START:
        raise ValueError("P17 exceeds the stock shadow block")
    edits = [(TYPE_BRANCH, branch, "Keep non-pedestrians on the camera path"),
             (START, code.ljust(LIMIT - START, b"\x90"), "Skip rider submissions on bikes and bicycles")]
    return [{"va": hex(va), "orig_sha1": hashlib.sha1(read(stock, va, len(data))).hexdigest(),
             "new": data.hex(), "note": note} for va, data, note in edits]


def selftest(stock, entries):
    path = Path(__file__).with_suffix(SUFFIX + ".json")
    disk, sha = load_entries([path])
    assert [(va, old, new) for va, old, new, _ in disk] == [
        (int(p["va"], 16), p["orig_sha1"], bytes.fromhex(p["new"])) for p in entries]
    out = apply(stock, disk, sha)
    assert len(out) == len(stock)
    ops = decode(START, read(out, START, LIMIT - START))
    camera, = [va for va, op in ops.items() if op == f"mov eax, dword ptr [{MATRIX:#x}]"]
    assert decode(TYPE_BRANCH, read(out, TYPE_BRANCH, 2))[TYPE_BRANCH] == f"jne {camera:#x}"
    # The exact instruction list also guards the stack, EDX (entity), EBX
    # (map) and all callee-saved registers on both paths.
    bypass = f"je {camera:#x}"
    assert list(ops.values()) == [
        "test byte ptr [edx + 0x46d], 1", bypass, "mov eax, dword ptr [edx + 0x530]",
        "cmp eax, 0x3a", bypass, "cmp eax, 0x3d", bypass,
        "mov eax, dword ptr [edx + 0x58c]", "test eax, eax", bypass,
        "mov eax, dword ptr [eax + 0x594]", "sub eax, 9", "cmp eax, 1", f"jbe {EXIT:#x}",
        f"mov eax, dword ptr [{MATRIX:#x}]", "test eax, eax", f"je {camera + 14:#x}",
        "add eax, 0x30", f"jmp {camera + 19:#x}", f"mov eax, {POSITION:#x}",
        "movss xmm0, dword ptr [ebp - 0x14]", "subss xmm0, dword ptr [eax + 4]", "mulss xmm0, xmm0",
        "movss xmm1, dword ptr [ebp - 0x18]", "subss xmm1, dword ptr [eax]", "mulss xmm1, xmm1",
        "addss xmm0, xmm1", "nop", "nop"]
    print("p17_rider_shadows selftest OK")


if __name__ == "__main__":
    stock = XBE.read_bytes()
    entries = build(stock)
    if "--selftest" in sys.argv:
        if not __debug__:
            raise SystemExit("selftest requires assertions")
        selftest(stock, entries)
    else:
        print(write_json(__file__, {"name": "P17 Rider shadows", "patches": entries}))

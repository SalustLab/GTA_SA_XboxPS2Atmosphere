"""P11 - restore the white bribe pickup material on every SetAtomic (issue #4)."""
import hashlib
import struct
import sys
from pathlib import Path

from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from keystone import KS_ARCH_X86, KS_MODE_32, Ks

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from rev0_map import A, SHA1, SUFFIX, XBE, offset, write_json  # noqa: E402
from xbe_patch import apply, load_entries  # noqa: E402

VTABLE, SET_ATOMIC = A(0x381230), A(0x9E9BF)
SITE, PIPE_CHECK = A(0x9EA26), A(0x1688ED)
BRIBE = A(0x52BA48) + 4 * 1247
CAVE, SPEEDFX = A(0x24F0E9), A(0x24F105)


def ops(va, code):
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    return [f"{i.mnemonic} {i.op_str}" for i in md.disasm(code, va)]


def build(stock):
    def read(va, size):
        pos = offset(stock, va, size)
        return stock[pos:pos + size]

    def verify(va, size, expected):
        if ops(va, read(va, size)) != expected:
            raise ValueError(f"unexpected stock instructions at {va:#x}")

    if read(VTABLE + 0x3C, 4) != struct.pack("<I", SET_ATOMIC):
        raise ValueError("unexpected atomic model vtable")
    verify(SET_ATOMIC + 5, 7, ["push esi", "push edi", "mov edi, ecx", "mov ecx, dword ptr [edi + 0x1c]"])
    verify(SET_ATOMIC + 0x23, 10, [
        "mov esi, dword ptr [esp + 0xc]", "mov dword ptr [edi + 0x1c], esi", "mov ecx, dword ptr [esi + 0x18]"])
    verify(SITE - 2, 9, ["mov ecx, esi", f"call {PIPE_CHECK:#x}", "test eax, eax"])
    # The stock callee replaces EAX and sets flags before either is consumed.
    verify(PIPE_CHECK, 13, [
        f"mov eax, dword ptr [{A(0x3CEBA8):#x}]", "mov eax, dword ptr [eax + ecx]", "cmp eax, 0x53f20096"])
    # Independent stock traversal: atomic -> geometry -> materials[0] -> RGBA.
    verify(A(0x2564E8), 17, [
        "mov eax, dword ptr [eax + 0x18]", "mov eax, dword ptr [eax + 0x20]", "mov eax, dword ptr [eax]",
        f"mov ecx, dword ptr [{A(0x5C7658):#x}]", "mov dword ptr [eax + 4], ecx"])
    # Unreachable under P2. Start on an instruction boundary after P6b.
    state = f"call dword ptr [{A(0x75DE80):#x}]"
    verify(CAVE, 28, [f"call dword ptr [{A(0x75DE94):#x}]", "push 2", "push 9", state,
                      "push ebx", "push 6", state, "push ebx", "push 8"])

    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    hook = bytes(ks.asm(f"call {CAVE:#x}", SITE)[0])
    helper = bytes(ks.asm(f"""
        cmp edi, dword ptr [{BRIBE:#x}]
        jne resume
        mov eax, [esi + 0x18]
        mov eax, [eax + 0x20]
        mov eax, [eax]
        or dword ptr [eax + 4], 0x00ffffff
    resume:
        jmp {PIPE_CHECK:#x}
    """, CAVE)[0])
    if len(hook) != 5 or CAVE + len(helper) != SPEEDFX:
        raise ValueError("unexpected P11 layout")
    entries = []
    for va, code, note in ((SITE, hook, "SetAtomic before the pipeline check"),
                           (CAVE, helper, "Model 1247 only: white RGB, preserve material alpha")):
        entries.append({"va": hex(va), "orig_sha1": hashlib.sha1(read(va, len(code))).hexdigest(),
                        "len": len(code), "new": code.hex(), "note": note})
    return {"name": "P11 Bribe pickup brightness", "requires": ["p2_filterblur"], "patches": entries}


def selftest(stock, doc):
    path = Path(__file__).with_suffix(SUFFIX + ".json")
    p2 = path.with_name("p2_filterblur" + SUFFIX + ".json")
    # Without P2 the game would execute the helper as part of ColourFilter.
    try:
        load_entries([path])
    except ValueError as exc:
        assert f"requires {p2.stem} " in str(exc)
    else:
        raise AssertionError("P11 accepted without P2")
    entries, sha1 = load_entries([p2, path])
    baseline = bytearray(apply(stock, *load_entries([p2])))
    for entry in doc["patches"]:
        pos = offset(stock, int(entry["va"], 16), entry["len"])
        baseline[pos:pos + entry["len"]] = bytes.fromhex(entry["new"])
    assert apply(stock, entries, sha1) == baseline
    # Only EAX is scratch. Both paths leave ECX and the original return address
    # intact, and the non-bribe branch skips every material access.
    assert ops(SITE, entries[-2][2]) == [f"call {CAVE:#x}"]
    assert ops(CAVE, entries[-1][2]) == [
        f"cmp edi, dword ptr [{A(0x52BA48) + 0x137C:#x}]", f"jne {SPEEDFX - 5:#x}",
        "mov eax, dword ptr [esi + 0x18]", "mov eax, dword ptr [eax + 0x20]",
        "mov eax, dword ptr [eax]", "or dword ptr [eax + 4], 0xffffff", f"jmp {PIPE_CHECK:#x}"]
    print(f"p11_bribe selftest OK ({SITE:#x} -> {CAVE:#x})")


if __name__ == "__main__":
    stock = XBE.read_bytes()
    if hashlib.sha1(stock).hexdigest() != SHA1:
        raise SystemExit("unexpected stock XBE SHA-1")
    doc = build(stock)
    if "--selftest" in sys.argv:
        selftest(stock, doc)
    else:
        print(f"wrote {write_json(__file__, doc).name}")

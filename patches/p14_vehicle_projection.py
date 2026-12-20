"""P14 - use the native textured shadow projector on supported vehicle classes."""
import hashlib
import struct
import sys
from pathlib import Path

from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from keystone import KS_ARCH_X86, KS_MODE_32, Ks

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from rev0_map import A, SHA1, SUFFIX, XBE, offset, write_json  # noqa: E402
from xbe_patch import apply, load_entries  # noqa: E402

GATE, STRENGTH, EXIT = A(0x251089), A(0x251096), A(0x25179E)
START, FADE, DROP = A(0x251145), A(0x2511A9), A(0x25179C)
KEEP, ADD, DISTANCE = A(0x25E720), A(0x25E7B8), A(0x25E62B)
SHORT, AIR, LARGE, OUTSIDE = map(A, (0x390858, 0x390EB8, 0x3913BC, 0x3913B4))


def decode(va, code):
    ins = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(code, va))
    if not ins or ins[-1].address + ins[-1].size != va + len(code):
        raise ValueError(f"bad instruction boundary at {va:#x}")
    return {i.address: f"{i.mnemonic} {i.op_str}".strip() for i in ins}


def build(stock):
    if hashlib.sha1(stock).hexdigest() != SHA1:
        raise ValueError("wrong stock XBE")
    ks = Ks(KS_ARCH_X86, KS_MODE_32)

    def read(va, n):
        off = offset(stock, va, n)
        return stock[off:off + n]

    def asm(va, body):
        return bytes(ks.asm(body, va)[0])

    def verify(va, size, expected):
        if list(decode(va, read(va, size)).values()) != expected:
            raise ValueError(f"unexpected stock instructions at {va:#x}")

    constants = SHORT, AIR, LARGE, OUTSIDE, A(0x390F94)
    if [struct.unpack("<f", read(x, 4))[0] for x in constants] != [18, 144, 288, 20736, 2500]:
        raise ValueError("unexpected stock shadow distances")
    verify(GATE - 3, STRENGTH - GATE + 3, [
        "mov ebx, dword ptr [ebp + 8]", f"call {A(0x25CFDC):#x}", "test al, al", f"jne {EXIT:#x}"])
    verify(KEEP - 2, 16, [
        "mov ecx, ebx", f"call {DISTANCE:#x}", f"comiss xmm0, dword ptr [{A(0x390F94):#x}]",
        f"jbe {A(0x25E755):#x}"])
    verify(ADD - 2, 20, [
        "mov ecx, edi", f"call {DISTANCE:#x}", f"movss xmm1, dword ptr [{A(0x390F94):#x}]",
        "comiss xmm1, xmm0", f"jb {A(0x25E7E3):#x}"])
    old = list(decode(START - 3, read(START - 3, FADE - START + 3)).values())
    if (old[:3] != ["mov ecx, dword ptr [ebp + 0xc]", "xor al, al", "cmp ecx, 2"]
            or old.count("comiss xmm1, xmm0") != 3 or old[-2:] != ["test al, al", f"je {DROP:#x}"]):
        raise ValueError("unexpected stock projector range checks")

    # One decision in all three paths. ECX is the entity, EAX scratch,
    # AL = 1 for auto/monster/quad/heli/plane and bike/BMX/trailer.
    # Test AL locally at both callers, without relying on flags after RET.
    entry = START + 2
    predicate = entry + 2
    test = asm(entry, """
        mov ecx, ebx
        cmp word ptr [ecx + 0x22], 539
        je done
        mov eax, [ecx + 0x594]
        cmp eax, 5
        jb done
        sub eax, 9
        cmp eax, 3
    done:
        setb al
        ret
    """)
    # Only the two type-2 distance queries are redirected. Return an
    # existing out-of-range float for projected vehicles, otherwise tail
    # call the original with ECX and ESI intact. Type 1 stays untouched.
    wrapper = entry + len(test)
    distance = asm(wrapper, f"""
        call {predicate:#x}
        test al, al
        jz {DISTANCE:#x}
        movss xmm0, [{OUTSIDE:#x}]
        ret
    """)
    # Share the three stock d² < D² tests to make room. D*D is exact
    # for all three integer radii. Selectors 2..4 use AIR, 5 uses LARGE.
    # ECX and XMM3 are overwritten before their next uses.
    limits = wrapper + len(distance)
    skip = asm(START, f"jmp {limits:#x}")
    code = skip + test + distance + asm(limits, f"""
        mov eax, {SHORT:#x}
        lea ecx, [ecx - 2]
        cmp ecx, 3
        ja check
        mov eax, {AIR:#x}
        jne check
        mov eax, {LARGE:#x}
    check:
        movss xmm1, [eax]
        movaps xmm3, xmm1
        mulss xmm3, xmm1
        comiss xmm3, xmm0
        jbe {DROP:#x}
    """)
    gate = asm(GATE, f"call {entry:#x}; test al, al; jz {EXIT:#x}")
    edits = [(GATE, gate, "Enable the native projector for eligible vehicles"),
             (START, code.ljust(FADE - START, b"\x90"), "Shared class test and native projection radii"),
             (KEEP, asm(KEEP, f"call {wrapper:#x}"), "Release stale projected type-2 casters"),
             (ADD, asm(ADD, f"call {wrapper:#x}"), "Allocate type 2 only for fallback vehicles")]
    if START + len(skip) != entry or [len(data) for _, data, _ in edits] != [STRENGTH - GATE, FADE - START, 5, 5]:
        raise ValueError("invalid P14 code layout")
    return [{"va": hex(va), "orig_sha1": hashlib.sha1(read(va, len(new))).hexdigest(),
             "new": new.hex(), "note": note} for va, new, note in edits]


def selftest(stock, entries):
    here = Path(__file__)
    paths = [here.with_name(f"p12_vehicle_shadows{SUFFIX}.json"), here.with_suffix(SUFFIX + ".json")]
    disk, sha1 = load_entries(paths)
    assert [(va, old, new) for va, old, new, src in disk if src == str(paths[1])] == [
        (int(p["va"], 16), p["orig_sha1"], bytes.fromhex(p["new"])) for p in entries]
    out = apply(stock, disk, sha1)
    assert len(stock) == len(out)
    ops = {}
    for va, _, new, src in disk:
        if src == str(paths[1]):
            pos = offset(out, va, len(new))
            ops.update(decode(va, out[pos:pos + len(new)]))
    entry = START + 2
    predicate = entry + 2
    assert ops[GATE] == f"call {entry:#x}"
    assert ops[GATE + 5] == "test al, al"
    assert ops[GATE + 7] == f"je {EXIT:#x}"
    assert ops[entry] == "mov ecx, ebx"
    wrapper = int(ops[KEEP].split()[1], 16)
    assert ops[ADD] == ops[KEEP] == f"call {wrapper:#x}"
    limits = int(ops[START].split()[1], 16)
    assert ops[START] == f"jmp {limits:#x}"

    def between(a, b):
        return [op for va, op in ops.items() if a <= va < b]

    # CF=1 for projected classes. A model match must leave CF clear.
    assert between(predicate, wrapper) == [
        "cmp word ptr [ecx + 0x22], 0x21b", f"je {wrapper - 4:#x}",
        "mov eax, dword ptr [ecx + 0x594]", "cmp eax, 5", f"jb {wrapper - 4:#x}",
        "sub eax, 9", "cmp eax, 3", "setb al", "ret"]
    for kind in (*range(16), 0x100, 0xffffffff):
        for model in (409, 539):
            project = model != 539 and (kind < 5 or ((kind - 9) & 0xffffffff) < 3)
            assert project == (model == 409 and kind in (0, 1, 2, 3, 4, 9, 10, 11))
    assert between(wrapper, limits) == [
        f"call {predicate:#x}", "test al, al", f"je {DISTANCE:#x}", f"movss xmm0, dword ptr [{OUTSIDE:#x}]", "ret"]
    check = limits + 25
    seq = between(limits, FADE)
    assert seq[:11] == [
        f"mov eax, {SHORT:#x}", "lea ecx, [ecx - 2]", "cmp ecx, 3", f"ja {check:#x}",
        f"mov eax, {AIR:#x}", f"jne {check:#x}", f"mov eax, {LARGE:#x}",
        "movss xmm1, dword ptr [eax]", "movaps xmm3, xmm1", "mulss xmm3, xmm1", "comiss xmm3, xmm0"]
    assert ops[check] == seq[7] and seq[11] == f"jbe {DROP:#x}"
    assert all(i == "nop" for i in seq[12:])
    print("p14_vehicle_projection selftest OK")


if __name__ == "__main__":
    stock = XBE.read_bytes()
    entries = build(stock)
    if "--selftest" in sys.argv:
        if not __debug__:
            raise SystemExit("selftest requires assertions")
        selftest(stock, entries)
    else:
        print(write_json(__file__, {"name": "P14 Native vehicle projection with P12 fallback",
                                    "requires": ["p12_vehicle_shadows"], "patches": entries}))

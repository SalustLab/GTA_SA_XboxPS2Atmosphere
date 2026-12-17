"""P12 - separate vehicle and scenery stencil opacity (issue #5)."""
import hashlib
import sys
from pathlib import Path

from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from keystone import KS_ARCH_X86, KS_MODE_32, Ks

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from rev0_map import A, SHA1, SUFFIX, XBE, offset, write_json  # noqa: E402
from xbe_patch import apply, load_entries  # noqa: E402

RENDER, VOLUMES = A(0x25E047), A(0x25E2C0)
HEAD, STRENGTH, SET_STATE = A(0x5F4BB8), A(0x6C8888), A(0x75DE80)
NEXT = A(0x25E5DE)


def decode(xbe, va, size):
    pos = offset(xbe, va, size)
    ins = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(xbe[pos:pos + size], va))
    if not ins or ins[-1].address + ins[-1].size != va + size:
        raise ValueError(f"bad instruction boundary at {va:#x}")
    return {i.address: f"{i.mnemonic} {i.op_str}".strip() for i in ins}


def build(stock):
    ins = decode(stock, RENDER, NEXT + 14 - RENDER)
    ins.update(decode(stock, A(0x25E7CD), 7))
    ins.update(decode(stock, A(0x25EBC9), 3))
    for va, op in {
        0x25E05B: "xor esi, esi", 0x25E0AC: "add esp, 0x40",
        0x25E110: "lea eax, [esp + 0x20]", 0x25E128: f"call {VOLUMES:#x}",
        0x25E157: f"call {VOLUMES:#x}", 0x25E17F: "add esp, 0x40",
        0x25E219: "push ebx", 0x25E21A: "push 0x18",
        0x25E21C: f"call dword ptr [{SET_STATE:#x}]", 0x25E222: f"call {A(0x25C082):#x}",
        0x25E227: f"mov eax, dword ptr [{STRENGTH:#x}]", 0x25E22F: "imul eax, eax, 0x32",
        0x25E232: "sar eax, 8", 0x25E248: "movss dword ptr [esp + 0x1c], xmm0",
        0x25E279: f"call {A(0x25CC65):#x}", 0x25E27E: "push esi", 0x25E2B3: "add esp, 0x3c",
        0x25E2C0: "push ebp", 0x25E2C1: "lea ebp, [esp - 0x78]",
        0x25E2DC: f"mov esi, dword ptr [{HEAD:#x}]", 0x25E2F7: "mov eax, dword ptr [esi + 0x14]",
        0x25E2FA: "mov dword ptr [ebp + 0x5c], eax", 0x25E2FD: "mov eax, dword ptr [esi + 0xc]",
        0x25E300: "push 6", 0x25E312: f"jle {A(0x25E4DB):#x}",
        0x25E318: "movzx ebx, byte ptr [ebp + 0x77]", 0x25E337: "lea eax, [edi + edi*2]",
        0x25E5DE: "mov eax, dword ptr [ebp + 0x5c]", 0x25E7CD: "mov dl, 2",
        0x25E7CF: f"call {A(0x25EB57):#x}", 0x25EBC9: "mov byte ptr [edi + 6], dl",
    }.items():
        if ins.get(A(va)) != op:
            raise ValueError(f"unexpected stencil instruction at Rev 1 {va:#x}")

    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    entries = []

    def emit(start, end, code, note):
        va = A(start)
        size = A(end) - va
        pos = offset(stock, va, size)
        new = bytes(ks.asm(code, va)[0])
        if va not in ins or va + size not in ins or len(new) > size:
            raise ValueError(f"bad P12 layout at {va:#x}: {len(new)}/{size}")
        entries.append({"va": hex(va), "orig_sha1": hashlib.sha1(stock[pos:pos + size]).hexdigest(),
                        "len": size, "new": new.ljust(size, b"\x90").hex(), "note": note})

    # Same RW state/value pairs and caller cleanup as stock. Cache the setter
    # in EDI for short calls so the new loop fits inside RenderStencilShadows.
    def states(pairs, setter="edi"):
        return "".join(f"push {v}; push {k}; call {setter}; " for k, v in pairs)

    # EBP doubles as the kind and the final stencil pass op (2 ZERO, 1 KEEP).
    # No second draw if there is no vehicle geometry. Never relink live nodes.
    scan = f"""
        xor esi, esi
        xor ebx, ebx
        inc ebx
        mov ebp, ebx
        mov eax, [{HEAD:#x}]
    scan:
        test eax, eax
        jz begin
        cmp byte ptr [eax + 6], 2
        jne advance
        cmp dword ptr [eax + 0xc], 0
        jg vehicles
    advance:
        mov eax, [eax + 0x14]
        jmp scan
    vehicles:
        inc ebp
    begin:
    """
    setup = A(0x25E05B)
    begin = setup + len(ks.asm(scan, setup)[0])
    emit(0x25E05B, 0x25E0FC, scan + f"""
        mov edi, [{SET_STATE:#x}]
        {states([(8, 0), (21, 1), (7, 1), (14, 0), (1, 0), (12, 1), (10, 1), (11, 2)])}
        add esp, 0x40
        {states([(27, -1), (28, -1), (25, 8), (22, 1), (23, 1), (24, 1), (26, 0), (6, 1)])}
        add esp, 0x40
        push 2
        pop edi
    """, "Select vehicle volumes first when present, then scenery")
    rw = f"dword ptr [{SET_STATE:#x}]"
    emit(0x25E110, 0x25E19C, f"""
        lea eax, [esp + 0x20]
        mov dword ptr [eax], 0xff000000
        push ebp
        call {VOLUMES:#x}
        add esp, 4
        {states([(23, 8), (20, 2)], rw)}
        lea eax, [esp + 0x30]
        mov dword ptr [eax], 0xff000000
        push ebp
        call {VOLUMES:#x}
        add esp, 4
        {states([(12, 0), (8, 1), (6, 1), (21, 0)], rw)}
        add esp, 0x40
        {states([(7, 2), (20, 2), (8, 0)], rw)}
    """, "Pass the volume kind explicitly to both windings")
    emit(0x25E219, 0x25E21A, "push ebp", "Consume vehicle stencil pixels before scenery")
    # 7 << 5 gives 224 with a short immediate. Both paths divide by 256
    # before packing the low byte, excluding the adjacent strength field.
    emit(0x25E22F, 0x25E248, """
        cmp ebp, edi
        jne scenery
        imul eax, eax, 7
        shl eax, 5
        jmp scale
    scenery:
        imul eax, eax, 50
    scale:
        sar eax, 8
        shl eax, 24
        mov [esp + 0x18], eax
    """, "Vehicle ShadowStrength at 7/8, scenery at 50/256")
    # The first pass leaves two state arguments and the rectangle on the
    # stack. Discard those before looping. Last pass uses stock cleanup.
    emit(0x25E27E, 0x25E2B3, f"""
        cmp ebp, edi
        jne restore
        dec ebp
        add esp, 12
        jmp {begin:#x}
    restore:
        mov edi, [{SET_STATE:#x}]
        {states([(21, "esi"), (8, "ebx"), (6, "ebx"), (12, "esi"), (7, 2), (20, 2)])}
    """, "Run scenery once and restore the six stock exit states")
    # XeFu 1 stores saved EBP in native PowerPC order. Keep it for POP only.
    # The kind argument follows saved EBP (+0x78) and the return PC (+0x7c).
    emit(0x25E2FD, 0x25E337, f"""
        mov eax, [ebp + 0x80]
        cmp byte ptr [esi + 6], al
        jne {NEXT:#x}
        mov eax, [esi + 0xc]
        push 6
        cdq
        pop edi
        idiv edi
        mov ecx, [esi + 0x10]
        xor ebx, ebx
        mov [ebp + 0x64], ecx
        mov edi, eax
        test edi, edi
        jle {A(0x25E4DB):#x}
        mov ebx, [ebp + 0x74]
        bswap ebx
        ror ebx, 8
    """, "Filter by kind before batching, pack RGBA as ARGB")
    return {"name": "P12 Vehicle stencil shadows", "patches": entries}


def state_trace(ops, kind):
    """Read the two cdecl arguments of each RW call, including stock's register constants."""
    args, calls = [], []
    values = {"ebx": 1, "esi": 0, "ebp": kind, "eax": "rectangle"}
    for va, op in ops.items():
        if not A(0x25E05B) <= va < A(0x25E2B3):
            continue
        if op.startswith("push "):
            arg = op[5:]
            args.append(values[arg] if arg in values else int(arg, 0))
        elif op.startswith("pop "):
            values[op[4:]] = args.pop()
        elif op in ("call edi", f"call dword ptr [{SET_STATE:#x}]"):
            calls.append((args[-1], args[-2]))
        elif op == "add esp, 4":
            assert args.pop() == kind
        elif op.startswith("add esp, ") and op != "add esp, 0xc":
            assert len(args) == 16 and op == "add esp, 0x40"
            args.clear()
        elif op == f"call {A(0x25CC65):#x}":
            assert values["edi"] == 2
            assert args == [1 if kind == 8 else kind, 0x18, "rectangle"]
    assert len(args) == 15  # stock add esp, 0x3c before the four pops
    return calls


def selftest(stock, doc):
    path = Path(__file__).with_suffix(SUFFIX + ".json")
    entries, sha1 = load_entries([path])
    assert [(va, old, new) for va, old, new, _ in entries] == [
        (int(p["va"], 16), p["orig_sha1"], bytes.fromhex(p["new"])) for p in doc["patches"]]
    out = apply(stock, entries, sha1)
    assert len(stock) == len(out)
    ops = decode(out, RENDER, VOLUMES - RENDER)
    loop = decode(out, A(0x25E2FD), A(0x25E337) - A(0x25E2FD))
    assert list(loop.values())[:3] == [
        "mov eax, dword ptr [ebp + 0x80]", "cmp byte ptr [esi + 6], al", f"jne {NEXT:#x}"]
    # ESI = 0, EBX = 1, EDI = 2 and EBP = kind at each composite.
    seq = list(ops.values())
    assert seq[4:12] == ["push ebx", "push ebp", "push esi", "push edi",
                        "xor esi, esi", "xor ebx, ebx", "inc ebx", "mov ebp, ebx"]
    assert "cmp byte ptr [eax + 6], 2" in seq and seq.count("inc ebp") == 1
    begin, restore = [va for va, op in ops.items() if op == f"mov edi, dword ptr [{SET_STATE:#x}]"]
    assert list(decode(out, A(0x25E27E), 13).values()) == [
        "cmp ebp, edi", f"jne {restore:#x}", "dec ebp", "add esp, 0xc", f"jmp {begin:#x}"]
    alpha = A(0x25E22F)
    assert A(0x25E248) - alpha == 25
    assert list(decode(out, alpha, 25).values()) == [
        "cmp ebp, edi", f"jne {alpha + 12:#x}", "imul eax, eax, 7", "shl eax, 5",
        f"jmp {alpha + 15:#x}", "imul eax, eax, 0x32",
        "sar eax, 8", "shl eax, 0x18", "mov dword ptr [esp + 0x18], eax"]
    baseline = state_trace(decode(stock, RENDER, VOLUMES - RENDER), 8)
    assert state_trace(ops, 1) == baseline
    # Only the vehicle composite consumes its mask. Reset to KEEP on the next pass.
    assert baseline[-7] == (24, 1)
    assert state_trace(ops, 2)[:-6] == baseline[:-7] + [(24, 2)]
    assert seq[-7:] == [
        "pop edi", "pop esi", "pop ebp", "mov al, bl", "pop ebx", "add esp, 0x14", "ret"]
    calls = [i for i, op in enumerate(seq) if op == f"call {VOLUMES:#x}"]
    assert len(calls) == 2
    assert all(seq[i - 1] == "push ebp" and seq[i + 1] == "add esp, 4" for i in calls)
    assert not any(op == "int3" or "xmm2" in op for op in [*ops.values(), *loop.values()])
    print("p12_vehicle_shadows selftest OK")


if __name__ == "__main__":
    stock = XBE.read_bytes()
    if hashlib.sha1(stock).hexdigest() != SHA1:
        raise SystemExit("unexpected stock XBE SHA-1")
    doc = build(stock)
    if "--selftest" in sys.argv:
        selftest(stock, doc)
    else:
        print(f"wrote {write_json(__file__, doc).name}")

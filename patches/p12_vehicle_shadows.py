"""P12 - separate stencil casters and protect vehicle receivers (issues #5 and #6)."""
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
    ins.update(decode(stock, A(0x1697BC), 6))
    for va, op in {
        0x1697BC: f"push {A(0x168EB1):#x}", 0x1697C1: "push edi",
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
        new = code if isinstance(code, bytes) else bytes(ks.asm(code, va)[0])
        if va not in ins or va + size not in ins or len(new) > size:
            raise ValueError(f"bad P12 layout at {va:#x}: {len(new)}/{size}")
        entries.append({"va": hex(va), "orig_sha1": hashlib.sha1(stock[pos:pos + size]).hexdigest(),
                        "len": size, "new": new.ljust(size, b"\x90").hex(), "note": note})

    # Stencil layout during the two z-fail windings
    #   bit 7    depth-passing vehicle receiver, written by the vehicle pipe
    #   bits 0-6 wrapping volume count (INCR / DECR with write mask 0x7f)
    # The vehicle composite consumes marked counts at stock strength first.
    # The second quad tests the low bits and clears even rejected pixels,
    # before the independent scenery pass. No extra geometry is submitted.
    #
    # Compact, zero-terminated RW state/value lists share the same cdecl
    # setter loop. Place the tables after the callback, inside the old body.
    start, finish = A(0x25E05B), A(0x25E2B6)
    tables = []

    def states(*pairs):
        label = f"states{len(tables)}"
        values = ",".join(str(x) for pair in pairs for x in pair)
        tables.append(f"{label}: .byte {values},0")
        return f"mov esi, {label}; call apply"

    # Save the RW mirrors as (value, state) pairs. The read mask is untouched
    # by the marker. Each successive fourth argument is at 16 + 8 + 7*8.
    fields = [(21, 0x75D480), (22, 0x3D4710), (23, 0x3D4714), (24, 0x3D4718),
              (25, 0x3D471C), (26, 0x75D35C), (28, 0x75D364)]
    save = "".join(f"push dword ptr [{A(va):#x}]; push {state};" for state, va in fields)

    # EBP holds the volume kind. The stock prologue saved four registers
    # below its 20-byte scratch area. In quad, the weight and return address
    # raise those offsets by eight. RET 4 consumes only the weight.
    body = f"""
        mov edi, [{SET_STATE:#x}]
        xor ebx, ebx
        inc ebx
        mov ebp, ebx
        mov eax, [{HEAD:#x}]
    scan:
        test eax, eax
        jz begin
        cmp byte ptr [eax + 6], 2
        jne next
        cmp dword ptr [eax + 12], 0
        jg found
    next:
        mov eax, [eax + 20]
        jmp scan
    found:
        inc ebp
    begin:
        {states((8, 0), (21, 1), (7, 1), (14, 0), (1, 0), (12, 1), (10, 1), (11, 2),
                    (27, 255), (28, 127), (25, 8), (22, 1), (23, 7), (24, 1), (26, 0), (6, 1), (20, 3))}
        lea eax, [esp + 16]
        mov dword ptr [eax], 0xff000000
        push ebp
        call {VOLUMES:#x}
        add esp, 4
        {states((23, 8), (20, 2))}
        lea eax, [esp + 16]
        mov dword ptr [eax], 0xff000000
        push ebp
        call {VOLUMES:#x}
        add esp, 4
        {states((12, 0), (8, 1), (6, 1), (21, 0), (7, 2), (20, 2),
                    (8, 0), (6, 0), (21, 1), (14, 0), (12, 1), (10, 5), (11, 6), (7, 1), (1, 0), (20, 1),
                    (26, 1), (25, 4), (22, 1), (23, 1))}
        cmp ebp, 1
        je scene
        {states((28, 255), (26, 129), (24, 2))}
        push 50
        call quad
        {states((27, 127), (26, 1), (22, 2))}
        push 224
        call quad
        dec ebp
        jmp begin
    scene:
        {states((27, 127), (24, 1))}
        push 50
        call quad
        {states((21, 0), (8, 1), (6, 1), (12, 0), (7, 2), (20, 2))}
        push -1
        push 27
        call edi
        push -1
        push 28
        call edi
        add esp, 16
        jmp {finish:#x}
    quad:
        call {A(0x25C082):#x}
        mov eax, [{STRENGTH:#x}]
        imul eax, [esp + 4]
        sar eax, 8
        shl eax, 24
        mov [esp + 24], eax
        xor eax, eax
        mov [esp + 28], eax
        mov [esp + 40], eax
        cvtsi2ss xmm0, dword ptr [{A(0x5B8530):#x}]
        movss [esp + 36], xmm0
        cvtsi2ss xmm0, dword ptr [{A(0x5B8534):#x}]
        movss [esp + 32], xmm0
        lea eax, [esp + 28]
        push eax
        lea eax, [esp + 28]
        call {A(0x25CC65):#x}
        pop ecx
        ret 4
    apply:
        movzx eax, byte ptr [esi]
        test eax, eax
        jz done
        movzx ecx, byte ptr [esi + 1]
        push ecx
        push eax
        call edi
        add esp, 8
        add esi, 2
        jmp apply
    done:
        ret
    mark:
        push esi
        push edi
        mov edi, [{SET_STATE:#x}]
        {save}
        {states((22, 1), (23, 1), (24, 3), (25, 8), (26, 128), (28, 128), (21, 1))}
        {'push dword ptr [esp + 80];' * 4}
        call {A(0x168EB1):#x}
        add esp, 16
        push 7
        pop esi
    restore:
        call edi
        add esp, 8
        dec esi
        jnz restore
        pop edi
        pop esi
        ret
    """
    code = bytes(ks.asm(body + "\n".join(tables), start)[0])
    prefix = bytes(ks.asm(f"push esi; push edi; mov edi, [{SET_STATE:#x}]")[0])
    assert code.count(prefix) == 1
    marker = start + code.index(prefix)
    emit(0x1697BC, 0x1697C1, f"push {marker:#x}", "Mark visible vehicle pixels around the stock callback")
    emit(0x25E05B, 0x25E2B6, code, "Vehicle receivers and scenery at 50/256, other vehicle shadows at 224/256")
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


def state_trace(out, ops):
    """Decode the emitted lists in call-site order, excluding the inline data from x86."""
    result = []
    for op in ops:
        if not op.startswith("mov esi, 0x"):
            continue
        pos = offset(out, int(op.split(", ")[1], 16))
        pairs = []
        while out[pos]:
            pairs.append(tuple(out[pos:pos + 2]))
            pos += 2
        result.append(pairs)
    return result


def selftest(stock, doc):
    path = Path(__file__).with_suffix(SUFFIX + ".json")
    entries, sha1 = load_entries([path])
    assert [(va, old, new) for va, old, new, _ in entries] == [
        (int(p["va"], 16), p["orig_sha1"], bytes.fromhex(p["new"])) for p in doc["patches"]]
    out = apply(stock, entries, sha1)
    assert len(stock) == len(out)
    start, finish = A(0x25E05B), A(0x25E2B6)
    marker = int(decode(out, A(0x1697BC), 5)[A(0x1697BC)].split()[1], 16)
    # The first mov esi, <list> points at the start of the data section.
    pos = offset(out, start)
    stream = Cs(CS_ARCH_X86, CS_MODE_32).disasm(out[pos:pos + finish - start], start)
    table = next(int(i.op_str[5:], 16) for i in stream if i.mnemonic == "mov" and i.op_str.startswith("esi, 0x"))
    assert start < marker < table < finish
    seq = list(decode(out, RENDER, marker - RENDER).values())
    callback = decode(out, marker, table - marker)
    wrap = list(callback.values())
    loop = list(decode(out, A(0x25E2FD), A(0x25E337) - A(0x25E2FD)).values())
    assert loop[:3] == ["mov eax, dword ptr [ebp + 0x80]", "cmp byte ptr [esi + 6], al", f"jne {NEXT:#x}"]
    assert seq[4:8] == ["push ebx", "push ebp", "push esi", "push edi"]
    assert list(decode(out, finish, VOLUMES - finish).values()) == [
        "pop edi", "pop esi", "pop ebp", "mov al, bl", "pop ebx", "add esp, 0x14", "ret"]
    assert seq.count("inc ebp") == seq.count("dec ebp") == 1
    calls = [i for i, op in enumerate(seq) if op == f"call {VOLUMES:#x}"]
    assert len(calls) == 2 and all(seq[i-1:i+2:2] == ["push ebp", "add esp, 4"] for i in calls)
    assert [op for op in seq if op in ("push 0x32", "push 0xe0")] == ["push 0x32", "push 0xe0", "push 0x32"]
    assert "mov dword ptr [esp + 0x18], eax" in seq and "ret 4" in seq
    assert seq[seq.index("push -1"):][:8] == [
        "push -1", "push 0x1b", "call edi", "push -1", "push 0x1c", "call edi", "add esp, 0x10", f"jmp {finish:#x}"]
    assert wrap[:2] == ["push esi", "push edi"] and wrap[-3:] == ["pop edi", "pop esi", "ret"]
    # Match each saved value to its RW state, including the noncontiguous mirrors.
    for j, (key, addr) in enumerate(((21, 0x75D480), (22, 0x3D4710), (23, 0x3D4714),
                                    (24, 0x3D4718), (25, 0x3D471C), (26, 0x75D35C), (28, 0x75D364))):
        assert wrap[3 + 2*j:5 + 2*j] == [f"push dword ptr [{A(addr):#x}]", f"push {key:#x}"]
    i = wrap.index(f"call {A(0x168EB1):#x}")
    assert wrap[i-4:i] == ["push dword ptr [esp + 0x50]"] * 4
    assert wrap[i+1:i+7] == ["add esp, 0x10", "push 7", "pop esi", "call edi", "add esp, 8", "dec esi"]
    assert wrap[i+7] == f"jne {list(callback)[i+4]:#x}"
    first, second, blend, paint, ground, scene, restore, mark = state_trace(out, seq + wrap)
    assert first[-9:] == [(27, 255), (28, 127), (25, 8), (22, 1), (23, 7), (24, 1), (26, 0), (6, 1), (20, 3)]
    assert second == [(23, 8), (20, 2)]
    assert blend[-4:] == [(26, 1), (25, 4), (22, 1), (23, 1)]
    assert paint == [(28, 255), (26, 129), (24, 2)] and ground == [(27, 127), (26, 1), (22, 2)]
    assert scene == [(27, 127), (24, 1)]
    assert restore == [(21, 0), (8, 1), (6, 1), (12, 0), (7, 2), (20, 2)]
    assert mark == [(22, 1), (23, 1), (24, 3), (25, 8), (26, 128), (28, 128), (21, 1)]
    # Check all input bytes against the two emitted LEQUAL tests, applying
    # ZERO on pass for the first quad and on both outcomes for the second.
    mask, ref, op = dict(paint)[28], dict(paint)[26], dict(paint)[24]
    for value in range(256):
        body = ref <= value
        left = value & ~mask if body and op == 2 else value
        road = dict(ground)[26] <= (left & dict(ground)[27])
        assert body == (value > 128) and road == (0 < value < 128)
    for op in seq + wrap + loop:
        assert op != "int3" and ("xmm" not in op or
                                op.startswith(("cvtsi2ss xmm0,", "movss ")) and "xmm0" in op)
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

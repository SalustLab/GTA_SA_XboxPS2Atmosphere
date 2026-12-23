"""P16: PS2 lunar mask on the clipped Xbox sprite. No destination alpha needed."""
import hashlib
import json
import struct
import sys
from pathlib import Path

from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from keystone import KS_ARCH_X86, KS_MODE_32, Ks

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from rev0_map import A, SHA1, SUFFIX, XBE, offset, write_json
from xbe_patch import apply, load_entries

HOOK, STOCK, MOON = A(0x25B490), A(0x263B40), A(0x23BD60)
END = A(0x1695BD)
BASE = END - 275
VS, TEX, PAL = A(0x29DDD0), A(0x35F150), A(0x35F310)
# Stage 1: clamp, bilinear, colour CURRENT, alpha TEXTURE.
STATES = [(0, 3), (1, 3), (3, 2), (4, 2), (5, 0), (12, 3), (15, 1), (16, 2), (18, 2), (20, 1)]
CS = Cs(CS_ARCH_X86, CS_MODE_32)
KS = Ks(KS_ARCH_X86, KS_MODE_32)


def asm(source, va):
    return bytes(KS.asm(source, va)[0])


def build(stock):
    assert hashlib.sha1(stock).hexdigest() == SHA1
    pos = offset(stock, HOOK)
    call = next(CS.disasm(stock[pos:pos + 5], HOOK))
    assert call.mnemonic == "call" and int(call.op_str, 16) == STOCK
    # One byte per state: index in the high five bits, value in the low three.
    # PS2 offset (5.4 * (day/31 - .5), .7), radius 1.7 in moon half-sizes:
    # u1 = u0/1.7 + 1 - 27*day/527, v1 = v0/1.7. No month or size term.
    table = bytes(i * 8 + v for i, v in STATES) + struct.pack("<fff", -27/527, 10/17, 1)
    start = A(0x23BCD4)
    # Keep the stock sprite ABI, colour truncation, and projected sizes.
    # MoonSize is an integer in 0..7. Reclaim the unsigned x87 conversion.
    args = asm(f"""
        add esp,32
        push esi
        push esi
        mov ebx,255
        push ebx
        movss xmm0,[{A(0x39087C)}]
        divss xmm0,[ebp-8]
        push ecx
        movss [esp],xmm0
        push ebx
        cvtsi2ss xmm0,dword ptr [ebp-12]
        mulss xmm0,[{A(0x390A20)}]
        cvttss2si eax,xmm0
        push eax
        push dword ptr [ebp-12]
        push dword ptr [ebp-12]
        mov eax,[{A(0x3CDE30)}]
        lea eax,[eax*2+4]
        cvtsi2ss xmm0,eax
        movaps xmm1,xmm0
        mulss xmm1,[ebp-16]
        mulss xmm0,[ebp-20]
        sub esp,8
        movss [esp+4],xmm1
        movss [esp],xmm0
        push dword ptr [ebp-8]
        push dword ptr [ebp-36]
        movss xmm1,[ebp-40]
        jmp {MOON-5}
    """, start)
    data = start + len(args)
    # Verify the entire replacement span and that its next call still targets
    # the sprite whose final Im2D dispatch we intercept.
    off = offset(stock, start, MOON - start)
    original = list(CS.disasm(stock[off:off + MOON - start], start))
    assert original[0].mnemonic == "fild" and original[0].op_str.endswith(f"[{A(0x3CDE30):#x}]")
    assert original[-1].address == MOON - 5 and original[-1].mnemonic == "call"
    assert int(original[-1].op_str, 16) == A(0x25B169)
    assert original[-2].mnemonic == "fstp" and original[-2].op_str.endswith("[esp]")
    assert data + len(table) <= MOON - 5
    # The sprite has already clipped XY and UV0. Its caller's return address
    # distinguishes the moon from every other use of this shared function.
    # Run stock textured Im2D setup and flush RW before touching D3D directly.
    # Keep RW caches intact. Save the actual stage-1 bindings (even a null
    # texture can have a live palette), then push each exchanged TSS value.
    # BL is a modulo-256 sentinel for the ten-byte forward/reverse walk.
    # EDI ends exactly above the 4 x 36-byte scratch vertices after the fan.
    code = asm(f"""
        cmp dword ptr [ebp+4], {MOON}
        je moon
    vanilla:
        jmp {STOCK}
    moon:
        mov eax, [{A(0x5C0DF8)}]
        test eax,eax
        jz vanilla
        pushad
        mov ebx,[eax]
        add ebx,[{A(0x75D028)}]
        mov esi,edx
        call {A(0x2AB710)}
        call {A(0x2A0230)}
        push dword ptr [{A(0x3D4750)}]
        push 0x244
        call {VS}
        pop ecx
        mov eax,[{A(0x36E278)}]
        push dword ptr [eax+0xf9c]
        push dword ptr [eax+0xf8c]
        push dword ptr [ebx]
        push 1
        call {TEX}
        push dword ptr [ebx+4]
        push 1
        call {PAL}
        mov edi,{A(0x36BBC8)+128}
        mov ebx,{data}
    setup:
        movzx eax,byte ptr [ebx]
        mov ecx,eax
        shr ecx,3
        and al,7
        xchg [edi+ecx*4],eax
        push eax
        inc ebx
        cmp bl,{(data+len(STATES))&255}
        jne setup
        mov ebp,{A(0x36E280)}
        or word ptr [ebp],0x802
        push edi
        sub esp,144
        mov edi,esp
        movzx eax,byte ptr [{A(0x55F3E0)}]
        cvtsi2ss xmm1,eax
        mulss xmm1,[ebx]
        addss xmm1,[ebx+8]
        push 4
        pop edx
    vertex:
        push 7
        pop ecx
        rep movsd dword ptr es:[edi], dword ptr [esi]
        movss xmm0,[esi-8]
        mulss xmm0,[ebx+4]
        addss xmm0,xmm1
        movss [edi],xmm0
        movss xmm0,[esi-4]
        mulss xmm0,[ebx+4]
        movss [edi+4],xmm0
        add edi,8
        dec edx
        jnz vertex
        mov eax,esp
        push 36
        push eax
        push 4
        push 7
        call {A(0x3603C0)}
        mov esp,edi
        pop edi
    restore:
        dec ebx
        movzx ecx,byte ptr [ebx]
        shr ecx,3
        pop dword ptr [edi+ecx*4]
        cmp bl,{data&255}
        jne restore
        or word ptr [ebp],0x802
        push 1
        call {TEX}
        push 1
        call {PAL}
        call {VS}
        pop ecx
        popad
        ret
    """, BASE)
    assert BASE + len(code) <= END
    audit(args, start, code, table)
    rows = []
    for va, blob, note in [
        (HOOK, asm(f"call {BASE}", HOOK), "Dispatch clipped moon quad"),
        (start, (args + table).ljust(MOON - 5 - start, b"\x90"), "Moon arguments and mask constants"),
        (BASE, code.ljust(END - BASE, b"\x90"), "Apply lunar mask on stage 1"),
    ]:
        off = offset(stock, va, len(blob))
        digest = hashlib.sha1(stock[off:off + len(blob)]).hexdigest()
        rows.append(dict(va=hex(va), orig_sha1=digest, new=blob.hex(), note=note))
    return dict(name="P16 Moon phases", requires=["p9_veh_reflections"], patches=rows)


def audit(args, start, code, table):
    for va, blob in [(start, args), (BASE, code)]:
        ins = list(CS.disasm(blob, va))
        assert sum(i.size for i in ins) == len(blob)
        for i in ins:
            assert i.mnemonic != "int3" and "xmm2" not in i.op_str
            if "xmm" in i.op_str:
                assert i.mnemonic in {"movss", "movaps", "cvtsi2ss", "cvttss2si", "mulss", "divss", "addss"}
        if va == start:
            assert ins[-1].mnemonic == "jmp" and int(ins[-1].op_str, 16) == MOON - 5

    ops = [(i.mnemonic, i.op_str) for i in ins]
    assert ops[2] == ("jmp", hex(STOCK))
    assert ops[6] == ("pushal", "") and ops[-2:] == [("popal", ""), ("ret", "")]
    assert [int(i.op_str, 16) for i in ins if i.mnemonic == "call"] == [
        A(0x2AB710), A(0x2A0230), VS, TEX, PAL, A(0x3603C0), TEX, PAL, VS]
    draw = ops.index(("call", hex(A(0x3603C0))))
    # TL, BL, BR, TR is a fan. A strip draws overlapping triangles.
    assert ops[draw-4:draw] == [("push", v) for v in ("0x24", "eax", "4", "7")]
    assert ops[draw+1:draw+3] == [("mov", "esp, edi"), ("pop", "edi")]
    assert ("push", "0x244") in ops and ("sub", "esp, 0x90") in ops
    assert ("push", "dword ptr [eax + 0xf9c]") in ops and ("push", "dword ptr [eax + 0xf8c]") in ops
    assert ("xchg", "dword ptr [edi + ecx*4], eax") in ops[:draw]
    assert ("pop", "dword ptr [edi + ecx*4]") in ops[draw:]
    assert ops.count(("or", "word ptr [ebp], 0x802")) == 2
    assert table[:-12] == bytes([3, 11, 26, 34, 40, 99, 121, 130, 146, 161])
    delta, scale, bias = struct.unpack("<fff", table[-12:])
    for day in range(1, 32):
        for u in (0, .25, .5, 1):
            expected = (u - .5 - 2.7 * (day / 31 - .5)) / 1.7 + .5
            assert abs(scale * u + bias + delta * day - expected) < 1e-6
    assert abs(scale - .5882352941) < 1e-6


def selftest(stock, doc):
    path = Path(__file__).with_suffix(SUFFIX + ".json")
    p9 = path.with_name("p9_veh_reflections" + SUFFIX + ".json")
    saved = json.loads(path.read_text())
    assert saved["patches"] == doc["patches"]
    assert saved["requires"] == ["p9_veh_reflections" + SUFFIX]
    try:
        load_entries([path])
    except ValueError as exc:
        assert "requires" in str(exc)
    else:
        raise AssertionError("P16 accepted without P9")
    entries, digest = load_entries([p9, path])
    assert any(va + len(blob) == BASE for va, _, blob, _ in entries)
    assert len(apply(stock, entries, digest)) == len(stock)
    print(f"P16{SUFFIX} OK")


if __name__ == "__main__":
    stock = XBE.read_bytes()
    doc = build(stock)
    if "--selftest" in sys.argv:
        selftest(stock, doc)
    else:
        print(write_json(__file__, doc))

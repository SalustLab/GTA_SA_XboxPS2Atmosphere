"""P15: repair radar DXT1 selectors once, at the end of CRadar::LoadTextures.

The replacement tiles are original pixel art drawn on 16x16 canvases for
the Xbox palettes. Only the affected 4x4 cells are stored, in row-major
order. k/w are the darker/lighter RGB565 endpoints, m their midpoint and
. transparent. Neither the original selectors nor the colours are embedded.
"""
import hashlib
import struct
import sys
from pathlib import Path

from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from keystone import KS_ARCH_X86, KS_MODE_32, Ks

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from rev0_map import A, SHA1, XBE, offset, write_json  # noqa: E402
from p3_radiosity import END, TAIL  # noqa: E402

HOOK, POP = A(0x12B85A), A(0x265400)
SPRITES, NAMES = A(0x6EB098), A(0x3C92D8)
LOCK, UNLOCK, EXT = A(0x29F8C0), A(0x29F6F0), A(0x75D028)

# ID, name, block numbers (hex), and four scanlines per block.
ART = (
    (7, "radar_barbers", "5", (
        ".kkk mwkk kkmk kkkm",
    )),
    (10, "radar_burgershot", "89a", (
        "kkkk kkww kmkk kkww",
        "mmmm wwkk mmww wwww",
        "mmmm wwww mmkk wwww",
    )),
    (11, "radar_bulldozer", "c", (
        "kmww kkmw .kkm ..kk",
    )),
    (14, "radar_chicken", "8d", (
        ".kkw .kmw .kww .kmw",
        "wwwk mmkk kkkk ....",
    )),
    (17, "radar_diner", "1", (
        "..kk ..km ..kw kkkk",
    )),
    (21, "radar_girlfriend", "8", (
        "kmww kkmw .kkm ..kk",
    )),
    (25, "radar_mafiacasino", "67", (
        "wwmm wmkk wwmm wwww",
        "kk.. mkk. wmkk wwkk",
    )),
    (29, "radar_pizza", "1347ade", (
        "kkkk mmmm wwww kkkk",
        "kkkk mmkk wmkk wwkk",
        "kkmw kkmw .kkw .kkm",
        "wmkk wmkk wkk. mkk.",
        "wwww mwww wwww wmkk",
        "kkww kkmw .kkw ..kk",
        "wwkk wmkk wkk. kk..",
    )),
    (43, "radar_triads", "7be", (
        "wkk. wmkk mwkk wwwk",
        "wwwk wwkk wmkk wkk.",
        "mwww wwwm mkkk kkk.",
    )),
    (44, "radar_triadscasino", "17e", (
        ".kkk kkkm kmww wwww",
        "wkk. wmkk mwkk wwwk",
        "mwww wwwm mkkk kkk.",
    )),
    (45, "radar_tshirt", "1247", (
        "kkkk kkmm wwkk wwwm",
        "kkkk mmkk kkww mwww",
        ".kkw kkww kmww kkkm",
        "wkk. wwkk wwmk mkkk",
    )),
    (49, "radar_datedrink", "0", (
        "kkkk kkkk kkmw .kkm",
    )),
    (54, "radar_gym", "9a", (
        "mmww mkkk mkk. mkk.",
        "wwmm kkkm .kkm .kkm",
    )),
    (55, "radar_impound", "568c", (
        "kkkk kwww mwwk mmmk",
        "kkk. wkkk wwwk mmmk",
        "kkwm kwwm kmkk kkmw",
        "kmww kkmw .kkm ..kk",
    )),
    (56, "radar_light", "569a", (
        ".kkk kkmw kmww kwww",
        "kkk. wmkk wwmk wwwk",
        "kwww kmww kkmw .kkk",
        "wwwk wwmk wmkk kkk.",
    )),
    (58, "radar_gangb", "56ab", (
        "..kk kkkm kwww wwww",
        "kkk. wmkk mwww wwww",
        "wwmw wwkm mmkk wwkk",
        "wk.. wk.. mk.. kk..",
    )),
    (59, "radar_gangp", "569ab", (
        "..kk kkkm kwww wwww",
        "kkk. wmkk mwww wwww",
        "wwmw wmkw kkkm kkkw",
        "wwmw wwkm mmkk wwkk",
        "wk.. wk.. mk.. kk..",
    )),
    (61, "radar_gangn", "6b", (
        "www. mwww kkkk kkkk",
        "wk.. wk.. mk.. kk..",
    )),
    (62, "radar_gangg", "b", (
        "wk.. wk.. mk.. kk..",
    )),
    (63, "radar_spray", "4", (
        ".kkw .kkk .kkm .kkw",
    )),
)


def table():
    data = bytearray()
    for sprite, _, cells, tiles in ART:
        blocks = [int(c, 16) for c in cells]
        assert blocks == sorted(set(blocks)) and len(blocks) == len(tiles)
        data.extend(struct.pack("<BH", sprite, sum(1 << b for b in blocks)))
        for tile in tiles:
            pixels = tile.replace(" ", "")
            assert len(pixels) == 16
            bits = sum("kwm.".index(p) << (2 * i) for i, p in enumerate(pixels))
            data.extend(struct.pack("<I", bits))
    data.append(0xff)
    return bytes(data)


def build():
    payload = table()
    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    hook = bytes(ks.asm(f"jmp {TAIL:#x}", HOOK)[0])

    # Assemble twice so ESI points immediately past the final jump.
    def assemble(ptr):
        asm = f"""
            pushad
            mov esi, {ptr:#x}
        sprite:
            movzx eax, byte ptr [esi]
            inc esi
            cmp al, 0xff
            je done
            movzx ebx, word ptr [esi]
            add esi, 2
            xor edi, edi
            mov ebp, [eax*4 + {SPRITES:#x}]
            test ebp, ebp
            jz scan
            mov ebp, [ebp]
            test ebp, ebp
            jz scan
            cmp dword ptr [ebp + 0xc], 16
            jne scan
            cmp dword ptr [ebp + 0x10], 16
            jne scan
            mov edx, [{EXT:#x}]
            cmp byte ptr [ebp + edx + 0x11], 0xc
            jne scan
            push 1
            push 0
            push ebp
            call {LOCK:#x}
            add esp, 12
            mov edi, eax
        scan:
            xor ecx, ecx
        block:
            shr ebx, 1
            jnc advance
            lodsd
            test edi, edi
            jz advance
            mov [edi + ecx*8 + 4], eax
        advance:
            inc ecx
            test ebx, ebx
            jnz block
            test edi, edi
            jz sprite
            push ebp
            call {UNLOCK:#x}
            add esp, 4
            jmp sprite
        done:
            popad
            jmp {POP:#x}
        """
        return bytes(ks.asm(asm, TAIL)[0])

    length = len(assemble(TAIL))
    code = assemble(TAIL + length)
    assert len(code) == length and len(hook) == 5
    assert len(code) + len(payload) <= END - TAIL == 435
    assert b"\xcc" not in hook + code + payload
    return hook, code, payload


def validate_stock(stock):
    assert hashlib.sha1(stock).hexdigest() == SHA1
    md = Cs(CS_ARCH_X86, CS_MODE_32)

    def decode(va, n):
        pos = offset(stock, va, n)
        return list(md.disasm(stock[pos:pos + n], va))

    jump, = decode(HOOK, 5)
    assert jump.size == 5 and (jump.mnemonic, jump.op_str) == ("jmp", hex(POP))
    load = decode(HOOK - 0x72, 10)
    assert [(i.mnemonic, i.op_str) for i in load] == [
        ("mov", f"edi, {SPRITES:#x}"), ("mov", f"esi, {NAMES:#x}")]
    for sprite, name, _, _ in ART:
        ptr, = struct.unpack_from("<I", stock, offset(stock, NAMES + sprite * 8, 4))
        p = offset(stock, ptr, len(name) + 1)
        assert stock[p:p + len(name) + 1].lower() == name.encode() + b"\0"
    for va, size, first in ((LOCK, 45, "movzx"), (UNLOCK, 23, "push"), (POP, 20, "push")):
        ins = decode(va, size)
        assert ins[0].mnemonic == first and ins[-1].mnemonic == "ret"
        assert ins[-1].address == va + size - 1
    tail = decode(TAIL, END - TAIL)
    assert tail[0].mnemonic == "movss" and tail[-1].address == END - 1 and tail[-1].mnemonic == "ret"


def check_guards(ins):
    """Exercise the decoded compare/branch pairs against synthetic raster fields."""
    scan = next(i.address for i in ins if i.mnemonic == "xor" and i.op_str == "ecx, ecx")
    assert [(i.mnemonic, i.op_str) for i in ins if i.op_str.startswith("edi,")] == [
        ("xor", "edi, edi"), ("mov", "edi, eax"), ("test", "edi, edi"), ("test", "edi, edi")]
    assert any(i.mnemonic == "mov" and i.op_str == f"edx, dword ptr [{EXT:#x}]" for i in ins)
    pointers = [n for n, i in enumerate(ins) if i.mnemonic == "mov" and i.op_str.startswith("ebp,")]
    assert [ins[n].op_str for n in pointers] == [
        f"ebp, dword ptr [eax*4 + {SPRITES:#x}]", "ebp, dword ptr [ebp]"]
    for n in pointers:
        assert (ins[n+1].mnemonic, ins[n+1].op_str) == ("test", "ebp, ebp")
        assert ins[n+2].mnemonic == "je" and ins[n+2].operands[0].imm == scan
    checks = [(i, ins[n+1]) for n, i in enumerate(ins) if i.mnemonic == "cmp" and i.op_str != "al, 0xff"]
    assert [cmp.op_str.split(",")[0] for cmp, _ in checks] == [
        "dword ptr [ebp + 0xc]", "dword ptr [ebp + 0x10]", "byte ptr [ebp + edx + 0x11]"]
    assert all(j.mnemonic == "jne" and j.operands[0].imm == scan for _, j in checks)
    # Both rejection and a failed lock leave EDI zero. The table cursor still
    # advances through every set bit, but the only store is skipped.
    store, = [n for n, i in enumerate(ins) if i.op_str.startswith("dword ptr [edi")]
    assert ins[store].op_str == "dword ptr [edi + ecx*8 + 4], eax"
    assert ins[store-3].mnemonic == "lodsd"
    assert (ins[store-2].mnemonic, ins[store-2].op_str) == ("test", "edi, edi")
    assert ins[store-1].mnemonic == "je" and ins[store-1].operands[0].imm == ins[store+1].address
    assert [(i.mnemonic, i.op_str) for i in ins[store+1:store+6]] == [
        ("inc", "ecx"), ("test", "ebx, ebx"), ("jne", hex(ins[store-5].address)),
        ("test", "edi, edi"), ("je", hex(ins[2].address))]
    assert (ins[store-5].mnemonic, ins[store-5].op_str) == ("shr", "ebx, 1")
    assert ins[store-4].mnemonic == "jae" and ins[store-4].operands[0].imm == ins[store+1].address
    for fields, lock_ok, expected in [
        ((16, 16, 12), True, True), ((32, 16, 12), True, False),
        ((16, 32, 12), True, False), ((16, 16, 0), True, False),
        ((16, 16, 14), True, False), ((16, 16, 12), False, False),
    ]:
        accepted = all(value == cmp.operands[1].imm for value, (cmp, _) in zip(fields, checks))
        assert (accepted and lock_ok) == expected


def selftest(hook, code, payload):
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    jump, = md.disasm(hook, HOOK)
    assert jump.mnemonic == "jmp" and jump.operands[0].imm == TAIL
    ins = list(md.disasm(code, TAIL))
    assert sum(i.size for i in ins) == len(code)
    assert ins[0].mnemonic == "pushal" and ins[-2].mnemonic == "popal"
    assert ins[-1].mnemonic == "jmp" and ins[-1].operands[0].imm == POP
    assert ins[1].operands[1].imm == TAIL + len(code)
    assert all(i.mnemonic in {
        "pushal", "popal", "mov", "movzx", "inc", "cmp", "je", "jne", "jae",
        "add", "xor", "test", "push", "call", "shr", "lodsd", "jmp",
    } and "xmm" not in i.op_str for i in ins)
    assert [i.operands[0].imm for i in ins if i.mnemonic == "call"] == [LOCK, UNLOCK]
    assert [i.op_str for i in ins if i.mnemonic == "push"] == ["1", "0", "ebp", "ebp"]
    assert [(i.mnemonic, i.op_str) for i in ins if i.op_str.startswith("esp,")] == [
        ("add", "esp, 0xc"), ("add", "esp, 4")]
    assert [(i.mnemonic, i.op_str) for i in ins if i.op_str.startswith("esi")] == [
        ("mov", f"esi, {TAIL + len(code):#x}"), ("inc", "esi"), ("add", "esi, 2")]
    assert ins[5].mnemonic == "je" and ins[5].operands[0].imm == ins[-2].address
    ids, blocks, pos = set(), 0, 0
    while payload[pos] != 0xff:
        sprite, mask = struct.unpack_from("<BH", payload, pos)
        assert 7 <= sprite < 64 and sprite not in ids and mask
        ids.add(sprite)
        blocks += mask.bit_count()
        pos += 3 + 4 * mask.bit_count()
    assert len(ids) == 20 and blocks == 52 and pos + 1 == len(payload) == 269
    assert hashlib.sha256(payload).hexdigest() == "4e70f5374311fd08901c93b328581e5aa6648ee5a2dfbbc9155d1612a30b4e2e"
    check_guards(ins)
    print(f"p15_radar_blips selftest OK: {len(code)} code + {len(payload)} table, {END-TAIL-len(code)-len(payload)} free")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("P15 requires assertions")
    stock = XBE.read_bytes()
    validate_stock(stock)
    hook, code, payload = build()
    selftest(hook, code, payload)
    if "--selftest" not in sys.argv:
        rows = []
        for va, new, note in ((HOOK, hook, "CRadar::LoadTextures tail jump"),
                              (TAIL, code + payload, "Repair 52 DXT1 selector words after loading the HUD")):
            pos = offset(stock, va, len(new))
            rows.append(dict(va=hex(va), orig_sha1=hashlib.sha1(stock[pos:pos + len(new)]).hexdigest(),
                             len=len(new), new=new.hex(), note=note))
        path = write_json(__file__, dict(name="P15 Radar blips", requires=["p3_radiosity"], patches=rows))
        print(f"Wrote {path.name}")

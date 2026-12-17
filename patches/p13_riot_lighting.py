"""P13 - PS2 daylight riot lighting and ColourFilter inputs (requires P2).

Xbox fades the light multiplier to 0.01 and subtracts (1 - light) * 255
from both alphas. Stock still has the base frame. P2 replaces it, so the
first RGB and second alpha approaching zero together black out the world.
PS2 SLUS-20946 v1.03 clamps at 0.60 and scales just the first RGB.
"""
import hashlib
import struct
import sys
from pathlib import Path

from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from keystone import KS_ARCH_X86, KS_MODE_32, Ks

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from rev0_map import A, SHA1, XBE, offset, write_json  # noqa: E402

CLAMP, RESUME = A(0x18F2F2), A(0x18F32A)
LIGHT, FLOOR = A(0x3C61E0), A(0x3908B8)
ALPHA_STORE = A(0x24C6A1)


def build(stock):
    assert hashlib.sha1(stock).hexdigest() == SHA1
    md = Cs(CS_ARCH_X86, CS_MODE_32)

    def read(va, size):
        pos = offset(stock, va, size)
        return stock[pos:pos + size]

    def ops(va, code):
        ins = list(md.disasm(code, va))
        assert sum(i.size for i in ins) == len(code)
        return [(i.mnemonic, i.op_str) for i in ins]

    # Keep the original 0.01 step in xmm3 and the entire recovery branch.
    assert read(FLOOR, 4) == struct.pack("<f", 0.60)
    assert ops(CLAMP - 4, read(CLAMP - 4, 27)) == [
        ("subss", "xmm0, xmm3"),
        ("comiss", "xmm3, xmm0"),
        ("movss", f"dword ptr [{LIGHT:#x}], xmm0"),
        ("jbe", hex(RESUME)),
        ("movss", f"dword ptr [{LIGHT:#x}], xmm3"),
        ("jmp", hex(RESUME)),
    ]
    assert ops(RESUME, read(RESUME, 4)) == [("cvtsi2ss", "xmm0, esi")]
    assert ops(ALPHA_STORE - 9, read(ALPHA_STORE - 9, 15)) == [
        ("movzx", "eax, byte ptr [ebp - 5]"),
        ("sub", "eax, ecx"),
        ("cmovs", "eax, edi"),
        ("mov", "byte ptr [ebp - 5], al"),
        ("or", "esi, 0xffffffff"),
    ]

    # Only xmm0 changes, and RESUME immediately replaces its scalar value.
    # Reuse the read-only float. The 0.01 constant has many unrelated users.
    code = bytes(Ks(KS_ARCH_X86, KS_MODE_32).asm(
        f"maxss xmm0, dword ptr [{FLOOR:#x}]; movss dword ptr [{LIGHT:#x}], xmm0; jmp {RESUME:#x}",
        CLAMP)[0]).ljust(23, b"\x90")
    assert len(code) == 23
    assert ops(CLAMP, code) == [
        ("maxss", f"xmm0, dword ptr [{FLOOR:#x}]"),
        ("movss", f"dword ptr [{LIGHT:#x}], xmm0"),
        ("jmp", hex(RESUME)),
    ] + [("nop", "")] * 5

    # Skip only the write to a2. P2 ignores a1, so leave its calculation alone.
    keep_alpha = b"\x90" * 3
    assert ops(ALPHA_STORE, keep_alpha) == [("nop", "")] * 3
    edits = [(CLAMP, code, "Clamp daylight riot lighting at the PS2 minimum of 0.60"),
             (ALPHA_STORE, keep_alpha, "Keep the second ColourFilter alpha during the riot fade")]
    return [{"va": hex(va), "orig_sha1": hashlib.sha1(read(va, len(new))).hexdigest(),
             "new": new.hex(), "note": note} for va, new, note in edits]


if __name__ == "__main__":
    entries = build(XBE.read_bytes())
    if "--selftest" in sys.argv:
        print(f"p13_riot_lighting selftest OK ({CLAMP:#x}, {ALPHA_STORE:#x})")
    else:
        print(write_json(__file__, {"name": "P13 Riot lighting and colour filter",
                                    "requires": ["p2_filterblur"], "patches": entries}))

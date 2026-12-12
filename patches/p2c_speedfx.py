"""P2c (issue #3) - refresh the filtered frame before active SpeedFX draws.

P2 frees the old ColourFilter body. The last 31 bytes are reserved for P2b.
The helper fits between P6b and P2b. No camera or speed overrides are emitted.
"""
import hashlib
import struct
import sys
from pathlib import Path

from capstone import CS_ARCH_X86, CS_MODE_32, Cs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from rev0_map import A, SHA1, XBE, offset, write_json  # noqa: E402

# Relative positions verified with rev0_map.port on all three ports (docs/findings.md).
COPY = A(0x24BB7B)
SAVE = COPY + (0x24C1DF - 0x24BB7B)
SETUP = COPY + (0x24C268 - 0x24BB7B)
BLUR = A(0x24ECAA)
SITE = BLUR - (0x24ECAA - 0x24E9A0)
BORDER = A(0x24F133) - 31  # first byte reserved for P2b
# The old entry at BORDER - 10 froze XeFu 1 on the first active frame.
# Keep the 10-byte helper five bytes earlier (see docs/findings.md).
CAVE = BORDER - 15
RWSTATE = A(0x75DE80)


def branch(op, addr, target):
    return bytes([op]) + struct.pack("<i", target - addr - 5)


def build(stock):
    assert hashlib.sha1(stock).hexdigest() == SHA1
    md = Cs(CS_ARCH_X86, CS_MODE_32)

    def read(addr, size):
        off = offset(stock, addr, size)
        return stock[off:off + size]

    def ops(addr, code):
        return [(i.mnemonic, i.op_str) for i in md.disasm(code, addr)]

    assert ops(SITE - 13, read(SITE - 13, 20)) == [
        ("test", "ebx, ebx"), ("jle", hex(BLUR - 5)),
        ("call", hex(SAVE)), ("call", hex(SETUP)), ("test", "edi, edi")]
    assert ops(COPY, read(COPY, 2)) == [("push", "esi"), ("push", "edi")]
    assert ops(COPY + 0xbb, read(COPY + 0xbb, 3)) == [
        ("pop", "edi"), ("pop", "esi"), ("ret", "")]
    assert ops(SETUP, read(SETUP, 4)) == [("push", "5"), ("push", "0xa")]

    # Pin the tested XeFu entry to the start of the unused RW state call.
    assert ops(CAVE, read(CAVE, 6)) == [("call", f"dword ptr [{RWSTATE:#x}]")]

    # SAVE already ran. COPY preserves the callee-saved registers and the
    # tail jump leaves SETUP's original return address on the stack.
    hook = branch(0xe8, SITE, CAVE)
    helper = branch(0xe8, CAVE, COPY) + branch(0xe9, CAVE + 5, SETUP)
    assert len(hook) == 5 and len(helper) == 10 and CAVE + len(helper) == BORDER - 5
    assert ops(SITE, hook) == [("call", hex(CAVE))]
    assert ops(CAVE, helper) == [("call", hex(COPY)), ("jmp", hex(SETUP))]
    entries = []
    for addr, code, note in ((SITE, hook, "SpeedFX after state save"),
                             (CAVE, helper, "Refresh filtered frame then enter stock state setup")):
        orig = read(addr, len(code))
        entries.append({"va": hex(addr), "orig_sha1": hashlib.sha1(orig).hexdigest(),
                        "new": code.hex(), "note": note})
    return entries


if __name__ == "__main__":
    entries = build(XBE.read_bytes())
    if "--selftest" in sys.argv:
        print(f"p2c_speedfx selftest OK ({SITE:#x} -> {CAVE:#x})")
    else:
        print(write_json(__file__, {"name": "Experimental SpeedFX refresh",
                                    "requires": ["p2_filterblur"], "patches": entries}).name)

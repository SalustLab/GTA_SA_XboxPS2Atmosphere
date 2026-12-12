"""P2b (issue #2) — give P2's +0.5 texel LINEAR sample a valid last neighbour.

The unscaled BB -> copy draw already clamps its source. Extend its destination
and UVs together by one texel during quad setup, keeping the 1:1 mapping.
The scaled path is untested and keeps its stock dimensions.
"""
import hashlib
import struct
import sys
from pathlib import Path

from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from keystone import KS_ARCH_X86, KS_MODE_32, Ks

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from rev0_map import A, SHA1, XBE, offset, write_json  # noqa: E402

# Both offsets proved with rev0_map.port on all three ports (docs/findings.md).
SITE = A(0x24BB7B) - 0x130  # height conversion in the preceding copy-quad setup
END = A(0x24F133)           # dead ColourFilter tail after P2's jump and P6b's cave
CAVE = END - 31


def build(xbe):
    assert hashlib.sha1(xbe).hexdigest() == SHA1
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    start = offset(xbe, SITE - 16, 31)
    half, store, width, height, pop, mode = md.disasm(xbe[start:start + 31], SITE - 16)
    assert half.mnemonic == "movss" and half.op_str.startswith("xmm0, dword ptr [0x")
    literal = half.operands[1].mem.disp
    assert struct.unpack_from("<ff", xbe, offset(xbe, literal, 8)) == (0.5, 1.0)
    assert (store.mnemonic, store.op_str) == ("mov", "dword ptr [edx + 0x60], eax")
    assert (width.mnemonic, width.op_str) == ("cvtsi2ss", "xmm4, dword ptr [esi + 0xc]")
    assert (height.address, height.size, height.mnemonic, height.op_str) == (
        SITE, 5, "cvtsi2ss", "xmm5, dword ptr [esi + 0x10]")
    assert (pop.mnemonic, pop.op_str) == ("add", "esp, 0xc")
    assert mode.mnemonic == "cmp" and mode.op_str.endswith("], 0x11")
    flag = mode.operands[0].mem.disp
    one = literal + 4
    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    call = bytes(ks.asm(f"call {CAVE:#x}", SITE)[0])
    code = bytes(ks.asm(f"""
        cvtsi2ss xmm5, dword ptr [esi + 0x10]
        cmp dword ptr [{flag:#x}], 0x11
        jne done
        addss xmm4, dword ptr [{one:#x}]
        addss xmm5, dword ptr [{one:#x}]
    done:
        ret
    """, CAVE)[0])
    assert len(call) == height.size and CAVE + len(code) == END
    return call, code, flag, one


def selftest(xbe):
    call, code, flag, one = build(xbe)
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    # Exact instruction set also guards register preservation. Only W/H and
    # flags change. Stock add esp, 0xc overwrites flags immediately on return.
    assert [(i.mnemonic, i.op_str) for i in md.disasm(call, SITE)] == [("call", hex(CAVE))]
    assert [(i.mnemonic, i.op_str) for i in md.disasm(code, CAVE)] == [
        ("cvtsi2ss", "xmm5, dword ptr [esi + 0x10]"),
        ("cmp", f"dword ptr [{flag:#x}], 0x11"), ("jne", hex(END - 1)),
        ("addss", f"xmm4, dword ptr [{one:#x}]"), ("addss", f"xmm5, dword ptr [{one:#x}]"),
        ("ret", "")]
    print("p2b_copy_border selftest OK")


if __name__ == "__main__":
    xbe = XBE.read_bytes()
    if "--selftest" in sys.argv:
        selftest(xbe)
        sys.exit()
    call, code, _, _ = build(xbe)
    entries = []
    for va, new, note in ((SITE, call, "BB copy quad setup: load height and extend unscaled dimensions"),
                          (CAVE, code, "Include the clamped right column, bottom row and corner for P2")):
        off = offset(xbe, va, len(new))
        entries.append({"va": hex(va), "orig_sha1": hashlib.sha1(xbe[off:off + len(new)]).hexdigest(),
                        "new": new.hex(), "note": note})
    print(write_json(__file__, {"name": "P2b framebuffer copy border", "requires": ["p2_filterblur"],
                                "patches": entries}).name)

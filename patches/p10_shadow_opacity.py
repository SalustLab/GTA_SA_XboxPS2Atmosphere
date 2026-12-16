"""P10 - increase MakeGradientRaster shadow opacity (issue #5)."""
import hashlib
import struct
import sys
from pathlib import Path

from capstone import CS_ARCH_X86, CS_MODE_32, Cs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from rev0_map import A, SHA1, SUFFIX, XBE, offset, sections, write_json  # noqa: E402
from xbe_patch import apply, load_entries  # noqa: E402

MINIMUM = A(0x3D2AB0)
MAXIMUM = A(0x3D2AB4)
NEW = struct.pack("<II", 128, 255)


def build(xbe):
    pos = offset(xbe, MINIMUM, 8)
    old = xbe[pos:pos + 8]
    if MAXIMUM != MINIMUM + 4 or struct.unpack("<II", old) != (64, 128):
        raise ValueError("unexpected MakeGradientRaster bounds")

    # MakeGradientRaster loads the maximum first, then the minimum.
    _, _, va, _, raw, size = next(s for s in sections(xbe) if s[0] == ".text")
    code = xbe[raw:raw + size]
    ref = struct.pack("<I", MINIMUM)
    if code.count(ref) != 1:
        raise ValueError("expected one reference to the gradient minimum")
    # The minimum operand follows a five-byte MOV and a two-byte opcode/ModR/M.
    start = code.index(ref) - 7
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    loads = list(md.disasm(code[start:start + 11], va + start))
    if [(i.mnemonic, i.op_str) for i in loads] != [
        ("mov", f"eax, dword ptr [{MAXIMUM:#x}]"),
        ("mov", f"ecx, dword ptr [{MINIMUM:#x}]"),
    ]:
        raise ValueError("unexpected MakeGradientRaster loads")

    return {"name": "P10 Shadow opacity", "patches": [
        {"va": hex(MINIMUM), "orig_sha1": hashlib.sha1(old).hexdigest(),
         "len": len(old), "new": NEW.hex(), "note": "MakeGradientRaster minimum and maximum"}
    ]}


def selftest(xbe):
    doc = build(xbe)
    path = Path(__file__).with_suffix(SUFFIX + ".json")
    entries, sha1 = load_entries([path])
    assert entries == [(MINIMUM, doc["patches"][0]["orig_sha1"], NEW, str(path))]
    pos = offset(xbe, MINIMUM, 8)
    assert apply(xbe, entries, sha1) == xbe[:pos] + struct.pack("<II", 128, 255) + xbe[pos + 8:]
    print("p10_shadow_opacity selftest OK")


if __name__ == "__main__":
    stock = XBE.read_bytes()
    if hashlib.sha1(stock).hexdigest() != SHA1:
        raise SystemExit("unexpected stock XBE SHA-1")
    if "--selftest" in sys.argv:
        selftest(stock)
    else:
        print(f"wrote {write_json(__file__, build(stock)).name}")

"""PS2 Atmosphere installer for GTA San Andreas (Xbox, USA or Europe, Rev 1 or Rev 0).

Patches default.xbe with "GTA SA (<region>) Rev <n>/default.xbe.xdelta" (USA or Europe, Rev 1 or Rev 0), picked by its SHA1.
That is the whole mod: since v1.1 the PS2 stream.ini settings are built into default.xbe, so stream.ini stays
untouched.

Usage:
    py apply_patch.py <game folder | image.iso>  [--xdelta path\\to\\xdelta3.exe]
    py apply_patch.py --selftest

A game folder must hold default.xbe; an .iso / .xiso is patched in place.
Either way the original is kept as *.bak first (an existing .bak is never replaced).
Any input other than the USA or Europe Rev 1 or Rev 0 default.xbe is refused and nothing is written.
"""
import glob
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.dirname(HERE))  # repo layout: xdvdfs_extract.py sits one level up
from xdvdfs_extract import SECTOR, image_files  # noqa: E402

XBE = {  # stock default.xbe SHA1 -> (patched SHA1, xdelta file)
    "10efb868f13d6944aa6684a52cac5156393f14c5": ("1c5d050121f28f3b0a9fc51b16ce5e939c2cf0b6", "GTA SA (USA) Rev 1/default.xbe.xdelta"),  # USA Rev 1
    "1ceae5be753b3675ce8c5c79d7f496dfc0ad597d": ("2e29e580cac10c7bde9ade85a9ede87e57cb2e9d", "GTA SA (USA) Rev 0/default.xbe.xdelta"),  # USA Rev 0
    "f0ed7d693c5b9b579ffef38cf40ae0efae6a71d3": ("b156f8d30fa3605598bd24749f86d935f3261d77", "GTA SA (Europe) Rev 1/default.xbe.xdelta"),  # Europe Rev 1
    "7a424b08e79a4feba39ec8acf2168c6c94bc0b5a": ("81ae648723fba1c91c9af87a33ac2159329038b9", "GTA SA (Europe) Rev 0/default.xbe.xdelta"),  # Europe Rev 0
}
OLDER = {
    "82bdd34782b8bf02f19b10a21fac1bbf7ec3b4ad": "PS2 Atmosphere v1.7.0 (USA Rev 1)",
    "44a8573c730c26cd0ed861f7c65157ba5bfb3e87": "PS2 Atmosphere v1.7.0 (USA Rev 0)",
    "69a134f4856391849b6a1b9f52f6076a401a5ba6": "PS2 Atmosphere v1.7.0 (Europe Rev 1)",
    "99bec074a679f957e0f7a13277e8f227c4a287df": "PS2 Atmosphere v1.7.0 (Europe Rev 0)",
    "6a64638fa992a06ec7345dba4dc51f0e84e466a4": "PS2 Atmosphere v1.6.3 (USA Rev 1)",
    "bfefdfa43a2f6bf10ee40a78f5e36f1df3ee8924": "PS2 Atmosphere v1.6.3 (USA Rev 0)",
    "e1d93ebc2cdde2e802262dfaf7fecf4de11d781a": "PS2 Atmosphere v1.6.3 (Europe Rev 1)",
    "398ec233ccb4e193f73cacc719c53863b7ff539b": "PS2 Atmosphere v1.6.3 (Europe Rev 0)",
    "ee0f1b06bb02643ceb581bfd9d468254f3a66068": "PS2 Atmosphere v1.6.2 (USA Rev 1)",
    "85f3590c9effcb5b193d7ac8733fd1b7f6438e4d": "PS2 Atmosphere v1.6.2 (USA Rev 0)",
    "12b93cd7e127d7be0aca3954115718c0bab3f9a6": "PS2 Atmosphere v1.6.2 (Europe Rev 1)",
    "0b60f7cb9ddaf3068c874874a6af292ff17a09f9": "PS2 Atmosphere v1.6.2 (Europe Rev 0)",
    "8484c88a127aa37c66c73722443b19c7658eadd2": "PS2 Atmosphere v1.6.1 (USA Rev 1)",
    "bebd188b8e919161dfb435d1b1e58c8af2f22eee": "PS2 Atmosphere v1.6.1 (USA Rev 0)",
    "5869c04c43070cead4b8f547610cd4e28e56d932": "PS2 Atmosphere v1.6.1 (Europe Rev 1)",
    "1cec0b9235e6b2288dbb3a1ead67b0b6e0c456b6": "PS2 Atmosphere v1.6.1 (Europe Rev 0)",
    "cc1766fb6e834df8b82c78e18776e03333707944": "PS2 Atmosphere v1.6 (USA Rev 1)",
    "f847e4cbd8974af7721945c74f76f4f5e7109717": "PS2 Atmosphere v1.6 (USA Rev 0)",
    "60ed11f7510d4d855bdcc48b5b6db160fa8ddaa4": "PS2 Atmosphere v1.6 (Europe Rev 1)",
    "6fc1463ec29d51cefff35f7107315d162096fc98": "PS2 Atmosphere v1.6 (Europe Rev 0)",
    "e421d5a0a27b89055ed5152bd67f5da4ae2f41f3": "PS2 Atmosphere v1.5.1 (USA Rev 1)",
    "b3b6ff3a3075b937c83e976e03a11f343d4b4fc7": "PS2 Atmosphere v1.5.1 (USA Rev 0)",
    "d6ecf7861b5e683602c0b6a40ada4c2e334ead92": "PS2 Atmosphere v1.5.1 (Europe Rev 1)",
    "c27e5122ca139a50fd14aca66ddb9a28476edc94": "PS2 Atmosphere v1.5.1 (Europe Rev 0)",
    "734ea5e4ef3edc2c2385f3c0fb419faa3b813a95": "PS2 Atmosphere v1.5 (USA Rev 1)",
    "ada446d1126b051f64d65874047987faaac2bf8a": "PS2 Atmosphere v1.5 (USA Rev 0)",
    "05763dbd2e9a03df68b87e76075961f12803f9c8": "PS2 Atmosphere v1.5 (Europe Rev 1)",
    "713d6523ccd6d94c5c9cf7483f6c134376cfb5ac": "PS2 Atmosphere v1.5 (Europe Rev 0)",
    "8581a9d0d5f3161a09ea0ba99e9bceb4fcaa7ff4": "PS2 Atmosphere v1.4 (USA Rev 1)",
    "8212c07e7952818bf7d0bfaefad6af12ddb779dd": "PS2 Atmosphere v1.4 (USA Rev 0)",
    "68631bc44a959f5658bfa5a81e7bf9ca920da06a": "PS2 Atmosphere v1.4 (Europe Rev 1)",
    "97d859222f39293551ca721ca36fd46faeb722f3": "PS2 Atmosphere v1.4 (Europe Rev 0)",
    "2d1829b5647f05930290d6e56425a4b656b8937b": "PS2 Atmosphere v1.0",
    "84e14eef41e0e83d7191a66973c99959815d7553": "PS2 Atmosphere v1.1–v1.3 (USA Rev 1)",
    "6883102c897eaa58e8e01fb41a51b9c4b44b481d": "PS2 Atmosphere v1.2–v1.3 (USA Rev 0)",
    "d4b4a593033690afcf298073e2a2eafac07eb15d": "PS2 Atmosphere v1.3 (Europe Rev 1)",
    "acd8ea4a872186adf7e67e6f9e1aec5340bbf346": "PS2 Atmosphere v1.3 (Europe Rev 0)",
}


def sha1(data):
    return hashlib.sha1(data).hexdigest()


def find_xdelta(arg):
    found = [arg] if arg else glob.glob(os.path.join(HERE, "xdelta3*")) + [shutil.which("xdelta3")]
    exe = next((p for p in found if p and os.path.isfile(p)), None)
    if not exe:
        raise SystemExit("xdelta3 not found: put xdelta3.exe next to this script or pass --xdelta <path>")
    return exe


def pick(have, table=XBE):
    """((stock, mod), xdelta file) for a stock or already-patched SHA1, else None."""
    for stock, (mod, patch) in table.items():
        if have in (stock, mod):
            return (stock, mod), patch
    return None


def xdelta_decode(exe, xbe, patch):
    with tempfile.TemporaryDirectory() as tmp:
        src, out = os.path.join(tmp, "in.xbe"), os.path.join(tmp, "out.xbe")
        with open(src, "wb") as f:
            f.write(xbe)
        subprocess.run([exe, "-d", "-f", "-s", src, os.path.join(HERE, patch), out], check=True)
        with open(out, "rb") as f:
            return f.read()


def backup(path):
    """Copy path to path.bak once; the copy goes through .part so a failed copy never looks like a backup."""
    if not os.path.exists(path + ".bak"):
        shutil.copyfile(path, path + ".bak.part")
        os.replace(path + ".bak.part", path + ".bak")


def patched(name, data, hashes, fn):
    """New bytes for one file, None if it is already patched; exits on any mismatch."""
    stock, mod = hashes
    have = sha1(data)
    if have == mod:
        print(f"{name}: already patched")
        return None
    if have in OLDER:
        raise SystemExit(f"{name} is {OLDER[have]}: put the original back (default.xbe.bak) and run again; nothing written")
    if have != stock:
        raise SystemExit(f"{name}: SHA1 {have} is not GTA SA USA / Europe Rev 1 or Rev 0 ({', '.join(XBE)}); nothing written")
    new = fn(data)
    if sha1(new) != mod or len(new) != len(data):
        raise SystemExit(f"{name}: patch result has SHA1 {sha1(new)}, expected {mod}; nothing written")
    return new


def run(target, exe):
    name = "default.xbe"

    def patch_xbe(data):
        hashes, patch = pick(sha1(data)) or (("", ""), None)   # unknown input: patched() refuses it
        return patched(name, data, hashes, lambda d: xdelta_decode(exe, d, patch))

    if os.path.isdir(target):
        path = os.path.join(target, name)
        with open(path, "rb") as f:
            new = patch_xbe(f.read())
        if new is not None:
            backup(path)
            with open(path, "wb") as f:
                f.write(new)
            print(f"patched {path}")
        return
    with open(target, "rb") as f:
        base, files = image_files(f)
        where = {path.lower(): (base + start * SECTOR, size) for path, start, size in files}
        if name not in where:
            raise SystemExit(f"{name} not found at the image root; nothing written")
        off, size = where[name]
        f.seek(off)
        old = f.read(size)
    new = patch_xbe(old)  # same length as old, so it fits in place
    if new is None:
        return
    print(f"backing up {target} -> {target}.bak (needs as much free space as the image)")
    backup(target)
    with open(target, "r+b") as f:
        f.seek(off)
        f.write(new)
    print(f"patched {name} inside {target}")


def selftest():
    h = (sha1(b"stock"), sha1(b"mod!!"))
    assert patched("t", b"stock", h, lambda d: b"mod!!") == b"mod!!"
    assert patched("t", b"mod!!", h, lambda d: 1 / 0) is None            # already patched: fn not called
    OLDER[sha1(b"old!!")] = "test v0"
    for data, fn in ((b"other", lambda d: b"mod!!"),                      # wrong input
                     (b"old!!", lambda d: b"mod!!"),                      # an older release
                     (b"stock", lambda d: b"bad!!")):                     # wrong result
        try:
            patched("t", data, h, fn)
            raise AssertionError("not refused")
        except SystemExit:
            pass
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "game.iso")
        for content in (b"stock", b"mod!!"):
            with open(p, "wb") as f:
                f.write(content)
            backup(p)
        with open(p + ".bak", "rb") as f:
            assert f.read() == b"stock"                                   # an existing backup is never replaced
        assert os.listdir(tmp) == ["game.iso", "game.iso.bak"]            # no .part left behind
    assert pick(sha1(b"x"), {sha1(b"x"): ("m", "a.xdelta")}) == ((sha1(b"x"), "m"), "a.xdelta")
    assert pick("m", {sha1(b"x"): ("m", "a.xdelta")})[1] == "a.xdelta"               # an already-patched file
    assert pick("zz", {sha1(b"x"): ("m", "a.xdelta")}) is None                       # unknown: patched() refuses
    assert {pick(s)[1] for s in XBE} == {f"GTA SA ({r}) Rev {n}/default.xbe.xdelta" for r in ("USA", "Europe") for n in (1, 0)}
    assert all(pick(h) is None for h in OLDER)
    assert all(pick(mod) == pick(stock) for stock, (mod, _) in XBE.items())
    print("apply_patch selftest OK")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args in ([], ["--selftest"]):
        selftest()
    else:
        exe = args[args.index("--xdelta") + 1] if "--xdelta" in args else None
        run(args[0], find_xdelta(exe))

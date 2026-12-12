# AGENTS.md — GTA SA Xbox: PS2 Atmosphere

Guidance for coding agents working in this repository.

## Project Overview

**PS2 Atmosphere** is a binary patch mod for *Grand Theft Auto: San Andreas* on the original Xbox (USA Rev 1 / Rev 0 and Europe Rev 1 / Rev 0). It restores the PS2 visual atmosphere (colour filter, soft blur, radiosity glow, building lighting, foliage alpha-test semantics, neutral gamma, and built-in PS2 `stream.ini` defaults) via surgical in-place x86 patches to `default.xbe`, while keeping Xbox advantages (DXT textures, longer LOD draw distance, 480p output, Xbox camera-space reflection mapping).

- **Whole mod = `default.xbe` only** (since v1.1; `stream.ini` and `timecyc.dat` remain stock).
- **Current shipped version:** v1.5 (hybrid vehicle reflections, border and SpeedFX fixes).
- **Reference docs:** `README.md` (overview & release commands), `docs/PLAN.md` (architecture, anchors, hypotheses), `docs/findings.md` (dated lab log of addresses, experiments, and verification), `docs/ROADMAP.md` (post-release ideas and testing gaps).

## Repository Layout

Tracked:
- `patches/` — One Python generator (`p*.py`) per patch using Keystone/Capstone, plus generated `*.json` (`rev1` default, `.rev0.json`, `.eu1.json`, `.eu0.json`) and proven address maps (`rev0_map.json`, `eu1_map.json`, `eu0_map.json`).
- `tools/` — XBE patcher (`xbe_patch.py`), cross-revision address mapper (`rev0_map.py`), whole-ISO VCDIFF builder (`iso_xdelta.py`), live emulator harnesses (`xemu_gdb.py`, `pcsx2_pine.py`, `ps2_cheats.pnach`), and image metrics/models (`compare.py`, `predict_filter.py`).
- `release/` — Player-facing installer (`apply_patch.py`), `README.md`, and `install_instructions.txt`.
- `xdvdfs_extract.py` — XDVDFS image reader/extractor (used by `release/apply_patch.py` and local workflows).
- `docs/` — Engineering plan, lab log, roadmap, and README media.

Untracked / gitignored (local machine only):
- `Microsoft - Xbox/`, `Sony - PlayStation 2/` — Original game dumps. **Read-only; never modify or commit.**
- `work/` — Working copies of stock `default.xbe` and `.xiso` images (`work/xbox/`, `work/xbox_rev0/`, `work/xbox_eu1/`, `work/xbox_eu0/`), plus emulator sandboxes.
- `captures/` — Emulator screenshots and `metrics.json` from validation runs.
- `dist/` — Built `.xbe` outputs and `SA-PS2Atmosphere-v*.zip` release archives.
- `CLAUDE.local.md` — Optional machine-specific paths/notes (never committed).

## Supported Targets

USA Rev 1 is the canonical VA reference for all patch generators and docs. In USA Rev 1 `default.xbe`:
- File offset = `VA - 0x10000` (`.text`), `VA - 0xFB60` (`.data`), `VA - 0x10280` (`.rdata`).
- Any `.data` VA `>= 0x3D2C04` is BSS (zero-initialized at boot; never patchable in-file).

| Tag | Edition | Title ID | Work dir | Stock `default.xbe` SHA-1 | v1.5 Patched SHA-1 | Patches |
|---|---|---|---|---|---|---|
| `rev1` (default) | USA Rev 1 (Platinum Hits / Trilogy) | `545400A3` | `work/xbox/` | `10efb868f13d6944aa6684a52cac5156393f14c5` | `734ea5e4ef3edc2c2385f3c0fb419faa3b813a95` | P2–P7, P9 |
| `rev0` (`--rev0`) | USA Rev 0 (original release) | `54540082` | `work/xbox_rev0/` | `1ceae5be753b3675ce8c5c79d7f496dfc0ad597d` | `ada446d1126b051f64d65874047987faaac2bf8a` | P2–P7, P9 |
| `eu1` (`--eu1`) | Europe Rev 1 | `545400A4` | `work/xbox_eu1/` | `f0ed7d693c5b9b579ffef38cf40ae0efae6a71d3` | `05763dbd2e9a03df68b87e76075961f12803f9c8` | P2–P9 |
| `eu0` (`--eu0`) | Europe Rev 0 (original release) | `54540086` | `work/xbox_eu0/` | `7a424b08e79a4feba39ec8acf2168c6c94bc0b5a` | `713d6523ccd6d94c5c9cf7483f6c134376cfb5ac` | P2–P9 |

Cross-revision VAs are resolved via `tools/rev0_map.py` (`A(va)`). Never hardcode unverified offsets for non-Rev 1 builds; let `rev0_map.py` prove them by instruction alignment / xref agreement and update `patches/*_map.json`.

## Patch Set & Dependencies

| Patch | Script | Purpose | Dependencies / Notes |
|---|---|---|---|
| **P1** | `patches/p1_colourfilter.py` | Initial PS2 colour filter (historical) | **Superseded by P2**; conflicts with P2 (`xbe_patch.py` rejects overlap) |
| **P2** | `patches/p2_filterblur.py` | PS2 colour filter + soft blur; disables stock Xbox blur pass | Moves body into dead Xbox blur pass (`0x24ECAA`) |
| **P2b** | `patches/p2b_copy_border.py` | Extend the unscaled framebuffer copy by one texel | Keep the final 31 bytes before `0x24F133` reserved |
| **P2c** | `patches/p2c_speedfx.py` | Refresh the filtered frame before SpeedFX | Keep the helper at `0x24F105` on Rev 1. Moving it five bytes later froze XeFu 1 |
| **P3** | `patches/p3_radiosity.py` | Fixed-function PS2 radiosity glow (SkyGfx model) | Rewrites `0x24DF8E` in place |
| **P4** | `patches/p4_building_ambient.py` | PS2 building lighting (G 0.91 / N 0.80 / KA 1.80) on building pipes only | Pure scalar SSE (see XeFu rule below); skips vehicle/unlit pipes |
| **P5** | `patches/p5_display_gamma.py` | Neutral display gamma ramp at default brightness (256) | Repoints `addss` operand to existing read-only `0.35` constant |
| **P6b** | `patches/p6b_dualpass.py` | Dual-pass PS2 alpha-test semantics for building foliage | `requires`: `p2_filterblur` |
| **P7** | `patches/p7_ini_defaults.py` | Bakes PS2 `stream.ini` defaults (blur 8, radiosity on) into XBE | `requires`: `p2_filterblur`, `p3_radiosity` |
| **P8** | `patches/p8_eu_regionfree.py` | Drops EEPROM `XGetGameRegion()` check so Europe builds run on any console | Europe (`--eu1` / `--eu0`) only |
| **P9** | `patches/p9_veh_reflections.py` | Hybrid C, Xbox camera-space EnvMap1 with PS2-style material lighting | Verify the three shader words against unique Rev 1 instruction sequences |

Both ranges above use USA Rev 1 addresses. Include P2b and P2c in every v1.5 build.

## Hard Rules & Engineering Invariants

1. **No copyrighted bytes or local details in Git.**
   - Patch JSONs must guard original bytes with `orig_sha1` (never raw Rockstar `orig` hex bytes).
   - Never commit game dumps, `.iso`/`.xiso`/`.xbe` files, BIOS names, or machine-specific emulator/backup paths. Keep local setup details in `CLAUDE.local.md`.
   - Never write into `Microsoft - Xbox/` or `Sony - PlayStation 2/` or overwrite stock inputs.
2. **Preserve XBE layout and safety checks.**
   - Every patch writes in place without changing `default.xbe` size, avoids BSS, and avoids overlaps.
   - Patch generators must verify stock instructions via Capstone before emitting JSON, and include a `--selftest`.
   - When modifying D3D/RW render states (e.g., `D3D__TextureState` at `0x36BBC8`, dirty flags `0x36E280`), restore them before returning so HUD/2D rendering is unaffected.
3. **Xbox 360 backward-compatibility (XeFu) safety.**
   - In x86 patches (especially hot rendering paths like P4), **avoid packed SSE instructions, `xmm2` usage, and `0xCC` (`int3`) padding**. Use pure scalar SSE (`movss`, `comiss`, `mulss`, `subss`, `movaps`) and `0x90` (NOP) padding, and explicitly verify register preservation in `--selftest`. (Packed SSE / `xmm2` / `int3` in P4 caused XeFu cutscene crashes in *Ryder* and *Catalyst*, fixed in v1.4.)
4. **Keep multi-revision parity.**
   - Any patch change must be regenerated and verified for all 4 targets (`rev1`, `--rev0`, `--eu1`, `--eu0`), and `xbe_patch.py` must apply cleanly to each stock XBE.
   - When shipping a new version, update `XBE` and `OLDER` SHA-1 tables in `release/apply_patch.py` and keep `release/README.md`, `release/install_instructions.txt`, and `README.md` consistent.
5. **Evidence discipline.**
   - Distinguish `[C]` Confirmed (from bytes/live runs), `[S]` Strongly inferred, and `[H]` Hypothesis.
   - Record new reverse-engineering addresses, experiments, and verification verdicts in `docs/findings.md`.

## Common Workflows

Environment: Python 3.13 (`py` on Windows) with `capstone`, `keystone-engine`, `pefile`, `pillow`, `numpy`; `xdelta3` for release diffs.

### Run self-tests
Every tool and patch generator has a `--selftest` mode:
```powershell
py tools/xbe_patch.py --selftest
py tools/rev0_map.py --selftest
py tools/iso_xdelta.py --selftest
py tools/compare.py --selftest
py tools/predict_filter.py --selftest
py tools/xemu_gdb.py --selftest
py tools/pcsx2_pine.py --selftest
py release/apply_patch.py --selftest
py patches/p4_building_ambient.py --selftest
py patches/p9_veh_reflections.py --selftest
```

### Regenerate a patch JSON (all 4 revisions)
```powershell
py patches/p4_building_ambient.py
py patches/p4_building_ambient.py --rev0
py patches/p4_building_ambient.py --eu1
py patches/p4_building_ambient.py --eu0
```

### Build patched `default.xbe`
```powershell
# USA Rev 1 (repeat with *.rev0.json / *.eu1.json / *.eu0.json + p8 for Europe)
py tools/xbe_patch.py work/xbox/default.xbe dist/default_v1.5.xbe `
  patches/p2_filterblur.json patches/p2b_copy_border.json patches/p2c_speedfx.json `
  patches/p3_radiosity.json patches/p4_building_ambient.json `
  patches/p5_display_gamma.json patches/p6b_dualpass.json patches/p7_ini_defaults.json patches/p9_veh_reflections.json
```

### Live emulator capture & comparison
```powershell
# Freeze scene in xemu (-s GDB stub on port 1234) or PCSX2 (PINE on port 28011)
py tools/xemu_gdb.py clock 19 0
py tools/xemu_gdb.py weather 0
py tools/xemu_gdb.py capture captures/<scene>/xbox_patched.png

# Compute metrics & diff images against captures/<scene>/ps2.png
py tools/compare.py captures/<scene>
```

### Release packaging
See `README.md` ("Building the release") for the exact `xdelta3` and `tools/iso_xdelta.py` commands to generate `default.xbe.xdelta`, `xiso.xdelta`, and `iso.xdelta` per version folder and zip `dist/SA-PS2Atmosphere-v<ver>.zip`. Always verify decoded outputs with `xdelta3 -d` and `py release/apply_patch.py --selftest` before publishing.

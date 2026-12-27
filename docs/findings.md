# Findings log

One entry per experiment / RE target: hypothesis, prediction, result, Confirmed/Refuted. Evidence legend as in PLAN.md.

## 2026-09-23 — Phase 0: workspace and tools

- `work/xbox/default.xbe` and `work/xbox/stream.ini` are copies of the originals; SHA1 match (`10efb868…` / `67732726…`) [C].
- XBE section table [C]: `.text` VA 0x11000 raw 0x1000 (Δ0x10000); `.rdata` Δ0x10280; `.data` Δ0xFB60, raw ends at VA 0x3D2C04 (BSS above); `D3D` VA 0x35AD80 Δ0xDD80 (raw 0x10B44 < vsize 0x14418, so the deferred-state area near 0x36BBF8 is partly BSS). `xbe_patch.py` maps VAs through this table.
- `0x24F007` begins `55 8B EC 53 56 33 DB 57 43 53 6A 09 FF 15 80 DE 75 00` = prologue + `RwRenderStateSet(9 filter, 1 nearest)` — consistent with PLAN §9 ColourFilter [C].
- Installed: xemu 0.8.136 (`E:\Emuladores\xemu`), Ghidra 12.1.4 (`F:\Tools\ghidra`, JDK 21), numpy, keystone-engine, capstone (was missing on py 3.13). xdelta already at `F:\Tools\xdelta`.
- Tools: `tools/xbe_patch.py`, `tools/predict_filter.py`, `tools/compare.py`, `tools/xemu_gdb.py`, each with an assert self-check (`--selftest`, all pass; `xemu_gdb` against a fake RSP stub, not yet a live xemu). `predict_filter` reproduces the PLAN §6 LA 12:00 gains for both formulas using in-memory alpha 254 (timecyc 127 ×2) [C].

## 2026-09-23 — RE target 6: clock / weather / player (static)

### Xbox (`default.xbe` Rev 1)

| Item | Address | Evidence |
|---|---|---|
| CClock::Initialise(eax = ms/minute) | 0xEBBA6 (sets 12:00, day 1, month 1, weekday 4) | [C] |
| CClock::SetGameClock(h, m, day) | 0xEBBE4 | [C] |
| CClock::Update | 0xEBD11 | [C] |
| ms_nGameClockHours (byte) | 0x55F3DF | [C] |
| ms_nGameClockMinutes (byte) | 0x55F3DE | [C] |
| ms_nGameClockSeconds (word) | 0x55F3DC | [C] |
| day / month / weekday (bytes) | 0x55F3E0 / 0x55F3E1 / 0x55F3DA | [C] |
| ms_nLastClockTick / ms_nMillisecondsPerGameMinute | 0x55F3E4 / 0x55F3E8 (signed compare; also written at 0x163D4C) | [C] |
| CTimer::m_snTimeInMilliseconds | 0x56B9CC | [C] |
| CCheat active flags read by Update | 0x45660B (faster clock), 0x456637, 0x456638 (clock-stop cheats) | [S] names |
| CWeather::Update | 0x26025D | [C] |
| OldWeatherType / NewWeatherType / ForcedWeatherType (short) | 0x5E62FC / 0x5E62F8 / 0x5E62F4 | [C] (Update: Old=New; New = Forced≥0 ? Forced : list[(idx+1)%64]) |
| WeatherTypeInList / InterpolationValue | 0x5E62EC / 0x5E62E8 | [C] |
| Weather cheat handlers (Old=New=Forced=k) | 0x39D9D… | [C] |
| CWorld::Players (stride 0x190) / PlayerInFocus (byte) | 0x6C8F18 / 0x56BC54 | [C] (FindPlayerPed 0x102F07) |
| FindPlayerEntity / FindPlayerCoors | 0x102EA0 / 0x102F37 | [C] |
| CPed: bInVehicle bit / m_pVehicle / heading | +0x46D bit0 / +0x58C / +0x558, +0x55C (current, aiming) | [C] (heading live: −1.71 / 4.57 = same angle mod 2π) |
| Entity position | `[ent+0x14]` matrix → +0x30 (x,y,z floats); else `ent+4` | [C] |
| TheCamera placement / m_matrix | 0x6C44D4 / 0x6C44E4 | [S] |

### PS2 (`SLUS_209.46` v3.00; `$gp` = 0x66B870, set in crt0 at 0x100198)

| Item | Address | Evidence |
|---|---|---|
| CClock::SetGameClock | 0x22CD60 | [C] |
| CClock::Update | 0x22CF30 | [C] |
| hours / minutes (bytes), seconds (short) | 0x66BF2C / 0x66BF30 / 0x66BF34 | [C] |
| day / month / weekday | 0x66BF28 / 0x66BF24 / 0x66BF38 | [C] |
| LastClockTick / ms per minute | 0x66BF20 / 0x66BF1C | [C] |
| CTimer::m_snTimeInMilliseconds | 0x66C194 | [C] |
| CCheat flags read by Update | 0x88E28B, 0x88E2B7, 0x88E2B8 (same 0x2C spacing as Xbox) | [S] names |
| CWeather::ForceWeather / ForceWeatherNow / ReleaseWeather | 0x2BDF50 / 0x2BDF60 / 0x2BDFC0 | [C] |
| Old / New / Forced weather (short) | 0x66C4A4 / 0x66C4A8 / 0x66C4AC | [C] (Update shift at 0x2BC6CC) |
| WeatherTypeInList / InterpolationValue | 0x66C4B4 / 0x66C4B8 | [C] / [S] |
| CWorld::Players (stride 0x1BC) / PlayerInFocus | 0x70A160 / 0x66C1F4 | [C] |
| CPed: bInVehicle bit / m_pVehicle | +0x4A5 bit0 / +0x5CC | [C] |
| CPed heading | unknown — PS2 CPed offsets are not a constant shift of Xbox (0x38 vs 0x40) | [H] |
| Entity position | `[ent+0x14]` matrix → +0x30, same as Xbox | [C] |
| TheCamera placement / m_matrix | 0x6FF094 / 0x6FF0A4 | [S] |

### Consequences for the harness (E0)

- Clock freeze: continuously write hours/minutes/seconds (pnach place 1), or set ms-per-minute to 0x7FFFFFFF (signed compare → never ticks). On Xbox re-poke 0x55F3E8, since 0x163D4C also writes it.
- Weather freeze: write the same id to Old/New/Forced; with Forced ≥ 0 Update keeps New = Forced.
- `tools/ps2_cheats.pnach` implements clock + weather groups for the §16 scenes; installed as `PCSX2\cheats\SLUS-20946_2C6BE434.pnach`. CRC = XOR of all ELF words [C] (method reproduces PCSX2's logged `2F56CBC9` for Klonoa 2 SLUS_201.51).
- xemu: portable `E:\Emuladores\xemu\xemu.toml` points at the BIOS files, the official copyright-free `xbox_hdd.qcow2` (xemu-project/xemu-hdd-image) and the original Xbox ISO (read-only DVD). Teleport (pointer chase to the ped matrix) and PS2 heading are still open.
- Weather ids are taken from gta-reversed `eWeatherType` [S]; the code's special-cases (0x10, 0x13, and the 0/0xB/0x11/0x12 group) are consistent with it.

## 2026-09-24 — E0: xemu live validation

- The Redump ISO (video partition first) shows "insert an Xbox disc" in xemu. Fix: `work/xbox/gtasa_stock.xiso` = original ISO bytes from 0x18300000 to the end (game partition). The embedded `default.xbe` (sector 348678, 4018176 B) hashes to Rev 1 [C]. Patched builds = copy of this XISO with the XBE bytes replaced in place.
- xemu 0.8.136 `-s` boots it; `tools/xemu_gdb.py` works live [C]:
  - clock 0x55F3DF/0x55F3DE ticks (8:00 → 8:02); `clock 12 0` holds 12:00:00 after 10 s (ms-per-minute 0x7FFFFFFF freeze works);
  - `weather 1` holds Old/New/Forced = 1 (was 14/14/14 at boot);
  - Players[0].m_pPed = 0xEB71A0, matrix pos (2489.3, −1667.0, 13.3) = Grove Street;
  - PostFX floats at 0x6C88B8 have alpha 254 = timecyc 127 ×2 (loader doubling confirmed live); radiosity flag 0x5F4B1C = 0, postfx disable 0x5F4B1F = 0.

## 2026-09-24 — E0/E4 prep: deterministic check of the stock Xbox ColourFilter (Grove St, 12:00, SUNNY_LA)

- **Hypothesis (PLAN §5/§9):** stock Xbox output = `fb·(1 + c1·a1 + c2·a2)`, with a = vertex alpha and framebuffer-copy alpha = 1.0 (H3).
- **Setup:** world frozen via `CTimer::ms_fTimeScale` 0x56B9AC = 0 (4.0% → 0.86% changing px). Real ColourFilter args read by breakpoint at 0x24CAF5: c1 = (70,121,120, a240), c2 = (160,88,21, a254) = the 0x6C88B8 floats (lighting mult ≈ 1 at noon) [C]. Live RAM-only code patches (XBE on disk untouched): NOP `call ColourFilter` (raw frame); alpha of pass 1 or pass 2 forced to 0 (`movzx eax,[ebp+0xb|0xf]` → `xor eax,eax`).
- **Code [C]:** ColourFilter sets filter NEAREST, fog/ztest/zwrite off, raster = fb copy 0x5F4B28, vtxalpha on, SRC = SRCALPHA, DST = ONE, then draws two Im2D quads with vertex colour c1, then c2 (ARGB packed from the arg bytes, R at byte 0).
- **Result:** gain vs raw is spatially constant (road/wall/ground agree; IQR ≤ 0.03 on R/G). Per pass:
  - pass 2 alone: α2 = 0.585 / 0.587 / 0.592 (R/G/B), vertex a2 = 0.996;
  - pass 1 alone: α1 = 0.552 / 0.552 / 0.531, vertex a1 = 0.941;
  - both: gain 1.517 / 1.462 / 1.296 (PLAN's formula predicted 1.883 / 1.790 / 1.525).
  - The model `fb·(1 + Σ c·α)` holds (α is consistent across channels), but **α ≈ 0.58–0.59 × vertex alpha**, i.e. the effective framebuffer-copy alpha is a constant ≈ 0.585 (≈149/255), not 1.0.
- **Verdict:** H3 **Refuted** as stated (fb alpha ≠ 1). Stock Xbox formula corrected to `fb + fb·c1·(a1·k) + fb·c2·(a2·k)`, k ≈ 0.585 [C for this scene]. The origin of k (backbuffer alpha content vs. xemu NV2A behaviour) is open [H]; it matters for P1, since `ALPHAOP=MODULATE` would inherit it.
- **Also:** the PostFX disable-all byte 0x5F4B1F changes 19% of pixels vs NOP-ing only the ColourFilter call, so it is **not** a clean "raw" frame. E3/E4 must use the call-NOP raw frame.

## 2026-09-24 — E3: offline filter transplant (LS street by the tracks, (2277.4, −1254.4, 24.0), 12:00, SUNNY_LA)

- **Hypothesis H1:** the colour-filter formula explains most of the PS2/Xbox colour gap. *Prediction:* the PS2 formula applied to a raw Xbox frame lands near the PS2 capture; stock Xbox stays far.
- **Setup:** both emulators frozen (timeScale 0; PS2 timeScale = 0x66C1A8 = 0x938($gp) [C, live]). Same clock/weather/position via `xemu_gdb.py` / `pcsx2_pine.py` (PS2 heading +0x598/+0x59C written; PS2 CJ drifted 3.6 m before capture). PCSX2 software renderer 1× (per-game ini). Xbox raw = ColourFilter call NOP'd in RAM. PS2 formula applied with the real call-site args c1 (70,121,120,a240), c2 (160,88,21,a254) → `xbox_raw_ps2formula.png`. Files in `captures/ls_2277_noon/`.
- **Result (matched regions, CIE76 ΔE vs PS2):**

| Region | PS2 RGB | Xbox stock | Xbox raw + PS2 formula | ΔE stock | ΔE PS2-formula |
|---|---|---|---|---|---|
| ground left of CJ | 141 118 61 | 121 108 74 | 143 121 63 | 14.5 | **1.1** |
| railway | 108 92 45 | 103 96 73 | 122 107 62 | 14.9 | **6.4** |
| sky (hue-classified) | 64 229 238 | 67 190 229 | 80 218 233 | — | G gap 39 → 11 |

  Global stats are skewed by framing (a parked car on PS2, xemu menubar in the top 12 rows, no Xbox HUD): saturation PS2 0.615 / stock 0.460 / PS2-formula 0.549; R/B 0.82 / 0.75 / 0.97.
- **Verdict:** H1 **Confirmed** (visually and on the matched ground/rail patches). Residual: the PS2-formula frame is a little too red in the sky (R 80 vs 64) and the PS2 has darker shadows (lum p5 0.087 vs 0.154). Candidates: radiosity (not modelled), the per-pass clamp points, or c1 on PS2 differing from the Xbox call-site value [H].
- **Harness notes:** set `display.ui.show_menubar = false` in xemu.toml (the menubar appears in captures on mouse-over); give the PS2 camera time to settle before freezing.

## 2026-09-24 — RE targets 1–2 + diagnosis of the k ≈ 0.585 filter factor

**RE target 1 — fb copy `0x24BB7B` [C]:** not CopyRects. It ends the scene camera `[0x5B8528]`, begins the postfx camera `[0x5F4B30]` (its raster is the copy `[0x5F4B28]`), draws the Im2D quad at 0x5C72A8 (0..640 × 0..480, vertex colour FFFFFFFF, texel-space UVs 0.5..640.5 = linear texture) textured with the screen raster `[0x5F4B2C]` (vtxalpha 0, ztest/zwrite/fog off, address CLAMP, cull none), then restores the scene camera.
- Copy raster: RwRaster 1024×512×32; D3D texture at plugin +0x34 → `D3DPixelContainer` {Common 0x000C0001, Data phys, Format 0x09A10729 = fmt 0x07 **X8R8G8B8 swizzled**}. Screen raster: 640×480×32, surface 0x36D7F4 in the D3D section, fmt 0x1E LIN_X8R8G8B8, pitch 2560. Guest VA = 0x80000000 | Data.
- ColourFilter quad at 0x5C7318: 0..1024 × 0..512, UV 0..1 plus a half texel, rhw 1.111 → samples the 1024×512 copy 1:1.

**RE target 2 — Xbox D3D texture-stage state [C]:** `D3D__TextureState` base **0x36BBC8**, 0x80 bytes per stage, XDK 5849 order (ADDRESSU 0, ADDRESSV 1, MAGFILTER 3, MINFILTER 4, MIPFILTER 5, COLOROP 12, COLORARG0/1/2 13/14/15, ALPHAOP 16, ALPHAARG0/1/2 17/18/19, RESULTARG 20, TEXCOORDINDEX 28). Values: D3DTOP DISABLE 1, SELECTARG1 2, SELECTARG2 3, MODULATE 4, MODULATE2X 5; D3DTA DIFFUSE 0, CURRENT 1, TEXTURE 2. During ColourFilter: stage0 COLOROP = ALPHAOP = MODULATE(DIFFUSE, TEXTURE), CLAMP, POINT; stage1 DISABLE. Dirty flags 0x36E280 = 0x20 at that point.

**Diagnosis of k (live pass-2 probes, pass 1 alpha = 0, c2 forced via `push imm8; pop reg` RAM patches):**
- gain − 1 = k·c·a with k = 0.585 ± 0.005, constant over channel, colour value (64/127) and vertex alpha (64/128/255) [C].
- rhw 1.111 / 20 / 1.0 → same k; c2 = 0 → gain exactly 1 (no additive term) → **fog/depth refuted**.
- Blend ONE/ONE with a = 128 → gain − 1 = 0.585·c (alpha unused) → **k is in the colour path** (combiner output = 0.585·texel·diffuse), not in the blend factor.
- Copy texels in guest RAM equal the backbuffer exactly (Morton-swizzle check at 7 points) → the data in RAM is not darkened. (xemu keeps render targets on the GPU, so RAM may not be what gets sampled.)
- RW alpha test kills a = 0 source pixels (a0 + ONE/ONE adds nothing).
- By the book (MODULATE, X8 texture, SRCALPHA/ONE) real hardware gives k = 1. The HUD (also Im2D + MODULATE) does not look darkened, so k is specific to sampling this render-target texture.

**Status:** H-a (fb alpha) refuted, H-b refuted, fog refuted. Leading hypothesis **H-c: xemu artefact when sampling a render-target texture** [H] — needs a hardware or second-emulator reference. Consequences:
- The E3 transplant stays valid (the raw frame has no filter).
- On real hardware the stock Xbox gain should be the PLAN's 1.88/1.79/1.53 (brighter, more washed out than xemu's 1.52/1.46/1.30).
- P1 must be designed to hardware semantics; xemu validation then needs k in the prediction, until k is explained.

## 2026-09-24 — k cross-check on Cxbx-Reloaded (HLE)

- Cxbx-Reloaded CI-585c49a runs `work/xbox/game/default.xbe` (a copy of the extracted folder). CJ is invisible, but the scene renders. The XBE lives at its own VAs inside `cxbxr-ldr.exe`, so `xemu_gdb.py --cxbx` pokes memory via Read/WriteProcessMemory (the same addresses work: clock, ped, code). Capture needs PrintWindow flag 2 on the D3D9 child window (automatic fallback in `capture`).
- Same scene/state, same RAM patches: pass 2 alone k = 0.581 / 0.583 / 0.577 (a255); ONE/ONE a128 identical to SRCALPHA a255 → colour path; stock full-filter gain **1.519 / 1.462 / 1.304** (xemu 1.517 / 1.462 / 1.296).
- **Verdict:** H-c (xemu artefact) **Refuted**. Two independent GPU implementations (LLE NV2A vs HLE D3D8→D3D9) agree, so k ≈ 0.58 comes from the game's D3D state/data. The PLAN's "Xbox gain 1.91 / 1.76 / 1.42" (k = 1) is wrong for the real game. Stock Xbox = `fb·(1 + 0.585·(c1·a1 + c2·a2))` [C for this scene; both emulators].
- Remaining candidates (matter for P1, because stage-state MODULATE2X only works if the fixed-function stages are what is really active) [H]:
  1. a pixel shader still bound during PostFX (stage states ignored; the PS computes tex·diffuse·const);
  2. the copy pass `0x24BB7B` stores fb·0.585 on the GPU (guest RAM compare in xemu could be stale);
  3. RW's Xbox Im2D draws through a vertex shader that scales diffuse;
  4. a D3D state not yet read (e.g., a stage-0 texture-transform or colour-sign side effect).

## 2026-09-24 — Where k lives (continued)

Symbols come from the Cxbx-Reloaded symbol cache (`E:\Emuladores\Cxbx-Reloaded\SymbolCache\GTA San Andreas-80a6f8dd6db3ccc6.ini`, 354 XDK 5849 functions and D3DRS addresses, e.g. SetPixelShader 0x368270, SetVertexShader 0x35CF30, DrawIndexedVertices 0x360610, D3DRS_FogEnable 0x36E3F8).

- Device global `[0x36E278]`; current pixel shader `[dev+0x784]`; current vertex shader `[dev+0x794]` [C].
- During ColourFilter: **pixel shader = 0** (fixed function) [C]. RW `Im2DRenderIndexedPrimitive` 0x2ABA40 copies the vertices verbatim (movntq), calls the 2D setup 0x2AB710 (SetPixelShader(0); with a texture: COLOROP = ALPHAOP = MODULATE, ARG1 DIFFUSE, ARG2 TEXTURE; VS 0x3D4D18), then DrawIndexedVertices [C].
- Im2D vertex shaders (created at 0x2AB5A2; decl/func in .rdata): 0x3D4D18 = {oPos = v0·c96 + c97, oPos.w = 1/v0.w, **oD0 = v1**, oT0 = v2}; 0x3D4D1C = no texcoord; 0x3D4D20 = no colour. No oFog write, no colour scaling [C]. RW uploads only c96/c97 (viewport).
- Render state at the draw: FOGENABLE 0, ZFUNC ALWAYS, ALPHATEST on (GREATER, ref 2), SRCBLEND SRCALPHA, DESTBLEND ONE, BLENDOP ADD, BLENDCOLOR 0, COLORWRITE all, DITHER 1 [C].
- **Texture-less probe** (raster push → 0, ONE/ONE, c2 = (64,32,16,a255)): the result is an addition of +37/+19/+10 = 0.58·c → k is on the **diffuse** side, not in the texture/copy [C].
- The HUD (Im2D) is not visibly scaled (clock digits 225,225,225) → k is draw-specific; cause still unknown [H]. A float 0.585 at 0x36A4D4 (D3D section) is part of a log2 table {0, 0.585, 1, 1.322, 1.585} with no code reference, so it's a coincidence.
- **Decision for P1:** treat k as an empirical property of this draw (present in LLE xemu and HLE Cxbx). The P1 colour constants get a single tunable k (default 0.585), so the patched output matches the PS2 formula in the emulators. Hardware validation remains open (if k = 1 on hardware, re-tune one constant).

## 2026-09-24 — k solved: the Xbox blur pass; P1 built and E4 (live, RAM-only)

**k = the Xbox-only blur pass `0x24ECAA` [C].** It runs after ColourFilter (called at 0x24CC89 with count `[0x3CE7B4]` = 2, alpha `[0x3CE7B8]` = 60, UV-offset scale `[0x3CE7B0]` = 1, enable byte `[0x3CE7AD]` = 1; static .data defaults, no direct writers). Each iteration draws the **pre-filter copy** `[0x5F4B28]` full-screen (colour 255,255,255, a = 60, default SRCALPHA/INVSRCALPHA) with slightly larger UV offsets. Two lerps at 60/255 → `out = 0.585·F + 0.415·raw`, and **(1 − 60/255)² = 0.5854** = the measured k.
- Evidence: in replace mode the output is `0.415·raw + 0.585·F` (pass-1-only probes with MODULATE/2X/4X fit this); with `0x3CE7AD` = 0 the additive-probe k goes from 0.489 to 0.83 (ratio 0.589).
- H-a (fb alpha), H-b, H-c (xemu), fog, VS scaling and pixel shader are all refuted. The HUD is unaffected because it is drawn later.
- This pass is part of the Xbox "washed-out" look: it re-adds 41.5% of the unfiltered frame (plus a slight blur).

**Residual k2 ≈ 0.80–0.83 [H].** It appeared only after the controller was disconnected/reconnected (before that, total k was exactly 0.585). It sits in the colour path (ONE/ONE and SRCALPHA give the same result; alpha is exact) and fits a further ~17% raw mix. Not the 0x24E90C/0x24B93E SpeedFX block, heat haze, underwater, 0x24E55E, 0x24E513, 0x110594, or 0x24EF1A (night vision only). Not a fade (black level normal). The trace of `0x263B40` callers after the filter: blur ×2 (0x24C42F), 0x24FA3A (render-to-texture, shadows), 0x250410 ×4, 0x25CCA8, 0x25BBAC ×9. Next check: a fresh boot, to see whether it disappears.

**P1 (`patches/p1_colourfilter.py` → `.json`) [built]:** a full rewrite of 0x24F007–0x24F132 (261 of 300 B): NEAREST, fog/z off, raster = copy, vtxalpha on; D3D-only stage0 COLOROP = MODULATE4X (RW cache 0x75D5A0 stays 4, so 0x2AB710 does not overwrite it), vertex colour = c·S (S = 128/256 for k = 1); pass 1 ONE/ZERO A = FF, pass 2 SRCALPHA/ONE A = a2; restores MODULATE and the original tail. Plus a data patch `0x3CE7AD` 01 → 00 (blur off). The JSON uses `orig_sha1` (no Rockstar bytes); `xbe_patch.py` now supports it. `dist/default_p1.xbe` sha1 96956a41…, 292 bytes changed.

**E4 (live RAM patch, blur off, frozen scene):**
- pass 1 alone: gain/c1 = 2.20 / 2.00 / 2.02 → `clip(fb·2c1)` reproduced [C] (R slightly high at a low c value).
- pass 2 alone: (gain − 1)/c2 = 1.59 / 1.63 / 1.56 vs 2·a2 = 1.99 → the residual k2 ≈ 0.8.
- Verdict: the P1 mechanism is **Confirmed** (MODULATE4X survives RW's 2D setup; the pass-1 term is exact). The ±2 E4 criterion is **not met yet** while the k2 residual is present; to be re-run after a fresh boot.
- Bug fixed on the way: `capture` letterbox auto-crop cut into dark 4:3 frames; it now crops only non-4:3 windows (PCSX2).

## 2026-09-24 — Residual k2 = display gamma; E4 passes

- **Residual k2 ≈ 0.83 = display gamma [C].** `D3DDevice_SetGammaRamp` (0x35E4E0) keeps a double-buffered ramp in the device at `dev + 0x1C28 + 0x1DC + idx·0x300` (R, G, B × 256; current idx `[dev+0x240C]`). The game builds it from the brightness setting with pow() into 0x5F20F0 and calls it from 0x2746EE. Active ramp after loading the save: R = G = B, `[0,32,64,128,192,255] → [2,44,79,142,200,255]`, fitted exponent **0.843**; the other buffer is the identity (the first session, a new game → k was exactly 0.585). xemu applies the ramp at display, so the captures are `fb^0.843`. This explains every "k2" probe, e.g. pass-1 R 0.549 → 0.608 (measured 0.604), 0.275 → 0.343 (0.338), 0.137 → 0.192 (0.191). A fresh boot + the same save keeps it; it is not a render pass (a trace of 1,372 RwRenderStateSet calls after the filter found no rebind of the copy raster).
- **Rule for all future captures:** read the active ramp and linearize with its inverse before any per-pixel comparison (the E3 captures were taken while the ramp was still the identity).
- **P1 final form:** MODULATE2X with the colours as-is (S = 256, exact for k = 1; the builder falls back to 4X + scale only if k < 1), rounding in the scale, plus blur off. 266 of 300 B. `dist/default_p1.xbe` regenerated via `xbe_patch.py`.
- **E4 (live RAM patch, frozen scene, framebuffer space):** P1 vs `predict_filter` PS2 formula on the raw frame: MAE 2.49 / 2.29 / 0.97, **86.9% of pixels within ±2**, 93% within ±4, mean bias ≈ −1 level. Residual spread is consistent with gamma-inversion quantization of 8-bit captures + dithering. **Verdict: E4 Confirmed** (P1 implements the PS2 colour-filter formula on the Xbox). (MODULATE4X variants: truncated S = 1/2 → 83.8% within ±2; rounded → 77.5%.)

## 2026-09-24 — P1 boot test (v0.1 candidate)

- `work/xbox/gtasa_p1.xiso` = a copy of `gtasa_stock.xiso` with the embedded default.xbe (sector 348678) replaced by `dist/default_p1.xbe` (sha1 c54604a8…; same size; the XDVDFS listing is still valid). Booted in xemu via Machine → Load Disc + Reset; the save loads.
- Live check [C]: RAM at 0x24F007 = P1 code, blur byte 0x3CE7AD = 0. The gamma ramp is the identity in this session (captures are linear).
- HUD, radar, clock and money render normally at dawn (06:51) and noon, so the MODULATE restore works. The dawn sky is strongly orange (PS2-like).
- Fidelity vs PS2 (same spot/time/weather; camera framing differs a little; `captures/ls_2277_noon/_p1_vs_ps2.png`):

| Metric | PS2 | Xbox stock | Xbox + P1 |
|---|---|---|---|
| ground patch RGB / ΔE vs PS2 | 141 118 61 | 121 108 74 / 14.5 | 131 113 66 / **6.3** |
| rail patch ΔE (framing-sensitive) | — | 14.9 | 10.5 |
| sky RGB (hue-classified) | 64 229 238 | 67 190 229 | **80 221 236** |
| HSV saturation mean | 0.615 | 0.460 | 0.533 |
| luminance p5 | 0.087 | 0.136 | 0.102 |

- **Verdict:** P1 closes most of the colour gap (Phase 2 goal). Remaining gap (saturation, deep shadows, glow) is expected from P2 blur / P3 radiosity / P4 building ambient, which are not applied yet.
- Note: `display.ui.show_menubar = false` in xemu.toml did not hide the menubar (it still appears in the top ~12 rows of captures); the analysis masks rows < 14.

## 2026-09-24 — Test saves past the first missions (interiors)

- The xemu HDD had no GTA SA save, only `UDATA/545400a3/{TitleMeta,TitleImage,SaveImage}.xbx`. Title ID `545400A3` = Second Edition (v2). First-edition saves use `54540082` (NTSC) and `54540086` (PAL).
- Xbox save format [C]: `GTA_SA.xsv` = a 20-byte signature + the standard 0x31800-byte SA save (checksum = byte sum, as on PC). Signature = HMAC-SHA1(key, data[20:]), key = HMAC-SHA1(XboxCERTKey `5C0733AE…1FE0`, XBE cert SignatureKey at cert+0xC0)[:16] = `2914C3D3C61115BF5CD42C09655FED02`. The computed signature matches a genuine v2 save (roamable, not tied to the console).
- v1 → v2 conversion [C]:
  - Version ID: v1 = `4CDC1D64`, v2 = `F68D14FD` (block 0 +0).
  - MAIN is 196293 B in v1 and 196272 B in v2, and the 21-byte edit comes before every saved IP. Every relative thread IP and return-stack slot is shifted −21. All 28 threads then land after a `wait`, and the return slot lands after a `gosub`. A genuine v2 save has main at `0xEB36` = v1's `0xEB4B` − 21.
  - The scm-size field is set to 196272, then the checksum is recomputed and the save re-signed. Block sizes match v1/v2 exactly.
- Installed in `E:\Emuladores\xemu\xbox_hdd.qcow2` (original backed up as `xbox_hdd.qcow2.bak_20260924`):
  - slot 1 "Big Smoke": a genuine v2 save, unmodified (GameFAQs 9370), $999,999,999;
  - slot 2 "Ryder": EU v1, converted, clean (GameFAQs 12695);
  - slot 3 "Ryder": NA v1, converted, $999M, has-cheated flag set (GameFAQs 8099).
- Tools (read-only qcow2+FATX reader, installer that rewrites a fresh qcow2 and verifies every cluster, converter) and the downloads are in `work/saves/` (gitignored).
- Status: slot 1 is the zero-risk save. Slots 2–3 depend on the conversion **[S]**; untested in-game.

## 2026-09-24 — P1 in-game interior check (CJ's house)

- Setup: `gtasa_p1.xiso` with save slot 2 (the converted Ryder save, which loads fine → the v1→v2 conversion is **[C]**). CJ is inside interior 3 at (2495.6, −1700.9, 1014.7), clock about 06:30, `timescale 0`.
- Live checks [C]: RAM at 0x24F007 = P1 code, and `0x3CE7AD` = 0.
- Gamma ramp idx 0 is **not** the identity (`[0,32,64,128,192,255] → [6,63,101,160,210,255]`). Saved as `captures/cj_house_int/_gamma_ramp.bin`; captures are linearized through its inverse.
- ColourFilter args (`filterargs`) [C]: c1 = (64,64,64, a128), c2 = (64,64,64, a254). This is a neutral interior filter.
  - PS2 formula: gain ≈ 1.00.
  - Stock Xbox formula: 1.376 (before the blur mix).
- Hypothesis: P1 in an interior matches `predict_filter` (PS2) within ±2 and leaves the HUD untouched. Prediction: ≥ 90% of pixels within ±2, and HUD P1 == raw (raw = ColourFilter call NOP at 0x24CAF5).
- Result:
  - Whole frame (rows < 14 masked): 95.6% within ±2. The misses all fall in one box (x 268–396, y 173–428) where CJ's idle animation and the bobbing entry marker keep moving at `timescale 0`; two P1 captures differ from each other in the same box.
  - Outside that box: **100% within ±2**, MAE 0.51 / 0.51 / 0.48.
  - HUD (clock, money, health, weapon, radar): P1 vs raw max 2, MAE 0.30, so the MODULATE restore holds in interiors.
- **Verdict: Confirmed.** Caveat: the interior filter is close to the identity under the PS2 formula, so this scene tests state safety (HUD, restore, no artefacts) more than the colour transform. The night check is the stronger remaining test.

## 2026-09-24 — P1 in-game night check (Grove St, 00:00, SUNNY_LA)

- Setup: slot 2 save on `gtasa_p1.xiso`, player at (2488.2, −1665.5, 13.3). Clock frozen at 00:00, weather 0, then `timescale 0`. Gamma ramp idx 0 is the same non-identity ramp as in the interior check; captures are linearized.
- ColourFilter args [C]: c1 = (93,93,93, a254), c2 = (64,129,130, a254).
  - PS2 gain ≈ 1.23 / 1.74 / 1.75.
  - Stock Xbox gain ≈ 1.61 / 1.87 / 1.87 (formula only).
- Hypothesis: P1 at night matches the PS2 formula within ±2 on filtered pixels. Prediction: ≥ 95% within ±2 and near-zero bias; P1 vs the Xbox formula far off.
- Result (rows < 14 masked; pixels that move between two P1 captures masked, 6.1%):
  - All static pixels: 94.8% within ±2. Every outlier is a pixel where P1 == raw: the HUD, radar, help text and streetlight coronas. These are drawn after PostFX, so the prediction wrongly filters them.
  - Excluding pixels drawn after the filter (P1 == raw within ±2): **98.6% within ±2, 99.5% within ±4**, MAE 0.47 / 0.68 / 0.80, bias +0.2 / −0.0 / +0.1.
  - P1 vs the stock-Xbox formula: 5.3% within ±2 (bias −11.5 / −5.8 / −4.5).
  - HUD and coronas are unfiltered and intact (`_raw_vs_p1_bad.png`).
- **Verdict: Confirmed.** P1 applies the PS2 colour-filter formula at night, and the stage-state restore holds. PS2 fidelity at this spot/time (a PCSX2 reference) is not measured yet.

## 2026-09-24 — PS2 test save (PCSX2 memory card)

- Our PS2 disc is v3.00 (Greatest Hits): MAIN is 196586 B, globals 43792 [C], and the save version ID is `F68D14FD` (the same as Xbox v2). v3.00 MAIN differs from Xbox v2 MAIN (+314 B), so an Xbox→PS2 conversion would need an IP remap. Most PS2 saves online are v1 (`4CDC1D64`, globals 43768), which is incompatible.
- Used a native v2 save instead: GTASnP `Kn1lF4` "Tagging up Turf" (the mission after Ryder), downloaded with all site edits off. It has no cheats, $50,723, and was saved in CJ's house.
  - Checks [C]: ID `F68D14FD`, globals 43792, scm size 196586 = our MAIN, checksum OK, and all 28 thread IPs land after a `wait` in our v3.00 `MAIN.SCM`.
- Folder `BASLUS-20946GTA50000` (one folder holds every slot's `N  Mission.b`):
  - `icon.sys` and icons come from a PCSX2 `.psu` (GameFAQs 34735). Its `icon.sys` is identical to that of a v3.00 save.
  - The 1 KB `BASLUS-20946GTA50000` header comes from a genuine v3.00 save (GameFAQs 25084).
- Imported into `E:\Emuladores\PCSX2\memcards\Mcd001.ps2` with `mymcplus` (pip). Original backed up as `Mcd001.ps2.bak_20260924`. `mymcplus check`: no errors; the save read back from the card is byte-identical. Card free space is now 108 KB, so extra in-game save slots will not fit on this card. Untested in-game.

## 2026-09-24 — Interior fidelity vs PS2 (CJ's house)

- PS2 reference: `Tagging up Turf` save (it loads in PCSX2 → PS2 save **[C]**), software renderer 1×, clock 06:30, weather 0. CJ teleported to the Xbox capture spot (2495.6, −1700.9, 1014.7), then `timescale 0`.
  - Framing differs: the PS2 camera is lower and closer, so only global stats and hand-matched patches are used.
  - Variants are in `captures/cj_house_int/vs_ps2/`, rows < 14 cropped. The Xbox frames are linearized (= default brightness), because this Xbox save has a raised brightness ramp.
  - "Stock" is an **estimate**: raw × (1 + 0.585·(c1·a1 + c2·a2)) = 1.22×. It is not a capture.
- Global metrics (linear): see the table.

| Metric | PS2 | Xbox stock (est.) | Xbox + P1 |
|---|---|---|---|
| luminance mean | 0.140 | 0.199 | **0.165** |
| luminance p5 | 0.003 | 0.046 | 0.036 |
| HSV saturation mean | 0.472 | 0.322 | 0.329 |
| R/B | 1.342 | 1.275 | 1.280 |

- Patches (ΔE76 vs PS2, stock → P1): blue wall 20.7 → 13.4; wooden floor 7.5 → 4.6; door 17.3 → 8.9; ceiling 1.3 → 4.2.
- As displayed with this save's brightness ramp, Xbox luminance is 0.28 vs PS2 0.14, so the brightness option alone dominates. Fidelity captures need the Xbox brightness at its default (identity ramp).
- **Reading:**
  - The interior filter is neutral, so P1 only removes Xbox's 1.22× brightening. That closes about 57% of the luminance-mean gap and most of the wall/door ΔE.
  - What remains is **not** ColourFilter: the PS2 has much deeper shadows (p5 0.003 vs 0.036) and far more saturation (0.47 vs 0.33), for example the PS2 floor at 26/12/2. These are candidates for lighting/ambient (H5/P4), radiosity (P3) or the PS2 brightness setting (unknown for this save) [H].

## 2026-09-24 — Xbox brightness default + night fidelity vs PS2 (Grove St, 00:00, SUNNY_LA)

**Xbox brightness [C]:**
- `SetBrightness(float b)` is at 0x274662. `b` = menu int `[0x6E79AC]` (FrontEndMenuManager+0x3C) × 1/512.
- Exponent = 1 − 0.7·b + 0.2 (constants 0x390AAC / 0x39087C / 0x390A24). The ramp is `pow(i/256, exp)·255` → `SetGammaRamp(1, 0x5F20F0)`.
- Callers: menu slider 0x11C9E9, "restore defaults" 0x11DDCB (writes 256 and calls with 0.5), and settings load 0x11BFC7/0x11C11B/0x163FCE.
- **The default 256 is not the identity**: exponent 0.85 (`128→141`), which brightens. The identity seen in the first session was an untouched buffer. The Ryder save had 384 (exponent 0.675).
- Set live to 256 by injecting `SetBrightness(0.5)` through GDB (hijacked at the PostFX Render entry 0x24C537, registers restored). Resulting ramp idx 1 = `[2,44,79,142,200,255]`, the known 0.843 ramp.

**Night captures:**
- Both consoles were at (2488.2, −1665.5, 13.3), heading 1.43, 00:00, weather 0, `timescale 0`. Xbox stock was captured live by restoring the original 0x24F007 bytes + blur byte 1, then P1 was put back and verified.
- The PS2 frame has no HUD/CJ and a slightly different camera, so the stats are regional with CJ/HUD/menubar masked. Files: `captures/grove_night/{ps2,xbox_stock_display,xbox_p1_display}.png`, `_ps2_stock_p1.png`.

| Region | Metric | PS2 | Xbox stock | Xbox P1 |
|---|---|---|---|---|
| frame | R/B | 0.73 | 1.07 | **0.95** |
| road | R/B | 1.19 | 1.92 | **1.56** |
| road | saturation | 0.306 | 0.476 | **0.366** |
| frame | lum (displayed, ramp 256) | 0.133 | 0.175 | 0.192 |
| frame | lum (ramp removed) | 0.133 | 0.130 | 0.144 |

**Reading:**
- P1 moves the night hue toward PS2 (teal instead of brown).
- The displayed image is brighter than PS2 because of the **Xbox display gamma at default brightness (exp 0.85)**. With the ramp removed, luminance matches PS2 within ~0.01. So PS2 ≈ Xbox framebuffer without a display ramp **[S]** (the PS2 save's own brightness setting was not read).
- Candidate data patch [H]: `0x390A24` 0.2 → 0.35 makes brightness 256 give exponent 1.0 (identity), leaving the slider working. Test it against the PS2 in another scene before adopting it.

## 2026-09-24 — Gamma fix test: `0x390A24` 0.2 → 0.35 (brightness 256 = identity ramp)

- Hypothesis: the remaining displayed-brightness gap to PS2 is the Xbox default display gamma (exp 0.85). Prediction: with brightness 256 mapped to the identity ramp, P1's luminance and mean-colour ΔE vs PS2 drop in both a day and a night scene.
- Method:
  - Live RAM poke `0x390A24` = 0.35, then `SetBrightness(0.5)` injected. The ramp becomes **exactly the identity** on all 768 entries [C].
  - Grove St (2488.2, −1665.5, 13.3), heading 1.43, weather 0, at 12:00 and 00:00. Both consoles frozen. Captures:
    - PS2;
    - Xbox P1 and stock (live), both captured with the fix;
    - "default gamma" variants: the default ramp applied to those same frames, exact because the fixed display = framebuffer.
  - Masks: HUD, radar, CJ, menubar. Files: `captures/grove_{noon,night}_gammafix/`, `_grid.png`.
- Result (PS2 vs Xbox; ΔE76 of the region's mean colour; dlum = Xbox − PS2):

| Scene / region | stock, default gamma | P1, default gamma | **P1 + fix** |
|---|---|---|---|
| noon frame | ΔE 21.6, dlum +0.034 | ΔE 5.7, dlum +0.055 | **ΔE 1.0, dlum +0.002** |
| noon sky | 35.4 | 7.6 | 7.5 |
| noon road | 25.2 | 11.3 | **6.9** |
| night frame | ΔE 3.8, dlum +0.017 | ΔE 3.8, dlum +0.031 | **ΔE 2.1, dlum −0.015** |
| night sky | 6.8 | 9.3 | **3.2** |
| night road | 7.9 | 3.5 | 4.9 |

- **Verdict: Confirmed.** The fix improves whole-frame fidelity in both scenes. With it, PS2 ≈ the Xbox framebuffer with no display ramp [S→C for these two scenes].
  - Side effect: the brightness slider still works (exp = 1.35 − 0.7·b, so it brightens only above 256).
  - Remaining gaps: noon saturation (−0.10), noon sky (PS2 more teal), night road slightly darker (−0.03). These are candidates for P2/P3.
- Live state left in the xemu session: `0x390A24` = 0.35, brightness 256.

## 2026-09-24 — Diagnosis of the two residuals after P1 + gamma fix (noon sky, night asphalt)

- **Region boxes were framing-confounded.** The PS2 camera sits lower and closer and is pitched differently, so the same box samples a different height of the sky gradient. Re-measured by content (sky/asphalt pixel classes) at matched luminance. **Both residuals are real:**
  - Noon sky at equal luminance: PS2 81/187/178 vs P1+fix 104/178/173 (PS2 less red); the PS2 sky reaches higher luminance.
  - Night asphalt at equal luminance: PS2 40/47/31 vs 42/44/27 (PS2 greener/bluer); median lum 42 vs 36.
- **E2 (live `0x5F4B1C` = 1, noon) → H2 Confirmed.** The Xbox radiosity is called after ColourFilter at 0x24CD7D with args limit `[0x6C88DC]` (int; 180 at noon, 90 at midnight), filterPasses 2, renderPasses 1, intensity 35 (`0x3CE7C4..D0`). With it on, only edges change (a slight shift/blur) and bright pixels get marginally darker (−0.3). There is **no bloom**.
- **Offline PS2-radiosity model** (PLAN §9 P3: downsample ×4, `2D − limit`, add ×intensity/k):
  - Noon: the sky gets closer (ΔE 6.3 → **3.3** with /255; /128 overshoots, 10.2, so H4 favours **/255**), but the whole frame gets worse (ΔE 1.1 → 3.3) because the ground passes the limit too.
  - The PS2 sky's lower R cannot come from an additive bloom, so part of the sky gap is already in the pre-filter sky [H].
  - Night: the model does not touch asphalt (below limit 90) and the frame ΔE goes 2.2 → 2.0.
- **E1 (lighting mult) ruled out here [C].** 0x24C6B6–0x24C75F: `L` (smoothed light level at the player, `[0x75865C]`, rate `pe_lightchangerate`, cap `pe_lightingbasecap`) gives `mult = 1 + (1 − L/cap)·pe_lightingbasemult`, which scales the ColourFilter colour bytes. Live at Grove St, midnight: L = 0.30 of cap 0.35 → mult 1.071 (Xbox 0.5) vs 1.057 (PS2 0.4). That is about 1%, negligible.
- **Night asphalt → H5 (building ambient) is the remaining candidate [S].** The PS2 − P1 difference at matched luminance is ≈ +2/+8/+7, i.e. a teal additive term that looks like extra night ambient. Not gamma, not E1, not radiosity.
  - For P4: the building-pipe constant-upload functions around 0x166E26 (c6D–c70, c77, c80/81, c74–76) do not fire in this scene.
  - A 400-hit log of `SetVertexShaderConstant*` saw only RW Im2D's c96 (0x2AB925). So the 3D pipes write their constants **inline into the push buffer**; RE target 5 has to find those writers.

## 2026-09-24 — P5 built: neutral display gamma (operand repoint, not a constant edit)

- **Correction to "Gamma fix test".** `0x390A24` is the compiler's pooled float 0.2, with ~335 references game-wide (raw operand search). Editing it changes unrelated systems, and the live test did that while its captures were taken. Reverted in RAM.
  - The ramp and fidelity results stand: those frames were frozen, and the ramp depends only on SetBrightness.
  - "Candidate data patch `0x390A24` 0.2 → 0.35" is **withdrawn**.
- **P5 as built [C]:**
  - `addss xmm0, [0x390A24]` at 0x27468E (`F3 0F 58 05` imm32) now reads `[0x390C44]`, an existing float 0.35 in the same constant pool.
  - `.rdata` flags 0x6: not writable.
  - Only the 4-byte operand at 0x274692 changes (`240A3900` → `440C3900`, 2 bytes differ).
  - Live: operand poked, pooled 0.2 untouched, `SetBrightness(0.5)` → exact identity ramp on all channels.
- `patches/p5_display_gamma.py`: guards the instruction bytes and the 0.35 value. Its `--selftest` models the game's ramp loop and reproduces all three live ramps: stock 256, Ryder-save 384, and fixed = identity.
- `dist/default_p1p5.xbe` sha1 9c4db1ab…; `work/xbox/gtasa_p1p5.xiso` (embedded XBE replaced at sector 348678 after verifying the stock bytes). Boot test pending.
- **P5 boot test (2026-09-24) [C]:** `gtasa_p1p5.xiso` boots and slot 2 loads. Live: P1 code, blur byte 0, P5 operand `440C3900`, pooled 0.2 intact. The save restores its own brightness (384 → exp 0.825 under P5, ramp `128→144`; stock at 384 gives `128→160`), so brightness is per-save state. Setting 256 (slider or "restore defaults") gives the exact identity ramp.

## 2026-09-24 — P1 pause-menu check (Phase 2 closed)

- `gtasa_p1p5.xiso`, pause menu (Map tab). A breakpoint at 0x24F007 never hits within 3 s → **ColourFilter is not called while the menu is up [C]**.
- Capture with P1+P5 vs live stock ColourFilter + blur on: **0 pixels differ** (max diff 0). Repeat P1 capture also identical. The menu renders normally, with no leaked stage state (`captures/pause_menu/_p1p5_vs_stock.png`).
- **Verdict: Confirmed.** Phase 2 in-game checks (interior, night, menu) are all passed.

## 2026-09-24 — Phase 3 prep: RE target 3a (ColourFilter quad) + P2 design notes

- **ColourFilter quad at 0x5C7318 (live) [C]:**
  - Vertices (stride 28):
    - v0 = (0, 0) top-left, UV (0.00049, 0.00098);
    - v1 = (0, 512) bottom-left;
    - v2 = (1024, 512) bottom-right;
    - v3 = (1024, 0) top-right.
  - Index buffer 0x3CE82C = (0,1,2, 0,2,3). This **matches SkyGfx's corner mapping** directly: left → v0,v1; top → v0,v3; right → v2,v3; bottom → v1,v2.
  - UV at +0x14/+0x18; the half-texel bias is already present.
- **Blur offsets `0x3CE808/80C/810/814` (left/top/right/bottom) read 16/16/16/16 live**: Xbox `stream.ini` value; the PS2 ships 8.
  - SkyGfx: off_u = pe·(W/640)/16/rasW, off_v = pe·(H/448)/16/rasH, with the copy raster 1024×512.
  - pe 8 → +0.5 texel (u and v), which with LINEAR gives the PS2's soft 2×2 blur of the pass-2 term. pe 16 → a full-texel shift, with no blur.
  - [S] The PS2 value 8 is needed; for the RAM test poke the four globals. The shipped mod gives the ini lines (PLAN §15).
- **Code cave candidate:** the Xbox blur pass 0x24ECAA–0x24EEA1 (0x1F8 B; dead since P1 sets 0x3CE7AD = 0).
  - It starts `push ebp; mov ebp,esp; sub esp,0x28; cmp byte [0x3CE7AD],0; …; je 0x24EE9F`, and its only known call is at 0x24CC89. Not checked yet: whether other callers exist.
  - Alternative: 34 free bytes left in P1's 300-byte ColourFilter slot. That is too small for UV shift + restore.
- **P2 requirements:** pass 2 only, texture filter LINEAR (RwRenderStateSet 9 = 2), then back to NEAREST. The UVs must be restored after the draw (0x5C7318 persists across frames, so shifts would accumulate).

## 2026-09-24 — P2 filter blur: built, live RAM test and E5 (Grove St 12:00, SUNNY_LA)

- **Hypothesis:** the PS2 softness is pass 2 of the colour filter sampling fb′ with LINEAR filtering at +pe/16 texels (pe = 8 → +0.5 texel, a 2×2 box). **Prediction:** the patched frame matches `predict_filter.predict(raw, c1, c2, shift=(0.5, 0.5))` within ±2 levels, and its Laplacian variance moves from P1's value to the PS2's.
- **Cave [C]:** the Xbox blur pass 0x24ECAA–0x24EEA1 (504 B) has exactly one reference, `call` at 0x24CC89 (rel32 scan of every section; no absolute pointers). The caller pops the two args itself, so NOP-ing the call is equivalent to P1's blur byte = 0.
- **P2 as built (`patches/p2_filterblur.py` → `.json`):** P1 plus blur is 439 B, which does not fit P1's 300 B slot. P2 is therefore self-contained and **supersedes P1**. `xbe_patch.py` refuses P1 + P2 because both patch 0x24F007.
  - `0x24F007`: `jmp 0x24ECAA`. Every caller lands in the new body, with the stack and ABI unchanged.
  - `0x24CC89`: the blur-pass call becomes 5 × NOP.
  - `0x24ECAA`: P1's code (`p1_colourfilter.build(blur=True)`, which emits the same bytes as v0.1 when `blur=False`; the selftest asserts this) plus, for pass 2: filter LINEAR, a stack copy of the quad 0x5C7318, and UVs += `pe/(16·rasW|rasH)`. The raster size is read from the copy raster, where RwRaster width/height sit at +0xC/+0x10 = 1024/512 [C]. The persistent quad is never modified.
  - Unlike SkyGfx, no `W/640`, `H/448` scale is applied: the Xbox renders 640×480 natively, and the PS2 meaning of the value is pe/16 of a framebuffer pixel.
- **PS2 pe globals [C]:** `0x668D28..0x668D34` (`$gp` − 0x2B48): 8, 8, 8, 8, followed by 1.0, 1.0, 0.0008 (`pe_lightchangerate`) and 0.35 (`pe_lightingbasecap`). Found by a batched PINE scan of $gp ± 32 KB. Poking them to 0 visibly sharpens the PS2 image, so they are read every frame.
- **Live RAM test (xemu, P1+P5 session, brightness 256 = identity ramp, timescale 0):** c1 66,66,48,a254, c2 166,129,60,a254. The mask drops rows < 14, the last 2 rows/columns, moving pixels and the HUD (91.9 % of the frame kept). Files: `captures/grove_noon_p2/`.

| Capture vs model | MAE R/G/B | within ±2 | within ±4 |
|---|---|---|---|
| P1 vs predict (no shift) | 0.68 / 0.76 / 0.34 | 98.2 % | 99.5 % |
| **P2 pe 8 vs predict (+0.5)** | 0.83 / 0.86 / 0.45 | **97.1 %** | 98.3 % |
| P2 pe 8 vs predict (no shift) | 2.91 / 2.76 / 1.79 | 59.9 % | 78.6 % |
| P2 pe 16 vs predict (+1.0) | 1.12 / 1.19 / 0.60 | 97.1 % | 98.1 % |

- **E5 (sharpness):**
  - The PS2 blur toggle (pe 8 ↔ 0, three alternating pairs): Laplacian-variance ratio **0.626**, repeatable to 5 digits.
  - Xbox P2/P1: 0.497 as captured. Through a simulated PS2 display resample (448 → 480 bilinear, the PCSX2 present path) it is 0.557.
  - Absolute Laplacian variance: PS2 0.0064, P1 0.0115 (+79 %), **P2 0.0056 (−12 %)**, P2 with pe 16 0.0067.
  - Mean colour, R/B ratio, saturation and luminance percentiles are unchanged from P1, since the blur does not shift colour.
- **Verdict:** P2 mechanism **Confirmed** (97.1 % within ±2, and the unshifted model is clearly rejected). E5 **Confirmed [S]**: the sharpness gap to PS2 drops from +79 % to −12 %. The rest is inside the confounds (the PCSX2 present-path resample, different framing and content, and an offline sweep that is not reliable because the model also blurs the HUD). If visual sign-off wants less blur, the knob is data-only: ini pe 6 = +0.375 texel.
- **Harness note:** the PS2 camera keeps swinging for about 20 s after a teleport even at timescale 0. Wait until frame-to-frame diffs settle (mean |d| ≈ 1) before paired toggles.
- **Build:** `dist/default_p2p5.xbe` (P2 + P5) has sha1 ed5c41e3…. `work/xbox/gtasa_p2p5.xiso` = a stock copy with the embedded XBE replaced after checking the stock bytes, and with the embedded `stream.ini` (sector 1998977, 197 B, same size) set to pe 8 (`\t16` → `\t\t8`; a copy is at `work/xbox/stream_pe8.ini`). Boot test pending.
- **P2 boot test (2026-09-24) [C]:** `gtasa_p2p5.xiso` boots, and slot 2 loads. Live: all P2 and P5 bytes equal the JSONs; pe offsets are 8 ×4, read from the ISO's edited `stream.ini`; blur byte 0x3CE7AD = 1, as expected (P2 NOPs the call instead). Grove St 12:00, c1 66,66,48,a254, c2 166,129,60,a254: P2 vs `predict(raw, shift=0.5)` = **99.0 % within ±2** (MAE 0.63/0.62/0.35) with the overlays and animated characters masked (help box, Stats panel, HUD, CJ, one pedestrian; 69.7 % of the frame kept). The unshifted model gets 58.1 %. The unmasked frame gives 93.2 %, and all of the excess is the translucent HUD boxes (drawn after the filter) and CJ's idle animation. The HUD renders crisp and complete. Files: `captures/grove_noon_p2boot/`.
  - Brightness after "set 256" in the menu read **284** (`[0x6E79AC]`, ramp max +4, not the identity). The captures were linearized with the captured ramp. For exact-identity captures use `work/session_tools/xbright.py 256`.
- **Visual sign-off (2026-09-24):** the user accepted P2 with pe 8 against the PS2. Phase 3 is closed.

## 2026-09-24 — Phase 4: P3 radiosity (RE targets 3b/4, build, E6 live)

**RE [C]:**
- Stock `CPostEffects::Radiosity` is **0x24DF8E–0x24E512 (1413 B)**, not ~2.4 KB: 0x24E513 (darkness quad), 0x24E55E and 0x24E665 are separate functions with their own callers. References: only `call` at 0x24CD7D (main: limit = `[0x5F4B1E]` ? `[0x3CE7CC]` 220 : timecyc `[0x6C88DC]`; filterPasses `[0x3CE7C4]` 2, intensity `[0x3CE7D0]` 35, eax = renderPasses `[0x3CE7C8]` 1; skipped while the darkness filter `[0x5F4B14]` is on) and 0x24CB32 (darkness filter: `[0x3CE7A4]` 45, 0, 255, eax 2). UV corrections `[0x3CE7D4/D8]` = 2/2. The same defaults as PC `CPostEffects::m_Radiosity*`.
- Render order: 0x24BB7B (copy) → ColourFilter → darkness filter + radiosity → … → radiosity 0x24CD7D. No copy between the filter and the radiosity: the stock function samples the **pre-filter** copy. It builds a 2-vertex-per-rect sprite list at 0x5DB7C0 and draws it as a tristrip through 0x263B40, which degenerates on Xbox (the E2 result).
- `0x24BB7B` = RwCameraEndUpdate (0x2977F0, jmp [cam+0x1C]) on the scene camera `[0x5B8528]`, RwCameraBeginUpdate (0x297800, jmp [cam+0x18]) on the postfx camera `[0x5F4B30]` (raster = the copy 0x5F4B28, 1024×512, confirmed live), 0x263368 (2D default states), then the full-screen quad 0x5C72A8 textured with the screen raster, then back. So "render into C" is just a camera switch; no new raster or Initialise patch is needed (RE target 3b is not needed for P3).
- Screen W/H `[0x5B8530]/[0x5B8534]` = 640/480.
- `pe_bRadiosity` → `atoi != 0` → byte `0x5F4B1C` (handler 0x1580C7; tokens split on `" ,\t"`). `devkit_memory` sets the same memory global as `memory` (0x39F334 = v<<10) plus a "devkit" flag that makes later `memory` lines ignored; in the Xbox ini both are 38000.
- **PS2 `m_bRadiosity` = `$gp+0x1658` = 0x66CEC8** (INIT.NM stream.ini handler `sb $v0, 0x1658($gp)` at 0x895C20, next to `pe_bottomy` at `$gp−0x2B3C`). Live: 1, read every frame.

**P3 as built (`patches/p3_radiosity.py` → `.json`, 978 of 1413 B):** SkyGfx's fixed-function PS2 radiosity (`postfx.cpp CPostEffects::Radiosity` @926616a3), on the two Xbox surfaces:
1. `0x24BB7B`: C = F (the filtered frame).
2. Downsample ×filterPasses, SkyGfx geometry (src [UC+0.5, dw+0.5] → dst [0, dw/2+1], LINEAR), ping-pong C → backbuffer corner (scene camera) → C strip x ≥ 640 (postfx camera; that strip is never on screen).
3. Highlight `2D − L` = stage-0 `ADDSIGNED2X` (9) with vertex grey d = 128 − L·128/255, merged into the last hop when it lands in C, else a 1:1 hop (odd filterPasses; no stock caller).
4. Restore the backbuffer 1:1 from C, then add the (dw+1)-texel highlight stretched to full screen: LINEAR, SRCALPHA/ONE, A = intensity (/255), ×renderPasses. filterPasses 0 (darkness filter): highlight inside the 1:1 composite.
5. COLOROP back to 4, `0x24BB7B` again (C = final frame, SkyGfx UpdateFrontBuffer), stock tail states.
- Self-check (`--selftest`): code fits, disassembles fully, calls only 0x24BB7B / camera begin/end / its own draw helper, one Im2D draw site; `model()` = the same operator in numpy (analytic flat-frame and single-dot cases).

**PS2 reference (Grove St 12:00, weather 0, software renderer 1×, `m_bRadiosity` toggled live):**
- Hypothesis: SkyGfx's PS2 path with the timecyc limit and /255 reproduces the PS2 bloom (H4: /255 vs /128). Prediction: `model(ps2_off, L, 2, I)` ≈ `ps2_on` with best fit at the Xbox's live limit (180) and 35.
- Result: PS2 on − off mean +4.8/+5.5/+4.5 (repeatable, on/on MAE 0.8). Grid fit over L ∈ {140…220}, I ∈ {25, 35, 50, 70}: **best L = 180, I = 35: MAE 1.02, bias −0.02/0.00/−0.01** (no radiosity: MAE 6.01). /128 (I 70) is clearly worse. UC/VC 2 beats 0 and 1 (MAE 1.02 vs 1.58/1.27). The residual is unstructured scanline noise (PS2 448 → 480 display resample; modelling it gives 0.94).
- Night (00:00, limit 90): the PS2 bloom is tiny (+0.14/+0.32/+0.07); model(90, 35) bias ≈ 0, MAE 0.167 vs 0.222 with no radiosity (consistent, weak signal).
- **Verdict: H4 Confirmed = /255 [C for these scenes].** The PS2 radiosity operator is SkyGfx's, with the timecyc limit and the stock 35.
- Harness: the **idle camera** (CIdleCam) starts panning after CJ is left idle, on both consoles, even at timescale 0 (it made the first PS2 night set unusable). Nudge the player, then capture quickly.

**E6, Xbox live RAM test (`work/session_tools/p3live.py`; `gtasa_p2p5.xiso` session, brightness 256 = identity ramp, timescale 0):** P3 poked into 0x24DF8E, `0x5F4B1C` toggled. Deterministic check: capture vs `model(flag-off frame, …)`. The HUD boxes and moving pixels (dilated 16 px) are masked, because the HUD is drawn after PostFX and the model would bloom it.

| Path | Scene / args | kept | P3 − off mean | vs model MAE | within ±2 |
|---|---|---|---|---|---|
| filterPasses 2 (highlight merged) | noon, 180/2/35/1 | 75.6 % | +8.4/+7.4/+4.5 | 0.08/0.20/0.02 | **100 %** |
| (same, model without UC/VC) | | | | 1.28/1.47/0.72 | 79.4 % |
| filterPasses 2 | midnight, 90/2/35/1 | 72.7 % | +0.3/+0.4/+0.2 | 0.02/0.03/0.01 | **100 %** |
| filterPasses 0 (darkness filter forced via `0x5F4B14` = 1, darkness alpha 170) | 45/0/255/2 | 89.8 % | +0.5/+0.8/+0.3 | 0.04/0.06/0.02 | **100 %** |

- The HUD is intact, with no edge or strip artefacts; the game keeps running (GDB responsive, frames repeatable to MAE 0.15). `ADDSIGNED2X` = 9 and drawing at x ≥ 640 in the postfx camera are confirmed by the 100 % match.
- **Verdict: E6 Confirmed**: P3 draws exactly the PS2 (SkyGfx) radiosity on the Xbox.
- Fidelity vs PS2 at noon (content classes; framing differs): **sky ΔE 6.8 → 3.9** (the "noon sky" residual after P1 + gamma is mostly radiosity). Ground ΔE 8.1 → 10.6 and frame 3.8 → 6.6 get worse, because the Xbox ground is already brighter than the PS2's *before* radiosity (142/106/56 vs PS2 no-radiosity 121/86/42) and the bloom grows with it. Since the operator matches, that gap is upstream (building/ground lighting, H5/P4, or framing) [H].
- **Build:** `dist/default_p2p3p5.xbe` (P2 + P3 + P5; sha1 d7e1d28c…) → `work/xbox/gtasa_p2p3p5.xiso` (a copy of `gtasa_p2p5.xiso`, both regions verified before the write). The embedded `stream.ini` is pe 8 + `devkit_memory\t38000\r\n` → `pe_bRadiosity\t\t\t\t\t1\r\n` (same 21 B, file stays 197 B; a copy is at `work/xbox/stream_pe8_rad.ini`). Boot test pending.
- **P3 boot test (2026-09-24) [C]:** `gtasa_p2p3p5.xiso` boots and the save loads (slot 1, now a copy of slot 2 re-saved with brightness 256). Live (`work/session_tools/p3boot.py`):
  - All P2, P3 and P5 bytes equal the JSONs.
  - pe 8 ×4; `0x5F4B1C` = 1 read from the ISO's `stream.ini`; memory 38000 (the `devkit_memory` swap is harmless); brightness 256 → identity ramp.
  - Grove St 12:00, limit 180, c1 66,66,48,a254, c2 166,129,60,a254: P3 vs `model(flag-off frame, 180)` = **100 % within ±2** (MAE 0.08/0.22/0.02; 66.2 % kept after masking the HUD, radar and phone help box, dilated 16 px, plus CJ's phone animation, his shadow and a pedestrian). The first pass (95.9 %) left the help box and the later animation unmasked.
  - Overlays drawn after PostFX are unchanged. Side-by-side for sign-off: `captures/grove_noon_p3boot/_signoff_grid.png`.
- **P3 pause-menu check (2026-09-24) [C]:** with the pause menu up, breakpoints at 0x24DF8E (radiosity) and 0x24C537 (PostFX Render) never hit within 3 s. Captures with `0x5F4B1C` = 1 / 0 / 1: **0 pixels differ** (`captures/pause_menu_p3/`).
- **Visual sign-off (2026-09-24):** the user accepted P3 against the PS2 (`_signoff_grid.png`). **Phase 4 is closed**; v0.3 candidate = `gtasa_p2p3p5.xiso`.

## 2026-09-24 — P3 interior check (CJ's house, both consoles, 12:00)

- Setup: `gtasa_p2p3p5.xiso` (slot 1), the user walked CJ into his house on both consoles (Xbox (2495.5, −1702.3, 1014.7) area 3; PS2 (2495.8, −1701.6, 1014.7)), clocks 12:00, then `timescale 0`. ColourFilter args c1 64,64,64,a128, c2 64,64,64,a254 (neutral). Files: `captures/cj_house_p3/`.
- **Interior radiosity limit `[0x6C88DC]` = 0 [C]**: every pixel passes, so H = clip(2D) and the bloom is a relative gain (≈ +27 % of 2D·35/255).
- PS2 radiosity on/off (55 % static px): on − off +5.3/+4.4/+3.9. Grid fit: **best L = 0, I = 35** (MAE 1.43, bias −0.6), next L = 10. So the PS2 uses the same interior limit 0 [C].
- Xbox P3 vs `model(off, 0)`: **100 % within ±2** (MAE 0.11; 71 % kept); P3 − off = +10.8/+9.5/+8.5.
- Same relative bloom on both consoles: blue wall 108 → 133 (PS2, ×1.23) vs 122 → 155 (Xbox, ×1.27); window +33 on both.
- **The absolute gap is upstream of P3 [C for this frame]:** before radiosity, the Xbox interior is already brighter in the shadows (median luminance 18 vs 8; floor 18/11/7 vs 6/1/0; mean 33.4 vs 27.7), matching the earlier "PS2 has much deeper shadows" interior result. At L = 0 radiosity scales that gap by ~1.3× (mean 35.0 PS2 vs 42.6 Xbox P3).
- **Consequence for Phase 5 [H]:** in this interior the Xbox is brighter in the darks than the PS2. That is the *opposite* of H5 (PS2 building ambient ×2 → brighter PS2 shadows, from the night-asphalt residual). P4 must be tested in both directions: interiors may use a different pipe/prelight path (the 11:11:10 night/day prelight packing, or a missing PS2 darkening), rather than a plain ambient ×2.

## 2026-09-24 — Harness: idle camera disabled on both consoles

- After 90 s with no pad input, `CIdleCam` hides the HUD and radar and pans to nearby peds. It does this even at `timescale 0`. It spoiled several capture sets, including the HUD-less Xbox noon frames and PS2 frames aimed at a pedestrian.
- Xbox [C]: `CIdleCam::Init` 0xD271F is called once, from the static initializer 0x2D55F3, with `gIdleCam` = **0x6C5248**. Init writes the kick-in time 90000.0 ms to +0x28, so the float is at **0x6C5270** (live 90000.0).
- PS2 [C]: the same layout sits at **0x6FFE20**, found by searching the savestate RAM for 2000.0 at +0x14, 1.0 at +0x24, 90000.0 at +0x28 and 5000.0 at +0x38. The kick-in float is at **0x6FFE48**.
- Live test on both consoles: kick-in 3000 → idle mode starts within 7 s (the HUD vanishes, then the camera pans). 1e30 → it exits and does not come back.
- New harness command on both consoles: `xemu_gdb.py idlecam off|on` and `pcsx2_pine.py idlecam off|on`. `off` writes 1e30 and lasts until the emulator reboots. It is in the CLAUDE.md capture rules and in the session capture scripts.
- Other harness additions this session:
  - `work/session_tools/ps2dump.py`: full PS2 RAM through a PINE savestate (slot 9) plus `eeMemory.bin` extraction. The .p2s is a zip with zstd entries, decoded with the zstd bundled with Poppler.
  - `trace.py`-style breakpoint loggers must remove the breakpoint, single-step and re-insert it on every hit. A plain `c` from a software breakpoint re-reports the same hit forever (RF set, no progress). That explains the earlier "building constant uploads 0x166E26 do not fire" note, which is wrong: they fire every frame.

## 2026-09-24 — Phase 5: RE target 5 (building lighting) + H5 test + P4 (E7)

**RE target 5 — the Xbox building lighting path [C]:**
- The building pipes upload their constants with plain `SetVertexShaderConstant1/4` calls, not inline push-buffer writes; the earlier 400-hit log only ever saw Im2D because of the tracer bug above. The per-frame setup functions are 0x166C70 (VS `[0x5F291C]`), 0x1675DF (DN pipe 0x53F20096, VS `[0x5F2928]`/`[0x5F292C]`) and 0x16A1E5. 0x16A1E5 is shared by the building VS `[0x5F2934]`/`[0x5F2940]` and by the vehicle VS `[0x5F2960]` and the unlit VS `[0x5F2984]`.
  - They upload: c0–c3 the transform; c13 the directional light and c15 the **ambient light**, each `min(RpLight colour, 1)` from pDirect `[0x5F4C00]` and pAmbient `[0x5F4BFC]`; c23 = (DN balance `[0x3C9DA4]` or `[0x3C9B10]`, 1−b); c32 = (0, 1, 0.5, 2).
  - Per material, 0x166EE3 uploads c20/c21/c22 from the D3DMATERIAL at 0x3D26C0, filled by 0x16AFAD: c20 = matCol·surfDiff, c21 = matCol·surfAmb.
- NV2A decoder (xemu vsh.c layout). All 8 building VS blobs (0x3C9B18, 0x3C9C00, 0x3C9DA8, 0x3C9E90, 0x3C9FB8, 0x3CA060, 0x3CA1C8, 0x3CA270) share one lighting core: **`oD0.rgb = (v1·c23.x + v2·c23.y)·c20 + c15·c21`**, clamped to [0, 1]. This is SkyGfx's `xboxBuildingVS`, exactly.
  - Declaration 0x3D25E0: v1 = NORMPACKED3 night colours (weight b), v2 = D3DCOLOR day colours (weight 1−b).
  - The blobs from 0x3CA480 on also light with c13/c16 (directional) and c14/c22 (specular). They are vehicle/ped shaders.
- The DN balance is a pure function of the clock (0x168918 via 0x11028D; setter 0x168824 clamps to [0, 1]). It is 0 at 12:00 and 1 at 00:00.
- pAmbient for buildings is `SetAmbientColours` 0x26409A → `AmbientLightColourForFrame` 0x5ECCC8 = timecyc ambient / 255 (A/255 exactly, live). The timecyc current colour set is at 0x6C8840. The ambient tables, laid out [hour][weather] u8, are at Xbox **0x56B8B8 / 0x56B800 / 0x56B748** (R/G/B) and PS2 **0x7073F0 / 0x7074B0 / 0x707570**.
- Interior (CJ's house, 12:00): c15 = 0, c13 = 0, DN = 0, so the Xbox interior is exactly `tex·day prelight·matCol`. Forcing D3D fog off (0x361872 `je`→`jmp`) changes 2.7 % of pixels by +0.02, so **fog is refuted** as the source of the interior dark gap. Forcing DN to 0.5 or 1 moves the Xbox away from the PS2 (the night set has brighter darks), so **the DN hypothesis is refuted**.

**H5 test (ambient sweep on both consoles, radiosity off, Grove St, weather 0; `work/session_tools/p4amb.py`):** timecyc ambient forced to A on every hour slot, then ΔOut = Out(A) − Out(0) per console.
- Frame means: PS2/Xbox ΔOut = **1.74–1.84** at 00:00 (A 64/128) and **1.73** at 12:00 (A 32).
- Registered facade, per pixel, 00:00: ambient term PS2/Xbox **1.78** (IQR 1.63–1.93); night-prelight term (A0) **0.75** for R and G. B is not usable: tiny values, and the PS2 darks are quantized in steps of 4.
- Texture-free ratio (P/g)PS2 / (P/g)Xbox, where the texture cancels per pixel: **0.47–0.54 at noon**, against 0.502 predicted by SkyGfx (prelight ×1, ambient ×255/128). At night it is 0.41.
- **Verdict: H5's mechanism is confirmed.** Relative to prelight, the PS2 adds the building ambient at ~2× the Xbox. **H5's prediction** ("doubling the ambient closes the dark gap") **is refuted**: the PS2 prelight term is also *weaker*, about 0.87× (day set) and 0.75× (night set) in absolute frame terms [S]. Whether that shared ~0.87 comes from lighting or textures is open [H]. The interior "PS2 darker in the darks" fits the same ~0.85–0.9 prelight factor (Xbox 96–200 → PS2 ×0.85–0.9; darks lower still).

**P4 (`patches/p4_building_ambient.py` → `.json`) [built]:** c15 × 2 on the building pipes only.
- A VS-operand edit (`mov r, c15` → `add r, c15, c15`) is **not possible**. In every blob that `mov` is paired with an ILU `mov oT0/oD0.w, …` that reads operand C. The first try broke the texture coordinates live: darker facade, lit windows.
- As built, the three 86-byte clamp blocks are rewritten in place (65 B each):
  - `c15 = minps(pAmbient, 1)`, then xyz doubled and w kept (the vehicle VS reads c15.w);
  - 0x166D91 and 0x167700 (building-only setups) are always doubled;
  - 0x16A30A (shared) is doubled only if RW's current VS `[0x3D4750]` is `[0x5F2934]` or `[0x5F2940]`.
- The selftest checks the stock block pattern, fit, full disassembly, that eax (pDirect) and xmm4 (1.0) are preserved, and that only the shared block carries the check.
- **E7 live (RAM, 00:00, A 0/64):** A0 frame P4 vs stock mean|d| **0.014**. Ambient response **2.00×** per pixel (IQR 1.98–2.03). PS2/Xbox ambient ratio 1.74–1.81 (stock) → **0.87–0.91** (P4).
- c15 log with P4 on:
  - building DN 0.1725 = 2 × 0.0863;
  - unlit `[0x5F2984]` 0.0863 and vehicle `[0x5F2960]` (0.189, 0.182, 0.112): not doubled [C];
  - building `[0x5F2940]` gets 0 on stock as well.
- **E7 verdict: the mechanism is confirmed**. P4 does exactly what it should to the ambient term.
- **Natural-scene fidelity (`p4fid.py`, radiosity as shipped, idle cam off) — P4 makes things worse:**

| Grove St, frame mean (median lum) | PS2 | Xbox stock | Xbox + P4 |
|---|---|---|---|
| 00:00 | 37/47/30 (37.3) | 36/44/29 (35.0) | 50/63/44 (53.7) |
| 12:00 | 111/84/47 (89.3) | 120/102/63 (104.0) | 131/102/63 (108.0) |

  - At night the stock total already matches the PS2. The sweep model predicts the PS2 night R mean at 0.75·25.5 (prelight) + 1.78·10.8 (ambient) = 38.3, against 37.4 measured, and P4 alone at 47 (49.6 measured).
  - **Conclusion:** P4 as planned (ambient ×2) must not ship alone. A faithful P4 needs ambient ×~1.75 **and** prelight ×~0.87 (day) / ×~0.75 (night), which is a 2-parameter model. Or skip P4, since the PS2/stock totals already agree at night.
  - Build for A/B only: `dist/default_p2p3p4p5.xbe` (sha1 b38df22e…). Not boot-tested; no ISO made.
- **Decision (user, 2026-09-24): option (a), the 2-parameter P4.** Next session starts with the texture check (PS2 vs Xbox TXD for a Grove St facade texture), then the refit and the building-pipe-only implementation. The step list is in PLAN §18 "Next session plan (P4 v2)".

## 2026-09-24 — P4 v2 step 1: texture check, prelight data check, PS2 display chain

**Texture check (offline, `work/tex/txdmean.py`; IMG reader `work/session_tools/imgtool.py`):**
- Hypothesis: the shared PS2 ≈ 0.87× factor is in the textures. Prediction: PS2/Xbox per-texture mean ≈ 0.87.
- Method: every TXD whose name contains `lae` in both `gta3.img`, decoded natively. PS2: PAL4/PAL8 (CSM1 bit 3/4 swap for PAL8), alpha ×255/128. Xbox: DXT via PIL `bcn`, 8888, PAL8. Only order-free stats are used: swizzling is a texel permutation, so no unswizzle is needed. The Xbox often has 2× the resolution (same texture set, same names).
- Result: **1483 textures, PS2/Xbox mean-luminance ratio 0.985 (IQR 0.982–0.987)**, per channel 0.981/0.987/0.981. `ganton01_lae2` (Grove facades): 0.982. **Refuted [C]:** the textures are equal; the 1.5 % is PS2 palette quantization.

**Prelight data check (`work/tex/prelight.py`, `pmatch.py`):**
- Hypothesis: the PS2 DFF vertex colours are darker than the Xbox ones.
- Formats [C]:
  - Xbox native geometry 0x510: the vertex buffer is the last numVerts × 28 B of the chunk: pos f32×3, night NORMPACKED3 (11:11:10 signed, /1023 /1023 /511), day D3DCOLOR (BGRA), uv f32×2.
  - PS2 native 0x510: per mesh {size, noPointers, data}. DMA REF tags alternate with empty CNT tags. Unpacks: V4_16 signed = position (/128), V2_16 = uv (/4096, padded to an even count), **V4_16 unsigned = colour: low byte day, high byte night**. ExtraVertColour 0x253F2F9 carries the same night colours.
- Result: vertices matched by position + uv in `compfukhouse3`, `carlshou1_lae2`, `ganghous01_lax`, `lae2_roads89` (97–99 % matched). **PS2 = Xbox within 1–3 %** for both day and night; for example `ganghous01_lax` day ratio 0.996/0.998/1.002, night 0.98. Materials: colour ffffffff and surfProps 1/0/1 on both (`compfukhouse3`). **Refuted [C]:** the vertex data are equal.

**PS2 display chain [C] (HUD check + GS state; `captures/hud_check/`, `work/session_tools/ps2entry.py`, `ps2disp.py`):**
- The Xbox HUD reads the exact CHudColours constants (money 54/104/44, clock 225, health 180/25/29), so with P5 and brightness 256 the Xbox display is the identity.
- The PS2 HUD reads 44–48/96/36–40, 216–220 and 176/20–24: always multiples of 4, and 5-bit levels or the mean of two.
- GS state from a PINE savestate: the render `FRAME` is **PSMCT32** (0xa0046, 640×448) with `DTHE = 0` (DIMX holds the standard matrix). The display `DISPFB2 = 0x51400` is **PSMCT16S** (FBW 10). `PMODE = 0x8067`: both circuits on, ALP 0x80, so a **50/50 merge of two circuits one line apart** (anti-flicker; circuit 1 has DH 446). The register slot mapping inside PCSX2's internal structures is inferred from the values [S].
- Model (`ps2disp.disp`): truncate to 5 bits (`<<3`, no dither), then average rows y and y+1. It reproduces the PS2 HUD (225 → textured 223 → 216; 180 → 176; 54/104/44 → 48/96/40). Mean effect −3.5 levels, which is large in dark scenes. It also explains the earlier note "the PS2 darks are quantized in steps of 4". PCSX2 is the software renderer at 1×, and ReShade is not loaded (its log is from 2024-10). This is the game's own register setup, so it is expected on real hardware too [S].
- Consequence: every PS2-vs-Xbox absolute comparison must apply `disp()` to the Xbox frame, or +3.5 to the PS2. Differences (on − off, ΔA sweeps) are unaffected.
- Sweep frame means, re-read with `disp()`:

| Set | raw PS2/Xbox | PS2/disp(Xbox) |
|---|---|---|
| night A0 (prelight only) | 0.66/0.70/0.59 | **0.75/0.79/0.76** |
| noon A0 | 0.86/0.88/0.85 | **0.88/0.91/0.91** |
| ambient slope (night Δ64 / noon Δ32) | 1.73 / 1.69 | unchanged |

- **Verdict:** the ~0.87 day / ~0.75 night factor is neither texture nor data. About 3.5 levels of it is the PS2 16-bit display truncation. The rest (frame level: day ≈ 0.90, night ≈ 0.77, ambient ≈ 1.7×) is in the PS2 render path [S]; its exact mechanism (VU1 building microcode) is still [H]. The sky is also a little darker on the PS2 (noon ≈ 0.92–0.97 after the correction, framing-limited), so the building-only scope of the residual is [S], not [C].
- **Decision (user, 2026-09-24): reference only.** The PS2 display chain is not emulated (the Xbox keeps 32-bit colour, no banding). `disp()` is used only to correct PS2 comparisons; P4 is fitted against the pre-display PS2 image.

## 2026-09-24 — P4 v2 step 2: refit with the display model (Grove St, fresh sweeps)

- Setup: `p4amb.py` on both consoles, radiosity off, weather 0, `idlecam off`. 12:00 A ∈ {0, 32, 64} → `captures/p4v2_noon/`; 00:00 A ∈ {0, 64, 128} → `captures/p4v2_night/`.
- Analysis (`work/session_tools/p4fit.py <dir> <A> [--show] [--curve]`):
  - The PS2 frame is registered onto the Xbox with a similarity search on gradients. Noon: scale 1.06, shift (−16, −36), corr 0.46. Night: 1.05, (−12, −28), corr 0.70.
  - Region: the main house box (Xbox x 200–465, y 70–245), sky excluded, pixels unclamped, the 30 % worst local gradient mismatch dropped.
  - g = mean(PS2_A0)/mean(disp(Xbox_A0)); ka = ΔPS2/ΔXbox.

| Set | region | g or n (disp) | g raw | ka |
|---|---|---|---|---|
| noon A32 | house | 0.914/0.919/0.881 | 0.877/0.875/0.802 | 1.80/1.81/1.82 |
| noon A64 | house | 0.891/0.899/0.857 | | 1.81/1.82/1.83 |
| night A64 | house | 0.825/0.830/(0.54) | 0.747/0.743/0.376 | 1.82/1.83/1.79 |
| night A128 | house | 0.777/0.792/(0.57) | | 1.75/1.72/1.71 |

- By storey the corrected ratio still rises with brightness: noon upper 0.94 vs ground 0.88; night upper 0.87–0.89 vs ground 0.56–0.72. So a small extra dark-end loss remains [H] (integer floors in the PS2 colour path, or registration). Blue at night is too dark to fit.
- **Model [S]:** PS2 building ≈ `t·(0.91·Pday·(1−b) + 0.80·Pnight·b + 1.80·A)`, then the PS2 display chain. ka/g ≈ 1.97, i.e. SkyGfx's ×2 ambient times the common ≈ 0.9 factor. Check on the natural night frame (p4fid table): 0.80·25.5 + 1.80·10.8 − 3.5 = 36.3 vs PS2 37 ✓.
- Scalar (channel-uniform) parameters for P4 v2: **g 0.91, n 0.80, ka 1.80**.

## 2026-09-24 — P4 v2 step 3–4: built, live RAM test, natural-scene fidelity

**Constant readers [C] (`work/session_tools/vsc.py`, xemu vsh.c fields: FLD_CONST dword1 bit 13, −96; A/B/C MUX = 3):**
- c23 is read **only by the 4 DN building blobs** 0x3C9B18/0x3C9C00/0x3C9DA8/0x3C9E90.
- The other 4 building blobs (0x3C9FB8/0x3CA060/0x3CA1C8/0x3CA270) light as `prelight·c20 + c15·c21`, without c23. The earlier "all 8 share the DN core" note is corrected here.
- No vehicle or ped blob reads c23. c15 is read by all 15 lit blobs.

**c23 sites [C]:** 0x166E4C (b = `[0x3C9B10]`) and 0x1677BB (b = `[0x3C9DA4]`), 41 B each: `movss b; movaps xmm1, xmm4(=1,0,0,0); subss; stores b, 1−b, xmm7(=0, xorps), xmm7`, then `call 0x35D0A0` with ecx 0x77 (c23). The shared setup 0x16A1E5 does not upload c23.

**P4 v2 (`patches/p4_building_ambient.py` → `.json`, 5 blocks):**
- c15 blocks: `min(pAmbient, 1) · (KA, KA, KA, 1)`; the shared block keeps the building-VS gate.
- c23 sites: `(b, 1−b, 0, 0) · (N, G, 0, 0)` via `unpcklps` + `mulps`.
- The constants (N, G, 0, 0) and (KA, KA, KA, 1) sit in the tail of block 0x166D91 (0x166DC7), after its `jmp`.
- G 0.91, N 0.80, KA 1.80. The selftest checks the stock patterns, full disassembly, the preserved registers (eax, xmm4, xmm7), the constant bytes and a scalar `model()`.
- A/B build: `dist/default_p2p3p4p5.xbe` (sha1 2d98911b…), not boot-tested.

**Live (RAM, `p4live.py on`, 00:00) [C]:** c23 = (0.800, 0, 0, 0) = N·b with b = 1; c15 = 0.1553 = 22/255 × 1.8 on the DN setup and the shared setup (building VS).
- `vslog.py` now steps off each breakpoint (the tracer bug in "Harness"); before this it logged the same Im2D hit 400 times.

**Natural-scene fidelity (`p4fid.py`, radiosity as shipped; `captures/p4v2_fid_{night,noon}/`), PS2 / disp(Xbox), 1.0 = match:**

| Region | 00:00 stock | 00:00 P4 v2 | 12:00 stock | 12:00 P4 v2 |
|---|---|---|---|---|
| house facade (registered) | 1.14/1.24/1.49 | **1.04/1.02/0.97** | 1.03/0.95/0.93 | **1.02/1.03/1.00** |
| ground y ≥ 255 | 1.07/1.18/1.32 | 0.90/0.88/0.81 | 0.90/0.86/0.84 | **0.93/0.96/0.93** |
| frame median lum (PS2 39.8 / 99.7) | 34.9 | 44.4 | 112.9 | 104.9 |

- **Verdict:** the facade is matched at both hours and the noon ground improves. At night the ground overshoots about 10–20 % (the Xbox is now too bright). Candidates [H]:
  - (1) the ground models are non-DN or use a different pipe (prelight ×1, ambient ×1.8);
  - (2) the street lamps' light pools at 00:00 differ between the consoles;
  - (3) weak registration on the near ground (parallax).
- **Decision (user, 2026-09-24):** no parameter compromise. The next session investigates the ground first (pipe/VS, alpha decals, lamp pools). The step list is in PLAN §18 "Next session plan (ground)". P4 v2 stays off in RAM, and the committed JSON holds the facade values.

## 2026-09-25 — Ground investigation (P4 v2 night-ground overshoot)

**Step 1, which pipe draws the ground (xemu live, `work/session_tools/p4mask.py`; `captures/p4v2_ground_mask/`):**
- Hypothesis (1): the ground is a non-DN building blob or another pipe, so it gets KA 1.8 but not G/N. Prediction: ground pixels respond to KA = 0 but not to c23 = 0.
- Method: P4 v2 on in RAM, Grove St 00:00, `timescale 0`. Zero the pooled constants one at a time: c23 (N, G) at 0x166DC7 → only DN-blob pixels change; KA at 0x166DD7 → only building-blob pixels change. Noise = P4 vs P4 again (0.2 %). The camera kept the user's angle (facing the overpass, not the house), but the asphalt in view is the same street.
- Result [C]: ground y ≥ 255 = **89.4 % DN blobs**, 0.5 % non-DN building, 10.1 % unaffected (CJ, radar). The whole frame is 67 % DN. **Refuted:** the ground gets exactly the facade's G/N/KA.

**Ground-only refit (offline, `p4fit.py` with `BOX=255,480,0,640` on the step 2 sweeps):**

| Set | facade (step 2) n or g / ka | ground n or g / ka |
|---|---|---|
| night A64 | 0.825/0.830 · 1.82/1.83 | 0.728/0.764 · 1.65/1.67 |
| night A128 | 0.777/0.792 · 1.75/1.72 | 0.736/0.775 · 1.67/1.68 |
| noon A32 | 0.914/0.919 · 1.80/1.81 | 0.856/0.879 · 1.64/1.66 |

- Every term on the ground is ≈ 0.93× the facade value, at both hours. So the gap is one multiplicative factor per surface, not a lighting term.

**Materials and textures (offline, `work/tex/means_lae.json` from step 1):**
- Materials of `lae2_roads89` / `lae2_landhub05`: colour ffffffff, surfProps 1/0/1 on both consoles [C] (same as the facade).
- The ground textures are outliers in the step 1 texture check, which only looked at the median [C]:
  - `plaintarmac1` (the asphalt): PS2/Xbox **0.918/0.935/0.921**, bottom 1.2 % of 1483 textures;
  - `dt_road_stoplinea` 0.946; `grasspatch_64hv` 0.91; the `sidewgrass*` textures 0.97–0.98;
  - the facade texture `comptwall4` is 0.982 (median 0.983).
  - The PS2 textures are 128², the Xbox ones 256² (a different mip or a re-quantized source).
- Asphalt relative to facade: 0.925/0.982 = **0.94**, matching the refit's ground/facade ratio of ≈ 0.93–0.94.
- **Verdict [S]:** most of the night-ground overshoot is texture content. The Xbox asphalt texture is ≈ 6 % brighter relative to the facades than the PS2 one. The lighting model (G/N/KA) holds on the ground too. What's left: P4 v2 at night measured 0.90/0.88 (R/G) against an expected ≈ 1.03 × 0.94 ≈ 0.97. That leaves ≈ 5–7 % open [H]: lamp pools (step 3) or the dark-end loss seen on the facade's ground storey. Blue at night is too dark to fit.
- **Decision (user, 2026-09-25): option (a).** The ground texture gap is asset content and is accepted: the Xbox keeps its own textures (PLAN §8), and P4 keeps the facade-fitted G/N/KA. Next: step 3 (lamp pools) on the remaining ≈ 5–7 %.

**Step 3, what's left at night (offline on `captures/p4v2_fid_*` + one Xbox live toggle):**
- Lamp pools (2) — **refuted.** A per-tile map of PS2/disp(Xbox P4) over the night ground is flat at 0.83–0.90. The only exceptions are the bottom row (edge effect of the `disp` line merge) and CJ's shadow edge. No lamp pool falls on the ground in this framing.
- Radiosity — **refuted.** Toggling the Xbox radiosity flag 0x5F4B1C with P4 on (00:00) changes the ground by only +0.4/+2.6/0 %. It is additive, so it cannot darken the PS2 ground.
- Registration (3) — **refuted.** Re-measured on registered pixels (`p4fit.py`, X0 = Xbox P4, P0 = PS2):

| | facade | ground | ground/facade |
|---|---|---|---|
| 12:00 | 1.01/1.03/1.00 | 0.93/0.96/0.93 | 0.92–0.94 (texture predicts 0.94 ✓) |
| 00:00 | 1.03/1.01/0.95 | 0.90/0.88/0.81 | 0.87 (texture 0.94 → ≈ 7 % extra) |

- **Verdict [S]:** the noon ground is fully explained by the asphalt texture. At night ≈ 7 % (≈ 3 levels at ground level ≈ 50) is left over. It shows only on dark pixels, and the facade's ground storey had the same dark-end loss in step 2. So it is a low-level nonlinearity in the PS2 colour path, not specific to the ground [H]. Candidates: integer floors in the VU1 colour output or in the GS `(tex·col)>>7` modulate. The ground-specific question is closed.

## 2026-09-25 — P4 v2 boot test (`gtasa_p2p3p4p5.xiso`)

- **Build:** `patches/p4_building_ambient.json` regenerated byte-identical (selftest OK). `xbe_patch.py` P2 + P3 + P4 + P5 → sha1 2d98911b…, equal to `dist/default_p2p3p4p5.xbe`. `work/xbox/gtasa_p2p3p4p5.xiso` = a copy of `gtasa_p2p3p5.xiso` (its embedded XBE was checked to be `default_p2p3p5.xbe` first) with the XBE at sector 348678 replaced; the embedded sha1 is 2d98911b…. The ISO's `stream.ini` is unchanged (pe 8 + `pe_bRadiosity 1`).
- **Boot [C]:** it boots, slot 1 loads, and all blocks are live in RAM (P2 3/3, P3 1/1, P4 5/5, P5 1/1). The radiosity flag is 1. The HUD is intact at 00:00 and 12:00 (`captures/p4v2_boot_{night,noon}/_grid.png`).
- **Boot = live poke [C]:** P4/stock on the ground at 00:00 is 1.198/1.346/1.581 (boot) vs 1.213/1.360/1.601 (live poke on the v0.3 ISO, `captures/p4v2_ground_mask/`), with nearly the same framing. At 12:00 it is 0.97/0.89/0.91. Stock vs stock-again: 0.01 % of pixels |d| > 2.
- Not done: a registered PS2 comparison on this set. The Xbox camera kept a manual angle (facing the overpass) while the PS2 faced the house, and Xbox CJ had a weapon drawn. `xemu_gdb.py` has no camera reset.
- **Fidelity on the boot build [C] (`captures/p4v2_boot2_{night,noon}/`, the user turned the Xbox camera to face the house, framing matched):** registered PS2/disp(Xbox), 1.0 = match (`p4fit.py`, X0 = Xbox variant, P0 = PS2):

| Region | 00:00 stock | 00:00 P4 v2 | 12:00 stock | 12:00 P4 v2 |
|---|---|---|---|---|
| house facade | 1.18/1.30/1.56 | **1.06/1.05/1.03** | 1.00/0.94/0.96 | **1.01/1.04/1.05** |
| ground y ≥ 255 | 1.03/1.16/1.34 | 0.88/0.88/0.83 | 0.89/0.85/0.83 | **0.92/0.96/0.92** |

  - This matches the live-poke set (facade 00:00 1.04/1.02/0.97, ground 0.90/0.88/0.81). The ground residual is the texture + dark-end loss described above (accepted).
  - Mean |1 − ratio|: facade night 0.35 → 0.05, noon 0.03 → 0.03; ground night 0.18 → 0.14, noon 0.14 → 0.07.
- Harness note: `p4fid.py` leaves `timescale 0`, which also freezes the camera. Set `timescale 1` before asking the user to reframe.
- **Visual sign-off (user, 2026-09-25) ✅** on `captures/p4v2_boot2_{night,noon}/_grid.png` and live. **Phase 5 is closed**; v0.4 candidate = `gtasa_p2p3p4p5.xiso`.

## 2026-09-25 — Phase 6A: RE target 7 (display filters)

- **Question:** does the Xbox game set a flicker or soft-display filter that could stand in for the PS2's 2-line display merge (Phase 5, `ps2disp.py`)?
- **Result [C] (static, `default.xbe`):**
  - `D3DDevice_SetFlickerFilter` (Cxbx symbol cache 0x35F820) = `AvSendTVEncoderOption(dev+0x1C28, 0xB, esi, 0)`, cached in 0x36F134/0x36F13C. Its only caller is D3D device init: `mov esi, 5; call 0x35F820` at 0x3637FF (the XDK default, 5).
  - `SetSoftDisplayFilter` is inlined in the same init: `AvSendTVEncoderOption(dev+0x1C28, 0xE, 0, 0)` at 0x363828–0x36382F, i.e. **off**.
  - Every other `call [0x375408]` (AvSendTVEncoderOption) is D3D-internal: option 6 (0x35FC19, 0x35FCE5, 0x36617C), 9 (0x363A6E, 0x36504C) and 0x10 (0x369525). No game code calls either filter API.
- **Reading:** the game ships the XDK defaults (flicker 5, soft display off). Both options act on the SDTV video encoder only, so they have no effect at 480p and are not emulated by xemu or Cxbx.
- **Verdict:** RE target 7 resolved. **No patch**: turning the soft display filter on (`push 0` → `push 1` at 0x363829) would be SDTV-hardware-only and unverifiable here, and the PS2 display chain is reference only (user decision, 2026-09-24). Listed as an optional hardware-only note for the Phase 7 README.

## 2026-09-25 — Phase 6C: grass, static RE and asset check

- **Xbox `CPlantMgr` [C]:**
  - `CPlantMgr::Initialise` 0x16D239 (caller 0x154321) loads `models\grass\plant1.txd` (string 0x38B270) into TXD slot `grass_pc` (0x38B118).
  - Textures: `txgrass0_0…0_3` go to 0x5F29B4…0x5F29C0 (set 0, pointer 0x5F29F4/0x5F29FC) and `txgrass1_0…1_3` to 0x5F29C4…0x5F29D0 (set 1, pointer 0x5F29F8/0x5F2A00); 0x38B204 goes to 0x5F2A54.
  - Model sets: `grass0_1…0_4` → 0x5F2A04 and `grass1_1…1_4` → 0x5F2A14. They are loaded by 0x16D168.
- The model loader clears the geometry flags PRELIT, NORMALS and LIGHT (`and ~0x38`) and sets MODULATEMATERIALCOLOR (`or 0x40`) at 0x16D1D9. So **Xbox grass is unlit**: out = tex · matCol, with no ambient and no directional term [C]. This is the same as PC SA.
- **Per-plant draw loop** 0x16B8A8 (stride 0x5C, caller 0x16BABA):
  - material colour = plant colour `+0x40..0x42` × intensity `+0x44`, `>> 8` (0x16B9E5–0x16BA0F);
  - set on all materials through 0x16B889 → callback 0x16B865;
  - then `call [edi+0x48]` (the RpAtomic render callback) at 0x16BA28.
  - The distance fade reads `[0x3CAF9C]`.
- **PS2 `CPlantMgr` (INIT.NM strings near 0x151D0) [C]:** textures `txgrassbig0`/`txgrassbig1` from TXD `particle`, and **four** model sets `grass0_1…grass3_4`, plus `PLANTS.DAT`. The Xbox uses the PC grass assets instead: the `grass_pc` TXD with 8 textures of 64×64, and two model sets. The PS2 assets are **already on the Xbox disc**: `models/grass/grass2_*.dff` and `grass3_*.dff`, and `txgrassbig0/1` inside `models/particle.txd`, whose texels have the same opaque-pixel means as the PS2's (the channel order differs only because of the decoder). The grass DFFs are byte-size-identical on both consoles.
- Texture means (opaque pixels): PS2 `txgrassbig0` 87/91/51 and `txgrassbig1` 120/121/106; Xbox `txgrass0_0…0_3` 82–92 / 83–99 / 34–65 and `txgrass1_0…1_3` 105–138 / 103–140 / 80–138. Comparable brightness, different art.
- **SkyGfx @926616a3 (`src/main.cpp`, `shaders/ps/grassPS.hlsl`):**
  - PS2 grass is `tex · matCol · 255/128` (`ps2ModulateGrass`, default = `ps2ModulateGlobal`);
  - `dualPassGrass` (default = `dualPassGlobal`) draws Z-write alpha ≥ ref first, then alpha < ref with Z-write off;
  - `grassAddAmbient` is an **optional, default-off** hack (it adds the timecyc ambient to the colour before the intensity `>>8`);
  - grass backface culling is on by default; there is also a far-distance tweak to 78.0 and an unused `ps2grassFiles` option.
- **Re-ranked hypotheses:**
  - **H7b** (PS2 ×2 modulate) first. Prediction: PS2/disp(Xbox) on grass pixels ≈ 2 in unclamped areas.
  - **H7a** (ambient) second.
  - **H7d (new)**: the grass look also differs in assets (PS2 texture/model set). That is PLAN §8 territory ("do not port PS2 textures or models"), although here it would only be a pointer/string patch to files already on the Xbox disc.
- **Decision (user, 2026-09-25): shading only.** The Xbox keeps its grass assets (consistent with PLAN §8 and the asphalt decision). Phase 6C tests and patches only the engine difference: ×2 modulate (H7b), then ambient (H7a).

## 2026-09-25 — Phase 6C: grass live tests (E8b, Glen Park)

- **Scene:** both consoles at (1970, −1180, ~23.5) Glen Park LS, weather 0, `timescale 0`, `idlecam off`; Xbox = v0.4 ISO (P4 on, identity ramp). Framing matches closely (the PS2 camera sits a little higher).
- **Grass masks (both consoles) [C]:**
  - Xbox: `work/session_tools/grass.py off` makes the per-plant draw loop 0x16B8A8 return at once.
  - PS2: `ps2grass.py off` puts `jr $ra` at the PS2 `CPlantMgr` render **0x489870** (SLUS_209.46). That function was found via `CPlantMgr::Initialise` 0x89CBB0 in INIT.NM (called at 0x88F170), which stores `txgrassbig0/1` at 0x846970/0x846974 and the atomic tables at 0x846980/0x846F80 (4 sets → 2 tables). It sets states zwrite/ztest/vtxalpha, SRCALPHA/INVSRCALPHA and filter LINEAR, and builds the geometry on VU0 (no RpAtomic).
  - PCSX2 picks up the code poke immediately.
  - Captures: 3× alternating on/off per console. Mask = |median on − median off| > 12 and > 4× the frame spread. Tools: `grasscap.py`, `grassfit.py` (Xbox through `disp()`), `grassvar.py`.
- **Xbox grass lighting [C]:** `CPlantMgr::Render`, loop 0x16BE9C. Per triangle, `CColLighting` byte +0x47 (day low nibble, night high nibble) gives `L = (day·(1−b) + night·b) · (1/30) · 255` (pool 0x390DB0 = 1/30, 0x3909E8 = 255; b = `[0x3C9DA4]`, the same DN balance as the buildings). Then plant colour × L `>> 8` (0x16BF61); the entry is added through 0x16B822; the draw loop applies × intensity `>> 8`. So L ≤ 127 = the PS2 GS 1.0 range.
- **Draw colours read live at 00:00 (breakpoint 0x16BA12):** RGB 3–22 (the lawn triangles mostly have night nibble 0, so L = 0 and the blades are near black on both consoles), **alpha 0x28 = 40** (faded plants 7–31).
- **H7b (SkyGfx ×255/128 on RGB) — refuted as the main effect.** Noon, stock: grass PS2/disp(Xbox) = 0.94/1.04/1.01 (equal).
- **Night gap [C]:** grass/ground luminance PS2 0.34 vs Xbox 0.56 (the PS2 grass covers the lawn more darkly). The night-weight test (N_g 0.45–1.0 through an operand repoint at 0x16BF4C) changes nothing, because the night nibble is 0. **H7e (night lighting) refuted.**
- **Mechanism [S]:** the plant alpha byte 40 means 40/255 = 0.16 in D3D but 40/128 = 0.31 on the PS2 GS (128 = 1.0). The Xbox port doubles the PostFX timecyc alphas for this reason (PLAN §1), but not the grass alpha.
- **Live variants** (`grassmod.py`; a cave in P3's 0xCC padding 0x24E360+ doubles bytes of the draw colour with a 255 clamp, site 0x16BA12 `call cave; nop×4`). Grass/ground luminance ratio (1 = invisible grass):

| Variant | 00:00 (PS2 0.338) | 12:00 (PS2 0.699) |
|---|---|---|
| stock | 0.559 | 0.756 |
| **A: alpha ×2** | **0.426** | **0.670** |
| C: RGB ×2 | 0.578 | 0.829 |
| AC: both | 0.452 | 0.780 |

- **Reading:** A is closest at both hours (it closes ≈ 60 % of the night gap and overshoots the noon gap slightly: 0.670 vs 0.699). RGB ×2 moves noon away from the PS2, so the PS2 grass RGB is not effectively doubled [S]. The residual is consistent with the different grass assets (PS2 `txgrassbig` 64×256 vs Xbox `txgrass` 64×64; different density and placement: Xbox mask 3.7 % vs PS2 1.0 % at noon), which are kept by decision. Absolute grass colour PS2/disp(Xbox) favours stock/AC at noon, but it is confounded by the lawn itself differing (ground PS2/disp(Xbox) 0.99/1.12/1.30).
- **Verdict: H7 (PS2 grass alpha = 2× Xbox) supported [S]; RGB ×2 refuted.** Visual grid: `captures/grass_glen_noon2/_grid.png`.
- **Decision (user, 2026-09-25): build P6c = alpha ×2.**
- **Source of the alpha [C]:** it is the `plants.dat` colour column **A** (Xbox == PS2 file except 2 ModelID fields; values 16–200, mostly 40/50). It is parsed into definitions at 0x5F2EB0–0x5F428C (RGBA dword, stride 0x28). Live, `work/session_tools/plantsa.py x2` sets A = min(2A, 255) in those RAM definitions and gives **the same frame as the draw-time cave** (0.15 % of pixels > 4 vs 5.57 % against stock; grass/ground 0.670 = cave A). The fade path already clamps to 255 (0x16B985); the near path uses A as-is, and the file's A > 127 rows must clamp (310 would wrap as a byte).
- No free code cave exists outside the committed patch JSONs (no ≥ 24-byte 0xCC run in `.text`; the P3 padding belongs to P3's JSON entry, and `xbe_patch.py` refuses overlaps). So **P6c is data-only** and the XBE is untouched.
- **P6c as built (`patches/p6c_grass_alpha.py`):** `work/xbox/plants.dat` (stock sha1 5576de10…) → `work/xbox/plants_p6c.dat` (sha1 7588d60b…, same 9887 B: a field that gains a digit takes one tab from the separator before it). The selftest checks the line transform, the clamp, comment lines, and, on the local stock copy, that only column A changes.
- **v0.5 candidate:** `work/xbox/gtasa_v05.xiso` = a copy of `gtasa_p2p3p4p5.xiso` (stock `plants.dat` verified at sector 1999020 first) with `plants_p6c.dat` written in place. The embedded XBE is unchanged (2d98911b…). Boot test pending.
- **Heat haze (user question) [C]:** `CPostEffects::HeatHaze` 0x24D7E2 is present on the Xbox, with one call in PostFX Render at 0x24CE9F. It is gated by the weather heat-haze intensity `[0x5E62B4]` against `[0x5F4BCC]` (or a force flag). It is never active in the LS weather-0 test scenes. PS2 parity untested [H]: candidate 6D.

## 2026-09-25 — Heat haze "missing on Xbox" = harness artefact (frozen clock)

- **Report (user):** at Glen Park 12:00, weather 0, the PS2 shows heat haze and the Xbox does not.
- **Xbox gate (PostFX Render 0x24CE3E–0x24CEA5) [C]:**
  - force byte `[0x5F4B09]` → HeatHaze(1.0);
  - otherwise, if `HeatHazeFXControl` `[0x5E62B8]` > 0 (or flag `[0x608AF8]`), it calls `CPostEffects::HeatHaze` 0x24D7E2 with intensity `CWeather::HeatHaze` `[0x5E62B4]`.
  - Live: control 1.0, but **intensity 0.0**.
- **Where the intensity comes from [C]:** `CWeather::Update` 0x260908–0x260A5D. The control is 1 for weather 0/0xB/0x11/0x12 (old or new). The intensity is a ramp `[0x74AEE0]` (0..1) × the control.
  - The ramp moves **only when the game minute changes** (0x260972: minute `[0x55F3DE]` vs last `[0x3D2B40]`): +0.05 `[0x3CE788]` per minute inside hours [10, 19) (`[0x3CE780]`/`[0x3CE784]`), and −0.5 `[0x3CE78C]` per minute outside them or in interiors.
- **Cause:** `xemu_gdb.py clock` / `pcsx2_pine.py clock` freeze the minute (ms-per-minute 0x7FFFFFFF), so each console keeps whatever ramp it had when frozen. The Xbox had come from 06:00 → ramp 0. The PS2 still had its daytime ramp.
- **Check:** ramp poked to 1.0 → HeatHaze 1.0, and the Xbox draws an animated edge distortion (5.7 % of pixels vs off; 6.4 % between two "on" frames 1 s apart, even at `timescale 0`). `captures/heathaze/`.
- **Verdict:** the Xbox heat haze works; there is no missing effect. **Harness rule:** captures in 10:00–19:00 with weather 0/0xB/0x11/0x12 must set the ramp equally on both consoles (Xbox `0x74AEE0`; the PS2 address is still to be found), or let the clock run ≥ 20 game minutes before freezing. Earlier noon sets (Grove St, Glen Park) may carry a PS2-only haze. It is an animated edge shift, so it adds noise but no colour bias. PS2/Xbox haze parity (strength, shape) is untested [H] → 6D.
- **Visual check (user, 2026-09-25) ✅:** with the Xbox ramp at 1.0, the Xbox heat haze looks the same as the PS2's live (Glen Park, 12:00, weather 0). **6D closed**: no patch.

## 2026-09-25 — P6c boot test (`gtasa_v05.xiso`)

- **Boot [C]:** v0.5 boots and slot 1 loads. The XBE blocks are live (P2 3/3, P3 1/1, P4 5/5, P5 1/1; unchanged from v0.4). All 61 parsed plant definitions carry the P6c alpha (0 stock-only values). Brightness 256, radiosity flag 1.
- **Boot = live poke [C]** (Glen Park, the user reframed to the earlier view; Xbox heat-haze ramp 0 as in the live sets; A/B in the same session by writing the stock or P6c alpha into the RAM definitions with `work/session_tools/plantsab.py`). Grass/ground luminance:

| | 12:00 | 00:00 |
|---|---|---|
| v0.5 P6c | **0.668** (repeat 0.668) | **0.432** |
| stock alpha (v0.4) | 0.756 | 0.565 |
| live cave A / stock (earlier) | 0.670 / 0.756 | 0.426 / 0.559 |
| PS2 | 0.699 | 0.338 |

- Harness note: with the Xbox haze ramp at 1 the noon ratio reads 0.608. The animated distortion enters the spread filter and biases the mask, so grass metrics need the same haze state on both consoles, or haze off on the Xbox, with the PS2 frames judged by eye.
- Sign-off grid: `captures/grass_glen_noon_v05ab_p6c/_signoff_grid.png`.
- **Decision (user, 2026-09-25): P6c rejected on visual sign-off.** The user prefers the v0.4 grass (stock alpha, middle column of the grid) to the more PS2-like P6c. **v0.4 stays the release candidate**; P6c is not shipped. `patches/p6c_grass_alpha.py` is kept as a documented, opt-in data patch (the mechanism finding stands [S]). `work/xbox/gtasa_v05.xiso` is not a candidate.

## 2026-09-25 — Phase 6B: foliage alpha test (E8a), state RE on both consoles

- **Hypotheses:**
  - H6a: the PS2 GS AFAIL = FB_ONLY (failed pixels still write colour, but not Z) while the Xbox discards them;
  - H6b: a different reference;
  - H6c: no difference.
- **PS2 [C]** (`work/ps2_ee_foliage.bin`, EE RAM from a PINE savestate, Glen Park 09:38; GIF A+D qwords with register 0x47/0x48 counted in the resident display lists):
  - TEST_1 = **0x5140B** ×1107 and 0x3140B ×128: **ATE 1, ATST GEQUAL, AREF 64 (of 128 = 0.5), AFAIL FB_ONLY**, ZTE 1 (ZTST GEQUAL/GREATER);
  - the ATE 0 variants carry the same fields;
  - a few special draws use GREATER with AREF 8–51 (still FB_ONLY), and 6 use RGB_ONLY.
  - So on the PS2 **no alpha-tested pixel is discarded**. Pixels below 0.5 are still blended into the colour buffer and only skip the Z write. This is exactly what SkyGfx's `dualPass` emulates.
- **Xbox [C]** (`work/session_tools/alphalog.py`: breakpoints on the building setups 0x1675DF / 0x166C70 / 0x16A1E5; D3D simple render states at D3D_g_RenderState 0x36E288, indices 0x39–0x40 → NV2A DEPTH_FUNC, ALPHA_FUNC 0x36E370, BLEND_ENABLE 0x36E374, ALPHA_TEST_ENABLE 0x36E378, ALPHA_REF 0x36E37C, SFACTOR, DFACTOR, DEPTH_MASK 0x36E388; mapping from the method table 0x381BD0):
  - building draws run with ALPHA_FUNC **GREATER**, ref **140 or 100** (plus 0–2), and z-write on;
  - a failed pixel is discarded.
  - The refs come from the game: `push 0x8C` (imm32) at 0x10507B (render-list pass, skipped when `[0x5F273C]` ≠ 0) and `push 0x64` at 0x266848 (per-entity, unless entity flag +0x12 & 8), both `RwRenderStateSet(30 = ALPHATESTFUNCTIONREF, …)`.
  - (0x360610 DrawIndexedVertices only saw one 2D batch caller, 0x2A0F19. The 3D pipes do not go through the three symbol-cache draw entries, so the state is read at the setups.)
- **Verdict: H6a confirmed [C]** (both consoles read from bytes and state). The Xbox cuts foliage at alpha 100/140 of 255 (0.39/0.55); the PS2 keeps every pixel, blended, and cuts only the Z write at 0.5.
- **Live approximation** (`work/session_tools/aref.py 2`: both refs → 2; faint pixels are drawn and blended, but still write Z, so it is not the PS2 dual pass): 3.7 % of pixels change at Glen Park 09:38, mostly palm fronds and bush edges, which get softer and fuller. Crops: `captures/foliage_glen/_ref_zoom.png`. The faithful fix is a dual pass (pass 1: ref 128 with Z write; pass 2: alpha < 128 with Z write off). No free code cave is outside the committed JSONs (see "Phase 6C"), so a dual pass would have to live inside an existing patch's reserved bytes (P3's padding).
- **Visual grid (user camera, Glen Park 09:38 on both, Xbox haze 0):** `captures/foliage_user/_signoff_grid.png` (PS2 | Xbox v0.4 | Xbox refs 2), plus the noon grid `captures/foliage_glen_noon/_signoff_grid.png`. The central palm crown is the same tree in all three: the PS2 fronds are thicker and softer; Xbox stock is thinner, with cut-out gaps; refs 2 are in between.
- **Decision (user, 2026-09-25): dual pass** (technically the most correct: depth-correct solid part plus soft blended fringe, as the PS2 GS does in one pass with FB_ONLY).
- **Draw path [C]:**
  - building render CB (DN pipe) 0x167852 (registered by pointer at 0x167C04);
  - per mesh: 0x166B49 (material → 0x16AFAD), 0x166EE3 (c20/c21), then the mesh helper 0x16AD9A (textures, then **the one draw**: `call 0x2A0F00` at 0x16AFA3);
  - 0x2A0F00 = RW flush of deferred states 0x2A0230 + `D3DDevice_DrawIndexedVertices` 0x360610, return 0x2A0F19;
  - 0x16AD9A has 5 building-pipe callers (0x167317, 0x167A55, 0x1680D2, 0x16864C, 0x16965A).
  - `RwRenderStateGet` = `[0x75DE84]`; RW 3.6 states 8 ZWRITEENABLE, 29 ALPHATESTFUNCTION (2 LESS, 7 GREATEREQUAL; e.g. `push 7; push 0x1D` at 0x2166C2), 30 ALPHATESTFUNCTIONREF.
- **P6b prototype (`patches/p6b_dualpass.py`, selftest OK, 220 B; live `work/session_tools/dualpass.py on`, cave in P3's padding 0x24E360):**
  - site 0x16AFA3 → `call cave`;
  - the cave flushes, and if D3D ALPHA_TEST_ENABLE and BLEND_ENABLE are both on: pass 1 GEQUAL 128 (Z write as set), pass 2 LESS 128 with Z write off, then restores the three RW states; otherwise it tail-jumps to the single draw.
- **Live [C]:** the game runs; 10.9 % of pixels change at the palm scene (Glen Park 09:38, user camera). The changes are on the palm fronds (fuller and softer, visibly closer to the PS2 crown) and on a distant glass tower that now draws its below-ref pixels translucent instead of cut (PS2 FB_ONLY does the same); the smoke plume is animated noise. Grid: `captures/foliage_user/_dualpass_grid.png`; change mask `_dual_mask.png`.
- **Visual sign-off (user, 2026-09-25) ✅ of the live dual pass** ("the dual-pass result is much better"; A/B toggled live).
- **P6b as built:**
  - `patches/p6b_dualpass.py` → `.json` (selftest OK). Cave = **0x24F00C–0x24F132**, the stock ColourFilter body that is dead under P2 (P2 writes only the 5-byte `jmp` at 0x24F007). A scan of every section finds no external rel32 jump/call and no absolute pointer into that range. 220 B are used.
  - The JSON carries `"requires": ["p2_filterblur"]`; `tools/xbe_patch.py` gained `requires` (selftest OK) and refuses P6b without P2 (checked).
  - The live prototype moved to the JSON bytes (`work/session_tools/dualpass.py`): same effect (8.0 % of pixels vs stock at a palm/bush view; 0.5 % dual vs dual).
- **Build:** the P2 + P3 + P4 + P5 rebuild still gives sha1 2d98911b… (v0.4 unchanged by the patcher edit). `dist/default_p2p3p4p5p6b.xbe` sha1 **2d1829b5…** → `work/xbox/gtasa_p2p3p4p5p6b.xiso` (a copy of the v0.4 ISO with the XBE at sector 348678 replaced after checking it; stock `plants.dat`; `stream.ini` as v0.4). Boot test pending.

## 2026-09-25 — Cleanup after Phase 6 (user: "delete all the trash")

- Removed:
  - the rejected P6c artefacts: `patches/p6c_grass_alpha.py`, `work/xbox/plants_p6c.dat` and `work/xbox/gtasa_v05.xiso`. The mechanism and the exact transform (A → min(2A, 255), keep the file size by trimming a tab) stay documented above;
  - the scratch captures `captures/grass_scout`, `grass_glen_night_n0.*`, `grass_glen_noon_v05` and `foliage_json`;
  - the session tools of rejected paths (`grassn.py`, `grassmod.py`, `grassvar.py`, `plantsa.py`, `plantsab.py`, `aref.py`).
- Kept:
  - every capture set cited above;
  - `work/ps2_ee_foliage.bin`, the evidence for the PS2 TEST histogram;
  - the harness tools `grass.py`, `ps2grass.py`, `grasscap.py`, `grassfit.py`, `alphalog.py`, `bphits.py` and `dualpass.py`.

## 2026-09-25 — P6b boot test (`gtasa_p2p3p4p5p6b.xiso`)

- **Boot [C]:** v0.5 boots and slot 1 loads. Live blocks: P2 3/3, P3 1/1, P4 5/5, P5 1/1, **P6b 2/2**. Brightness 256, radiosity flag 1, pe 8 ×4.
- **A/B on the boot build** (`dualpass.py off/on` restores the stock bytes and re-applies the JSON bytes; heat-haze ramp 0; `timescale 0`):

| Scene | dual vs stock (px > 8) | dual vs dual | what changes |
|---|---|---|---|
| Glen Park 09:38 | 1.67 % | 0.21 % | tree canopies, bushes, CJ idle outline |
| Grove St 12:00 | 3.87 % | 0.23 % | palms/trees, power lines (thin alpha textures now continuous), CJ outline |
| Grove St 00:00 | 2.04 % | 1.39 % | same, weaker |

- Opaque geometry (road, house walls, the overpass, the P4-lit facades) is unchanged, and the HUD is intact. Files: `captures/p6b_boot_{glen,grove}/`.
- Not done yet: the pause-menu check.
- **Pause-menu check [C]** (Map tab): breakpoints at the P6b cave 0x24F00C and the site 0x16AFA3 never hit within 3 s each. The menu captured with dual pass on vs off: **0 pixels differ**; on vs on: 589 px, the blinking player marker. `captures/pause_menu_p6b/`.
- **Phase 6 closed (2026-09-25).** v0.5 candidate = `work/xbox/gtasa_p2p3p4p5p6b.xiso` (P2 + P3 + P4 v2 + P5 + P6b; XBE sha1 2d1829b5…; stock `plants.dat`; `stream.ini` pe 8 + `pe_bRadiosity 1`).

## 2026-09-25 — Harness: live code swaps only at a safe point

- **Incident:** a live `modswap.py stock` (stock bytes over all 12 mod blocks) hung the Xbox. EIP stayed at kernel 0x800151EF with a fixed ESP, and the frame no longer changed.
- **Cause:** the guest had been stopped at an arbitrary point, here inside the P6b cave's draw call. When that call returned, it ran into the restored stock ColourFilter bytes. The earlier Grove St swaps were lucky.
- **Rule:** write patch bytes only with the main thread stopped at the PostFX Render entry **0x24C537**. It runs once per frame after all 3D pipes, and no patched function is on the stack there. Now in `work/session_tools/safepoint.py` (`write_safely`), used by `modswap.py` and `dualpass.py`. Earlier one-block tools (p3live, p4live, grass…) wrote at arbitrary stops too. They worked because their code is rarely on the stack; prefer `write_safely` for any new live poke.

## 2026-09-25 — Showcase grids (for posting)

- Paired captures with the user's framing on both consoles: weather 0, clock frozen, Xbox heat haze 0. The Xbox "original" column is taken live: `modswap.py stock` restores all 12 blocks, the radiosity flag 0 and pe 16, and applies brightness 256 through SetBrightness, giving the stock ramp exponent 0.85. The mod is swapped back afterwards, and every swap is done at the safe point.
- Scenes: Grove St 12:00 / 19:00 / 00:00, and Glen Park 09:38 (palm canopies zoomed).
- Output: `captures/showcase/_tweet_grove_{1200,1900,0000,all}.png`, `_tweet_glen_palms.png` (`work/session_tools/tweetgrid.py`).

## 2026-10-12 — Phase 7: release package v0.5 (xdelta + installer), clean tests

- **Lost ISOs (noted 2026-10-12):** `work/xbox/` held only `gtasa_stock.xiso`. Both the v0.4 and v0.5 ISOs were gone, deleted after 2026-09-25 with no log entry. `dist/default_p2p3p4p5p6b.xbe` (sha1 2d1829b5…) and `work/xbox/stream_pe8_rad.ini` (sha1 dda7e888…) were intact, so the release is built from them.
- **Package:** `dist/SA-PS2Atmosphere-v0.5.zip` holds `README.md`, `apply_patch.py`, `xdvdfs_extract.py` and `default.xbe.xdelta` (1439 B). The xdelta3 3.1.0 encode uses `-9 -S none -A=default.xbe//default.xbe/`. The first encode had lzma secondary compression, which older decoders lack, and named the internal file `default_p2p3p4p5p6b.xbe` in its app header; both were removed. Round-trip decode → sha1 2d1829b5… [C].
- **Installer [C]** (run from the unzipped package, `py -B`):
  - Folder (copies of the extracted Rev 1 `default.xbe` + `stream.ini`): patched to 2d1829b5… / dda7e888…, with `.bak` files equal to stock. A re-run prints `already patched` for both files. Without xdelta3 it exits with the help message.
  - Wrong input (1 byte flipped in `default.xbe`): refused, exit 1. `stream.ini` is untouched and no `.bak` is written, because both files are checked before any write.
  - Image: `work/xbox/gtasa_v05_release.xiso` is a copy of `gtasa_stock.xiso`. Files are located through `xdvdfs_extract.image_files` (default.xbe sector 348678, stream.ini sector 1998977) and patched in place. Full compare against stock: 2436 bytes differ, **0 outside the two files**, and the embedded sha1s are 2d1829b5… / dda7e888…. A re-run prints `already patched`.
- **Boot (xemu, `dvd_path` → `gtasa_v05_release.xiso`) [C]:** `modswap.py state` polled every 15 s shows **12/12 mod blocks** from the first poll. The radiosity flag `0x5F4B1C` goes 0 → **1 at ~135 s**, when the game reads `stream.ini`. pe reads 8 ×4 throughout, but the stock XBE's .data default is already 8 (only the ini's `16` changes it), so pe = 8 is consistent, not proof [S]. In game at CJ's house, 06:00: HUD intact. `captures/release_v05/boot.png`.
- Not done: real hardware (none available here); a GUI xdelta decoder (Delta Patcher / xdelta UI) on the `.xdelta`.
- **Visual sign-off (user, 2026-10-12) ✅** on `gtasa_v05_release.xiso`, in game at Grove St: "all is fine". **Phase 7 closed.**

## 2026-10-12 — Release renamed v1.0; installer backs up images too

- The user named this release **v1.0**. It is the v0.5 build with the same XBE and ini SHA1s. The package is now `dist/SA-PS2Atmosphere-v1.0.zip`, and the v0.5 zip was deleted.
- `apply_patch.py` now saves `<image>.bak` (a full copy) before patching an image in place, as folder mode already did for its files (user request). The copy goes through `.bak.part` and is renamed when complete, so an interrupted copy is never taken for a backup on the next run; an existing `.bak` is never replaced. The backup happens only after both files pass the SHA1 checks and the xdelta decode, and never on an already-patched image. Selftest covers it.
- **Retest from the unzipped v1.0 [C]:** folder mode unchanged (2d1829b5… / dda7e888…, `.bak` = stock). Image: a fresh `gtasa_stock.xiso` copy → `.bak` byte-identical to stock (`cmp`), patched image 2436 bytes differ and 0 outside the two files, and a re-run prints `already patched` without a second copy. Test images deleted afterwards.

## 2026-10-12 — Real hardware: v1.0 on a Cerbios Xbox

- **Setup:** the user's original Xbox with the Cerbios BIOS and the XBMC4Gamers dashboard. The game was copied to the HDD as an extracted folder, `work/hdd/GTA San Andreas/`, made with `xdvdfs_extract.py` from the patched ISO (now `work/xbox/gtasa_v1.0.xiso.xiso`). 368 files; `diff -rq` against the original extracted Rev 1 folder differs only in `default.xbe` (2d1829b5…) and `stream.ini` (dda7e888…).
- **Result (user report) [C]:** boots from XBMC4Gamers, and the first mission was played with no problems. The user's TV photo at Grove St shows the PS2-style orange sunset filter with the HUD intact. So the unsigned patched XBE runs under Cerbios.
- **CCI route, dropped:** Repackinator 2.0.4 (`F:\Tools\Repackinator`) built `.cci` (2.76 GB, no split) + Cerbios attacher `default.xbe` (title ID 0x545400A3, same as the game) + `default.tbn`. The CCI was checked by extracting it again: the patched files were inside. The user preferred the plain folder and the CCI set was deleted, without being tested on the console.

## 2026-10-12 — P7: PS2 stream.ini settings as XBE defaults (v1.1, one-file xdelta)

- **Why:** the user wants the xdelta to be plug and play in any GUI. v1.0 also needed five `stream.ini` lines, so the mod has to live in `default.xbe` alone.
- **RE [C]:** the stream.ini key handlers live in the parser at 0x157EFD:
  - `pe_leftx` 0x15805D, `pe_rightx` 0x15807E, `pe_topy` 0x15809C and `pe_bottomy` 0x1580BA each do `push edi; call atoi; mov [0x3CE808/0C/10/14], eax`. These are the only writers, and the stock .data values are already 8 ×4.
  - `pe_bRadiosity` 0x1580D8 does `atoi; test; setne al; mov [0x5F4B1C], al`. That BSS byte has exactly two references: this writer and the reader `cmp byte [0x5F4B1C], 0; je 0x24CD85` at 0x24CD43, which skips the radiosity call at 0x24CD7D.
- **P7 as built:** `patches/p7_ini_defaults.py` → `.json` (selftest OK), with 6 edits:
  - the four pe stores → NOP ×5;
  - 0x1580E1 `95` → `94` (`sete`);
  - 0x24CD4A `74` → `75` (`jne`).

  The byte now means "radiosity off". With no line or with `pe_bRadiosity 1` (the v1.0 ini) radiosity is on, and `pe_bRadiosity 0` turns it off. `requires` P2 + P3. P2 + P3 + P4 + P5 + P6b + P7 → `dist/default_v1.1.xbe` sha1 **84e14eef…**. The diff against v1.0 is exactly the 22 bytes above.
- **Boot test:** `work/xbox/_p7test.xiso` = `gtasa_stock.xiso` with only the v1.1 XBE written (stock `stream.ini`, sha1 67732726…).
  - The user loaded it in xemu (a session the user started, without the GDB stub) and played in Grove St at 06:00. The warm filter and blur are present (`captures/release_v05/p7_grove.png`).
  - Boot with the untouched ini [C]. pe 8 and radiosity on are [S], from the visual only: that instance had no GDB to read 0x3CE808 / 0x5F4B1C.
- **Harness incident:** the xemu install is shared with the BFBB DELUXE project. `xemu.toml`'s `dvd_path` was switched to the BFBB disc while this test ran, so one GDB attach landed on BFBB, and a software breakpoint at 0x158063 was planted into the wrong game. Rules from now on:
  - never edit `xemu.toml` for tests; launch with `-dvd_path <iso> -s`;
  - check that no other xemu is running;
  - verify the expected code bytes in RAM before any `Z0`.
- **Release v1.1 [C]:** `dist/SA-PS2Atmosphere-v1.1.zip` (xdelta 1475 B, `-S none`, app header `default.xbe`). `apply_patch.py` now patches only `default.xbe` and refuses the v1.0 XBE with a hint. From the unzipped package:
  - `xdelta3 -d` on the original `default.xbe` (what every GUI runs) → 84e14eef…;
  - folder mode: XBE patched, `stream.ini` untouched (67732726…), `.bak` = stock; a re-run prints `already patched`; the v1.0 XBE is refused (exit 1, nothing written);
  - image mode on a fresh `gtasa_stock.xiso` copy: `.bak` == stock, and the patched image is **byte-identical to `_p7test.xiso`**, the ISO played in xemu.

## 2026-10-12 — Real hardware: v1.1

- **Result (user report) [C]:** the v1.1 `default.xbe` (sha1 84e14eef…, P2–P7) runs on the user's original Xbox with Cerbios + XBMC4Gamers. P7's parser and guard edits behave on hardware as in xemu.
- The local `work/hdd/GTA San Andreas/` is still the v1.0 folder (XBE 2d1829b5…, ini dda7e888…). The console copy was patched separately.

## 2026-10-12 — Whole-ISO xdelta patches (XISO + Redump)

- **Why:** the user wants ISO patches, as is usual for xdelta releases. An ISO xdelta only applies to the exact image it was made for, and image layouts differ by tool. Found on this box: a 3.06 GB rebuilt xiso with `default.xbe` at sector 265, sha1 1ceae5be… (not Rev 1, probably Rev 0; not supported). The user chose two targets: the Redump image and our game-partition XISO.
- **Tool:** `tools/iso_xdelta.py` (selftest decodes with the real xdelta3 and rejects a wrong source). It diffs stock vs v1.1 XISO into 51 runs, all inside `default.xbe`, and writes 8 MiB VCDIFF windows. Each window is a same-offset COPY (code table 19, mode 0) plus ADD (1) of the changed bytes, with `VCD_ADLER32`, laid out as xdelta3 writes it (checked on its own output). With `--redump` everything shifts by 0x18300000. The video-partition windows get no checksum: the Redump ISO isn't on this box, and a same-offset copy reproduces whatever is there.
- **Validation [C]** (xdelta3 3.1.0):
  - `xiso.xdelta` (28,595 B) on `gtasa_stock.xiso` gives a byte-identical `gtasa_v1.1.xiso`. On that rebuilt image it fails with "target window checksum mismatch", exit 1.
  - `redump-iso.xdelta` (29,818 B) on a synthetic Redump (random 0x18300000-byte video partition + `gtasa_stock.xiso`, 7,825,162,240 B): the video partition is untouched and the game partition equals `gtasa_v1.1.xiso`. Synthetic files deleted.
  - Not tested: a real Redump Rev 1 dump (none on this box).

## 2026-10-16 — USA Rev 0 port

- **Target [C]:** the Redump image `Grand Theft Auto - San Andreas (USA) (En,Es).iso` (7,825,162,240 B, the same layout as Rev 1: game partition at 0x18300000). Its `default.xbe` sits at partition sector 348552, 4018176 B, sha1 **1ceae5be…**. That is the XBE of the rebuilt xiso noted on 2026-10-12, so that image was Rev 0. Cert title ID 0x54540082 (Rev 1: 0x545400A3). Working copies: `work/xbox_rev0/gtasa_stock.xiso` (ISO[0x18300000:]) and `default.xbe`.
- **Layout [C]:** the same build with small code changes. `.text` is 0x200 B shorter, every later section starts 0x200 lower except `.data` (−0x240, same vsize). Inside `.text` the shift is piecewise: −0x2CF around PostFX (ColourFilter, Radiosity, blur pass, guard), −0xB9 at the stream.ini parser, −0x200 at RW. The building-pipe area 0x166C70–0x16AFA8 is reordered. Rev 1 has a 0x26 B stub at 0x166C4A that Rev 0 lacks, and the shared setup 0x16A1E5 moved to 0x167C14.
- **Method:** `tools/rev0_map.py` disassembles the code sections of both XBEs and aligns them, masking absolute operands, in two passes. Pass 1 builds a data map from paired instructions. Pass 2 repeats with those proven addresses translated rather than masked, which separates functions that differ only in a global, such as the four building pipes with different VS handles. A Rev 1 address is accepted only if:
  - code: its ±256-instruction window matches one Rev 0 candidate clearly best (difflib), or every caller of the function calls one Rev 0 target ("callers"), or it sits inside such a function at an equal offset with all instructions between equal ("function");
  - data: every reference to it pairs with one Rev 0 value ("xref").

  Generators run with `--rev0`. Each address goes through `A()`, which raises if the address is unproven. Proven pairs: `patches/rev0_map.json` (64 entries).
- **[S] exceptions:** `D3D_g_RenderState` ALPHA_TEST/BLEND 0x36E378/0x36E374 (P6b) have no direct reference (indexed). The D3D library section is identical modulo relocations: 1339 differing bytes, 1113 explained as dwords shifted −0x200/−0x228/−0x240, the rest rel32 calls. So they map at −0x200 (0x36E178/0x36E174).
- **Notable proofs [C]:** the DN setups 0x166C70 → 0x166BEC and 0x1675DF → 0x16755C (each Rev 0 copy reads the mapped VS handle and DN balance). The shared setup 0x16A1E5 → 0x167C14: its four Rev 1 callers (pipes with VS 0x5F2934/40/60/84) map to the four Rev 0 calls at the shifts their own VS references give (+0x19C ×3, −0xF0). P4's `stock_ok` / `c23_stock_ok`, P2's call-site check, P5's 0.35 check, P6b's site check and P7's handler bytes all pass on Rev 0.
- **Build:** all Rev 1 JSONs regenerate byte-identical, and Rev 1 v1.1 is still 84e14eef…. Rev 0 P2 + P3 + P4 + P5 + P6b + P7 (`*.rev0.json`, `xbe_sha1` = Rev 0) → `dist/default_rev0_v1.1.xbe` sha1 **6883102c…**, 2434 bytes changed (Rev 1: 2434). `xbe_patch.py` refuses Rev 1 JSONs on Rev 0 and the reverse.
- **Boot test [C]:** `work/xbox_rev0/gtasa_rev0_v1.1.xiso` (XBE at sector 348552) boots in xemu and plays. P2's jmp is live in RAM. Live reads through `xemu_gdb.py --rev0` (data −0x240): clock, position, idle cam 90000, pe offsets 8 with the stock `stream.ini` (P7), radiosity flag 0. Grove St 12:00, weather 0: Rev 0 mod ground/sky medians (156,100,52)/(121,204,200) vs Rev 1 mod (153,98,51)/(116,204,198); Rev 1 stock ground (133,114,96). The camera angles differ, so these are regional medians, not a per-pixel diff. **User visual sign-off ✅** ("the mod is identical and working").
- **Release:** `default_rev0.xbe.xdelta` (1472 B), `rev0-xiso.xdelta` (28,587 B) and `rev0-redump-iso.xdelta` (29,810 B, 51 runs). Decoded with xdelta3 3.1.0 [C]:
  - the XBE patch gives 6883102c…;
  - the XISO patch gives a byte-identical `gtasa_rev0_v1.1.xiso`;
  - the Redump patch, applied to the **real** Rev 0 Redump ISO, leaves the video partition untouched and makes the game partition equal to the boot-tested XISO;
  - each patch fails with "target window checksum mismatch" on the Rev 1 source.

  `apply_patch.py` picks the patch by SHA1 (table stock → (mod, xdelta)). On a Rev 0 folder and a Rev 0 XISO copy it gives 6883102c… with a stock `.bak`, and a re-run prints "already patched". A Rev 1 folder still gives 84e14eef….
- **GUI patcher [C]:** xdeltaUI with `default_rev0.xbe.xdelta` on the stock Rev 0 XBE gives 6883102c….
- **Real hardware [C] (user report, 2026-10-16):** that `default.xbe` in an extracted Rev 0 game folder runs fine on the user's Xbox (Cerbios + XBMC4Gamers).
- **Not tested:** a per-pixel A/B with the same save and camera, and the Rev 0 ISO patches in a GUI patcher (they were decoded with xdelta3 only).

## 2026-10-16 — Release v1.2 (Rev 0 support)

- **Package:** `dist/SA-PS2Atmosphere-v1.2.zip` (47 KB):
  - `install_instructions.txt` (quick guide: xdelta GUIs, web, CLI, Python);
  - `README.md`;
  - `GTA SA (USA) Rev 1/` and `GTA SA (USA) Rev 0/`, each with `default.xbe.xdelta`, `iso.xdelta` (full Redump-layout ISO, formerly `redump-iso.xdelta`) and `xiso.xdelta`;
  - `apply_patch.py` (the patch table now points into the two folders) and `xdvdfs_extract.py`.

  The Rev 1 patched bytes are unchanged from v1.1 (84e14eef…); only the ISO patches' internal output names say v1.2. The user-facing docs name the ISO by its game title and say the ISO patches target the Redump dumps.
- **Validation [C]:**
  - every packaged xdelta decodes with xdelta3 3.1.0: XBE patches → 84e14eef… / 6883102c…; XISO patches → byte-identical modded XISOs;
  - `GTA SA (USA) Rev 0/iso.xdelta` on the real Rev 0 Redump ISO changes exactly 2434 bytes, and the embedded XBE is 6883102c…;
  - the packaged `apply_patch.py` patches a Rev 0 and a Rev 1 folder correctly.
- **Editions [C] (2026-10-16):** per xemu-project/xdb `titles/TT/130/info.json`, title ID 54540082 = USA Original (our Rev 0) and 545400A3 = USA Platinum Hits / *The Trilogy* (our Rev 1). Both IDs match the XBE certificates read earlier. The docs keep the Rev 0 / Rev 1 names and add the editions.

## 2026-10-20 — Europe Rev 1 / Rev 0 port (release v1.3)

- **Targets [C]** (Redump images in `Microsoft - Xbox/`, same layout as USA: 7,825,162,240 B, game partition at 0x18300000):

  | Build | `default.xbe` sha1 | Title ID / region / version | XBE partition sector |
  |---|---|---|---|
  | Europe Rev 1 `(Europe) (En,Fr,De,Es,It) (Rev 1)` | f0ed7d69… | 545400A4 / 4 / 1 | 347516 |
  | Europe Rev 0 `(Europe) (En,Fr,De,Es,It)` | 7a424b08… | 54540086 / 4 / 3 | 347390 |

  Both are 4018176 B, the same section list as USA. `.text` vsize: EU1 0x2C9ED4, EU0 0x2C9CD4 (USA Rev 0 0x2C9C74). `.data` VA: EU1 0x392BC0, EU0 0x392980. Work copies: `work/xbox_eu1/`, `work/xbox_eu0/` (`gtasa_stock.xiso` = ISO[0x18300000:], `default.xbe`).
- **Map [C]:** `tools/rev0_map.Map` (unchanged) ports all 64 addresses the generators use from USA Rev 1 to both builds: 58 code, 2 function, 64 xref, 4 near ([S], the two `D3D_g_RenderState` fields, as on Rev 0), with no failures. Shifts: EU1 code −0x183…+0x80, data +0x48/+0x60/+0x70; EU0 code −0x2A9…−0x124 (function −0x1EB4: the building shared setup), data −0x1E0/−0x1C8/−0x1A0. `rev0_map.py` now holds a target table (`--rev0`, `--eu1`, `--eu0`; caches `patches/eu1_map.json`, `eu0_map.json`; output `pN.eu1.json` / `pN.eu0.json` with `xbe_sha1`).
- **Generators [C]:** P1–P7 build for both with all built-in byte checks passing (P2 call site, P4 `stock_ok` / `c23_stock_ok`, P5 0.35, P6b site, P7 handler bytes). The USA Rev 1 and Rev 0 JSONs regenerate byte-identical.
- **Build [C]:** P2–P7 → `dist/default_eu1_v1.1.xbe` sha1 **fc50bdfd…** and `dist/default_eu0_v1.1.xbe` sha1 **f6f9e051…**, each 2434 bytes changed in the same 23 runs (lengths and order) as USA Rev 1 and Rev 0. `xbe_patch.py` refuses EU JSONs on USA XBEs, the reverse, and EU1/EU0 mixed. Boot candidates: `work/xbox_eu1/gtasa_eu1_v1.1.xiso`, `work/xbox_eu0/gtasa_eu0_v1.1.xiso`.
- **xemu_gdb [C]:** `--eu1` (data +0x60) and `--eu0` (data −0x1E0) live addresses, each proven by xref (idle cam via its base 0x6C5248). The same method reproduces the hand-written `--rev0` block exactly. Not used live yet.
- **Release v1.3:** `GTA SA (Europe) Rev 1/` and `GTA SA (Europe) Rev 0/` with `default.xbe.xdelta` (1473 / 1472 B), `xiso.xdelta` (28,555 / 28,562 B), `iso.xdelta` (29,831 / 29,823 B, 51 runs); the USA folders are copied from v1.2 unchanged. Decoded with xdelta3 3.1.0 [C]: XBE patches → fc50bdfd… / f6f9e051…; XISO patches → byte-identical patched XISOs; `iso.xdelta` on each **real** Europe Redump ISO leaves the video partition untouched and gives a game partition equal to the patched XISO. `apply_patch.py` on folders of all four versions gives the patched SHA1 with a stock `.bak`, and a re-run prints "already patched".
- **Boot in xemu with the NA EEPROM [C] (2026-10-20):** every Europe image, **stock included**, returns to the dashboard ("Please insert an Xbox disc...", title FFFF0002) before the first frame; USA v1.1 boots in the same setup. Not the patch, not the BIOS (BIOS images are region-neutral). Traced with hardware breakpoints:
  - `HalReturnToFirmware(2)` is reached from the CRT exit after the game's `main` (EU0 0x27391c) **returns**;
  - `main` passes init events 0x18 / 0x15 and the camera, then `call 0x27859b; cmp eax, 4; jne exit` (EU0 0x273B14, EU1 0x273D0A). 0x27859b is `XGetGameRegion` (`XQueryValue(0x104 = XC_FACTORY_GAME_REGION)`), so the game itself requires the **EEPROM** game region = 4 (Europe) and quits silently otherwise. USA builds do the same with `cmp eax, esi` (= 1), at Rev 1 0x273CCF and Rev 0 0x273ADC;
  - forcing the XBE certificate region to 7 changes nothing (that check passes; this one doesn't read the certificate).
- **Test-only builds** (not shipped): `work/xbox_eu{0,1}/_test_noregion_{stock,v1.1}.xiso` NOP the `jne` (6 bytes at call + 8). EU0 stock and v1.1 reach the Rockstar logo and intro credits in xemu with the NA EEPROM. For a real check: a Europe-region EEPROM (PAL console, or an EEPROM copy set to Europe), or these test builds in xemu.
- **User sign-off ✅ (2026-10-20):** the user booted both `_test_noregion_v1.1.xiso` builds (EU Rev 0 and Rev 1) in xemu and played: "funcionou sem problemas". The test images were then deleted (the shipped builds keep the region check; they differ from the tested ones only by those 6 bytes).
- **Real hardware ✅ (2026-10-20, user report):** both test XBEs (`dist/_test_noregion_eu{0,1}_v1.1.xbe`) in extracted game folders on the user's NTSC Xbox (Cerbios + XBMC4Gamers): "testei as duas no meu console, funcionou". The user chose to ship the Europe patch region-free.
- **P8 [C]:** `patches/p8_eu_regionfree.py` (`--eu1` / `--eu0` only; refuses USA). The sites come through `A()`: Rev 1 call 0x273CCF → EU1 0x273D0A / EU0 0x273B14, and XGetGameRegion 0x27872D → 0x278791 / 0x27859B (both "code"). It asserts `call XGetGameRegion; 83 F8 04; 0F 85` and that the callee is `XQueryValue(0x104)`, then NOPs the 6-byte `jne` (EU1 0x273D12, EU0 0x273B1C). P2–P8 → `dist/default_eu1_v1.3.xbe` sha1 **d4b4a593…** and `dist/default_eu0_v1.3.xbe` sha1 **acd8ea4a…**, byte-identical to the hardware-tested XBEs. The v1.1-only EU builds (fc50bdfd… / f6f9e051…) are superseded and not shipped.
- **Release v1.3, final:** the Europe xdeltas were rebuilt from the P2–P8 XBEs (`xiso.xdelta` 28,569 / 28,576 B, `iso.xdelta` 29,846 / 29,838 B, 52 runs; `work/xbox_eu{1,0}/gtasa_eu{1,0}_v1.3.xiso`). The installer table maps Europe to the new SHA1s. `apply_patch.py` on folders of all four versions gives 84e14eef… / 6883102c… / d4b4a593… / acd8ea4a… with a stock `.bak`.
- **Not tested:** a live RAM read on EU, and a non-HDTV (composite) TV on EU.

## 2026-12-07 — Xbox 360 XeFu compatibility fix (Issue #1, Ryder cutscene crash)

- **Environment [C]:** Xenia Edge `20261207.1` + XeFu 1 (`xefu.xex`, selected automatically by `xbox.xex` for GTA SA USA Rev 1 `545400A3`), Vulkan 1× native, `memexport_enable = true`, `readback_resolve = true`, `occlusion_query = "strict"`, `log_safepoint_pc = true`. Isolated vanilla (`10efb868…`) vs Atmosphere v1.3 (`84e14eef…`) with 367 identical assets and native USA Rev 1 save `1  Big Smoke` (`187DF016FEA2\GTA_SA.xsv`, right before the Ryder mission).
- **Repro [C]:**
  - **Vanilla** (`vanilla_xefu_20261207_224325.log`): enters Ryder's `R` marker, loads `ANIM\CUTS.IMG` and `AUDIO\STREAMS\CUTSCENE` (frame 3244), plays the cutscene cleanly through frame 3536+.
  - **Atmosphere v1.3** (`atmosphere_xefu_20261207_224723.log`): on the very first frame after loading `ANIM\CUTS.IMG` (frame 1666), XeFu raises:
    ```text
    *** Fatal System Error: 0x0000001e
                           (0xC0000005,0x00299EB0,0x00000000,0x3F8000A0)
    ```
    `0x00299EB0` is `RwFrameGetLTM(RwFrame *frame)`: `mov esi, [esp+8]; mov eax, [esi+0xa0]`. Faulting read address `0x3F8000A0` means `esi = 0x3F800000` (IEEE-754 `1.0f`) — an `RwFrame*` arrived corrupted with `1.0f`.
- **Bisection [C]:**
  1. `p2_filterblur + p3_radiosity + p5_display_gamma + p7_ini_defaults` (without `p4` and `p6b`, sha1 `1eaee61f…`): Ryder cutscene plays start to finish with no crash. Clears P2, P3, P5, P7.
  2. `p4_building_ambient` alone (sha1 `a42accbf…`, `atmosphere_xefu_20261207_225837.log`): reproduces the exact crash `(0xC0000005, 0x00299EB0, 0x00000000, 0x3F8000A0)` at frame 991.
  3. `p4_building_ambient` without hunk 2 `0x16A30A` (sha1 `b35d42b4…`, `atmosphere_xefu_20261207_230346.log`): still reproduces the exact crash `(0xC0000005, 0x00299EB0, 0x00000000, 0x3F8000A0)` at frame 979.
- **Root cause [S] / Fix [C]:**
  - Scan of the stock `.text` section (`0x11000..0x2DA000`) confirms **0 occurrences** of packed SSE (`movups`, `shufps`, `minps`, `mulps`, `unpcklps`, `addps`, `subps`, `maxps`) `[C]`, whereas `xmm2` is used 112 times in `0x166000..0x170000` and overwritten immediately after the P4 blocks by `0x139436` (`0x13943A: movss xmm2, [eax+4]`) `[C]` (refuting live-register clobber in game code).
  - The rewrite changed three variables together — packed SSE → pure scalar SSE (`movss`, `comiss`, `mulss`, `subss`, `movaps`), removing `xmm2` usage, and replacing `0xCC` (`int3`) padding with `0x90` (NOP) — which eliminated the Ryder cutscene crash `[C]`. Packed SSE translation in XeFu is the leading hypothesis `[S]`, not isolated individually by ablation `[H]`.
  - Scalar constants `(N, G, KA)` (12 B) live at the tail of block 0 (`0x166DDB`); a 34 B scalar `c23` helper lives at the tail of block 1 (`0x167734`). `p4_building_ambient.py --selftest` enforces an instruction whitelist, zero `xmm2` references, and preservation of live registers (`eax`, `ebx`, `esi`, `edi`, `ebp`, `xmm4–xmm7`) across all blocks and the helper.
- **Validation [C]:**
  - Scalar P4 alone (`bisect_P4_scalar.xbe`, sha1 `5f6657ce…`, `atmosphere_xefu_20261207_230752.log`): Ryder cutscene passes with zero fatal errors.
  - Full Atmosphere v1.3 (`p2 + p3 + p4_scalar + p5 + p6b + p7`, sha1 `07f2131b…`, `atmosphere_xefu_20261207_231225.log`, `C23_HELPER` at `0x167733`): Ryder cutscene and mission gameplay pass with zero fatal errors and normal Atmosphere visuals (user-verified on Xenia Edge `20261207.1` + XeFu 1; not yet tested on physical Xbox 360 hardware).
  - Regenerated `patches/p4_building_ambient.json` (USA Rev 1, `C23_HELPER` at `0x167734`, sha1 `0cfda131…`); `p4_building_ambient.py --selftest` passes and `tools/xbe_patch.py` applies P2–P7 cleanly (sha1 `8581a9d0…`, 2437 bytes changed).
  - **4-mission Xenia Edge validation (2026-12-08) [C]:** `default.xbe` `8581a9d0…` tested by user on Xenia Edge `20261207.1` + XeFu 1 in a single continuous session through frame 13691 (`atmosphere_xefu_20261208_231725.log`, 0 crashes / 0 `0xC0000005` / 0 post-boot errors):
    - Slot 1 (`187DF016FEA2` → **Ryder**, intro inside Ryder's house): load `f:1363–1364`, cutscene `f:1838–1839` — OK.
    - Slot 2 (`2A0000000002` → **Cleaning the Hood**): load `f:2630–2631`, cutscene `f:3424–3425` — OK.
    - Slot 3 (`3A0000000003` → **Catalyst**, intro inside Ryder's house): load `f:10713–10714`, cutscene `f:11224–11225` — OK.
    - Slot 4 (`4A0000000004` → **Robbing Uncle Sam**): load `f:12156–12157`, cutscene `f:12592–12593` — OK.
  - **Multi-revision propagation (2026-12-08) [C]:** extracted stock `default.xbe` read-only from `E:\BACKUPS\GTASA_XBOX.zip` into `work/xbox_{rev0,eu1,eu0}/default.xbe` (all stock SHA-1s matched). `p4_building_ambient.py --selftest` and JSON generation pass for all 4 targets; `tools/xbe_patch.py` builds cleanly and rejects cross-revision JSONs:
    - USA Rev 1 (P2–P7): `p4_building_ambient.json` (`0cfda131…`) → XBE `8581a9d0…` (2437 B changed).
    - USA Rev 0 (P2–P7): `p4_building_ambient.rev0.json` (`b9e320f4…`) → XBE `8212c07e…` (2437 B changed).
    - Europe Rev 1 (P2–P8): `p4_building_ambient.eu1.json` (`258f3514…`) → XBE `68631bc4…` (2443 B changed).
    - Europe Rev 0 (P2–P8): `p4_building_ambient.eu0.json` (`be7cad25…`) → XBE `97d85922…` (2443 B changed).
  - **4-mission xbased validation (2026-12-08) [C]:** `default.xbe` `8581a9d0…` (USA Rev 1, P2–P7) tested by user on **xbased v1.3.1** (Vulkan HLE, original Xbox emulator, no mods/cheats enabled, 4 saves re-signed with xbased's zero title key `0x00*16`). All 4 missions (**Ryder**, **Cleaning the Hood**, **Catalyst**, **Robbing Uncle Sam**) load and play their cutscenes cleanly (`work/xbased/xbased.log`, 197,250 B, 0 crashes / clean exit).
  - **4-mission physical Xbox 360 validation (2026-12-09) [C]:** `default.xbe` `8581a9d0…` (USA Rev 1, P2–P7) uploaded to user's RGH Xbox 360 (`/Hdd1/xbox_classic/GTA San Andreas/`, DashLaunch 3.21 offline without Proto, hacked XeFu 1 compatibility pack) with the 4 official-key saves in `/Hdd1/Compatibility/Xbox1/UDATA/545400a3/`. User verified all 4 missions (**Ryder**, **Cleaning the Hood**, **Catalyst**, **Robbing Uncle Sam**) pass cleanly on physical Xbox 360 hardware (Issue #1 resolved). User also noted not observing the Issue #2 symptom on screen during this session.
  - **Release v1.4 package (2026-12-08) [C]:** `dist/SA-PS2Atmosphere-v1.4.zip` (86,702 B) built with all 4 versions (`default.xbe.xdelta`, `xiso.xdelta`, `iso.xdelta`), updated `release/apply_patch.py`, `release/README.md`, `release/install_instructions.txt`, and `README.md`. All 4 `default.xbe.xdelta` decoded with xdelta3 3.1.0 to exact v1.4 SHA-1s; `rev0`/`eu1`/`eu0` `xiso.xdelta` and `iso.xdelta` window Adler-32 checksums verified bit-for-bit against the real Redump ISOs in `E:\BACKUPS\GTASA_XBOX.zip`; `apply_patch.py` validated from unzipped package (folder mode, `.bak`, re-run `already patched`, rejection of v1.3 XBEs and corrupted input).
- **Pending:** commit, tag, and publish v1.4 when authorized by the user.

## 2026-12-11 — Issue #2, right and bottom edge pixels

**[C] USA Rev 1, xemu 0.8.138.** Reproduced the [reported seam](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/2) on v1.4 and the local C hybrid build. The earlier P2 fidelity mask excluded the last two rows and columns. Rechecking the archived `captures/showcase/grove_1200` pair gave right/bottom jumps of 4.61/8.94 for stock and 18.55/19.28 for the mod. The vehicle A/C images are scaled xbased captures with borders, so use native xemu frames for the one-pixel comparison.

**Reproduction.** Use the same save, exit CJ's house, disable the idle camera, freeze weather 0 at 12:00, teleport to (2488.2, −1665.5, 13.3), heading 1.4309, let the camera settle and set timescale 0. Capture a 640×480 client without cropping. Measure mean absolute RGB differences (0–255) between columns 639 and 638 over rows 30–469, and rows 479 and 478 over columns 10–629. Independent boots vary slightly in framing. The adjacent interior columns and rows provide a control.

| Cold boot | Right | Bottom | Nearby interior, right / bottom |
|---|---:|---:|---:|
| Stock | 11.39 | 2.06 | 9.28 / 2.24 |
| v1.4 (A, `8581a9d0…`) | 29.32 | 30.98 | 5.89 / 2.60 |
| Dev C (`39ab27de…`) | 34.64 | 31.17 | 5.55 / 2.59 |
| v1.4 + P2b (`82c2efce…`) | 4.09 | 1.98 | 6.92 / 2.54 |
| Dev C + P2b (`2ca27c82…`) | 5.46 | 1.92 | 7.47 / 2.56 |

**[C] Isolation.** With the same frozen dev scene, disabling radiosity (P7 off flag = 1) gave 34.62/31.03. Horizontal blur alone gave 34.86/3.25 and vertical alone 9.55/31.19. P2's LINEAR pass at +0.5 texel samples column 640 and row 480, including the corner. The copy at `0x24BB7B` writes only 640×480 into a 1024×512 raster. Texture clamping at the outer boundary cannot protect the interior rectangle. The draws can therefore read stale texels without accessing memory outside the allocation.

**[C] Reversible experiment.** Leave all four pe values at 8 and extend both destination and source UV endpoints on the copy quad at `0x5C72A8`. The screen source already uses CLAMP. Adding only one column took 34.64/31.00 to 6.71/31.02. Adding the row too gave 6.71/2.24. Reverting gave 26.56/22.22 with a *lighter* seam. The upper-right HUD sample (x 500–633, y 30–159) was identical before and after extension. The patched dev boot also passed inside CJ's house (3.83/7.86 → 0.38/0.75), with radiosity off and after clock jumps between midnight, noon and sunset. Local frames, metrics and magnified views are under `work/issue2/` (ignored).

**Optional P2b.** Include `p2b_copy_border[.<tag>].json` alongside the matching P2 in the normal patch set. Omit it and rebuild from stock to recover the previous hash. The 5-byte call replaces the height conversion at `0x24BA4B` in the copy-quad initializer. A 31-byte helper at `0x24F114` in the unused P2 tail beyond P6b replays the conversion and adds 1.0 to both dimensions only on the unscaled branch (`[0x5ED060] == 0x11`). Live readback showed 641×481 with UV maxima 641.5/481.5, the same 640×480 display and unchanged P2 sampling. No render-state changes.

**[C] Port checks.** `tools/rev0_map.py` proved the site and helper at copy entry − 0x130 and ColourFilter end − 31 on each port. Site/helper pairs are `0x24B77C/0x24EE45` (rev0), `0x24B968/0x24F031` (eu1), `0x24B7A2/0x24EE6B` (eu0). P2b selftests and application with the full regional patch sets passed on all four stock inputs. Each output changed 35 bytes versus v1.4 at unchanged size. Omitting P2b reproduced all four v1.4 files byte for byte.

**[S] Hardware.** The same sampling error likely explains the original Xbox report. Still open are original hardware in 480i/480p and both aspect settings, runtime tests outside USA Rev 1, XeFu and any scaled path. The scaled branch retains stock geometry. No release change.

## 2026-12-11 — Issue #3, SpeedFX washes out the Xbox colour filter

**[C] Controlled reproduction.** The report is for Europe Rev 1. Runtime comparison here used USA Rev 0 v1.4 in xemu and SLUS-20946 v1.03 (CRC 399A49CA) in PCSX2, 640×480 captures. At Grove Street (2488.2, −1665.5, 13.3), weather 0, idle camera disabled, set the clock, let the scene settle and set time scale to 0. Camera mode 3 in both SpeedFX routines. CJ stayed on foot. Framing, pedestrians and HUD differ, so compare changes within each platform.

**[C] Trigger, emulator RAM only.** Xbox addresses below use the USA Rev 1 reference. On foot the camera clears the per-frame gate. Temporarily redirect the check at 0x24CB6D from 0x3CE7C1 to the preceding enabled gate 0x3CE7C0. Toggle the existing force-max byte 0x5F4B17 (tested Rev 0 values 0x24C89E, 0x3CE581 → 0x3CE580, 0x5F48D7). On PS2 change the load at 0x515618 from gp−0x2BA0 to gp−0x2BA4 and toggle gp+0x1650 (0x66C740). Restore both flags and instructions afterwards. Both paths feed the normal SpeedFX renderer (Xbox 0x24E90C, PS2 0x519150). The tables at 0x3CE860 and 0x6275F0 match byte for byte. For the sweep, feed the seven bands starting at 0.60, 0.70, 0.80, 0.90, 0.93, 0.96 and 1.00 via the forced input, leaving the tables intact. These controls are test instrumentation only.

**[C] Measurement.** Off → maximum → off → maximum → off, one second between states. Saturation is 100 × (max − min) / max of mean RGB on pavement [385,575) × [290,440). Values below are mean on minus mean off, in percentage points, rounded to one decimal. Exclude emulator overlays and HUD. Require repeat spread below 2 points, a gap to the PS2 change below 3 points and a fall of at least 10% in mean absolute horizontal luma step (equal RGB weights) over [150,490) × [135,235) to reject a disabled blur. These are scene-specific diagnostics.

| Hour | Xbox v1.4 | PS2 | Xbox with experimental refresh |
|---|---:|---:|---:|
| 06 | −14.2 | +0.6 | +0.2 |
| 12 | −17.2 | +0.3 | 0.0 |
| 19 | −18.0 | +0.4 | 0.0 |
| 20 | −27.4 | +0.4 | 0.0 |

**[C] Intervention.** SpeedFX samples the earlier framebuffer copy (0x5F4B28 at 0x24EBE8) after ColourFilter. In the active branch only, after saving RenderWare states, redirect the setup call at 0x24E9A0 to a 10-byte helper at 0x24F10A in P2's unused ColourFilter tail between P6b and P2b. Call 0x24BB7B to refresh the copy, then tail-jump to the original 0x24C268 setup. The stock restore and speed curve remain intact. At 20:00 the seven-band sweep gave 80.22 → 52.77 → 80.21 on v1.4, 83.05 → 83.43 → 83.05 on PS2 and 80.21 → 80.24 → 80.22 with the refresh. The reduction in edge contrast remains measurable. This isolates stale pre-filter sampling as the cause in the tested path.

**[C] Optional P2c.** Include `p2c_speedfx[.<tag>].json` alongside the matching P2. Omit P2c and rebuild from stock to revert. The mapper proved site/helper pairs 0x24E6D1/0x24EE3B (rev0), 0x24E8BD/0x24F027 (eu1), 0x24E6F7/0x24EE61 (eu0). P2c selftests and in-memory application alongside P2b passed for all four targets at unchanged size. Local captures, interactive comparison and scripts are under ignored work/issue3/. No installer or release changes.

**[C] Combined boot.** USA Rev 0 with P2b, experimental P2c and hybrid C (P9) booted in xemu. Readback confirmed all three changes. At 20:00 saturation was 80.22 / 80.25 / 80.22 / 80.25 / 80.22. Horizontal edge contrast fell from 4.08 to 2.53. Run `py work/issue3/regression.py` on the retained frames. The temporary emulator environments are not needed for this check.

**[S] Remaining checks.** Confirm PAL runtime, normal driving and braking with different cameras, other framebuffer consumers, scaled output, XeFu and the frame cost of one more copy during active SpeedFX on original hardware. Absolute blur and brightness parity remain unproven.

## 2026-12-12 — Issue #3, SpeedFX helper placement on XeFu 1

**[S] Hardware lead.** The maintainer reported a high-speed freeze on Xbox 360 USA Rev 1 with P9 hybrid C, P2b and the first P2c (`8487a540…`). The same drive and mission tests passed on that console with P2c omitted (`2ca27c82…`). The original Xbox USA Rev 0 report covers the earlier helper only. The physical trigger level and exception are unknown. The stationary light band also seen with the stock XBE is a separate observation.

**[C] Reproduction.** USA Rev 1, Xenia Edge 20261207.1, `GAME:\xefu.xex`, Vulkan 1× on RTX 3060. Each boot used a private desktop, storage copy and log. P9 C and P2b stayed fixed. From the Big Smoke save at 20:00, the lab controller used the Grove Street setup above. On foot it toggled 0x5F4B17, changed the gate at 0x24CB6D and supplied the float at 0x24CB41. The 0x3CE860 table and renderer were intact. With time running, the control passed three idle → 0.60 → idle cycles. The old helper stalled on the first 0.60 in two independent boots. Game time and controller polls stopped at 535111 ms / 360 and 535245 ms / 376. Captures repeated at 0 FPS. The last logged frames were 878 and 897.

**[C] Vehicle confirmation.** With both gates and the speed source left stock, a Hotring Racer accelerated by virtual trigger stopped progressing at 0.601113 in camera mode 3. The counter at the 0x24CC60 call recorded entry 250 with only 249 completions at 0x24CC66. The timer stayed at 563061 ms, poll 793, log frame 1312. All three failures showed the main thread at watchdog safepoint 0xB9FFBFDC, followed by a dump on thread F800000C with PC 0x82062D50, LR 0x82062D4C, write to 0x0000000100000050. This later fault does not identify the initiating instruction or establish a GPU hang.

**[C] Isolation and local change.** Skipping COPY at the old address while keeping the redirect and setup still failed (frame 889). CALL/CALL/RET at 0x24F109 also failed (945). A longer sequence at 0x24F105 worked twice. Moving just the original 10-byte CALL COPY / JMP SETUP helper five bytes earlier also worked. The latter is the candidate. The site at 0x24E9A0 still runs after SAVE. The new entry starts on an unused six-byte indirect state call. The old entry landed on its last byte. P6b ends at 0x24F0E8 exclusive, the helper occupies [0x24F105, 0x24F10F) and P2b starts at 0x24F114. Capstone checks the entry, COPY register saves and restores, and both branch targets. No new register use or padding.

**[S] Interpretation.** Placement alone changed the outcome with the same call sequence and visual work. The extra framebuffer copy was unnecessary for the stall. **[H]** XeFu translation of this particular layout may be involved. There is no evidence for a general alignment rule or a recurrence of the P4 exception.

**[C] Visual regression.** Three independent sweeps with the same candidate base passed the minimum cycles, seven bands, a hold of at least five game seconds at maximum and a stepped return to idle. In the counted boot the renderer saw all seven requested floats, with 60 calls over 5106 ms at maximum and 224/224 completed by the end. Scaled client captures were cropped to the viewport and sampled at 640×480 for the existing regions. The off/max/off/max/off change was −27.748 pp without P2c, +0.032 to +0.035 pp with the candidate and +0.369 pp on the archived PS2 reference. The largest band difference from the PS2 change was 0.351 pp. Contrast fell at all seven levels and by 34.99–35.09% at maximum. Idle saturation returned within 0.001 pp. Clock, health and radar regions stayed within one mean absolute channel unit. The money display varied. Scaled edge samples cannot certify the native last row and column.

**[C] Four-target builds.** `rev0_map.Map.port` confirmed the new addresses. P2c selftests and `xbe_patch.py` passed with and without P2b, including P8 for Europe. Each output is 4,018,176 bytes. Rebuilding without both optional patches reproduced the four v1.4 hashes. P9 is excluded from this table.

| Target | Site / helper | v1.4 + P2c SHA-1 | v1.4 + P2b + P2c SHA-1 |
|---|---|---|---|
| USA Rev 1 | 0x24E9A0 / 0x24F105 | `6ae76e804d098afdb20de7890712b9fd19caaed0` | `3f6704b17a779c8fb7a273cf8f8a1b0e21579e49` |
| USA Rev 0 | 0x24E6D1 / 0x24EE36 | `7cf7f0fee54b90c140ee766a3e1e2d8a3d66be64` | `6d8ecc00651f76cf4f412b2fa5b2b63e9c6a866c` |
| Europe Rev 1 | 0x24E8BD / 0x24F022 | `e7de168096d4d120b4dc7e47493f29fd11ce541b` | `162afe54d8f068ccf82f19496689f4c09ef85de6` |
| Europe Rev 0 | 0x24E6F7 / 0x24EE5C | `414824a295bd7371e7c06183443b4cfa73a286ce` | `ae59ccf57063d52931206713bf4d2613856ce921` |

**[C] Separate experimental builds.** Adding P9 hybrid C to the last column gave `734ea5e4ef3edc2c2385f3c0fb419faa3b813a95` for USA Rev 1 and `ada446d1126b051f64d65874047987faaac2bf8a` for USA Rev 0. USA Rev 1 matched the successful placement-only trial byte for byte and differed from the control by 14 bytes. All input and counter instrumentation is confined to the ignored lab under `work/speedfx_xefu/`. Run `py -B regression.py` there to recheck the new captures and traces, and `py -B matrix.py` for the local builds.

**[C] Natural activation and braking.** On the same USA Rev 1 setup, the Hotring Racer (502) completed two acceleration and braking cycles with the original speed source and gates. The control (`basecar`) peaked at 0.8023 and 0.8003. The candidate (`newcar4`) peaked at 0.8080 and 0.8117, returning to zero with cumulative entry/completion counts of 500/500 and 773/773. BACK was sampled between runs. Framing changed, but the camera mode stayed at 3 in all 72 driving samples. Two earlier attempts started off the intended line. One ended with CJ's death and the other missed the second threshold. Both kept polling. The lab now lets the car settle and places it back on the line before accelerating, with no repositioning between runs.

**[C] Mission openings.** Separate candidate boots loaded slots 1–4 with the controller probe. Both `ANIM\CUTS.IMG` and `AUDIO\STREAMS\CUTSCENE` opened successfully. The images advanced in each case.

| Slot and mission | Run | First log frame for both assets | Controller polls |
|---|---|---:|---:|
| 1 · Ryder | `ryder2` | 916 | 496 → 792 |
| 2 · Cleaning the Hood | `sweet4` | 1072 | 556 → 770 |
| 3 · Catalyst | `catalyst` | 1208 | 707 → 1001 |
| 4 · Robbing Uncle Sam | `sam` | 1481 | 991 → 1287 |

**[C] Clean boot and scope.** The uninstrumented USA Rev 1 experimental build (`734ea5e4…`, verified at launch) advanced through the logos and opening credits to the title screen with the Start prompt. The clean boot covered startup only. Driving and mission openings used instrumented copies. Run `py -B field.py` in the lab to recheck the saved evidence. Physical retests on both consoles, PAL execution, other camera modes and the hardware cost of the extra copy remain open. No release change.

### 2026-12-12 — Physical retests of the relocated P2c helper

**[C] Installation and maintainer feedback.** Both consoles ran the experimental P9 hybrid C + P2b + relocated P2c combination. FTP readback matched each local build byte for byte. The gameplay observations below come from the maintainer.

| Console | Installed SHA-1 | Result |
|---|---|---|
| Xbox 360 RGH, USA Rev 1 | `734ea5e4ef3edc2c2385f3c0fb419faa3b813a95` | The high-speed freeze did not recur. The maintainer confirmed that saturation held and blur remained active. |
| Original Xbox, USA Rev 0 | `ada446d1126b051f64d65874047987faaac2bf8a` | The maintainer reported no problems with the updated build. |

Both physical retests are complete. PAL coverage remains limited to build and static checks. The tests did not measure the cost of the extra copy or identify the internal cause of the XeFu freeze.

## v1.5 hybrid vehicle reflections

2026-12-12. **[C] P9, variant C.** The Xbox camera still drives the first environment map. The alternative prototype used a world-space transform. We chose the camera-relative version after comparing the Stretch and Romero in xbased against PCSX2. The [release comparison](media/vehicle_reflections.png) uses the stock USA Rev 1 XBE, the PS2 reference and the complete USA Rev 1 release build. Both cars are on Grove Street at noon in weather 0. The crops show the full effect of the mod. The earlier A/C comparison used v1.4 as the baseline to isolate P9.

**[C] Implementation, USA Rev 1 VAs.** The specular hook at `0x169059` uses the material's specular coefficient and the light multiplier. It scales by `0.75 / (0.7 * 0.5)` and caps the result at 1. The texture factor at `0x1691B8` uses `min(255, trunc(1.5 * shininess * lightmult))`. The second map reuses the additive setup of the first. Its former block at `[0x169432, 0x1695BD)` holds the redirect, constants and two helpers. The diffuse multiplier on veh3/4/5 changes from 0.5 to 1.0 by selecting `c[32].y` at `0x3CA8AC`, `0x3CAB14` and `0x3CAD8C`. The shader instruction count stays the same.

**[C] Port checks.** The mapped material global at `0x3CA35C` anchors the shader addresses. Each 80-byte sequence around a swizzle must match the Rev 1 reference exactly once in the target. Capstone checks the stock blocks and decodes the new instructions separately from the constants. On Europe Rev 1 the handle address `0x5F29CC` contains a byte equal to `0xCC` in its operand. There is no INT3 instruction. Padding uses NOPs.

All four builds include P2, P2b, P2c, P3, P4, P5, P6b, P7 and P9. Europe also includes P8. Each XBE is 4,018,176 bytes. The US outputs match the physical retest builds above byte for byte.

| Version | v1.5 XBE SHA-1 | Runtime coverage for this version |
|---|---|---|
| USA Rev 1 | `734ea5e4ef3edc2c2385f3c0fb419faa3b813a95` | Xbox 360, XeFu 1 and xbased |
| USA Rev 0 | `ada446d1126b051f64d65874047987faaac2bf8a` | Original Xbox |
| Europe Rev 1 | `05763dbd2e9a03df68b87e76075961f12803f9c8` | Build and static checks only |
| Europe Rev 0 | `713d6523ccd6d94c5c9cf7483f6c134376cfb5ac` | Build and static checks only |

**[C] USA Rev 1 image coverage.** The original XBE was available, but the complete disc image was unavailable. For both layouts, we placed the stock XBE at game sector 348678 in synthetic data. We reconstructed each v1.4 VCDIFF window from its recorded checksum and the stock-to-v1.4 XBE edits and required an exact match with the previous patch. The synthetic bytes outside the executable reproduce the previous target Adler-32 values. We then changed only the XBE to generate the new edits and checksums. xdelta3 decoded both releases for both layouts and the complete outputs matched the expected synthetic images. This checks the transformation against v1.4. It does not verify an original USA Rev 1 disc dump.

**[C] Release v1.5 package.** `dist/SA-PS2Atmosphere-v1.5.zip` (SHA-256 `b3d1eb149c8151a03c38a8b245c2ed1c1a749e5dda6965c59b0373e6520e6c10`) holds 16 files: the 12 `.xdelta` patches across the four version folders plus `README.md`, `install_instructions.txt`, `apply_patch.py`, and `xdvdfs_extract.py`. All 12 deltas passed full `xdelta3 -d` verification (USA Rev 0, Europe Rev 1, and Europe Rev 0 against full disc dumps; USA Rev 1 against the stock XBE and synthetic disc data). From the unzipped archive, `apply_patch.py --selftest` passed and all four editions passed v1.4 refusal, clean install to the expected v1.5 SHA-1, `.bak` preservation, and `already patched` re-run checks.

## 2026-12-15 — P10 shadow opacity (#5, in progress)

**[C]** `MakeGradientRaster` reads the maximum into EAX and the minimum into ECX. P10 changes two consecutive little-endian DWORDs from 64/128 to 128/255. Vehicle shadows follow a separate path and remain unchanged. No assets or timecycle edits are required.

| Revision | Minimum VA | Maximum VA | Integrated XBE SHA-1 (v1.5 + P10) |
|---|---|---|---|
| USA Rev 1 | `0x3D2AB0` | `0x3D2AB4` | `f8d8c638a0875270d05629ea799bfc37b36b4eee` |
| USA Rev 0 | `0x3D2870` | `0x3D2874` | `35ea2776d4aeb9fd6182ad44b97b25c281109201` |
| Europe Rev 1 | `0x3D2B10` | `0x3D2B14` | `76a74b8a8148f1553d4934e590cb8e2ae0bbe06a` |
| Europe Rev 0 | `0x3D28D0` | `0x3D28D4` | `a5e5ce1d886098e450c0ab255286cea060dc3d7c` |

**[C]** All six non-reference addresses resolved through xrefs. Each stock XBE and its rebuilt v1.5 baseline held 64/128. Applying P10 alone to stock or adding it to the full patch set changed only file offsets `0x3C2F50` and `0x3C2F54` within the eight-byte range. The other six bytes and all bytes outside it matched the corresponding baseline.

**[C] USA Rev 1 runtime.** xemu loaded a save with the integrated binary. The gradient held 128/255 indoors and in Grove Street at noon, where CJ cast a visible shadow. Xenia Edge with XeFu 1 ran the same unmodified build through 110 seconds of startup and intro playback. A separate copy instrumented for controller input loaded a save inside CJ's house and retained 128/255 in guest memory. Outdoor appearance was checked in xemu only. The other revisions received static validation only.

## 2026-12-15 — P11 police bribe star (#4, unreleased)

**[C] Scope.** The Xbox star (`bribe.dff`, model 1247) has one material using `bribe16` from `icons9.txd`. Its modulated RGB was 128/128/128. P11 sets it to the PS2 value of 255/255/255 on each atomic assignment. The star and body armour (1242) both use pipeline `0x53F2009E`. The discriminator is the model-info pointer, independent of the pipeline and texture. All assets stay stock.

**[C] Address proof.** `rev0_map.py` aligned the code sites and resolved the data addresses by xrefs. The atomic model vtable at +0x3C points to SetAtomic. EDI holds the model info and ESI holds the incoming atomic stored at [EDI+0x1C]. The slot is the mapped model table base plus 1247 × 4 (`0x137C`). All addresses below are VAs.

| Revision | Vtable | SetAtomic | Model table | Slot 1247 | Hook | Cave | Original callee |
|---|---|---|---|---|---|---|---|
| USA Rev 1 | 0x381230 | 0x9E9BF | 0x52BA48 | 0x52CDC4 | 0x9EA26 | 0x24F0E9 | 0x1688ED |
| USA Rev 0 | 0x381000 | 0x9EA30 | 0x52B808 | 0x52CB84 | 0x9EA97 | 0x24EE1A | 0x168A89 |
| Europe Rev 1 | 0x381210 | 0x9EA40 | 0x52BAA8 | 0x52CE24 | 0x9EAA7 | 0x24F006 | 0x168811 |
| Europe Rev 0 | 0x381060 | 0x9E9B4 | 0x52B868 | 0x52CBE4 | 0x9EA1B | 0x24EE40 | 0x168A1B |

**[C] Hook.** Redirect the five-byte call after `mov ecx, esi`. A mismatch skips all material accesses. On a match, follow atomic +0x18 → geometry +0x20 → first material. A stock RGBA writer independently confirms this path and the colour field at +4. OR with `0x00FFFFFF` sets RGB while retaining the high alpha byte. Both paths tail-jump to the original pipeline check with ECX and the return address intact. Only EAX and arithmetic flags are scratch. The callee overwrites EAX and sets flags before using them. No stack adjustments, SSE, padding or render-state changes.

| Revision | Stock RGBA writer | Colour source | Pipeline offset global | Cave end (P2c, exclusive) |
|---|---|---|---|---|
| USA Rev 1 | 0x2564E8 | 0x5C7658 | 0x3CEBA8 | 0x24F105 |
| USA Rev 0 | 0x256219 | 0x5C7418 | 0x3CE968 | 0x24EE36 |
| Europe Rev 1 | 0x256405 | 0x5C76B8 | 0x3CEC08 | 0x24F022 |
| Europe Rev 0 | 0x256246 | 0x5C7478 | 0x3CE9C8 | 0x24EE5C |

**[C] Integration.** P2 jumps over the old ColourFilter body. P11 uses 28 bytes starting on an indirect call one byte after the end of P6b, up to the first byte of P2c. All four builds rejected P11 without P2. No external rel32 branch or absolute pointer into the cave was found in stock. Capstone verified the stock instructions and the emitted branches and material access. Each rebuilt P10 baseline matched the SHA-1 above. P11 changed only the two specified ranges and kept all four files at 4,018,176 bytes.

| Revision | Bytes differing from P10 | Integrated XBE SHA-1 (v1.5 + P10 + P11) |
|---|---:|---|
| USA Rev 1 | 28 | `e421d5a0a27b89055ed5152bd67f5da4ae2f41f3` |
| USA Rev 0 | 27 | `b3b6ff3a3075b937c83e976e03a11f343d4b4fc7` |
| Europe Rev 1 | 28 | `d6ecf7861b5e683602c0b6a40ada4c2e334ead92` |
| Europe Rev 0 | 28 | `c27e5122ca139a50fd14aca66ddb9a28476edc94` |

**[C] xemu, USA Rev 1.** Separate P10 and P11 boots gave `808080FF` and `FFFFFFFF` for the star, with `969696FF` for body armour on both. After leaving the area, the star's atomic pointer went from `0x1711560` to null. Returning loaded a new atomic at `0x14135B0` with `FFFFFFFF`. At noon near (2296, −1696, 14), the frozen 640×480 view gave mean luma 213.07 in the central 11×11 pixels (x=365–375, y=205–215). Temporarily restoring RGB 128 in RAM gave 104.42, then restoring white gave 213.07 again. An adjacent background sample stayed within 0.06 levels. Luma uses 0.2126 R + 0.7152 G + 0.0722 B on the captured 8-bit channels.

**[C] Alpha probe.** On another stream-in, xemu stopped at the OR (`0x24F0F9`) with `808080FF`. Substituting alpha `0x57` for that instruction produced `FFFFFF57` at `0x24F100`. Restored the original alpha before entering the stock callee. GPRs matched across the OR and tail jump, with `0x9EA2B` still on top of the stack.

**[C] XeFu 1, USA Rev 1.** Xenia Edge booted the same integrated XBE, loaded a save and ran outdoors. Controller input and player positioning used guest RAM. No extra code hooks were installed. At the star, successive gameplay samples showed `bribe16` at `FFFFFFFF` and `gun_armour` at `969696FF` as the game clock advanced. The other three revisions received static and build checks only.

## P10 and P11 development build checks

**[C]** The four development XBEs matched the integrated P10 + P11 hashes above. The [star](media/bribe_star.png) and [shadow](media/character_shadows.png) comparisons show stock Xbox, PS2 and the development build at noon. The Xbox frames came from xemu and the PS2 frames from PCSX2. Camera distance and star rotation vary slightly between shots.

**[C]** All 12 deltas decoded with xdelta3. Each XBE matched the expected build. The full ISO and XISO outputs matched their sources byte for byte outside the XBE. USA Rev 0 and both European revisions used original disc dumps. For USA Rev 1 we used the original XBE at sector 348678 and synthetic data elsewhere, as in v1.5. Both previous disc deltas were reproduced exactly and decoded before testing the new ones. An original USA Rev 1 disc remains unverified.

**[C]** The test archive contained 12 deltas, two guides and two Python files. SHA-256 `c7886eb35570cbd5ad0f792f5b3c3d6433668deeb3ee7fbb9fefcab6c2179148`. The extracted installer passed its self-test and folder tests for all four revisions. It rejected v1.5 and invalid inputs, installed from stock, detected a second run and preserved existing backups.

## 2026-12-16 — P12 vehicle stencil opacity (#5, development)

**[C] Routing, USA Rev 1.** The vehicle path sets DL to 2 at `0x25E7CD`. The allocator writes DL to node +6 at `0x25EBC9`. Both winding draws in `0x25E047` call `0x25E2C0` on the list at `0x5F4BB8`. Stock combines scenery (1) and vehicles (2) before applying `(ShadowStrength * 50) >> 8` at `0x25E22F`. P10 changes gradient maps on a separate path. A scripted vehicle replica on the gradient path still uses P10.

**[C] Implementation.** P12 scans for a type 2 node with vertices. If found, both winding draws first select vehicles. The filter at `0x25E2FD` runs after saving the next link and before either triangle batch. EBP carries the kind, saved by the volume callee at `[ebp+0x78]`. The vehicle rectangle uses stencil pass ZERO to consume the mask. Scenery runs once with KEEP and stock opacity. The list, selection distance, vertex data and P10 stay intact. Each class retains Xbox geometry. Mixed scenes cost one more full-screen composite.

**[C] Intensity.** In the PCSX2 USA v1.03 runway captures the Stretch (409) used the static car texture with the current shadow strength at all three hours. P12 passes this value directly to vehicle alpha. Pixel contrast served only as a measurement. At `0x25E279` in xemu the two alphas matched the table. Both windings ran per class. EBX, ESI, EDI, EBP and ESP matched across entry and return. With only models 1290 and 4990 present, the sole noon composite used alpha 46.

| Hour | Vehicle / scenery alpha | PS2 contrast | Xbox P10 + P11 | With P12 |
| --- | --- | --- | --- | --- |
| 12:00 | 236 / 46 | 81.71% | 13.84% | 93.20% |
| 18:00 | 128 / 25 | 43.18% | 5.59% | 48.01% |
| 00:00 | 200 / 39 | 76.90% | 16.67% | 71.64% |

**[C] Reproduction.** Separate USA Rev 1 xemu boots used v1.5 + P10 + P11 and the same build plus P12, weather 0. Compare the 51 × 5 windows centered at x=206, y=285/299 on Xbox and 289/305 on PS2 at 640 × 480. Contrast is 100 × (1 − mean shadow luma / mean pavement luma). Discarded a run of off-screen window captures with a stale loading image. On the stationary camera, temporarily forcing the original vehicle weight while keeping the split changed noon contrast from 92.77% to 13.52%. Restoring P12 gave 93.20%.

**[C] Controls and limits.** A 10 × 10 scenery sample at (190,140) in Grove Street stayed at Y′ 83.89 with the merged control, the split at weight 50 and P12. Disabling scenery opacity raised it to 99.02. At midnight the NRG-500 headlight remained visible as its shadow darkened. The Romero, BMX, grounded Hydra and grounded Hunter also had vehicle volumes. The Stretch retained 750 vertices at 50.43 horizontal units and left the list by 54.53 in both Xbox runs. That records membership only. Flight, physical hardware and XeFu remain unverified.

**[C] Visual difference.** P12 is darker than PS2 at noon and 18:00. Beside the Stretch at noon, the 9 × 7 samples centered at (410,387) under the car and (235,387) where CJ's projection crosses it measured Y′ 4.10 and 0.94 with P12, 51.36 and 19.84 with the original vehicle weight, and 10.93 and 12.00 on PS2. The overlap is nearly black. The missing CJ shadow on the sloped canal approach also occurs on stock Xbox and remains a separate issue.

**[C] Integrated builds.** Append `p12_vehicle_shadows` with the matching revision suffix to the development patch list. All four in-place applications retained 4,018,176 bytes. The three non-reference builds received static checks only.

| Revision | SHA-1 of v1.5 + P10 + P11 + P12 |
| --- | --- |
| USA Rev 1 | `2fe66bc5a4abf94386e824836aafa9ae231f794a` |
| USA Rev 0 | `970afc48746bf903b78569fba8589fb3d1b4687f` |
| Europe Rev 1 | `614b64df8de9d19deaa53e7feb179dccbe39c86f` |
| Europe Rev 0 | `0cfef3e20bcaee474bda781be6e1a7477e5dcb88` |

### P12 calibration and XeFu 1 check — 2026-12-16

**[C]** On xemu USA Rev 1, switched the 25-byte alpha block in guest RAM with the camera held fixed for each series. The original 100% frames remain archived. The table uses new 100% controls to match the camera, weather and pavement of the two candidates. Contrast windows and edge samples follow the method above. The replay camera differs slightly from the earlier run and traffic varies. A stale intersection capture was discarded.

| Measurement | PS2 | 100% control | 7/8 | 13/16 |
| --- | ---: | ---: | ---: | ---: |
| Runway noon | 81.71% | 93.22% | 80.02% | 73.58% |
| Runway 18:00 | 43.18% | 48.12% | 41.05% | 37.86% |
| Runway midnight | 76.90% | 71.24% | 63.18% | 59.06% |
| Edge car Y′ | 10.93 | 4.09 | 11.88 | 15.81 |
| Edge overlap Y′ | 12.00 | 0.98 | 4.24 | 6.42 |

**[C]** Selected 7/8 for the smaller daytime errors and stronger night shadow. The intersection remains dark and the geometry still has a hard edge. The patch multiplies by 7, shifts left by 5 and shares the final shift right by 8 with scenery (50/256). Each integrated XBE matches the prior build outside the 25 bytes starting at USA Rev 1 `0x25E22F` or its mapped equivalent. No asset changes.

| Revision | Integrated SHA-1 with 7/8 |
| --- | --- |
| USA Rev 1 | `b94614e9827359d30826e7efa733effdd7763ec9` |
| USA Rev 0 | `b04ac26191fcb824ffa24c8c209ac1fc57fb91f9` |
| Europe Rev 1 | `715da556a308e4c64dd455e6d8d8ae9b50f4078b` |
| Europe Rev 0 | `f017961e76d74317763951d219c53d75823dc092` |

**[C] XeFu 1 visual check failed.** Xenia Edge 20261207.1 loaded `GAME:\xefu.xex` and the final USA Rev 1 XBE, loaded a save and reached outdoor gameplay on Vulkan FBO and FSI. Both kinds of stencil volume had vertices at noon with strength 236. No convincing vehicle shadow was visible beneath the sampled cars. CJ's map was visible. Scenery stencil coverage could not be confirmed independently. The same vehicle symptom occurred on Vulkan FBO with both the 100% build and v1.5 + P10 + P11 without P12. D3D12 failed graphics initialization before gameplay. **[H]** The cause of the missing stencil output remains open.

### 2026-12-17 — XeFu 1 drops both stencil classes in P12 (#5)

**[C] Stock first.** Xenia Edge 20261207.1, XeFu 1, USA Rev 1, isolated copies of the game and storage. The first launch used the unmodified retail XBE (`10efb868f13d6944aa6684a52cac5156393f14c5`). Both retail and v1.5 + P10 + P11 (`e421d5a0a27b89055ed5152bd67f5da4ae2f41f3`) produced measurable vehicle and scenery shadows. This resolves the earlier visual ambiguity about the control without P12. Rebuilding that control and adding only P12 reproduced the calibrated XBE above. Two separate boots of that XBE lost both projections.

**[C] Measurement.** Hold time and camera fixed per series at noon, weather 0, strength 236, quality 3, depth 32. Capture normally, temporarily zero only the selected model's volume counts at node + `0x0C` in guest RAM for three samples, then stop forcing and capture again. Verify the counts before, during and after. At 1280 × 762 sample the runway Stretch (409, 750 vertices) at [325,474) × [482,490) and the Grove Street pole shadow on a facade (1308, 3,222 vertices across nodes) at [410,420) × [290,300). Darkening is 100 × (1 − mean of the two normal Y′ samples / median of the suppressed samples) at the same pixels within each run. Adjacent controls varied by less than 0.5% in magnitude. This measures the final image after processing. It differs from the xemu pavement contrast above.

| USA Rev 1, Vulkan | Stretch | Pole |
| --- | ---: | ---: |
| Retail, FBO | 19.56% | 14.63% |
| v1.5 + P10 + P11, FBO | 23.80% | 19.00% |
| P12 at 7/8, FBO | 0.01% | 0.04% |
| P12 at 7/8, FBO, fresh boot | −0.01% | 0.18% |
| Explicit argument, FBO | 91.00% | 21.13% |
| Explicit argument, FSI | 92.47% | 19.91% |

**[C] Cause.** In the uninstrumented calibrated build, the 128-byte x86 window beginning at `0x25E2C0` matched the XBE in emulated physical memory. Located the corresponding XeFu PowerPC block via its guest entry address. The earlier virtual-address read failed and was not used. P12 assigns EBP = 2 for vehicles and 1 for scenery. The volume function saves EBP and sets its frame base 0x78 bytes below the saved value. XeFu saves and restores that register in native PowerPC order (`stwu` at block +0x00 and `lwz` at +0x678). The P12 data read at `0x25E2FD` uses `[ebp+0x78]` and translates to a byte-reversing `lwbrx` at +0x6C. The resulting values are `0x02000000` and `0x01000000`. The low byte is zero in both cases. The compare at `0x25E300` against node + 6 fails and the branch at `0x25E303` advances to `0x25E5DE` before either triangle path. Both rectangle colors (alpha 206 and 46 at `0x5E5FE0`) were observed even though the stencil received no matching volumes.

**[C] Discriminating test.** A byte load at +0x78 still failed. Changing only its displacement to +0x7B restored 91.02% vehicle and 20.02% pole darkening. Excluded one suppressed vehicle sample whose count had regenerated. The two translations used `lbz` at the respective offsets. The +0x7B probe depends on the byte order of this translation and would read the wrong byte on x86. Adding debug counters also changed the result. Use the intact build for translation evidence.

**[C] Lab candidate only.** Pass the kind as an ordinary stack argument to both winding calls, balance ESP after each and read `[ebp+0x80]` in the callee. XeFu emits matching `stwbrx` and `lwbrx`. Vehicle 7/8 and scenery 50/256, P10, P11, distance and assets stayed unchanged. On xemu USA Rev 1, breakpoints confirmed both calls per kind, explicit argument values, exit ESP and callee-saved registers, and alpha pairs 206/46, 112/25 and 175/39. Runway contrast at noon, 18:00 and midnight was 80.29%, 41.69% and 63.78%, respectively. The previous 7/8 captures measured 80.02%, 41.05% and 63.18%.

| Revision | Lab candidate SHA-1 |
| --- | --- |
| USA Rev 1 | `cc1766fb6e834df8b82c78e18776e03333707944` |
| USA Rev 0 | `f847e4cbd8974af7721945c74f76f4f5e7109717` |
| Europe Rev 1 | `60ed11f7510d4d855bdcc48b5b6db160fa8ddaa4` |
| Europe Rev 0 | `6fc1463ec29d51cefff35f7107315d162096fc98` |

**[C] Scope.** Four candidate generator self-tests and integrated patch applications passed, all at 4,018,176 bytes. Differences from the calibrated builds stayed inside the two P12 ranges [`0x25E110`, `0x25E19C`) and [`0x25E2FD`, `0x25E337`) or their mapped equivalents. Runtime verification covers USA Rev 1 only. No physical console test or new D3D12 run. The candidate remains separate from the working P12 generator and JSONs. CJ overlap remains a separate issue.

### 2026-12-17 — P12 explicit argument integrated in the working tree (#5)

**[C]** The explicit-argument regression check rejected all four previous 7/8 builds for reading saved EBP at `[ebp+0x78]`. Applied the candidate to the P12 generator and regenerated the four JSONs. Each JSON and each integrated XBE now matches its lab counterpart byte for byte, including the SHA-1 values in the table above. The builds used stock inputs, P2 through P12 including P2b and P2c, and P8 only on Europe. All retained 4,018,176 bytes. The check passed for both winding calls on every revision. Only the caller and volume filter changed relative to the previous calibrated XBEs.

**[C]** All 56 `--selftest` runs passed (12 generators × 4 revisions, seven tools and the installer). Xdelta 3.1.0 exercised both synthetic ISO decode paths and rejected the incorrect sources. The emulator results above apply to the identical USA Rev 1 binary. This integration check did not rerun the emulators or test physical hardware.

### 2026-12-17 — v1.6 release checks

**[C]** The four release builds match the integrated P12 hashes above. All 56 self-tests passed with the release installer and the repository version of the PCSX2 helper. All 12 xdelta patches decoded successfully. Compared each decoded disc image in full against its source with only the XBE replaced. USA Rev 0 and both European revisions used original discs. USA Rev 1 used a stock XBE at sector 348678 and a synthetic layout matching the published v1.5 disc patches. Its original disc remains unverified.

**[C]** ZIP SHA-256 `b0eeac4bdba7b01559a4f836544f415855daf1bec09cd49e14fd45f0aa4cb565`. The extracted installer passed its self-test and folder checks on all four revisions. It installed from stock, preserved backups, recognised a second run and refused v1.5, the withdrawn v1.5.1 and unknown inputs.

**[C]** The [vehicle comparison](media/vehicle_shadows.png) uses the stock Xbox and PS2 runway captures and the final USA Rev 1 XBE in xemu. All three noon crops match the source pixels. The [CJ comparison](media/character_shadows.png) shows the earlier P10 change. No new physical console tests for v1.6.

### 2026-12-17 — P13 daylight riot blackout (local candidate)

**[C] Trigger.** The Xbox script sets `06C8 SET_LA_RIOTS` in RIOT1 at script offset `0x2762B0` and clears it at `0x298936` and `0x2990D9`. The USA Rev 1 handler at `0x8047C` writes `0x5F2768` at `0x8048F`. The outdoor location check at `0x4219B` gates the fire and smoke path near `0xF0254` and the lighting update at `0x18F2C1`. When the check passes and the day/night blend at `0x3C9DA4` is below 0.5, the Xbox reduces the multiplier at `0x3C61E0` by 0.01 per update down to 0.01. The other branch raises it by 0.01 up to 1.0.

**[C] Cause.** Xbox code at `0x24C635` scales the first RGB and subtracts the integer part of `(1 - light) * 255` from both alphas, clamping at zero. The stock Xbox filter retains the base image. P2 replaces it with the first pass and adds the second pass weighted by its alpha. At noon the actual Xbox arguments at `0x24CAF5` reached `(0,0,0,2) + (166,129,60,2)`. Both contributions effectively disappeared. The HUD remained visible.

**[C] PS2 reference.** SLUS-20946 v1.03 uses riot flag `0x66B88C`, area check `0x2A3510` and multiplier `0x666128`. The update at `0x4F42E4–0x4F4318` uses the same step with a 0.60 minimum. The filter path at `0x513E60–0x513FD0` scales only the first RGB. A temporary PCSX2 probe at `0x515568` recorded `(39,39,28,127) + (166,129,60,127)` during the riot.

**[C] Reproduction.** Used separate xemu disc, HDD, save and EEPROM copies for each USA Rev 1 boot and an isolated PCSX2 session. Set the corresponding script flag in RAM at Grove Street, position `(2488.2, -1665.5, 13.45)`, heading 1.4309, weather 0, noon. Recorded the transition, guest clock, filter arguments, night and thermal vision toggles and recovery. Y is the mean 8-bit grayscale value in the 640 × 480 rectangle `[32,608) × [75,355)`. It excludes most HUD elements but can include part of the phone prompt. The two uncorrected mod boots independently failed the visibility check before P13. Both had a 95th percentile of zero during the riot.

| Boot | Y before | Y during | Y after | During, Y < 10 | Light | Second alpha |
|---|---:|---:|---:|---:|---:|---:|
| Stock Xbox | 98.76 | 70.81 | 97.52 | 0.55% | 0.01 | 2 |
| v1.5 | 90.29 | 1.24 | 88.78 | 98.51% | 0.01 | 2 |
| v1.6 | 90.25 | 1.24 | 87.46 | 98.51% | 0.01 | 2 |
| v1.6 + P13 | 92.28 | 74.37 | 88.92 | 1.01% | 0.60 | 254 |
| PS2 v1.03 | 84.19 | 69.20 | 83.11 | 2.24% | 0.60 | 127 |

**[C] Controls.** Disabling radiosity alone left v1.6 at Y 1.24. Temporarily skipping the ColourFilter call raised Y to 55.37 and restoring it returned Y to 1.24. With P13 temporarily removed from the running candidate, camera input moved the camera over two world units while guest time advanced from 871888 to 873930 ms. Both frames measured Y 1.22. Reinstating P13 with riots still active restored Y to 70.16.

**[C] Isolated changes.** Held camera, weather and simulation time fixed at guest tick 849893 while the lighting code kept updating. Neither change gave Y 1.22. Raising only the minimum gave Y 51.01 with second alpha 153. Preserving only the second alpha gave Y 55.87 with first RGB still zero. Both changes gave Y 75.39 and a repeat gave 75.40. The candidate passed `(39,39,28,153) + (166,129,60,254)` to P2. It ignores the first alpha and uses the Xbox equivalent of PS2 alpha 127 for the second.

**[C] Implementation.** `patches/p13_riot_lighting.py` requires `p2_filterblur`. The 23-byte replacement at `0x18F2F2` follows the original subtraction, clamps with scalar `maxss` against the read-only float at `0x3908B8`, stores the multiplier and resumes at `0x18F32A`, where `xmm0` is overwritten. The original step, recovery branch, fire, smoke, radiosity and render states stay intact. Three NOPs at `0x24C6A1` skip only the second alpha store in the block starting at `0x24C698`. At full light the original subtraction was zero.

**[C] Runtime checks on USA Rev 1.**

- With riots enabled, Y for P13 / PS2 was 38.14 / 31.30 at midnight, 44.00 / 37.48 at 05h, 73.60 / 66.07 at 06h, 64.25 / 59.31 at 07h, 74.13 / 68.58 at noon, 59.06 / 51.82 at 18h and 56.77 / 50.12 at 19h. Both multipliers settled at 1.00 for the first three times and 0.60 for the rest.
- Night and thermal vision raised v1.6 to Y 7.50 and 35.04, each returning to 1.24 when disabled. P13 measured 43.22 and 52.70, returning to 74.38 and 74.36.
- With the flag held on, the multiplier went from 0.60 in Grove Street to 1.00 on the LS airport runway, stayed at 1.00 in Red County and returned to 0.60 in Grove Street. Clearing the flag restored 1.00.
- Tested the separate RIOT4 darkness effect by setting the state used by opcode `0924` (handler `0x674E7`, function `0x24C50B`, flag `0x5F4B14`, alpha `0x72FFCC`). Script values 100, 140, 180 and 200 gave Y 129.12, 89.75, 41.24 and 22.42 during riots. Clearing the effect restored 75.36.
- Without riots, toggling P13 off and back on changed mean Y by at most 0.53 across sets at midnight, 18h and noon including a darkness control. The ordinary noon set spanned 88.92–88.95. These are sampled comparisons, not pixel identity checks.

**[C] Local XeFu 1.** Independent Xenia Edge 20261207.1 Vulkan boots used the unchanged v1.6 and candidate XBEs with separate storage. Sampled the central 23–77% of window width and 21–72% of height, so compare only within this pair. Before / active / recovered Y was 76.58 / 0.00 / 76.22 for v1.6 and 78.10 / 60.87 / 76.39 for P13. Guest time advanced throughout. A separate P13 boot covered four more cycles and both vision modes. No freeze or new visual fault was observed. Frame rates varied on both builds, with median displayed FPS of 11.1 and 13.6 over the final 30 samples. This was a functional check.

**[C] Build checks.** Regenerated four `orig_sha1` manifests using `rev0_map.A` for both sites, the resume address and the two data references. Capstone verified stock boundaries and emitted instructions. Applied the complete v1.6 set plus P13 to each stock XBE, including P8 only for Europe. Baselines matched the installer hashes. All builds stayed at 4,018,176 bytes and differences stayed within the two ranges. Missing P2 and overlapping writes were rejected.

| Target | Clamp VA | Second alpha store VA | Changed bytes vs v1.6 | Candidate SHA-1 |
|---|---|---|---:|---|
| USA Rev 1 | `0x18F2F2` | `0x24C6A1` | 26 | `8484c88a127aa37c66c73722443b19c7658eadd2` |
| USA Rev 0 | `0x18F056` | `0x24C3D2` | 26 | `bebd188b8e919161dfb435d1b1e58c8af2f22eee` |
| Europe Rev 1 | `0x18F1BB` | `0x24C5BE` | 26 | `5869c04c43070cead4b8f547610cd4e28e56d932` |
| Europe Rev 0 | `0x18F058` | `0x24C3F8` | 25 | `1cec0b9235e6b2288dbb3a1ead67b0b6e0c456b6` |

**[C] Evidence and limits.** All 60 self-tests passed (13 generators × four revisions, seven tools and the installer). The local replay `py -B work/riot/regression.py` checks saved frames and guest measurements. Local comparisons and data are in `captures/riot/index.html` and `captures/riot/metrics.csv`. Runtime checks covered USA Rev 1 and the PS2 reference. No suitable late-game save was available for full runs of *Los Desperados* or *End of the Line*. No physical console test, installer change or publication.

**[S]** The reproduced failure fits the reported loss of the world image during the final missions. The player's version and platform are unknown. The separate P9 vehicle reflection report remains open.

### 2026-12-17 — v1.6.1 release checks

**[C]** All four release XBEs match the P13 candidates above byte for byte. All 60 self-tests passed with the repository version of the PCSX2 helper. The [blackout comparison](media/riot_blackout_fix.png) shows v1.6 and v1.6.1. The [three-way comparison](media/los_santos_riots.png) shows stock Xbox, PS2 and v1.6.1. Every 640 × 480 panel matches its original capture pixel for pixel.

**[C]** Decoded all 12 patches and compared each full output to the expected XBE or disc image. USA Rev 0 and both European revisions used original discs. For USA Rev 1, the original XBE at sector 348678 and synthetic data elsewhere reproduced the published v1.6 ISO and XISO patches exactly before the v1.6.1 checks. An original USA Rev 1 disc remains unverified.

**[C]** ZIP SHA-256 `68ab87956183946d9fab30e7cdce4aa1251c1ab343b1ba9ae0b6acfd10a3e0ea`. The extracted installer passed folder and small XDVDFS image tests on all four revisions. It preserved backups, recognised a second run, and refused v1.5, v1.5.1, v1.6 and unknown XBEs in the folder tests. Gameplay evidence is unchanged from the P13 tests above.

## 2026-12-17 — Vehicle self-shadow and signed diffuse lighting (issue #6, local)

**[C] Independent failures.** At 10:36 on the Los Santos runway, hold the white Stretch (409), weather 0, camera and game time fixed. For the USA Rev 1 xemu 640 × 480 framebuffer, sample 24 × 6 rectangles at (274,261) on the door and (279,295) on the pavement. Y′ uses 0.2126 R + 0.7152 G + 0.0722 B on 8-bit channels. P9 toggles include the three loaded vertex programs. Suppression sets just the selected model's node count at +0x0C to zero for the volume draws and restores it. Each row uses a repeated frame.

| v1.6.1 control | Door Y′ | Pavement Y′ |
|---|---:|---:|
| P9 off, P12 off | 35.43 | 54.01 |
| P9 on, P12 off | 10.10 | 54.01 |
| P9 off, P12 on | 13.44 | 20.63 |
| Both on | 3.93 | 20.63 |
| Split stencil at stock weight | 10.10 | 54.01 |
| Both on, Stretch volume suppressed | 11.61 | 63.53 |
| Diffuse fixed, v1.6.1 stencil | 27.22 | 20.63 |
| Diffuse fixed, stock weight everywhere | 70.66 | 54.00 |
| Diffuse fixed, Stretch volume suppressed | 84.13 | 63.53 |
| Both fixes | 70.66 | 20.63 |

**[C]** Separate boots of stock Xbox, v1.4, v1.5 and v1.6 gave 35.54, 35.55, 10.30 and 4.01 on the door. At equal opacity the split agrees with the stock path on the sampled car and pavement. Stock stencil already reaches the paint. The extra darkening tracks the 4.48× vehicle weight. The P9 loss survives removing the volume. Before post-processing, a second white-door sample went from RGB (3.50, 2.83, 2.44) to (51.12, 48.01, 44.68). The warm morning cast survives post-processing.

**[C] P9.** In veh3, DP3 at instruction 9 uses the transformed normal and negative light direction. The following material and light multiplications preserve the sign. Instruction 15 scaled that signed term by 0.5 on Xbox and by 1 in P9. Instruction 28 adds specular and 30 adds ambient. Negative diffuse could cancel both. In veh3/4/5, replace the MAC and swizzle at instruction bases `0x3CA8A4`, `0x3CAB0C` and `0x3CAD84` (words 1 and 2) with `MAX r4.xyz, r4.xyzz, c[32].xxxx`. The positive half retains unity gain. The program length, output mask, camera-space mapping and specular path stay intact. Decode the temporary register from word 3 bits 23–20, as in [xemu's vertex program field table](https://github.com/xemu-project/xemu/blob/master/hw/xbox/nv2a/pgraph/glsl/vsh-prog.c).

**[C] Material controls.** Followed `0x169059`, `0x1691B8` and `0x169432`. The sampled (245,245,245) material used `xvehicleenv128`, shininess 22, specularity 0.18, light multiplier 0.53618, UV translation −0.35288 and TFACTOR `0xFF111111`. On the independent side view (175,256), 30 × 6, Y′ was 3.18 normally, 3.18 without EnvMap1, 0.91 without EnvMap2, 3.18 without specular, 14.10 at half diffuse, 26.92 at zero diffuse and 3.18 again after restoration. The map added light there. No texture or global colour correction was necessary.

**[C] P12.** The call at `0xF35A5` reaches `0x25E047` after vehicle drawing. Wrap the four-argument vehicle callback registered at `0x1697BC`. A depth-passing fragment writes 0x80 with REPLACE and write mask 0x80. Save and restore RW states 21–26 and 28 around `0x168EB1`. Test failures keep the previous byte. Both z-fail windings at `0x25E2C0` use write mask 0x7F and the existing XeFu-safe explicit kind argument. Wrapping increments and decrements retain the receiver bit. A full-byte LEQUAL reference of 129 consumes marked nonzero vehicle counts at 50/256. A low-seven-bit reference of 1 consumes the remaining counts at 224/256 and clears rejected markers. Scenery uses 50/256 independently. Both masks return to all ones. The renderer, callback and state tables occupy 543 of the 603 bytes at `[0x25E05B,0x25E2B6)`. The quad's colour lives at ESP+24 after the weight and return address. A first lab build used incorrect scratch offsets and failed in xemu. The final generator checks the corrected stack, mirrors, callback arguments, all 256 stencil inputs, both winding calls and the untouched epilogue.

**[C] Visual verification.** The PCSX2 reference used original PS2 rendering with a temporary guest input hook, controlled time and model selection. The Xbox sweep covered Stretch, Sabre (475), Camper (483), Romero (442) and Sadler (543) with 24 angles at 10:36, 13:04, noon, 18:00 and midnight, plus 24 vehicle rotations at fixed camera at 10:36. There are 720 before/after pairs with repeats. The central sweep rectangle includes the environment. It is separate from the paint checks. On the four additional models, the stable side samples matched their own corrected-material 50/256 controls. CJ's overlap strip at (275,349), 70 × 6, changed from 29.89 to 28.64. Suppressing then restoring model 596 in traffic, 1308 and 1265 in Grove Street recovered 956, 975 and 225 pixels respectively (normal repeats within 1 and suppressed Y′ higher by more than 4). Inspected glass, wheels, NRG-500, HUD, neighbouring traffic and night beams. Two instrumented 70-frame runway runs each measured 29.99/30.01 fps before and 30.18/30.00 after. The frame cap limits the usefulness of this measurement for estimating GPU overhead.

**[C] Tolerance and sampling limits.** The 120-view Stretch control sweep uses the same screen rectangle as panels and silhouettes move through it. A repeat-identical RGB and low centred gradient screen found 5 of 9,076 samples above 3 levels (maximum 4.643). Four are in bright highlights. One is beside a high-contrast edge at noon. A second check requires a 3 × 3 neighbourhood range ≤3 in each image independently. All 5,381 interior samples in 103 views were within 2.716 levels. The other 17 views have no qualifying interior there. At sunset the 0° lighting changes between consecutive frames, but the two paired comparisons each match exactly. Both screens are recorded in `captures/issue6/orbit-check.csv`. These measurements do not establish a whole-frame three-level bound.

| Revision | Integrated SHA-1 | xemu door Y′ | xemu road % | XeFu road % | XeFu noon % |
|---|---|---:|---:|---:|---:|
| USA Rev 1 | `ee0f1b06bb02643ceb581bfd9d468254f3a66068` | 70.82 | 67.48 | 82.17 | 91.03 |
| USA Rev 0 | `85f3590c9effcb5b193d7ac8733fd1b7f6438e4d` | 70.82 | 67.47 | 82.18 | 91.00 |
| Europe Rev 1 | `12b93cd7e127d7be0aca3954115718c0bab3f9a6` | 70.82 | 67.51 | 82.18 | 91.04 |
| Europe Rev 0 | `0b60f7cb9ddaf3068c874874a6af292ff17a09f9` | 70.82 | 67.47 | 82.03 | 91.02 |

**[C]** Contrast is 100 × (1 − Y′ normal / Y′ suppressed). Compare within each emulator. The xemu reference was 67.52%. Xenia Edge + XeFu 1 used Vulkan FBO and 32-bit depth. At 1280 × 762 the USA Rev 1 control was 82.18% at (400,490), 135 × 15, and 91.08% at noon at (325,490), 149 × 8. The older y=482–489 noon strip crossed the car boundary after a 4 cm camera displacement and differed by 5.17 points. The interior strip avoids that edge. XeFu USA Rev 1 door Y′ was 53.16 against 53.22 at stock weight. The other three XeFu runs placed the car about 45 cm away from that control and establish gameplay and shadow contrast. The pixel-matched comparison uses USA Rev 1 there and all four xemu builds. Scenery measurements use xemu because the XeFu town camera drifted. Quality zero in xemu left stencil disabled with the full write mask and a mean image difference of 0.079 levels against the unwrapped path.

**[S]** Body shape, lamps and windows fit the Sabre and Camper in [issue #6](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/6). Exact extras and location are uncertain. The independent diffuse failure matches the white-car side symptom. **[H]** Attribution of NKane's exact view remains open without a matched capture. The marker classifies vehicle pipe fragments, including another car under the same volume. Limits include later overdraw, translucent surfaces, 128 coincident winding counts, 16-bit depth and untested scripted scenes. The callback still runs when the compositor's quality gate is closed.

**[C] Local verification.** All 60 existing checks passed. Full patch application produced four 4,018,176-byte XBEs identical to the gameplay candidates. `py -B work/issue6/regression.py current` fails on the original door. `py -B work/issue6/regression.py` replays the saved controls and rebuilds all four outputs. Local gallery and raw measurements are in `captures/issue6/index.html`, `matrix.csv` and `vk/materials.json`. Disposable game and emulator copies were removed after capture. No physical console, installer change or publication was part of this run.

### 2026-12-18 - Issue #6 closeout, the five Stretch samples

**[C]** Repeated the original 13:04 views at 240 and 270 degrees and noon views at 30 and 240 degrees in xemu USA Rev 1. Kept the hybrid and reference XBEs unchanged. The control has the same corrected diffuse lighting and weight 50/256 everywhere. After 30 settling frames per pass, tested the full 24 by 6 rectangle starting at (274,261) without any spatial or temporal mask. In each view the camera and vehicle matrices, game timer, post-effect colours, shadow strength and volume count were constant. The shadow on the ground still changed between builds.

**[C]** Across 680 frames, all 144 pixels per view were RGB-identical between and within builds with post-processing disabled. With post-processing enabled, fixing the weather heat-haze ramp at zero gave the same exact agreement. Setting the ramp to 0.15 brought the variation back within each build. Returning to zero restored the first zero-ramp pixels exactly. The isolation used guest RAM and left the normal game effect intact. A separate 180-frame uninterrupted sequence per build and view (1,440 additional RGB samples of the entire rectangle) exceeded the previous five deviations at those coordinates in the control alone. The largest absolute difference of the two time averages there was 1.781 Y' levels.

**[S]** Heat-haze motion accounts for the previous apparent exceptions to the three-level criterion. The original animation phases were not recorded. Pausing the game clock and matching two consecutive RGB values did not guarantee stationary samples. The controlled comparison passes at the original coordinates and threshold. Local evidence is in `captures/issue6/settled/index.html`. Recheck with `py -B work/issue6/settle_check.py`. This closes the outstanding USA Rev 1 sampling check for the four unchanged candidate hashes above.

### 2026-12-18 — v1.6.2 release checks (local)

**[C]** The README build sequence reproduced the four 4,018,176-byte XBEs in the issue #6 table exactly. These are the builds tested in xemu and Xenia Edge with XeFu 1. The 59 generator and tool checks remain valid. The updated installer passed its self-test and recognised all four v1.6.1 hashes as older versions. The Camper comparison uses unmodified xemu frames at 13:04.

**[C]** Decoded all 12 xdelta patches and compared the entire output of each with the expected bytes. USA Rev 0 and both European revisions used original disc images. For USA Rev 1 the original XBE was at sector 348678 of a synthetic game partition. The test reproduced both v1.6.1 disc patches byte for byte before building their replacements. A separate check of the final ZIP parsed all 7,276 ISO and XISO windows, checked every copy offset and literal against the stock and patched XBEs, and predicted the target checksums from the v1.6.1 windows and XBE differences alone. An original USA Rev 1 disc remains untested.

**[C]** The ZIP contains 12 deltas, two scripts and two guides. SHA-256 `4e30f56e71ca24f8a756ce05acb3d0433ea2568a7a4865a9c2611c8f73aaf593`. On all four revisions the extracted installer passed folder and small XDVDFS ISO and XISO tests, including backup and repeat installation. Folder tests rejected unknown files and versions v1.5, v1.5.1, v1.6 and v1.6.1. Substituting a v1.6.1 delta for the v1.6.2 delta also failed before writing. Restoring the backup recovered the original XBE exactly. No physical console or graphical xdelta frontend was used for these checks.

## Shadow composition and object opacity

**2026-12-18 · v1.6.2 local decision.** Keep the existing package at `43c36b9`. Preserve P10 at 128/255, P12 at 224/256 on the ground under vehicles and 50/256 on vehicle surfaces and scenery, and the P9 lighting change. The dark strip is real. The tests below separate its extent from the strength of the blend. No new executable or installer change qualified.

### Isolating CJ and the vehicle

**[C]** On USA Rev 1 the renderer calls `0x252041` at `0x0F3522` before it calls the stencil pass `0x25E047` at `0x0F35A5`. Read the 16-bit count at `0x5C751C` and the 52-byte entries at `0x730078` before drawing. The store at `0x252CE3` clears the count. A nonzero pointer in the buffer after that store does not establish that a shadow was drawn. For each controlled frame the probe omitted only the selected entity's map, zeroed only the selected volume's vertex count at node +12, or did both. It restored the count at `0x25E2BF`. The list begins at `0x5F4BB8`.

**[C]** On SLUS-20946 v1.03, guest probes at `0x246D8C` and `0x246D94` wrapped `0x117700` and `0x116180`. They copied the dynamic queue before draw (count `0x66B230`, base `0x67A280`, stride 52), suppressed the selected dynamic intensity at +44 or static intensity at +52 (base `0x683E80`, stride 64) and restored the static entry after draw. We checked the identity and position of the selected entries across states. All instrumentation ran in disposable guest sessions on private desktops.

**[C]** The runway series used weather 0, a side view of the Stretch and a stationary CJ. We collected stock Xbox, v1.6.1 and v1.6.2 in xemu and PS2 in PCSX2 at five times. Each series has two frames per state with both shadows, vehicle only, CJ only, neither and both restored. Camera and player coordinates were constant within each ten-frame series. The Xbox heat-haze ramp was zero during capture and restored afterwards. Final positions, the camera and some clock-dependent strengths differed slightly between runs. In particular the original Xbox and v1.6.1 placements left CJ farther from the car than the first v1.6.2 run.

**[C]** At noon in the 9 × 7 window centred at (235,387), Y′ for floor / vehicle / CJ / both was 67.93 / 13.63 / 67.93 / 13.63 on PS2 and 66.36 / 12.70 / 24.34 / 4.12 on v1.6.2. Only Xbox had two projections there. The earlier 70 × 6 rectangle at (275,349) also included CJ and missed the darkest strip. Neither rectangle can establish a difference in blend strength.

**[C]** For each image use Y′ = 0.2126 R + 0.7152 G + 0.0722 B and per-pixel contrast 100 × (1 − Y′ on / Y′ off). Require an unshadowed floor of at least 15, repeat and return differences at most 2 and more than 10% contrast from **each isolated shadow** throughout a 3 × 3 neighbourhood. Search below 53% of frame height and right of 24.5% of frame width. This excludes the HUD, most moving edges and pixels occluded by the models. The joint contrast does not select the sample.

Group those pixels by the two isolated contrasts in five-point intervals. Keep bins containing at least five pixels on each platform. Weight the two means by the smaller count per bin. The weight measures shared support, not independent observations. The last column models a 25% interpolation in Y′ from the joint result towards the darker isolated shadow. This is a calculation on saved images. No such code ran in the game.

| Time | All shared pixels PS2 / Xbox | All contrast PS2 / Xbox | Weight | Matched PS2 | Matched v1.6.2 | Xbox − PS2 (pp) | With relief (pp) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 10:36 | 195 / 1,164 | 64.28 / 80.44% | 42 | 76.02% | 74.30% | −1.71 | −3.39 |
| 12:00 | 654 / 1,321 | 76.69 / 90.30% | 179 | 87.64% | 84.97% | −2.67 | −3.78 |
| 13:04 | 218 / 931 | 68.64 / 86.53% | 34 | 81.92% | 79.06% | −2.86 | −4.13 |
| 18:00 | 183 / 505 | 57.00 / 60.11% | 41 | 58.76% | 55.69% | −3.07 | −5.99 |
| 00:00 | 922 / 1,223 | 80.92 / 82.33% | 132 | 82.14% | 77.60% | −4.54 | −6.88 |

**[C]** Differences use unrounded means. The sign held at bin widths of 2.5 and 10 points. At noon both individual shadows exceeded 40% in 975 Xbox pixels and only 23 PS2 pixels. Their joint 95th percentile over the full intersection was 94.68% and 88.78% respectively. None of the five main views had adequate common support for that strong subset. With ten-point bins the Romero and a rear view of the Stretch provided weights of 39 and 15 there. Xbox was 1.24 and 2.81 points lighter. The other strong subsets were too small for calibration.

**[C]** The Sabre, Romero and Sadler gave matched differences of −3.69, −3.59 and −3.38 points. The Camper had weight 9. NRG-500 and BMX had only five and three PS2 intersection pixels, respectively. Traffic supplied independent suppression tests on different models. These sparse or unmatched views cannot set a blend coefficient. Four requested offsets and three other Stretch positions tested placement sensitivity. A fresh run at the v1.6.1 separation of 1.6982 units differed from v1.6.1 by at most 0.44 points after matching at the five times. The three-point preservation threshold applies to unchanged controls, not to cross-platform equality.

**[C]** Changing only the Xbox gradient from 128/255 to 64/128 and back in the lateral view produced 90.39 → 85.21 → 90.39% in the same 1,506 shared pixels. CJ alone fell from 49.70 to 24.91% and returned to 49.70% in 1,466 pixels. The vehicle-only area held at 64.50% in 3,742 pixels. In a separate vehicle-only control at (380,387), 49 × 7, the contrast of the mean Y′ values was 82.46% PS2 / 80.78% Xbox at noon and 78.70% / 67.83% at midnight. All 343 pixels passed the vehicle-only mask at both times. This window differs from the earlier 7/8 calibration.

**[S]** Sequential attenuation and the longer reach of the Xbox silhouette across the car shadow explain the strip. Across the five main views, the mean Xbox joint contrast differed from the product-of-transmissions prediction by −0.13 to +0.46 points. Post-processing and quantization limit this approximation. Lightening intersections increased the matched error in every main view. Reducing P10 globally also damaged the isolated control. **[H]** The cause of the vehicle-only night difference remains open. It persists with CJ's projection suppressed.

### Which objects use the gradient?

**[C]** The two direct calls to `0x25061C` are at `0x14C657` and `0x17421A`. The manager at `0x72FFF0` has 16 slots starting at +4. `0x250501` processes the refresh flag at +1. We triggered a texture rebuild on each gradient change and checked the restored values. `0x250324` tests map +0x20. The path through `0x251B6B` pushes kind 3 at `0x251E0B` and calls `0x250FCB` at `0x251E0D`. The Xbox distance test uses 225 at `0x73B2F8` and 15 at `0x3CE904` for the 7.5–15 fade. The PS2 pedestrian path uses 169 at `0x1152F0` and 6.5 at `0x115630` for 6.5–13. The original limits remain in place.

**[C]** Rechecked 211 Xbox records against the earlier `captures/shadow5/sha256.txt`. Linked gradient users included ped models 0, 12, 13, 19, 20, 56, 58, 63, 93, 101, 105, 106, 107, 180 and 243, plus cutscene IDs 1 and 300–308. Scripted IDs are local to the sequence. The new captures trace map, entity, model and draw intensity before suppression. A clock scale of zero still allowed movement in some scenes. For stationary repeats the lab bypassed the minimum time step in guest RAM only (Xbox `0x11055A` to before `0x110592`, PS2 `0x27B728`). The PS2 tattoo shop test temporarily enabled the entrance in the isolated session.

**[C]** Single-object tests use on / off / restored pairs, the same repeat threshold and an off-minus-on difference above four levels throughout a 3 × 3 neighbourhood. Of 231 series including gradient variants, 31 failed stability or identity checks, 103 had fewer than 15 usable pixels and 97 yielded measurements. An empty mask can mean occlusion, a weak projection or an off-screen caster. It cannot establish missing game content.

| Category | Observations and limits |
|---|---|
| Grove Street | Model 79 near / farther / returning measured 36.83 / 29.34 / 38.27% with P10 and 19.54 / 15.05 / 20.22% with the original gradient on common pixels. The PS2 NPC measured 40.88 / 37.30 / 40.79% with a different outline. Both queues lost the distant NPC and recovered it on return. Models 18 and 22 contributed separately in a group. |
| Interiors | At the club Xbox model 93 measured 34.24% against 35.37% for a nearby PS2 dancer. The tattoo artist measured 31.56% Xbox / 20.50% PS2 at the entrance and 26.17% / 31.74% at the counter. The marker, mirror, pose and furniture prevent a consistent isolated correction. |
| Prologue | Xbox queued a suitcase, scripted characters, taxi, police car and accessories. Each sampled PS2 view had one dynamic ped projection. The airport and low police views exposed too little floor. In the high view, the Xbox taxi alone contributed 24.81% on its mask. No separate PS2 taxi projection was available to calibrate it. |
| Scenery | Pole 1308, signal 1315, bin 1409, rubbish bag 1265, tree 714, palm 620 and bench 1280 used stencil volumes. The bin measured 18.22% and 18.32% in two views. The station wastebin was visible without a separate measured volume. PS2 pole projections were small and geometry differed. |
| Vehicles | The 90th percentile of isolated contrast was 81.27% Xbox / 82.58% PS2 on the grounded Hydra and 81.11% / 80.44% on the Hunter. Footprints differed substantially. The traffic, motorcycle and bicycle tests gave no comparable basis for a class-wide change. |

**[S]** No class showed a repeatable opacity error on equivalent surfaces that justified changing the existing gradient or volume weights. Retain the Xbox range and shapes. This does not establish visual parity for tiny masks, scripted props or the deepest parts of the strip.

### Local replay and release checks

**[C]** The local gallery is `captures/shadows162/index.html`. The capture logs, masks, CSV files and SHA-256 inventory are local only. From the repository root, `py -B work/shadows162/finalize.py recompute` recomputes the results from saved frames and refreshes this gallery. It needs the local lab files and Chrome. No emulator is required for replay.

**[C]** Rebuilt all four XBEs from stock and compared them byte for byte with the issue #6 candidates. P9, P10 and P12 self-tests passed on all four. Replayed the issue #6 checks on saved xemu and Xenia Edge / XeFu 1 captures, including the 720-pair inventory, 120-view paint check (5,381 stable interiors, maximum 2.7152 Y′), the four heat-haze cases and the road controls. The Xbox HUD sample also held within three levels in the new main series. The earlier headlight, traffic and capped frame-rate checks apply to these identical executables. The new live isolation tests used USA Rev 1 and PCSX2 only.

**[C]** The original ZIP still matches the SHA-256 above. Repeated the extracted installer's self-test, all four XBE installations, backups, repeat runs, rejection of older and unknown builds and the small ISO/XISO fixtures. Rechecked all 7,276 disc delta windows. The earlier full decodes remain applicable to the same 12 deltas, including the synthetic USA Rev 1 disc data around the original XBE. These local checks used no physical hardware and left the package unchanged.

## 2026-12-18 — v1.6.2 published and issue #6 closed

**[C]** Published [v1.6.2](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/releases/tag/v1.6.2) at 13:08:29 UTC. The tag points to [`4f5d5d3`](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/commit/4f5d5d326d9809b16e2aee25076608b103b38fc6). Only the roadmap and lab notes changed after the package was validated at `43c36b9`. The [published ZIP](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/releases/download/v1.6.2/SA-PS2Atmosphere-v1.6.2.zip) matched the local archive byte for byte (100,144 bytes, SHA-256 `4e30f56e71ca24f8a756ce05acb3d0433ea2568a7a4865a9c2611c8f73aaf593`).

**[C]** We [replied to mkardi](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/6#issuecomment-7841295353) and closed [issue #6](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/6) as completed at 13:08:55 UTC. The fix addresses the camera-dependent darkening of vehicle bodywork. The darker ground shadows and sharp Xbox outlines remain. The separate midnight contrast difference under the Stretch is still open.

## 2026-12-20 — Textured vehicle shadows (v1.6.3, issue #8)

**[C]** [Issue #8](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/8) asks for softer edges under vehicles. The Xbox already has a counterpart to the PS2 USA v1.03 projector at EE `0x1142A0`. In the local copies of `particle.txd`, all 13,312 texels of the four masks matched after unswizzling and converting alpha with `floor(255 × A_PS2 / 128)`. The three larger masks are 64×64 and `shad_rcbaron` is 32×32. P14 changes only `default.xbe`.

**[C]** On USA Rev 1, `0x25107F` asks `0x25CFDC` whether quality is at least 1 and depth at least 32. A positive answer normally skips the projector. The same test gates stencil rendering elsewhere. The vehicle scan at `0x25E764` can allocate type 2 independently, with a 50-unit sphere-distance limit and a shared 64-node pool. Scenery calls the allocator with type 1 at `0x25EA0A` and `0x25EACF`. These are the original branch sites verified with Capstone and `Map.port` (hex VAs).

| Stock decision | USA Rev 1 | USA Rev 0 | EU Rev 1 | EU Rev 0 |
|---|---:|---:|---:|---:|
| Skip projector | 251090 | 250DC1 | 250FAD | 250DE7 |
| Skip type 2 allocation | 25E7C8 | 25E4F9 | 25E6E5 | 25E526 |
| Retain type 2 | 25E72C | 25E45D | 25E649 | 25E48A |

### P14 routing

**[C]** The four edits below cover 123 bytes. P14 requires P12. The local gate replaces the quality call and its branch. The type 2 edits redirect only the two distance calls before the stock branches above. No change to the global quality test, type 1 calls, P10 gradient, P12 compositor, render states or texture files.

| Edited block | Bytes | USA Rev 1 | USA Rev 0 | EU Rev 1 | EU Rev 0 |
|---|---:|---:|---:|---:|---:|
| Projector gate | 13 | 251089 | 250DBA | 250FA6 | 250DE0 |
| Shared predicate, distance wrapper and range check | 100 | 251145 | 250E76 | 251062 | 250E9C |
| Existing type 2 node | 5 | 25E720 | 25E451 | 25E63D | 25E47E |
| New type 2 node | 5 | 25E7B8 | 25E4E9 | 25E6D5 | 25E516 |

**[C]** The predicate at `0x251149` tests model +0x22 first, then the unsigned class at +0x594. Both callers test its result in AL. The wrapper at `0x251166` returns 20,736 in XMM0 for projected classes. Both stock comparisons reject that value against 2,500, so the next full scan releases stale vehicle nodes and skips new ones. For fallback classes the wrapper jumps to the original distance routine at `0x25E62B` with ECX and ESI intact. The two routes are exclusive by class. Each retains its own visibility, geometry and capacity limits.

| Class (+0x594) | Producer | Rev 1 evidence |
|---|---|---|
| 0 car, 1 monster, 2 quad, 11 trailer | Native car path, normally `shad_car` | `0x1FB03C` and delegation to `0x1FA1B2` at `0x2176A1 / 0x21C8F6 / 0x21D5B8`. The stock flag and selector 4 can request `shad_rcbaron`. |
| 9 motorcycle, 10 BMX | `shad_bike` | `0x208455 / 0x20D757` |
| 3 helicopter | `shad_heli` | `0x21545D` |
| 4 plane except 539 | `shad_rcbaron` | `0x21A508` |
| Model 539 in any class | P12 | The Vortex exits the native projector at the model check `0x25130B–0x251311`. |
| 5 boat, 6 train and any other class | P12 | No equivalent call identified in `0x20E606 / 0x21E42A`. Unknown values default to the volume path. |

**[C]** The shared radius selector starts at `0x25117C`. A single scalar comparison at `0x2511A0` tests the squared radius against the squared distance. The squares of 18, 144 and 288 are exact in single precision. XMM3 is scratch and gets reloaded before the stock fade uses it. New code uses no XMM2, packed arithmetic or INT3. The stock projector still uses XMM2 at `0x25110C`. No new allocation or stack frame is required.

### Native intensity and reach

**[C]** Keep ShadowStrength S (`0x6C8888`). For cars and bikes the projector uses full strength to 13.5 units of camera-adjusted XY distance, then truncates S × (18 − d) / 4.5 and stops at 18. Helicopters fade from 108 to 144. Plane selectors 3 and 5 keep full strength to the cutoff at 144 or 288 (577 and 592). Static vertex alpha also depends on weather, with a multiplier of 1 − 0.5 × the interpolated fraction of weather 9 or 19. The player, a vehicle flag and speed can select the dynamic queue. The separate player light pass at `0x255808` can submit another car mask.

**[C]** The initial USA Rev 1 RAM experiment disabled all type 2 allocations. It measured the Stretch against a vehicle-shadow-off control with CJ's shadow suppressed in weather 0. The table gives the 90–10% edge width in 640×480 capture pixels and median interior luma contrast. Xbox samples used columns 390–439 and rows 365–373 for the interior, PS2 rows 388–396. The two consoles had different framing. These are PoC measurements, before class routing.

| Time | S | PS2 | v1.6.2 P12 | Xbox projector |
|---|---:|---:|---:|---:|
| 12:00 | 236 | 6.82 px / 82.39% | 1.56 px / 80.66% | 5.40 px / 75.61% |
| 18:00 | 128 | 6.59 px / 45.90% | 1.32 px / 43.78% | 5.40 px / 41.15% |
| 00:00 | 200 | 6.40 px / 78.42% | 1.48 px / 68.06% | 5.40 px / 64.75% |

**[S]** The wider transition addresses the sharp edge. The midnight gap alone gives insufficient grounds to change S globally. The projector loses P12's contribution to self-shadow on the lower body and can leave a bright strip between collision planes at a curb. Its shorter range on cars and bikes follows the PS2.

### P14 checks

**[C]** Rebuilt the four v1.6.2 baselines from stock and matched the installer's existing hashes. Applying P2–P13 plus P14, with P8 only in Europe, produced four 4,018,176-byte test executables. Replaying with P14 first produced identical outputs. The only differences from v1.6.2 were inside the four guarded ranges. Capstone checked the stock instructions, generated operations and destinations. The three maps add 17 proven pairs each. Separate checks of 22 class, model and delegation anchors per revision used `Map.port` without extending the maps.

| v1.6.3 build | SHA-1 | Changed bytes vs v1.6.2 |
|---|---|---:|
| USA Rev 1 | `6a64638fa992a06ec7345dba4dc51f0e84e466a4` | 102 |
| USA Rev 0 | `bfefdfa43a2f6bf10ee40a78f5e36f1df3ee8924` | 102 |
| EU Rev 1 | `e1d93ebc2cdde2e802262dfaf7fecf4de11d781a` | 101 |
| EU Rev 0 | `398ec233ccb4e193f73cacc719c53863b7ff539b` | 102 |

**[C]** All 64 self-test combinations passed across 14 patch generators on four revisions and eight tools including the installer. P1 and P8 have no standalone self-test. The ISO test also passed with the decoder enabled.

**[C]** xemu booted all four final XBEs directly on a private test disc with common USA Rev 1 data. In all 12 observations the Stretch used one static car projection at noon, sunset and midnight (236, 128, 200), zero type 2 nodes and the same CJ gradient 128/255 and two scenery models as v1.6.2. Directed USA Rev 1 tests checked AL, preserved registers and stack at the gate for 36 class/model combinations. All six selectors passed at 0.75, 0.875, 1 and 1.125 times the radius (24 checks). This probe samples the shared fade before the later full-strength override for plane selectors 3 and 5.

**[C]** Queue pressure was injected at submission, with the original memory restored before drawing. A dynamic request at 47 wrote slot 48. At 48 the next request left the queue and adjacent guard unchanged. With all 48 static keys occupied, a miss returned AL=1 and left the cache and guard unchanged. Normal submissions resumed. **[H]** Sustained full queues can drop a vehicle or pedestrian shadow. There is no per-frame stencil retry. A full static cache can report success without a new shadow, and the volume scan only updates every eighth cycle.

**[C]** Matched-camera A/B/A in xemu with the final Rev 1 changes applied in RAM over v1.6.2. The noon Stretch was closer than in the PoC. With CJ's shadow suppressed, columns 390–439 and interior rows 381–389 gave **1.55 px / 80.69%** for P12 and **7.09 px / 75.59%** for P14 in both repeats. On 889 stable CJ-only pixels the mean absolute luma difference was 0.0324 levels. CJ's queue entry, two scenery casters and seven sampled RW states agreed. In weather 0 at midnight, 9 at 18:00 and 19 at noon the submitted intensities equalled S (200, 60 and 50). This measures submission before weather modulation. The [side-by-side comparison](media/vehicle_projection.png) shows the rear door in the same two views with CJ’s shadow enabled.

**[C]** The Maverick 487, Hydra 520 and trailer 606 each had the expected static mask and no type 2 volume. The Vortex 539 retained 876 vertices and no static vehicle projection, alongside a separately projected car. The Streak 538 retained 198 vertices and no projection. Its matched view had zero pixels changing by more than four luma levels. Trailing cars 570 lacked drawable volumes in the sampled baseline. The fallback preserves eligibility, so a model without volume geometry can still cast no visible shadow.

**[C]** On a player-driven Sabre at midnight, a trace at the dynamic queue identified one primary submission from `0x251794` in each of 85 frames (I=200). The additional weaker car mask in 28 frames came from `0x255808`. That separate light pass also ran on v1.6.2. The two drives followed different paths, so their light counts cannot measure a frequency change.

**[C]** Further Rev 1 A/B/A checks in xemu found `shad_bike` on BMX 481 and NRG-500 522, `shad_car` on Monster 556 and Quad 471 and dynamic `shad_heli` on RC Raider 465. Each submitted at 236, dropped its volume under P14 and recovered the volume when switching back to P12. Predator 430 kept 354 vertices on the runway and at sea with no new vehicle projection. Geometry counts alone do not prove a visible shadow on water.

**[C]** A fresh Rev 1 run replaced an invalid post-teleport camera series. In 300 street frames, CJ appeared in the dynamic queue 300 times and a dynamic car projection appeared in 85 frames. No type 2 nodes appeared. With the camera moving around a stationary Sabre 475, all 74 frames on the slope and all 74 at the curb had a car projection and zero vehicle volumes. A bright strip remained at the curb. The Predator at sea had zero differences above four luma levels across 306,202 stable pixels.

**[C]** The airport and two police-stop camera angles in the opening cutscene had 3, 11 and 2 dynamic type 3 entries respectively. Matching v1.6.2 against the final XBE gave the same ordered model lists, gradient, scenery models and vertex counts, with no static vehicle masks. Scripted taxi and police props stayed on the cutscene path. Camera positions differed by up to 0.061 units. The comparison checks routing. Animation timing varied between runs.

### XeFu 1 regression check

**[C]** An earlier build returned the class decision through the carry flag. On Xenia Edge the opening sequence showed type 2 nodes for models 492 and 600 on all four revisions, including class 0 in USA Rev 0. A later Stretch test alone would have missed this. The final version returns an explicit byte via `setb al`, tests AL at each call site and uses a shorter selector check to fit. **[H]** Translation of flags across a return is one possible explanation. The different instruction layout and timing prevent isolating the translator's internal cause.

**[C]** In the USA Rev 1 XeFu run the Vortex 539 kept a single type 2 node with 888 vertices and no cached projection. The Stretch had a single `shad_car` projection at S=197 without a vehicle volume. The comparison uses common USA Rev 1 data with each revision's own XBE.

**[C]** Xenia Edge 20261207.1, Vulkan, XeFu 1. All four final builds booted, ran the opening cutscene, reached gameplay with a BMX projection and continued through the airport and street traffic tests. Each exited with code zero and all four edited regions matched the intended XBE on final readback. There were no type 2 nodes in the 309 early samples. At 10:36 in weather 0 each baseline Stretch had 780 volume vertices and no cached car projection. Each final Stretch had one projection at 197 and no volume. Runs without a successful spawn were excluded.

| Revision | Early samples | P12 edge | P14 edge |
|---|---:|---:|---:|
| USA Rev 1 | 78 | 2.06 px | 4.05 px |
| USA Rev 0 | 77 | 2.06 px | 4.07 px |
| EU Rev 1 | 76 | 2.64 px | 3.89 px |
| EU Rev 0 | 78 | 2.05 px | 3.97 px |

**[C]** First of two captures per build, 1280×762 window pixels. The 10–90% transition uses mean luma across x=350–499, y=530–610, normalized to the first eight and last ten rows by their medians. The repeated widths differed by at most 0.03 px. Spawn positions varied slightly. The measurement differs from the xemu isolation method and scale. **[H]** Physical Xbox and Xbox 360, complete missions, performance under sustained load and all model/camera combinations remain unverified.

### v1.6.3 builds

**[C]** The maintainer tested USA Rev 1 in xbased 1.3.1 and approved the change in gameplay. The four release executables rebuilt from stock match the tested files byte for byte. The installer recognises the four v1.6.2 hashes as older versions and requires the original file before upgrading.

**[C]** All 12 v1.6.3 deltas passed full xdelta3 decode, byte comparison and SHA-1 checks. Inputs included all four original XBEs, the USA Rev 0 and both European full disc images, and their game partitions. USA Rev 1 used its original XBE at sector 348678 of a synthetic game partition. The synthetic tests reproduced both v1.6.2 disc deltas byte for byte before checking v1.6.3. **[H]** USA Rev 1 still needs an independent check against the original full disc and its game partition.

**[C]** The ZIP contains 12 deltas, two scripts and two guides. The extracted installer passed the four folder upgrade and rollback tests, rejected stale patches, preserved existing backups and detected a second run. Eight small XDVDFS test images exercised the installer's ISO and XISO paths separately from the full disc delta checks.

<a id="p15-radar-blips"></a>

## 2026-12-23 — Issue #7, P15 radar blips

**[C]** [CHA0SHACKER reported damaged Xbox radar icons](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/7).
[Commit 5357ecd](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/commit/5357ecda5629b471ae73c340b3de83cb5b378169) adds the P15 generator and patch JSONs for all four Xbox revisions.

**[C] Scope and artwork.** The Xbox HUD dictionaries used here have SHA-1
`c5f7b8740686f3bbcb023adf428fa3bfd9afb7be` (33,192 bytes) and
`05f577854536310af12ad4cecd4c8debb9934327` (552 bytes). P15 changes only
`default.xbe`. The source stores original 4×4 tiles drawn on 16×16 canvases,
quantised against the Xbox endpoints. No PS2 pixels were read. All 52 cells
had distinct endpoints in three-colour DXT1 mode. The 832 decoded selectors
match the authored tiles across all four builds. Of 734 opaque samples, none
uses index 3. Compared with Xbox stock, 387 transparent samples became opaque
and eight opaque samples became transparent along the new contours. The
reported 383 missing and 124 misindexed samples refer to a different reference
mask. No pixel-for-pixel comparison with that mask was made.

**[C] Anchors.** Instruction alignment and data references in the revision
maps give the following VAs. The generator checks the stock jump, sprite and
filename operands, all 20 names, the RenderWare entries and the tail boundary.

| Site | USA Rev 1 | USA Rev 0 | Europe Rev 1 | Europe Rev 0 |
|---|---|---|---|---|
| CRadar::LoadTextures tail | 0x12B85A | 0x12B8D4 | 0x12B907 | 0x12B7A5 |
| CTxdStore::PopCurrentTxd | 0x265400 | 0x265128 | 0x265314 | 0x265150 |
| RadarBlipSprites | 0x6EB098 | 0x6EAE58 | 0x6EB0F8 | 0x6EAEB8 |
| RadarBlipSpriteFilenames | 0x3C92D8 | 0x3C9098 | 0x3C9338 | 0x3C90F8 |
| RwRasterLock | 0x29F8C0 | 0x29F6C0 | 0x29F8F0 | 0x29F730 |
| RwRasterUnlock | 0x29F6F0 | 0x29F4F0 | 0x29F720 | 0x29F560 |
| XboxRasterExtOff | 0x75D028 | 0x75CDE8 | 0x75D088 | 0x75CE48 |
| P15 entry after P3 | 0x24E360 | 0x24E091 | 0x24E27D | 0x24E0B7 |

**[C] Layout.** P3 retains all 978 executable bytes from v1.6.3. Removing
the trailing fill releases 435 bytes. The five-byte jump enters 121 bytes of
integer code followed by a 269-byte table (20 ID/mask pairs, 52 selector
DWORDs and a terminator). The last 45 bytes retain stock contents. There is
no SSE, padding or 0xCC in P15. Each set bit consumes one word even if a
texture, raster or lock is unavailable. Successful locks use level 0, mode 1
and write only at `base + 8 * block + 4`. The stub unlocks, restores the
general registers and jumps to the original TXD pop. A custom 16×16 DXT1
replacement at the same ID also passes the guard.

**[C] Builds.** P3 and P15 selftests passed for all four revisions, as did
the patcher and mapper selftests. The full P2–P15 set, with P8 on Europe
only, applied to each stock XBE. All outputs are 4,018,176 bytes. Outside
the hook and released tail they match v1.6.3 byte for byte. To reproduce
v1.6.3 use the P3 JSON at `b284c59`. Omitting P15 with the shortened P3
leaves the stock tail instead of the historical fill.

| Edition | Experimental P2–P15 XBE SHA-1 | XeFu game timer (ms) |
|---|---|---|
| USA Rev 1 | `ef4f95a60ef54d78b2dba8b8daf28906f2df483f` | 3230 → 8132 |
| USA Rev 0 | `e39e2c7c9c96f78feaefff8c9c09a9b4c0eee38e` | 3274 → 8000 |
| Europe Rev 1 | `9ec74e56fb418047918158ef6236a29a209aae3e` | 3257 → 7829 |
| Europe Rev 0 | `86719e559b83cf5d3b35e1933af241011e74b814` | 600 → 4572 |

**[C] xemu, USA Rev 1.** Private disc copies used the same Xbox assets with
v1.6.3 (`6a64638fa992a06ec7345dba4dc51f0e84e466a4`) and P15. GDB reads of
all 62 populated slots (2–63) matched the expected textures. Exactly 52
selector words changed in 20 rasters. The remaining blocks, RGB565 endpoints
and 42 other textures matched, including the 256 index bytes and 128 palette
bytes of the HUD2 centre. Idlewood captures cover normal blips and temporary
radar traces arranged for inspection on the minimap and pause map. The traces
were restored. The corrected silhouettes were visible on both displays.

**[C] Heart icon.** Only block 8 of `radar_girlfriend` (slot 21) changed.
The decoded 16×16 texture matched the xemu readback hash. Its opacity mask
is left-right symmetric in all 16 rows. The outline is intact.
In the minimap capture, the left outline
appears lighter than the right against a white road. **[S]** The colour
difference is consistent with filtering at a fractional screen position.

**[C] Persistence and guards.** One uninterrupted run produced identical
texture addresses and hashes at initial load, during New Game, on the street
in Jefferson and after Load Game (Ryder, slot 2). A separate GDB run stopped
at the tail jump and temporarily supplied a null texture, null raster, width
32, height 32 and format bytes 0 and 14 at six different IDs. All six buffers
stayed intact and the other 14 received their intended changes. All eight
general registers including ESP matched at the original TXD pop. The failed
lock path was checked offline only.

**[C] Radiosity.** At noon both builds entered P3 with limit 180, two filter
passes, intensity 35 and one render pass, then returned to 0x24CD82.
With P15, a frozen scene and the inverted P7 switch at 0x5F4B1C set to
0 → 1 → 0 gave mean RGB levels 119.18 → 111.01 → 119.22 over a 1000×460
window crop. Mean absolute channel differences were 8.64 (on/off) and 0.24
(on/repeat). Some separate framebuffer reads timed out with GDB and the
monitor unresponsive. Fresh private boots and window captures completed the
checks. The cause of the timeouts was not established.

**[C] Xenia Edge + XeFu 1.** The four clean XBEs booted through HUD loading
into the airport introduction using a common extracted Xbox asset set.
The timer samples above and changing frames confirm progress past the hook.
Some code pages were unavailable for host readback, including the Europe
Rev 0 tail. Direct verification of all 52 writes was confined to xemu.
On USA Rev 1, separate copies of the four regression saves reached the
opening cutscenes of Ryder, Cleaning the Hood, Catalyst and Robbing Uncle
Sam. Each opened both cutscene assets and advanced for at least 9.6 game
seconds. One transient host memory read during the second save required a retry.

**[C] SpeedFX.** Direct controller sampling failed to spawn the test car.
A separate diagnostic USA Rev 1 copy placed controller and counter helpers
in unused P9 padding, preserving P3, P15 and the SpeedFX renderer. The
Hotring Racer (502) reached 0.8058 and 0.8012 in two acceleration runs.
Both braking phases returned to zero, with cumulative entry/return counters
513/513 and 780/780. These checks cover mission openings and driving on
USA Rev 1. They do not establish full mission completion, original hardware
behaviour or save compatibility across editions.

<a id="p16-rendering"></a>

## 2026-12-23 — P16 lunar cycle prototype

**[C] USA Rev 1.** At 03:40 in weather 0, looking south from Los Santos
airport, the unmodified Xbox executable drew a full moon on days 1, 8,
15, 16, 23 and 31 at MoonSize 3 and 7. The PS2 reference (SLUS-20946
v1.03, CRC 399A49CA, PCSX2 software renderer, TV shader off) showed the
bright side on the right on day 8 and on the left on day 23. The small
remaining arc changes sides between days 15 and 16.

**[C] Implementation.** The stock Xbox sprite already clips both coordinates
and UVs. P16 compacts its argument setup at 0x23BCD4, leaving the call
at 0x23BD5B. The shared dispatch at 0x25B490 checks the caller's return
address against 0x23BD60 and forwards other sprites to 0x263B40. The
helper uses the last 275 bytes of P9 (0x1694AA to 0x1695BD exclusive).
Do not use that range for diagnostic helpers with P16. To reproduce the
P2–P15 baseline use P9 from 5357ecd. Omitting P16 with the shortened P9
leaves original file bytes in place of the old NOPs.

The helper calls the textured Im2D setup at 0x2AB710 and flushes RW at
0x2A0230. It copies four 28-byte vertices and appends UV1 for FVF 0x244.
For day d at 0x55F3E0, u1 = u0/1.7 + 1 - 27d/527 and v1 = v0/1.7.
Stage 1 takes CURRENT colour and the alpha of the existing lunar texture
(0x5C0DF8), with linear filtering and clamped edges. This avoids any
dependence on destination alpha. The direct D3D draw uses primitive 7.
In a controlled xemu comparison primitive 6 produced a gap and double
coverage with the same TL, BL, BR, TR order. Primitive 7 fixed both.

**[C] State checks.** In xemu the stage-1 texture was null while its
palette was still bound. Restore both device bindings, including the
previous palette. For days 8 and 23 at size 7, forcing projected X to
10, 630 and 320 for four draws each gave UV0 edges of 0.457, 0.543
and the full interval respectively. UV1 matched the formula within
1e-6. All 32 stage-1 states, RW and active texture cache entries,
device texture and palette pointers and shader handles matched between
the post-flush snapshot and sprite return. The observed stage-1
TEXCOORDINDEX was already 1. P16 leaves it unchanged.

**[C] Directed gameplay.** All 12 combinations ran on xemu and Xenia
Edge 20261207.1 with XeFu 1 (Vulkan, exit 0) using the same USA Rev 1
P2–P16 XBE. The table estimates bright area as a percentage of day 1
per row, counting G > 125 and B > 110 inside the projected moon ellipse.

| Renderer | Size | 1 | 8 | 15 | 16 | 23 | 31 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Stock Xbox, xemu | 3 and 7 | 100 | 100 | 100 | 100 | 100 | 100 |
| PS2 | 3 | 100 | 56.1 | 8.4 | 8.3 | 53.3 | 100 |
| P16, xemu | 3 | 100 | 57.5 | 9.2 | 9.0 | 53.9 | 100 |
| P16, XeFu | 3 | 100 | 56.4 | 8.0 | 7.7 | 52.6 | 100 |
| PS2 | 7 | 100 | 61.6 | 9.5 | 9.4 | 56.1 | 100 |
| P16, xemu | 7 | 100 | 62.4 | 10.5 | 10.3 | 57.1 | 100 |
| P16, XeFu | 7 | 100 | 59.9 | 8.8 | 8.6 | 53.7 | 100 |

**[S]** The temporal pattern and direction agree. Fence occlusion,
post-processing and sampling differ, so these measurements cannot
establish pixel or brightness equivalence. Dates and sizes were set
directly. Natural rollover and sniper input remain untested.

**[C] Offline.** P9 and P16 self-tests and full builds passed on all
four revisions. Each XBE is 4,018,176 bytes and differs from P2–P15 only
within the three P16 spans. The test disc and extracted vanilla tree
share particle.txd SHA-1 90acecd943d6132733d51df052f95bfc1b698d5a.
Independent asset checks and runtime tests for the other three editions,
and physical hardware tests remain open.

**[C] XeFu edge test.** A second USA Rev 1 run at size 7 turned the
camera from south to headings 2.62 and -2.62 radians and back. Days 8
and 23 retained their mask direction at both horizontal edges. The HUD
remained visible over the moon, the timer advanced, and Xenia exited
with code zero. This was a visual check, without D3D state readback.

<a id="p16-builds"></a>

## 2026-12-23 — P15 and P16 combined builds

These hashes cover the original P15 and P16 combination. For the
development build with the new default blur, use the
[updated XBE hashes](#p2-bilinear-builds).

**[C] Inputs.** Matched each original executable to its known SHA-1.
USA Rev 1 came from an extracted tree. USA Rev 0 and both European
editions came from their own XDVDFS partitions. All four copies of
`models/particle.txd` compared equal byte for byte (185,512 bytes,
SHA-256 `bb8d63956dca812c65e4f7f4e68a607d54117277336a9a0b73e65228d9e576db`).
The four copies of each of `hud.txd` and `hud2.txd` also matched.
For each additional edition, xemu and Xenia Edge ran identical P2–P16
executables with that edition's own game data in private copies.

| Edition | Title ID | Combined XBE SHA-1 | xemu | Xenia Edge + XeFu 1 |
|---|---|---|---|---|
| USA Rev 1 | 545400A3 | `9e371c39f77276316da351259093cc16cfd367d4` | 12/12 | 12/12 |
| USA Rev 0 | 54540082 | `9babee348fdcc597fcece5da8bf9d36814f18d26` | 12/12 | 12/12 |
| Europe Rev 1 | 545400A4 | `bfe07537533e1255bd8c782853bed9e041215164` | 12/12 | 12/12 |
| Europe Rev 0 | 54540086 | `180a7c0033fcee6b580878397b65d8efd4ed3679` | 12/12 | 12/12 |

The USA Rev 1 row summarises the preceding experiment. The remaining
three rows cover the additional editions described below.

**[C] Radar.** On each additional xemu run both patches matched their generated
bytes in guest memory. Before and after the lunar series, all 62 radar
textures matched the expected data, including exactly 52 changed DXT1
selector words across 20 icons. The centre texture and palette matched
stock. Early controller breakpoints timed out during loading and were
retried before sampling. On Xenia Edge 20261207.1 (Vulkan, XeFu 1),
all three runs retained the same 62 texture names across the series,
rendered the HUD and opened the map, then exited with code zero. Some
guest code pages were unavailable for readback. Direct per-block checks
were confined to xemu.

**[C] Moon.** All six runs reached gameplay from a new game. At Los
Santos airport, facing south at 03:40 in weather 0, sampled days 1, 8,
15, 16, 23 and 31 at sizes 3 and 7. Each series showed a full disc at
both ends, more light on the right on day 8 and on the left on day 23,
and a small arc switching sides between days 15 and 16. Using the
bright-area estimate above, the largest differences from USA Rev 1
on the same emulator were 0.7 percentage points in xemu and 0.3 in
XeFu. Against the PS2 reference they were 1.3 and 2.6 respectively.
These are directed samples. Natural date progression, sniper input
and physical consoles remain untested.

<a id="p16-clock"></a>

## 2026-12-23 — P16 clock rollover and sniper input

**[C] USA Rev 1, P2–P16.** xemu and Xenia Edge 20261207.1 with XeFu 1
ran SHA-1 `9e371c39f77276316da351259093cc16cfd367d4`. Private saves
started on January 4 and January 3 respectively. The test set the
initial clock to 23:57 once, left the date and MoonSize untouched and
let the game advance through three midnights. The clock used 1,000 ms
per game minute across midnight and at the morning samples, 50 ms on
the way to morning and 45 ms between morning and late evening. The six
23:59 to 00:00 transitions took 990–1,024 game timer milliseconds.
Each advanced the date by one. This tests the game's rollover logic
with accelerated intervals, without waiting three full days at stock speed.

At 03:40 by the clock in memory (the HUD can lag by a frame), size 3,
weather 0, looking south at Los Santos airport, the bright area decreased
each night and the lit centroid moved right. Using the same threshold
as above, xemu recorded 7,872, 7,138 and 6,299 pixels on days 5–7.
XeFu recorded 23,199, 21,420 and 19,373 on days 4–6. Compare counts
within each renderer because capture dimensions differ.

**[C] Sniper.** The test then held the clock at 03:40 and moved CJ to
the rooftop pickup at (733.433, -1356.470, 23.523) and back to the
airport. Both games supplied weapon 34 with ten rounds. Emulated
controller input operated the scope, aim and trigger. A horizontal shot
below the moon consumed one round and left size 3 unchanged. Eight
aimed shots each spent one round and produced 3 → 4 → 5 → 6 → 7 → 0
→ 1 → 2 → 3, leaving one round. The crescent remained visible at all
eight sizes. The illuminated width ranged from 45 to 206 capture pixels
in xemu and from 84 to 383 in XeFu. The original direction check and
increment at 0x26DFA7 are unchanged. These tests cover USA Rev 1 in
emulation, without a month boundary or physical console run.

<a id="p2-bilinear-builds"></a>

## 2026-12-23 — P2 bilinear quarter- and half-texel samples

**[C] Integrated builds.** A is the P2–P16 build at `0446e19`. All four
SHA-1s matched the [combined builds](#p16-builds) above. B makes
bilinear sampling at +0.25 and +0.50 texel the default on all four
revisions. Only the 504-byte P2 body differs in each full executable.
The 368 bytes of code end in a return followed by 136 NOPs. The table
gives virtual addresses with exclusive end points. The last column is
the SHA-1 of B without any test probes.

| Edition | P2 span | SpeedFX call | P2c helper | P2b start | B, 4,018,176 bytes |
|---|---|---|---|---|---|
| USA Rev 1 | 0x24ECAA–0x24EEA2 | 0x24E9A0 | 0x24F105 | 0x24F114 | `82bdd34782b8bf02f19b10a21fac1bbf7ec3b4ad` |
| USA Rev 0 | 0x24E9DB–0x24EBD3 | 0x24E6D1 | 0x24EE36 | 0x24EE45 | `44a8573c730c26cd0ed861f7c65157ba5bfb3e87` |
| Europe Rev 1 | 0x24EBC7–0x24EDBF | 0x24E8BD | 0x24F022 | 0x24F031 | `69a134f4856391849b6a1b9f52f6076a401a5ba6` |
| Europe Rev 0 | 0x24EA01–0x24EBF9 | 0x24E6F7 | 0x24EE5C | 0x24EE6B | `99bec074a679f957e0f7a13277e8f227c4a287df` |

**[C] Sampling.** The two existing indexed draws use LINEAR. After
packing the vertex colour, each draw copies all four 28-byte vertices
from 0x5C7318 to its own stack frame. Add 1/(d × width) to U and
1/(d × height) to V, with d = 4 then 2. Each pass starts at the
unshifted UVs. The offsets are now fixed independently of the four
`pe_*` fields. P7 still supplies 8 in each field. The x87 loop pops
both increments before drawing and uses no XMM registers. The blend
pairs remain ONE/ZERO and SRCALPHA/ONE. The same tail restores MODULATE,
marks it dirty and restores filtering, depth, raster and blend states. The old blur
call at 0x24CC89 stays disabled. P3, P6b, P7 and the P2b/P2c tail are
byte-identical to A. No external file or extra pass is required.

**[C] Regression checks.** The new P2 self-test failed on the original
point sample on all four targets. After the change, 64 generator checks
and seven tool checks passed. Regeneration matched the four manifests.
Checked stock SHA-1, mapped file spans, Capstone instructions, helper
targets, register saves and restores, stack clean-up, original P1 output,
dependencies and non-overlap. Applying all 16 US or 17 European manifests
gave 45 or 46 writes respectively. Negative controls rejected a missing
P2, a P1 overlap and a wrong input hash. In xemu on all four builds,
the 1024×512 raster gave (+0.25, +0.25) then (+0.50, +0.50) at every
vertex. Checked packed RGBA, the persistent UVs, EBX, ESI, EDI, EBP,
ESP and deferred colour state across the live call.

### Fixed views and camera motion

**[C] Native xemu, USA Rev 1.** Captured 640×480 frames before display
gamma. Paused simulation, set the same camera for each draw and checked
the incoming colours. The Grove Street camera was at (2491, −1656, 18),
yaw 170°, pitch −16°. The lamp-post crop matched the in-memory prototype
in all four views, with zero mean absolute luma difference in
[160,220) × [85,220). At the airport the camera was at (1704, −2471,
15.6), yaw −25°, pitch 10°. The Stretch had a slightly different pose
from the prototype session. Each A/B pair shares one pose.

The table reports the RMS of the largest absolute 8-bit luma changes
between adjacent rows along the lamp post and eave, or between adjacent
columns along the roof. Lower scores indicate softer steps. Reduced
contrast can also lower the score.

| Feature | Weather | Time | A | B | Change |
|---|---:|---:|---:|---:|---:|
| Lamp post | 0 | 12:00 | 33.63 | 26.08 | −22.4% |
| Lamp post | 0 | 19:00 | 43.38 | 27.81 | −35.9% |
| Eave | 0 | 19:00 | 56.30 | 37.35 | −33.7% |
| Lamp post | 2 | 20:00 | 52.49 | 33.39 | −36.4% |
| Lamp post | 9 | 12:00 | 53.31 | 33.39 | −37.4% |
| Stretch roof | 0 | 12:00 | 31.19 | 24.45 | −21.6% |
| Stretch roof | 0 | 19:00 | 46.54 | 30.61 | −34.2% |
| Stretch roof | 0 | 00:00 | 15.13 | 11.17 | −26.2% |

**[C] Detail and motion.** Across 21 views from 169.90° to 170.10°
in 0.01° steps, the RMS difference between adjacent views in a band
extending five pixels either side of the lamp post fell from 8.42 to
5.87. In the four Grove Street views horizontal RMS contrast fell
3.1–14.9% in the window crop and 10.6–30.7% in the palm crop
[345,440) × [170,225). For a daylight wire at rows 32–73, the RMS
deviation of its weighted centre from a straight line changed from
0.197 to 0.193 pixel. Mean peak contrast above the local threshold
fell from 93.6 to 89.6. The absolute change in mean central RGB stayed
below 0.19/255 per channel in all seven fixed views. The health sample
matched exactly and the clock differed by at most one level. Luma
differences between the last two columns and between the last two rows
fell in all seven pairs on the unscaled path.

### SpeedFX and issue #3

**[C] Driving.** Used private copies of the games and storage. Spawned
a Hotring Racer (502) via controller input. Staged two opposing runs at
Los Santos International, weather 0 at 20:00, camera mode 3. Repositioned
the stopped car between runs at x = 1380 or 1836, y = −2493. The virtual
controller accelerated, steered, moved the camera and braked. The game
supplied the speed, gate and camera response throughout each run.
The force-max byte stayed clear at the sampled points. Each build
started below threshold, crossed all seven bands from 0.60 through
1.00, sustained the effect and stopped refreshing on deceleration,
twice. The second run included a shallow turn and a camera orbit.

**[C] Execution evidence.** xemu booted B and checked its live code.
Switched the complete P2 span at ColourFilter entry for A and checked
its hash, then restored B. Traced the argument at 0x24CC60 and, on
active frames, entry to 0x24F105 with return address 0x24E9A5, COPY
at 0x24BB7B with return address 0x24F10A, SETUP at 0x24C268 and return
to 0x24CC65. The old freeze address 0x24F10A is the instruction after
the COPY call. The helper still **starts at 0x24F105**.

Xenia Edge 20261207.1 (Vulkan, XeFu 1) ran separate diagnostic copies
of A and B. One probe supplied controller input. The other counted
SETUP calls only with the SpeedFX return address, after COPY returned,
and recorded the input float. Both probes used spare code space outside
P2. Checked that P2, P2b and P2c matched the clean builds byte for byte.
After braking, counters stayed flat for another 40 controller polls.
The clean B executables also booted separately on all four revisions
with advancing game time. Those boots establish compatibility through
gameplay entry. The XeFu driving counts below come from the probes.

**[C] Measurements.** Counts are refreshes on the outbound/return
legs. The last two columns give the peak SpeedFX argument and active
iterations per wall-clock second for A and B. During intervals where
the counter advanced, counted traced game iterations in xemu and
controller polls in XeFu. Neither measure gives GPU frame time.

| Environment | Edition | A counts | B counts | Peak A / B | Active Hz A / B |
|---|---|---:|---:|---:|---:|
| xemu | USA Rev 1 | 300/251 | 302/251 | 1.101 / 1.101 | 29.71 / 29.73 |
| XeFu 1 | USA Rev 1 | 245/214 | 252/217 | 1.095 / 1.097 | 27.80 / 28.93 |
| xemu | USA Rev 0 | 291/242 | 293/242 | 1.100 / 1.100 | 29.72 / 29.69 |
| XeFu 1 | USA Rev 0 | 252/217 | 254/216 | 1.099 / 1.100 | 28.98 / 28.84 |
| xemu | Europe Rev 1 | 306/252 | 310/253 | 1.101 / 1.101 | 29.63 / 29.55 |
| XeFu 1 | Europe Rev 1 | 259/221 | 262/218 | 1.098 / 1.101 | 29.80 / 29.63 |
| xemu | Europe Rev 0 | 303/251 | 303/252 | 1.101 / 1.101 | 29.69 / 29.69 |
| XeFu 1 | Europe Rev 0 | 257/218 | 258/218 | 1.101 / 1.099 | 29.14 / 29.54 |

All 32 legs completed. The first observed active inputs ranged from
0.6001 to 0.6122. Each active interval lasted 7.16–10.41 seconds of
wall time. The return runs reached 2.64–4.02° of heading change. The
counter totals were 4,079 in A and 4,101 in B. At onset, high speed
and maximum on the outbound leg, the largest absolute A/B saturation
gap in the sky was 0.108 percentage point in xemu and 0.007 in XeFu.
Used the mean RGB statistic from issue #3 in [320,470) × [65,120)
after resizing the game area to 640×480. Compare within each emulator.
The camera had different angles early in the run and during turns.

**[C] Directed sweep, separate from driving.** Froze the lamp-post
view at 19:00 in xemu USA Rev 1. Set the gate and input for one frame
at a time, restoring them after the original renderer returned. The
RMS step scores in order (off, 0.60, 0.70, 0.80, 0.90, 0.93, 0.96,
1.00, off) were 43.38, 37.15, 31.92, 27.20, 27.20, 23.55, 23.58,
20.37, 43.38 in A and 27.81, 23.51, 20.15, 17.17, 17.17, 15.11,
15.13, 12.89, 27.81 in B. The reductions at maximum were 53.0% and
53.7%. At maximum, window contrast fell from 11.71 in A to 10.71 in B
(−8.5%). Saturation in [385,575) × [290,440) went from 38.07% to
36.72% in A and from 38.09% to 36.79% in B. The largest A/B difference
across the sweep was 0.093 percentage point. Both final off frames
matched their respective starting frames pixel for pixel.

**[C] Issue #3 view, 20:00.** Returned to Grove Street on foot at
(2488.2, −1665.5, 13.34), weather 0, in a separate USA Rev 1 xemu boot.
Repeated off → maximum → off → maximum → off using the pavement and
horizontal luma regions defined in issue #3. Measured after eight
draws per state. Mean saturation changed by less than 0.001 percentage
point in A and by +0.0082 in B. Mean absolute horizontal steps fell
37.7% and 37.0% respectively. This confirms that SpeedFX was visible
while pavement colour held.

**[C] Isolated timing.** In that frozen scene ran ABBA then BAAB,
discarding five warm-up draws per block and timing 75, for 300 draws
per build per state. Measured 30.01 / 30.00 Hz with SpeedFX off and
29.99 / 29.97 Hz at maximum. These capped rates include debugger
overhead and cannot quantify remaining GPU headroom.

**[C] Test limitations.** Discarded earlier XeFu probe layouts that
failed during boot or input polling. One such layout also failed on A.
The final diagnostic hooks used the 60 spare bytes at the end of the
P12 allocation. No probes are in the manifests or final XBEs. Switched
to window captures for driving after debugger framebuffer read timeouts.
Re-ran the US and Europe Rev 0 xemu pairs after large timing variation
with concurrent emulators. The USA Rev 0 rate over both full runs
changed from 27.98/24.26 Hz under load to 29.65/29.70 Hz in isolation.
Some window captures include different game messages or a shader
compilation notice. Matched framebuffer comparisons use the fixed views.

**[S] Interpretation.** The refreshed copy still carries the filtered
colours. The SpeedFX progression and displaced edges are present in
both builds. No new double image, lingering trail, first-activation
freeze or consistent throughput loss was apparent in these tests.
The HUD, radar, text, pause menu and map remained legible. Lighting and
radiosity looked consistent in matched views. Foliage and fine texture
lose contrast, especially when the first pass carries more weight.
The smaller steps do not recover missing detail in wires.

**[H] Open questions.** Long drives with tighter bends, internally
scaled rendering and frame pacing on an original Xbox or Xbox 360
remain untested. These short emulator runs cannot rule out rare stalls
or establish the preferred amount of softening.

## 2026-12-24 — P16 across month boundaries

**[C] USA Rev 1, build B above.** xemu and Xenia Edge 20261207.1
with XeFu 1 each passed all 12 month changes, including December to
January. Each case set the starting date and sampled the moon at
03:40, then set the time to 23:58. The game advanced through midnight
at 1,000 ms per game minute. The test observed 23:59 and 00:00
986–1,040 game timer milliseconds apart, then set only the time to
03:39 for the next 03:40 sample. All 24 transitions reached day 1
of the expected month. MoonSize stayed at 3.

**[C] Stock calendar.** The clock increments the day at `0xEBD86`
and rolls over on equality as well as overflow at `0xEBDC9`–`0xEBDDE`.
The clock code and month table at `0x3C60AC` match stock. In this
midnight path, February ends on day 28, April, June, September and
November on day 29, and the other months on day 30. The direct
day 31 rendering test therefore covers a different case.

Bright pixels at Los Santos airport, weather 0, using the P16 threshold
above and the same view within each emulator:

| Sample | xemu | XeFu 1 |
|---|---:|---:|
| Last day, February | 9,065 | 24,753 |
| Last day, months ending on day 29 | 9,469 | 25,880 |
| Last day, months ending on day 30 | 9,541 | 26,122 |
| First day, every month | 9,540 | 26,129 |

February showed the largest visible change. After December rolled over,
three further midnights with only time adjustments took January from
day 1 to day 4. Bright area continued to decrease on days 2–4
(9,466, 9,082 and 8,521 pixels in xemu, 25,892, 24,804 and 23,232
in XeFu). This run covers directed
emulator tests on one revision. It does not cover physical hardware,
save-related time jumps or uninterrupted months of gameplay.

### PS2 reference for the same 12 boundaries

**[C] PCSX2 2.9.254, USA v1.03, SLUS-20946, CRC 399A49CA.**
The live clock code at `0x22CF70`–`0x22CFFF` and the 12 month
lengths at `0x5F9B28` matched the original ELF. The game increments
the day at `0x22CF84` and compares it with the table at `0x22CFD0`.
Equality advances the month, as on Xbox.

Each case started on the penultimate day (month `0x66B7A4`, day
`0x66B7A8`). The test set the time and weather but left the date alone. The game
advanced through both midnights at 1,000 ms per game minute with
the original controller call restored. All 12 last days and all 12
first days matched Xbox, including 30 December to 1 January.

At 03:40, size 3, the last night of February had 94.9% of the next
morning's bright area (8,985/9,470 pixels), compared with 95.0% in
xemu and 94.7% in XeFu. Day 29 measured 99.1–99.2% and day 30
rounded to 100.0% on PS2. January days 1–4 measured 9,425, 9,316,
8,896 and 8,324 pixels in the same view after the December rollover.

The initial run showed weather changes and a mixed clock read.
The repeat checked weather 0 at each capture and required two
matching clock reads. A hospital respawn interrupted the series.
November and December were repeated at the airport, as was January
after a 0.5% variation on day 30. Counts use the day 1 reference
for each camera position. These are directed emulator observations.

<a id="v170-hardware"></a>

## 2026-12-24 — v1.7.0 on original Xbox hardware (USA Rev 0)

**[C]** The maintainer tested the moon (P16), radar blips (P15) and
bilinear blur (P2) on an original Xbox and reported no issues with
any of the three. The installed USA Rev 0 executable (Title ID
`54540082`) matched the development build from `25c7718` on FTP
readback (SHA-1 `44a8573c730c26cd0ed861f7c65157ba5bfb3e87`).

## 2026-12-24 — v1.7.0 on Xbox 360 hardware (USA Rev 1)

**[C]** The maintainer tested the moon (P16), radar blips (P15) and
bilinear blur (P2) on an Xbox 360 via backwards compatibility and
reported no issues with any of the three. The installed USA Rev 1
executable (Title ID `545400A3`) matched the development build from
`25c7718` on FTP readback (SHA-1 `82bdd34782b8bf02f19b10a21fac1bbf7ec3b4ad`).

<a id="v170-package"></a>

## 2026-12-24 — v1.7.0 package verification

**[C]** All four executables match the P2 bilinear build B hashes.
The two USA executables also match the files tested on hardware.
All 72 self-test runs passed.

| Revision | XBE | XISO and full ISO |
|---|---|---|
| USA Rev 1 | Original | Original XBE with synthetic data elsewhere |
| USA Rev 0 | Original | Original disc and its game partition |
| Europe Rev 1 | Original | Original disc and its game partition |
| Europe Rev 0 | Original | Original disc and its game partition |

All 12 deltas decoded with xdelta3. Each output matched its expected
contents byte for byte. Only `default.xbe` changed. For USA Rev 1 the
test also reproduced both v1.6.3 disc patches byte for byte. An original
USA Rev 1 disc image remains unverified.

The ZIP contains the 12 patches, two Python files and two guides.
On all four revisions the installer preserved backups, recognised a
second run and refused older builds and mismatched patches. Restoring
the original allowed an upgrade from v1.6.3 and a rollback. Separate
small XDVDFS fixtures covered in-place ISO and XISO installation.

**Archive SHA-256** for `SA-PS2Atmosphere-v1.7.0.zip`

`6fe1e71e0b180c81b902b23bd4b42b6de92378583d9dd7c58c086e682cc5c579`

## 2026-12-27 — Rider shadows on bicycles and motorbikes (issue #9)

**[C] PS2 USA v1.03, PCSX2.** The pedestrian draw path calls EE
`0x115190` at `0x19A978`. After the visibility test, `0x1151AC` checks
bit 0 of ped +0x4A5. When set, only states 58 and 61 at +0x568 can
continue to the strength check and the call to `0x115200`. This test
precedes the player check at `0x115320`. It reads neither the vehicle
class nor the seat. A vehicle pointer alone is insufficient. After CJ
dismounted, +0x5CC still pointed to the bike and the flag had cleared.

**[C] Live observations.** Recorded the dynamic queue before drawing,
checked static projections separately and traced the queue count across
the PS2 pedestrian call. Riding state was 50. The Xbox reference was
v1.7.0 USA Rev 1 in xemu. All experimental changes were in guest RAM.

| Case | PS2 | Xbox v1.7.0 → test → restored |
|---|---|---|
| CJ on BMX 481 and NRG-500 522, 08:00 | Pedestrian shadow on foot, absent while riding, back on foot | For each vehicle, rider submissions 1 → 0 → 1. The bike projection stayed at 127 |
| Police officer 284 driving 523 | No pedestrian submission from the driver | Driver intensity 105 → absent → 105. The motorbike and CJ on foot stayed at 236 |
| Sweet & Kendl, NPCs 290, 292 and 299 on BMXs | No rider submissions. Four bike projections and CJ on foot | All three rider maps released and recovered. Two visible queue entries → zero → two. Four bike projections and CJ on foot stayed at 126 |

**[C] Controls.** Bypassing the PS2 in-vehicle rejection in the mission
added pedestrian entries for 290 and 299. Restoring it removed both.
Substituting only the state read at `0x1151BC` admitted the same two at
58 and 61, and neither at 0, 50 or 59. Model 292 did not submit even
with the rejection bypassed. These were directed state tests.

**[C] Xbox cause and trial.** The high-quality pedestrian path tests
the in-vehicle flag at `0x174168` (ped +0x46D bit 0), follows +0x58C
and reads vehicle class +0x594. Classes 10, 9 and 2 explicitly restore
shadow eligibility. For 10 and 9 only, redirecting the two short
conditional branches past the assignment left the flag clear. This
changes two displacement bytes. It preserves the quad branch, the
separate task checks, P10 and P14. The manager at `0x250501` then
retires the unrefreshed map by three points per update. During BMX
mounting the first flagged sample had weight 97 and the 34th had no
map. On dismount the first unflagged sample had weight 3 and the map
returned to 100. PS2 gates submissions immediately.

**[C] Static mapping.** `Map.port` resolved the sites from stock images.
The two branches were unchanged in all four v1.7.0 executables. Addresses
refer to instruction starts.

| Revision | Bicycle branch | Motorbike branch | Current target | Trial target |
|---|---|---|---|---|
| USA Rev 1 | `0x174187` | `0x17418C` | `0x174193` | `0x174197` |
| USA Rev 0 | `0x174097` | `0x17409C` | `0x1740A3` | `0x1740A7` |
| Europe Rev 1 | `0x1740B1` | `0x1740B6` | `0x1740BD` | `0x1740C1` |
| Europe Rev 0 | `0x174060` | `0x174065` | `0x17406C` | `0x174070` |

**[S]** A pillion passenger with the same flag should follow the same
rule. Traffic sampling found car passengers only. The first trial left
the passenger case, forced dismounts and the separate task and override
paths at `0x174199` and `0x174200` open. The P17 tests below cover the
fade and a pillion passenger. No packaged build, XeFu or hardware test
for this first trial.

<a id="p17-rider-shadows"></a>

## 2026-12-27 — P17 immediate rider shadows (issue #9)

**[C] Cause and change.** The two-branch trial above stopped refreshing
the map and triggered the Xbox manager's 34-update fade. P17 leaves the
manager and the original refresh decisions intact. It skips the
individual shadow submission in `0x251B6B` while the pedestrian is riding.
The map can still occupy a slot, just as in v1.7.0. P14 continues to
project the vehicle shadow.

In USA Rev 1 the type branch at `0x251BA2` sends non-pedestrians straight
to the new camera block. After the bone lookup, `0x251BB9` checks the
in-vehicle bit, state at +0x530, vehicle pointer and class. Classes 9
and 10 return through `0x251E15` unless the state is 58 or 61. The code
fits by loading the camera position once and squaring each XY difference
with scalar SSE. The matrix fallback and stock distance comparison at
`0x251C22` remain in effect. The two edits cover 107 bytes in place.

**[C] xemu, USA Rev 1.** Captured 106 consecutive draws per transition
at `0x252041` with the clock set to 08:00. In the first trial CJ still
submitted at 123 on the first mounted frame and at 3 on the first frame
back on foot. The same regression check passed with P17 on the BMX and
NRG-500. Frame indices below start at zero in each trace.

| Vehicle | First mounted frame | First frame back on foot | Rider intensity at each change |
|---|---:|---:|---|
| BMX 481 | 60 | 18 | 127 → absent, absent → 127 |
| NRG-500 522 | 59 | 30 | 127 → absent, absent → 127 |

The bike projection remained at 127 while CJ was mounted. The brief dip
in map weight before mounting (100 → 82 → 100 on the BMX) also occurred
in the earlier trial, while the in-vehicle bit was still clear. In
*Sweet & Kendl* we followed the four bikes across both shadow queues.
Models 290, 292 and 299 kept their maps but made no separate submission
while mounted. CJ retained his on-foot shadow. Directed substitutions
limited to the submission call kept states 58 and 61 eligible and
preserved classes 1, 2 and 11.

**[C] Xenia Edge 20261207.1, Vulkan, XeFu 1, USA Rev 1.** Two boots of
the unmodified P17 development build reached the alley BMX. Sampled
the live queue against the game frame counter at `0x56B994`. The first
mounted frames (698 and 719) had the bike at 127 and no CJ entry. The
first frames back on foot (763 and 974) restored CJ at 127. Map weight
was 100 on both sides of each switch. These measurements used live
polling. Input retries preceded the second dismount.

**[C] XeFu motorbike control.** The emulator could not read the spawn
operand during live setup and three visits to parking locations yielded
no usable motorbike. A separate diagnostic XBE changed only the Stretch
cheat's model argument at `0x3A2FC` from 409 to 522. P17 matched the
development build in memory before and after the ride. The 140-frame
mount trace switched at frame 1103 (127 → absent) and the 139-frame
dismount trace at 1279 (absent → 127). Both the BMX and NRG-500 retained
their own projection at 127. The diagnostic XBE is for testing only.

**[C] Pillion passenger, xbased, USA Rev 1.** The maintainer rode a
PCJ-600 with a passenger and confirmed visually that P17 suppressed the
separate rider and passenger shadows while keeping the motorbike shadow.
This was a visual check during the ride. No frame timings were recorded
for the passenger. The test XBE differed from the P17 development build
only in the Stretch cheat's model argument at `0x3A2FC` (409 to 461).
P17 itself leaves the cheat unchanged.

**[C] Offline checks.** Rebuilt the four v1.7.0 baselines byte for byte.
Each P17 self-test passed. Applying P17 first or last gave identical
4,018,176-byte outputs with all v1.7.0 patches included.

| Revision | P17 development XBE SHA-1 |
|---|---|
| USA Rev 1 | `1c5d050121f28f3b0a9fc51b16ce5e939c2cf0b6` |
| USA Rev 0 | `2e29e580cac10c7bde9ade85a9ede87e57cb2e9d` |
| Europe Rev 1 | `b156f8d30fa3605598bd24749f86d935f3261d77` |
| Europe Rev 0 | `81ae648723fba1c91c9af87a33ac2159329038b9` |

**[C] Release comparison, xemu, USA Rev 1.** At 08:00, we held the
camera and CJ’s BMX in place. We switched the shadow submission code
in memory from v1.7.0 to the v1.7.1 bytes and back. The rider entry
went from 127 to absent and back to 127. The bike stayed at 127.
The [comparison](media/rider_shadows.png) shows the first two states.

<a id="v171-hardware"></a>

## 2026-12-27 — v1.7.1 on Xbox 360 hardware (USA Rev 1)

**[C]** The maintainer tested P17 on an Xbox 360 via backwards
compatibility and reported no issues. The installed USA Rev 1 XBE
(Title ID `545400A3`) matched the build from `71b9ed7` on FTP readback
(SHA-1 `1c5d050121f28f3b0a9fc51b16ce5e939c2cf0b6`). It retained the
original Stretch cheat. The passenger test above took place in xbased.

**[C] Emulator checks on the other three revisions.** USA Rev 0 and
both European executables reached the opening alley in xemu and Xenia
Edge 20261207.1 with XeFu 1 on Vulkan. All three used USA Rev 1 game
data. Both P17 edits matched the release executables in memory. The
first USA Rev 0 XeFu run checked the frame counter during loading. A
second run waited for the game to start and reached the alley. The
first Europe Rev 0 xemu session lost its debugger connection during
loading. The repeat used the same XBE.

**Limits.** The rider and passenger tests used USA Rev 1. The other
revisions received startup checks only in emulation. Forced dismounts,
shadow map slot exhaustion and original Xbox hardware remain untested
for P17.

<a id="v171-package"></a>

## 2026-12-27 — v1.7.1 package verification

**[C]** All 76 self-test runs passed. Each executable matches the
corresponding P17 development build above. Only the two P17 edits
differ from v1.7.0. The USA Rev 1 executable matches the Xbox 360
readback, including the original Stretch cheat.

| Revision | XBE | XISO and full ISO |
|---|---|---|
| USA Rev 1 | Original | Original XBE with synthetic data elsewhere |
| USA Rev 0 | Original | Original disc and its game partition |
| Europe Rev 1 | Original | Original disc and its game partition |
| Europe Rev 0 | Original | Original disc and its game partition |

All 12 patches decoded with xdelta3. Each output matched the expected
file byte for byte. Only `default.xbe` changed. For USA Rev 1 the test
also reproduced the v1.7.0 ISO and XISO patches exactly. An original
USA Rev 1 disc image remains unverified.

The ZIP contains 12 patches, two Python files and two guides. On all
four revisions the installer preserved existing backups, recognised a
second run and refused older builds, unknown inputs and mismatched
patches. Restoring the original allowed an upgrade from v1.7.0 and a
rollback. Small XDVDFS fixtures covered in-place ISO and XISO installation.

**Archive SHA-256** for `SA-PS2Atmosphere-v1.7.1.zip`

`7f8b74c69f6abaa1ab715af3e00d6df629ae8c69679fc740bb9895e5b7e4d067`

<p align="center">
  <img src="docs/media/banner.jpg" alt="PS2 Atmosphere: the same Grove Street frame, original Xbox on the left, patched on the right" width="100%">
</p>

<h3 align="center">The orange haze is back.</h3>

<p align="center">
  A binary patch that gives the original-Xbox <i>GTA: San Andreas</i> the look of the PS2 version<br>
  with Xbox textures, longer draw distance and 480p output.
</p>

<p align="center">
  <a href="https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/releases/latest"><img src="https://img.shields.io/github/v/release/SalustLab/GTA_SA_XboxPS2Atmosphere?label=release&color=FFC440" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/platform-original%20Xbox-107C10?logo=xbox&logoColor=white" alt="Platform: original Xbox">
  <img src="https://img.shields.io/badge/game-GTA%20SA%20%C2%B7%20USA%20%2F%20Europe%20Rev%200%20%2F%20Rev%201-F28C28" alt="Game: GTA San Andreas USA / Europe Rev 0 / Rev 1">
  <img src="https://img.shields.io/badge/runs%20on-xemu%20%7C%20softmod-4c8dff" alt="Runs on xemu or a softmodded console">
  <img src="https://img.shields.io/badge/game%20files-none%20included-2ea44f" alt="No game files included">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/SalustLab/GTA_SA_XboxPS2Atmosphere?color=blue" alt="MIT license"></a>
  <a href="https://ko-fi.com/salustlab"><img src="https://img.shields.io/badge/Ko--fi-support-ff5e5b?logo=ko-fi&logoColor=white" alt="Support on Ko-fi"></a>
</p>

<p align="center">
  <b><a href="https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/releases/latest">Download</a></b> ·
  <a href="#why-this-exists">Why this exists</a> ·
  <a href="#see-it">See it</a> ·
  <a href="#install">Install</a> ·
  <a href="#compatibility">Compatibility</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#known-limits">Known limits</a> ·
  <a href="#for-tinkerers">For tinkerers</a> ·
  <a href="#credits">Credits</a> ·
  <a href="#support">Support</a>
</p>

---

## Why this exists

I missed the orange haze over Los Santos at sunset and the glow on the walls at noon. I also liked the sharper textures and longer view down the street on Xbox.

Both games use exactly the same `timecyc.dat`. The difference is in how they draw the scene. I changed the Xbox renderer in `default.xbe` so you can keep the original game files and your saves.

## See it

### Grove Street through the day

<p align="center">
  <img src="docs/media/compare_grove.jpg" alt="Grove Street at 12:00, 19:00 and 00:00: PS2, original Xbox, Xbox with the patch" width="100%">
  <br><sub>Grove Street, same spot, same weather, clock frozen. Left to right: <b>PS2</b> · <b>Xbox original</b> · <b>Xbox + PS2 Atmosphere</b>.</sub>
</p>

Watch the same frame switch between the original Xbox game and the patch.

| Noon | Golden hour | Midnight |
|:---:|:---:|:---:|
| ![Grove Street at noon](docs/media/flip_grove_1200.webp) | ![Grove Street at sunset](docs/media/flip_grove_1900.webp) | ![Grove Street at midnight](docs/media/flip_grove_0000.webp) |

### Foliage

Look at the tips of the palm fronds in Glen Park. The Xbox alpha test cuts away the fine leaves. The PS2 test keeps them visible. [Watch the close-up](docs/media/flip_palms.webp).

![Glen Park palms on PS2, original Xbox and patched Xbox, with close-ups of the leaves.](docs/media/compare_palms.jpg)

### Vehicle lighting and reflections

The Stretch picks up the colour of the sky. On the Romero, watch the strip of light along the rear quarter. The patch uses PS2 lighting for the paint and keeps the way reflections move with the Xbox camera.

![Stretch and Romero at noon on Grove Street. Original Xbox, PS2 and patched Xbox from left to right.](docs/media/vehicle_reflections.png)

The Xbox shots are from xbased and the PS2 reference is from PCSX2. You can also compare the shaded side of the Camper [before](docs/media/vehicle_lighting_before.png) and [after the lighting fix](docs/media/vehicle_lighting_after.png).

### Vehicle shadows

Look below the rear door of the Stretch. On the right, the shadow fades into the tarmac instead of ending in a straight line. Both shots show the same view at noon in xemu.

![The Stretch with a sharp Xbox stencil shadow on the left and a softer projected shadow on the right.](docs/media/vehicle_projection.png)

The Xbox game still has the PS2 shadow textures and the code to project them onto the ground. I switched the projector back on for cars, motorbikes, BMX bikes, trailers, helicopters and planes. The game still sets the shadow strength according to the time of day and weather.

Look just ahead of the BMX’s front wheel. On Xbox, CJ’s separate shadow made him look as though he was floating. As on PS2, only the bike casts a shadow while you ride, even with a passenger. Your own shadow returns as soon as you get off.

![CJ on a BMX in xemu. The separate shadow beside the bike disappears on the right.](docs/media/rider_shadows.png)

### Moon phases

The moon changes with the in-game date, just as it does on PS2. These three shots show the same patch of sky at 03:40. You can still shoot the moon with the sniper rifle to change its size.

![The full moon on day 1 and opposite crescents on days 8 and 23 in xemu.](docs/media/moon_phases.png)

### Radar blips

Look at the tip of the pizza slice and the outline of the T-shirt in the top row. The patch repairs 20 icons on the minimap and pause map as the game loads them. The original texture files stay untouched.

![Enlarged pause map in xemu showing the original Xbox radar blips on the left and the repaired icons on the right.](docs/media/radar_blips.png)

## What changes, what stays

<table>
<tr>
<td width="50%" valign="top">

**What you get from the PS2**
- The colour filter: the warm orange (or green, or grey) grade from `timecyc.dat`, at full strength
- Vehicle lighting and highlights tuned per material
- Textured shadows under most vehicles
- A darker [shadow under CJ](docs/media/character_shadows.png) that follows his movements on foot
- A [softer edge on lamp posts and rooftops](docs/media/bilinear_blur.png) from the colour filter
- Moon phases tied to the in-game date
- The radiosity glow on bright surfaces
- PS2 building lighting: stronger ambient light, softer baked light
- Full, continuous foliage, palm fronds and power lines
- A neutral display gamma at the default brightness

</td>
<td width="50%" valign="top">

**What you keep from the Xbox**
- The original strength of scenery shadows
- DXT textures
- Longer draw distance (LODs)
- 480p output
- The way reflections move with the Xbox camera
- Your saves: the patch doesn't touch them

</td>
</tr>
</table>

## Install

You need **your own** copy of GTA San Andreas, **USA** or **Europe**, either revision:

| Version | Original `default.xbe` SHA1 |
|---|---|
| USA Rev 1 (Platinum Hits / *The Trilogy*) | `10EFB868F13D6944AA6684A52CAC5156393F14C5` |
| USA Rev 0 (original release) | `1CEAE5BE753B3675CE8C5C79D7F496DFC0AD597D` |
| Europe Rev 1 | `F0ED7D693C5B9B579FFEF38CF40AE0EFAE6A71D3` |
| Europe Rev 0 (original release) | `7A424B08E79A4FEBA39EC8ACF2168C6C94BC0B5A` |

 The whole mod is one file: only `default.xbe` changes, and `stream.ini` and everything else stay untouched.

**With any xdelta GUI (easiest):**

1. Unzip **`SA-PS2Atmosphere-v1.7.1.zip`** from [Releases](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/releases).
2. Open your xdelta patcher (Delta Patcher, xdelta UI, any of them) and pick the patch that matches your file:

   | Your file | Patch (in your version's folder: `GTA SA (USA) Rev 1`, `GTA SA (USA) Rev 0`, `GTA SA (Europe) Rev 1` or `GTA SA (Europe) Rev 0`) |
   |---|---|
   | `default.xbe` from a game folder | `default.xbe.xdelta` |
   | Full game ISO (7,825,162,240 bytes) | `iso.xdelta` |
   | XISO of the game partition (7,419,363,328 bytes, boots in xemu) | `xiso.xdelta` |

   The ISO patches are made for the Redump dumps. Not sure which version you have? The Redump names are `Grand Theft Auto - San Andreas (USA) (En,Es) (Rev 1)`, `… (USA) (En,Es)` (Rev 0), `… (Europe) (En,Fr,De,Es,It) (Rev 1)` and `… (Europe) (En,Fr,De,Es,It)` (Rev 0). Or use the script below, which picks the right patch by itself.

3. Apply. Keep the original somewhere safe. The wrong file is rejected with *"checksum mismatch"*.

**With the script (it also patches ISO images in place):** drop [`xdelta3.exe`](https://github.com/jmacd/xdelta-gpl/releases) next to `apply_patch.py` and point the script at your game folder or `.iso` / `.xiso`:

```
py apply_patch.py "D:\Games\GTA San Andreas"
py apply_patch.py "D:\xemu\GTA San Andreas.iso"
```

The script identifies your original `default.xbe` by SHA1 and verifies the patched file's size and SHA1 before writing to the game. It saves a `.bak` first (a full copy for a disc image) and preserves any existing backup.

Upgrading from v1.7.0 or earlier, including the withdrawn v1.5.1? Restore your original `default.xbe` or image before applying v1.7.1. See the [installation guide and checksums](release/README.md).

> [!TIP]
> Keep **Brightness** at its default. Saves remember their own brightness, so hit *restore defaults* in the Display menu once. The neutral gamma is calibrated for that setting.

## Compatibility

Both USA revisions and both European revisions are supported. The European patch also removes the console region check.

| Setup | What I tested |
|---|---|
| [xemu](https://xemu.app) and Xenia Edge with XeFu 1 | All four v1.7.1 executables with USA Rev 1 game data |
| [xbased](https://github.com/crazyriddler/xbased) | USA Rev 1 with a passenger on a PCJ-600 |
| Xbox 360 with XeFu | [USA Rev 1 with v1.7.1](docs/findings.md#v171-hardware) |
| Original Xbox | USA Rev 0 with v1.7.0 |

I tested the rider fix on a BMX and an NRG-500 with USA Rev 1. The other three executables reached the opening alley in both emulators. See the [test notes](docs/findings.md#p17-rider-shadows) for the passenger check and frame timings.

An unmodified console won't boot the patched XBE. The installer checks the original executable against the four hashes above.

I checked the ISO and XISO patches against original disc images for USA Rev 0 and both European revisions. For USA Rev 1 I used the original XBE with synthetic data for the rest of the disc.

## How it works

The patches change code and constants in place, so the XBE stays the same size. The diagram shows the main rendering passes.

```mermaid
flowchart LR
    A["3D world<br/>P16 · moon phases<br/>P17 · rider shadows"] --> B["Building pipe<br/>P4 · PS2 lighting<br/>P6b · PS2 alpha test"]
    A --> V["Vehicles<br/>P9 · hybrid reflections<br/>P14 · textured shadows<br/>P12 · stencil fallback"]
    V --> C
    B --> C["PostFX<br/>P2 · colour filter + soft blur"]
    C --> D["P3 · radiosity glow"]
    D --> E["HUD<br/>P15 · radar icons"]
    E --> F["Display<br/>P5 · neutral gamma"]
```

| Patch | What it does | How I checked it |
|---|---|---|
| **P2** | PS2 colour filter with bilinear samples at +0.25 and +0.50 texel. Disables the original Xbox blur pass | [Compared edges and motion in xemu and XeFu](docs/findings.md#p2-bilinear-builds) |
| **P2b** | Gives the blur a valid sample beyond the last row and column | Reproduced the border lines in xemu and checked the fix |
| **P2c** | Copies the filtered frame before SpeedFX draws | High-speed blur kept its colour on Xbox 360 |
| **P9** | Clamps negative diffuse light to zero so it cannot cancel ambient light and highlights. Keeps Xbox camera-space reflections | Isolated the reflection maps, specular highlights and diffuse lighting on a white Stretch in xemu |
| **P10** (#5) | Raises the `MakeGradientRaster` shadow opacity range from 64–128 to 128–255 | Verified on CJ. His shadow still follows his movements |
| **P11** (#4) | Restores white material RGB on the police bribe star (model 1247) each time it loads, keeping its original alpha | Verified in xemu and XeFu 1 on Xenia Edge. Body armour kept its original colour on the same pipeline |
| **P12** (#5, #6) | For vehicles that still use the Xbox stencil, shadows use 50/256 on bodywork and 224/256 on the road. Scenery stays at 50/256 | Checked the Vortex in xemu and Xenia Edge with XeFu 1, plus boats and trains in xemu |
| **P13** | Limits the daylight riot fade to the PS2 minimum of 0.60 and preserves the second colour pass's alpha | Reproduced the blackout in v1.5 and v1.6, compared the fix with PS2 and checked it on XeFu 1 in Xenia Edge |
| **P14** ([#8](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/8)) | Projects the original shadow textures under cars, monster trucks, quads, trailers, bikes, helicopters and planes. Boats, trains, the Vortex and other unsupported classes keep P12 | Compared the Stretch in xemu and Xenia Edge with XeFu 1. [Routing and measurements](docs/findings.md#p14-routing) |
| **P15** ([#7](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/7)) | Repairs 52 blocks across 20 radar icons at HUD load | [Checked all 62 populated slots](docs/findings.md#p15-radar-blips) and both map views |
| **P16** | Restores the [PS2 lunar cycle](docs/PLAN.md#p16-lunar-cycle) using Xbox textures | Tested all 12 month changes in xemu and XeFu on USA Rev 1 and checked [sniper input](docs/findings.md#p16-clock) |
| **P17** ([#9](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/9)) | Skips the rider’s separate shadow on bicycles and motorbikes while keeping the shadow map up to date | [Mount and dismount traces](docs/findings.md#p17-rider-shadows) in xemu and XeFu, passenger check in xbased |
| **P3** | PS2 radiosity (the fixed-function path documented by SkyGfx), intensity calibrated against the PS2 | 100 % of pixels within ±2 of the model, in the booted game |
| **P4** | PS2 building lighting on the building pipes only: baked light ×0.91 (the night set a further ×0.80), ambient ×1.8 | Fitted to paired PS2/Xbox captures, day and night |
| **P5** | Default brightness becomes an identity gamma ramp, as on the PS2 | Noon frame colour error vs PS2: ΔE 5.7 → 1.0 |
| **P6b** | Foliage drawn with PS2 alpha-test semantics (a dual pass) | Only alpha-tested textures change (1.7–3.9 % of pixels); opaque geometry is identical |
| **P7** | Sets the built-in `stream.ini` defaults. P2 uses fixed blur offsets. `pe_bRadiosity 0` still turns the glow off | Boots with the untouched `stream.ini`. The installer leaves that file alone |
| **P8** | Europe only: drops the game's own EEPROM region check (`XGetGameRegion() == Europe`), so the Europe disc runs on any console | Tested in earlier releases on an NTSC console and in xemu with a North American EEPROM |

See the [project plan](docs/PLAN.md), [lab notes](docs/findings.md) and [roadmap](docs/ROADMAP.md) for the research, test results and open questions.

## Known limits

- Car and bike shadows fade out sooner as the camera pulls back. A thin gap can appear in the shadow at a kerb.
- Boats, trains and the Vortex retain the sharper Xbox stencil shadows.
- Streets look slightly brighter at night. The Xbox tarmac texture is about 6% brighter than its PS2 counterpart.
- I kept the Xbox grass after comparing it with the PS2 version.
- Custom 16×16 DXT1 icons in the 20 repaired slots also receive the radar fix.
- The softer filter reduces contrast in fine detail such as palm leaves.

## For tinkerers

<details>
<summary><b>Build it yourself, poke at it, break it</b></summary>

### Requirements

- Your own dump of `default.xbe`, one of the four versions above (SHA1s above). Every tool refuses any other input. USA Rev 1 goes in `work/xbox/`, USA Rev 0 in `work/xbox_rev0/`, Europe Rev 1 / Rev 0 in `work/xbox_eu1/` / `work/xbox_eu0/`.
- Python 3.13 with `capstone`, `pefile`, `pillow`, `numpy` and `keystone-engine`.
- For live testing: xemu with its GDB stub, and PCSX2 with PINE for the PS2 reference.

No game data lives in this repo. Patch JSONs guard the original bytes with a SHA1 (`orig_sha1`) instead of storing them.

### Patch pipeline

**Build v1.7.1 (USA Rev 1).** Use the JSON files from the same checkout. P15 uses space freed by P3 and P16 uses space freed by P9. The game reads its original HUD and moon textures from disk. P15 also affects custom 16×16 DXT1 icons in the same 20 slots.

```sh
py tools/xbe_patch.py work/xbox/default.xbe dist/default_v1.7.1.xbe \
   patches/p2_filterblur.json patches/p2b_copy_border.json patches/p2c_speedfx.json \
   patches/p3_radiosity.json patches/p4_building_ambient.json \
   patches/p5_display_gamma.json patches/p6b_dualpass.json patches/p7_ini_defaults.json patches/p9_veh_reflections.json \
   patches/p10_shadow_opacity.json patches/p11_bribe.json patches/p12_vehicle_shadows.json patches/p13_riot_lighting.json \
   patches/p14_vehicle_projection.json patches/p15_radar_blips.json patches/p16_moon_phases.json \
   patches/p17_rider_shadows.json
```

Check the result against the [v1.7.1 XBE hashes](release/README.md). To regenerate the shared regions, run the P3, P9, P15 and P16 generators with the same revision flag.

For the other versions, run each generator with `--rev0` (USA Rev 0), `--eu1` or `--eu0` (Europe Rev 1 / Rev 0): it writes `patches/pN_*.rev0.json` / `.eu1.json` / `.eu0.json`, with every USA Rev 1 address mapped through `tools/rev0_map.py` (proven pairs cached in `patches/rev0_map.json` / `eu1_map.json` / `eu0_map.json`). Apply those to that version's `default.xbe` the same way.

`xbe_patch.py` refuses a wrong input hash (a non-Rev 1 JSON names its input in `xbe_sha1`), targets in BSS, overlapping patches, any mismatch in the original bytes, and patches whose `requires` are missing. P6b, P11 and P13 need P2. P7 needs P2 and P3. Europe also applies `p8_eu_regionfree` (built with `--eu1` / `--eu0` only). Run `py <script> --selftest` on the tools and current generators except P8, which checks its inputs during generation.

P14 requires P12, P15 requires P3 and P16 requires P9. Include all six and P17 in every v1.7.1 build.

### Building the v1.7.1 release

Use the tagged source tree to build all four XBEs as described above. Use a clean staging directory and copy `release/README.md`, `release/install_instructions.txt`, `release/apply_patch.py` and `xdvdfs_extract.py` into it. Create the four subdirectories named in the install guide.

Here is the USA Rev 1 example in Bash. Start with a stock game partition and a copy containing only the new XBE at the original offset. Repeat for each revision with its own paths, region and disc name.

```sh
R=dist/SA-PS2Atmosphere-v1.7.1
F="$R/GTA SA (USA) Rev 1"
N="Grand Theft Auto - San Andreas (USA) (En,Es) (Rev 1) (PS2 Atmosphere v1.7.1)"
xdelta3 -e -9 -S none -A=default.xbe//default.xbe/ -s work/xbox/default.xbe dist/default_v1.7.1.xbe "$F/default.xbe.xdelta"
py tools/iso_xdelta.py work/xbox/gtasa_stock.xiso work/xbox/gtasa_v1.7.1.xiso "$F/xiso.xdelta" --name "$N.xiso"
py tools/iso_xdelta.py work/xbox/gtasa_stock.xiso work/xbox/gtasa_v1.7.1.xiso "$F/iso.xdelta" --redump --name "$N.iso"
```

Decode every patch with `xdelta3 -d -s ORIGINAL PATCH OUTPUT`. Compare the entire output to the expected file and check the XBE hashes against `release/apply_patch.py`. Run `py release/apply_patch.py --selftest` before packaging.

```sh
(cd dist && py -m zipfile -c SA-PS2Atmosphere-v1.7.1.zip SA-PS2Atmosphere-v1.7.1)
```

### Tools

| Script | Purpose |
|---|---|
| `tools/xbe_patch.py` | Applies patch JSONs to `default.xbe`, with every safety check above |
| `tools/xemu_gdb.py` | Live pokes and captures through the xemu GDB stub: clock, weather, teleport, timescale, idle cam, capture |
| `tools/pcsx2_pine.py` | The same for the PS2 through PCSX2 PINE |
| `tools/compare.py` | Capture metrics against the PS2 reference, with diff images |
| `tools/predict_filter.py` | Expected PS2 / Xbox colour-filter output for a frame |
| `tools/ps2_cheats.pnach` | Alternative PS2 clock and weather freeze |
| `xdvdfs_extract.py` | Extracts or lists an Xbox XDVDFS image (7-Zip misreads the format) |
| `tools/iso_xdelta.py` | Builds the whole-ISO xdelta patches (XISO and full ISO) for an in-place mod |
| `tools/rev0_map.py` | Maps USA Rev 1 addresses to USA Rev 0 and Europe Rev 1 / Rev 0 by aligning the builds' code; each address is proven by matching code or by references that all agree |
| `release/apply_patch.py` | The player-facing installer |

### Layout

- `patches/`: one generator script per patch, plus its JSON.
- `tools/`: patcher, metrics and the live-memory helpers for both emulators.
- `release/`: installer and player README.
- `docs/`: plan, lab log, and the media on this page.

</details>

## Credits

- **aap** for the PS2 rendering research behind [SkyGfx](https://github.com/aap/skygfx).
- The [gta-reversed](https://github.com/gta-reversed/gta-reversed) team for mapping the engine.
- [MrEWhite](https://github.com/MrEWhite) for showing how [CJ appeared to float above the bike](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/9).
- [mkardi](https://github.com/mkardi) for spotting the [colour change at speed](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/3) and the [dim police bribe star](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/4), sharing [screenshots of the bodywork](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/6) and suggesting [softer vehicle shadows](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/8).
- [CHA0SHACKER](https://github.com/CHA0SHACKER) for the [border screenshots](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/2), suggesting [darker shadows](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/5), reporting [damaged radar icons](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/7) and pointing out [sharp edges](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/8).
- **NKane** for tracking down the Xbox 360 freeze in more missions and reporting the brown cast on white cars, the blackout during the Los Santos riots and jagged edges on Xbox.
- [Rod-96](https://github.com/Rod-96) for the original [Xbox 360 freeze report](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/1).
- The [xemu](https://xemu.app), [PCSX2](https://pcsx2.net), xbased and Xenia Edge teams for the emulators I used to test the patch.
- [xdelta](https://github.com/jmacd/xdelta) for the patch format.

## Legal

This is a fan project. It is not affiliated with or endorsed by Rockstar Games or Take-Two Interactive. *Grand Theft Auto* and *San Andreas* are their trademarks.

The repository and releases contain **no game code or assets**: the patch is a diff that only applies to your own legally dumped copy, and every tool refuses anything else. Screenshots are shown for comparison. The code in this repository is released under the [MIT License](LICENSE).

## Support

If this patch brought the PS2 look back for you, you can [buy me a coffee on Ko-fi](https://ko-fi.com/salustlab).

<a href="https://ko-fi.com/salustlab"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Support me on Ko-fi"></a>

<p align="center"><sub>Made solo by <b>SalustLab</b>, one patch at a time.</sub></p>

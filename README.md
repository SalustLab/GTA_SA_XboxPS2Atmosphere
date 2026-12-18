<p align="center">
  <img src="docs/media/banner.jpg" alt="PS2 Atmosphere: the same Grove Street frame, original Xbox on the left, patched on the right" width="100%">
</p>

<h3 align="center">The orange haze is back.</h3>

<p align="center">
  A binary patch that gives the original-Xbox <i>GTA: San Andreas</i> the look of the PS2 version<br>
  and keeps everything the Xbox does better.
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
  <a href="#see-it">See it</a> ·
  <a href="#install">Install</a> ·
  <a href="#compatibility">Compatibility</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#for-tinkerers">For tinkerers</a> ·
  <a href="#credits">Credits</a> ·
  <a href="#support">Support</a>
</p>

---

## Vehicle lighting and shadows in v1.6.2

At some camera angles, the whole side of a car could go almost black. Look at the Camper's doors and wheels in these xemu captures, then compare the shadow on the runway.

| v1.6.1 | v1.6.2 |
|:---:|:---:|
| ![The shaded side of the Camper is almost black at 13:04.](docs/media/vehicle_lighting_before.png) | ![The doors and wheels are visible again. The shadow on the runway stays dark.](docs/media/vehicle_lighting_after.png) |

Two things were happening. The stronger shadow introduced in v1.6 could fall on the bodywork, and the lighting on panels facing away from the sun could make white paint look brown. v1.6.2 restores the original Xbox shadow strength on the bodywork and fixes the lighting on those panels. Reflections still move with the camera, and the paint still picks up the colour of the sky.

## Los Santos riots fix in v1.6.1

During the riots near the end of the story, the screen could fade to black while the radar and clock stayed visible. You could still move CJ, but you couldn't see where you were going in *Los Desperados* or *End of the Line*.

![Grove Street during the riots. Only the HUD is visible in v1.6 on the left. The street is visible again in v1.6.1 on the right.](docs/media/riot_blackout_fix.png)

The streets still darken as the riots start. v1.6.1 follows the PS2 lighting limit and keeps the colour filter from blacking out the scene.

![Grove Street at noon during the riots, from left to right, on stock Xbox, PS2 and Xbox with PS2 Atmosphere v1.6.1.](docs/media/los_santos_riots.png)

Both comparisons show Grove Street at noon, with Xbox captures from xemu and the PS2 reference from PCSX2.

## Shadows and the police bribe star in v1.6

Look at the pavement between the wheels of the Stretch. v1.6 brings the shadow closer to the darkness of the PS2 version while keeping the outline of the Xbox car. CJ's shadow also gets darker and still follows his movements. Scenery keeps its original shadow strength.

![Stretch at noon on the airport runway. Xbox, PS2 and Xbox with PS2 Atmosphere v1.6.](docs/media/vehicle_shadows.png)

The Xbox captures are from xemu and the PS2 reference is from PCSX2. [Compare CJ's shadow](docs/media/character_shadows.png) or [see the restored yellow highlight on the police bribe star](docs/media/bribe_star.png). Those two comparisons come from the earlier development build.

## Hybrid vehicle reflections in v1.5

Look at the doors on the white Stretch, then at the strip of light along the back of the Romero. On Xbox, the paint can look dull even in the middle of the day.

![Stretch and Romero at noon on Grove Street. From left to right, stock Xbox, PS2 and Xbox with PS2 Atmosphere v1.5.](docs/media/vehicle_reflections.png)

I kept the way reflections move when you swing the camera around a car on Xbox. The PS2 side of the hybrid controls how the paint catches the light. Each material now sets the strength of its own reflections and highlights, and the game draws the bodywork at full brightness.

These are crops from xbased (stock Xbox and the full v1.5 patch, including the colour filter) and PCSX2.

v1.5 also fixes the thin lines along the bottom and right edges of the screen. When you pick up speed, the blur now keeps the colours you see while driving slowly.

## Why this exists

If you played San Andreas on a PS2, you remember the air. The orange haze over Los Santos at sunset, the soft glow on every bright wall, that slightly dreamy blur over everything.

The Xbox port is the sharper version: better textures, longer draw distance, 480p. But it lost the mood. Daylight goes grey and sunsets go flat.

I wanted both, so I took the game apart.

The first surprise: `timecyc.dat`, the file that holds the colours for every hour and every weather, is **byte-identical on both consoles**. The Xbox renderer handles that data differently.

- it blends the colour filter with a different formula;
- it runs an extra blur pass that washes the filter out;
- it ships with radiosity off;
- it lights buildings differently;
- it treats foliage transparency its own way.

**PS2 Atmosphere** is a set of small, surgical x86 patches to `default.xbe` that put the PS2 behaviour back. Each one was checked against PS2 captures of the same frozen scene.

## See it

<p align="center">
  <img src="docs/media/compare_grove.jpg" alt="Grove Street at 12:00, 19:00 and 00:00: PS2, original Xbox, Xbox with the patch" width="100%">
  <br><sub>Grove Street, same spot, same weather, clock frozen. Left to right: <b>PS2</b> · <b>Xbox original</b> · <b>Xbox + PS2 Atmosphere</b>.</sub>
</p>

Each loop below flips between the original Xbox and the patched game on the exact same frame:

| Noon | Golden hour |
|:---:|:---:|
| <img src="docs/media/flip_grove_1200.webp" alt="Grove Street 12:00, original vs patched" width="400"> | <img src="docs/media/flip_grove_1900.webp" alt="Grove Street 19:00, original vs patched" width="400"> |
| **Midnight** | **Palm canopies (zoomed)** |
| <img src="docs/media/flip_grove_0000.webp" alt="Grove Street 00:00, original vs patched" width="400"> | <img src="docs/media/flip_palms.webp" alt="Glen Park palm fronds, original vs patched" width="400"> |

<p align="center">
  <img src="docs/media/compare_palms.jpg" alt="Glen Park foliage: PS2, original Xbox, Xbox with the patch, with a zoom on the palm fronds" width="100%">
  <br><sub>Glen Park. The Xbox cuts palm fronds into hard, broken shapes; the PS2 alpha test keeps them full and soft. The patch draws them the PS2 way.</sub>
</p>

## What changes, what stays

<table>
<tr>
<td width="50%" valign="top">

**What you get from the PS2**
- The colour filter: the warm orange (or green, or grey) grade from `timecyc.dat`, at full strength
- Vehicle lighting and highlights tuned per material
- The soft blur on that filter
- The radiosity glow on bright surfaces
- PS2 building lighting: stronger ambient light, softer baked light
- Full, continuous foliage, palm fronds and power lines
- A neutral display gamma at the default brightness

</td>
<td width="50%" valign="top">

**What you keep from the Xbox**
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

1. Unzip **`SA-PS2Atmosphere-v1.6.2.zip`**. Published builds are listed under [Releases](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/releases).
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

Upgrading from v1.6.1 or earlier, including the withdrawn v1.5.1? Restore your original `default.xbe` or image before applying v1.6.2. See the [installation guide and checksums](release/README.md).

> [!TIP]
> Keep **Brightness** at its default. Saves remember their own brightness, so hit *restore defaults* in the Display menu once. The neutral gamma is calibrated for that setting.

## Compatibility

All four v1.6.2 builds ran in xemu and in Xenia Edge with XeFu 1 (Vulkan, 32-bit depth). We checked vehicle lighting and shadows in gameplay. The earlier v1.6.1 tests on USA Rev 1 activated the riots directly and checked the final mission's darkness effect separately. Full playthroughs of the last two missions are still pending. Physical console results below are from earlier releases.

| Setup | Status |
|---|---|
| GTA San Andreas, USA, Rev 1 (Platinum Hits / The Trilogy, title ID 545400A3) | Supported |
| GTA San Andreas, USA, Rev 0 (original release, title ID 54540082) | Supported since 2026-10-16: same patches, ported address by address; tested in xemu and on real hardware |
| GTA San Andreas, Europe, Rev 1 (title ID 545400A4) and Rev 0 (original release, title ID 54540086) | Supported since 2026-10-20: same patches, ported address by address, plus P8 (region-free); tested in xemu and on real hardware (NTSC console) |
| [xbased](https://github.com/crazyriddler/xbased) / [xemu](https://xemu.app) | xemu ran all four v1.6.2 builds. The xbased comparisons are from v1.5 |
| Xbox 360 backward compatibility | Tested on physical RGH Xbox 360 and Xenia Edge + XeFu 1 (v1.4: *Ryder*, *Cleaning the Hood*, *Catalyst*, *Robbing Uncle Sam* pass cleanly) |
| Real Xbox, Cerbios + XBMC4Gamers (game folder on the HDD) | Tested with v1.0, v1.1 and v1.2 (Rev 1 and Rev 0): boots and plays |
| Other softmodded / modchipped Xbox | Expected to work: the patched XBE loses its retail signature, which modded consoles don't check |
| Other regions or editions | Not supported: different binaries; the installer refuses them |
| Stock, unmodded console | Not supported: won't boot an unsigned XBE |

<p align="center">
  <img src="docs/media/real_hardware.jpg" alt="PS2 Atmosphere v1.0 running on a real original Xbox: Grove Street under an orange evening sky on the TV, the console below" width="420">
  <br><sub>v1.0 on real hardware: an original Xbox with Cerbios + XBMC4Gamers, Grove Street in the evening.</sub>
</p>

## How it works

The patches change code and constants in place, so the XBE stays the same size. The diagram shows the main rendering passes.

```mermaid
flowchart LR
    A["3D world"] --> B["Building pipe<br/>P4 · PS2 lighting<br/>P6b · PS2 alpha test"]
    A --> V["Vehicles<br/>P9 · hybrid reflections"]
    V --> C
    B --> C["PostFX<br/>P2 · colour filter + soft blur"]
    C --> D["P3 · radiosity glow"]
    D --> E["HUD"]
    E --> F["Display<br/>P5 · neutral gamma"]
```

| Patch | What it does | How I checked it |
|---|---|---|
| **P2** | PS2 colour-filter formula and its soft blur; also turns off the Xbox blur pass that washed it out (this supersedes the first version, P1) | 99 % of pixels within ±2 of the predicted PS2 result, in the booted game |
| **P2b** | Gives the blur a valid sample beyond the last row and column | Reproduced the border lines in xemu and checked the fix |
| **P2c** | Copies the filtered frame before SpeedFX draws | High-speed blur kept its colour on Xbox 360 |
| **P9** | Clamps negative diffuse light to zero so it cannot cancel ambient light and highlights. Keeps Xbox camera-space reflections | Isolated the reflection maps, specular highlights and diffuse lighting on a white Stretch in xemu |
| **P10** (#5) | Raises the `MakeGradientRaster` shadow opacity range from 64–128 to 128–255 | Verified on CJ. His shadow still follows his movements |
| **P11** (#4) | Restores white material RGB on the police bribe star (model 1247) each time it loads, keeping its original alpha | Verified in xemu and XeFu 1 on Xenia Edge. Body armour kept its original colour on the same pipeline |
| **P12** (#5, #6) | Marks vehicle pixels in the stencil. Vehicle shadows use 50/256 on bodywork and 224/256 on the road. Scenery shadows stay at 50/256 | Compared the paint with the original shadow strength and checked road contrast in xemu and Xenia Edge with XeFu 1 |
| **P13** | Limits the daylight riot fade to the PS2 minimum of 0.60 and preserves the second colour pass's alpha | Reproduced the blackout in v1.5 and v1.6, compared the fix with PS2 and checked it on XeFu 1 in Xenia Edge |
| **P3** | PS2 radiosity (the fixed-function path documented by SkyGfx), intensity calibrated against the PS2 | 100 % of pixels within ±2 of the model, in the booted game |
| **P4** | PS2 building lighting on the building pipes only: baked light ×0.91 (the night set a further ×0.80), ambient ×1.8 | Fitted to paired PS2/Xbox captures, day and night |
| **P5** | Default brightness becomes an identity gamma ramp, as on the PS2 | Noon frame colour error vs PS2: ΔE 5.7 → 1.0 |
| **P6b** | Foliage drawn with PS2 alpha-test semantics (a dual pass) | Only alpha-tested textures change (1.7–3.9 % of pixels); opaque geometry is identical |
| **P7** | Makes the PS2 `stream.ini` settings (blur offsets 8, radiosity on) the built-in defaults, so the stock `stream.ini` needs no edit. `pe_bRadiosity 0` still turns the glow off | Boots with the untouched `stream.ini`. The installer leaves that file alone |
| **P8** | Europe only: drops the game's own EEPROM region check (`XGetGameRegion() == Europe`), so the Europe disc runs on any console | Tested in earlier releases on an NTSC console and in xemu with a North American EEPROM |

The full research is public in this repo: [`docs/PLAN.md`](docs/PLAN.md) has the plan, hypotheses and roadmap, and [`docs/findings.md`](docs/findings.md) is the dated lab log of every address, experiment and verdict.

## Known limits & what's next

- **Shadows** can look very dark where CJ's shadow crosses a vehicle shadow. The Xbox edges are sharper than on PS2, and the shadow under the Stretch was lighter than the PS2 reference at midnight.
- **Night streets** come out a touch brighter than on the PS2. I traced most of it to the Xbox asphalt texture itself, which is about 6 % brighter than the PS2's. That's game data, not code, and this project keeps the Xbox textures, so I left it alone.
- **Grass**: I built a PS2-accurate grass tweak, put it side by side with the stock grass, and liked the Xbox grass better. The mechanism is documented in the lab log, but it isn't shipped.
- v1.5 ran on an original Xbox (USA Rev 0) and an Xbox 360 with XeFu 1 (USA Rev 1). Both European builds passed static and build checks. They have no new console tests for v1.5.
- **Other versions**: USA and Europe, Rev 1 and Rev 0. Another build would need its own address map (`tools/rev0_map.py` shows how Rev 0 and Europe were ported).

## For tinkerers

<details>
<summary><b>Build it yourself, poke at it, break it</b></summary>

### Requirements

- Your own dump of `default.xbe`, one of the four versions above (SHA1s above). Every tool refuses any other input. USA Rev 1 goes in `work/xbox/`, USA Rev 0 in `work/xbox_rev0/`, Europe Rev 1 / Rev 0 in `work/xbox_eu1/` / `work/xbox_eu0/`.
- Python 3.13 with `capstone`, `pefile`, `pillow`, `numpy` and `keystone-engine`.
- For live testing: xemu with its GDB stub, and PCSX2 with PINE for the PS2 reference.

No game data lives in this repo. Patch JSONs guard the original bytes with a SHA1 (`orig_sha1`) instead of storing them.

### Patch pipeline

This example builds v1.6.2 for USA Rev 1.

```sh
py patches/p2_filterblur.py          # each generator assembles its patch (keystone) and writes the JSON
py tools/xbe_patch.py work/xbox/default.xbe dist/default_v1.6.2.xbe \
   patches/p2_filterblur.json patches/p2b_copy_border.json patches/p2c_speedfx.json \
   patches/p3_radiosity.json patches/p4_building_ambient.json \
   patches/p5_display_gamma.json patches/p6b_dualpass.json patches/p7_ini_defaults.json patches/p9_veh_reflections.json \
   patches/p10_shadow_opacity.json patches/p11_bribe.json patches/p12_vehicle_shadows.json patches/p13_riot_lighting.json
```

For the other versions, run each generator with `--rev0` (USA Rev 0), `--eu1` or `--eu0` (Europe Rev 1 / Rev 0): it writes `patches/pN_*.rev0.json` / `.eu1.json` / `.eu0.json`, with every USA Rev 1 address mapped through `tools/rev0_map.py` (proven pairs cached in `patches/rev0_map.json` / `eu1_map.json` / `eu0_map.json`). Apply those to that version's `default.xbe` the same way.

`xbe_patch.py` refuses a wrong input hash (a non-Rev 1 JSON names its input in `xbe_sha1`), targets in BSS, overlapping patches, any mismatch in the original bytes, and patches whose `requires` are missing. P6b, P11 and P13 need P2. P7 needs P2 and P3. Europe also applies `p8_eu_regionfree` (built with `--eu1` / `--eu0` only). Run `py <script> --selftest` on the tools and current generators except P8, which checks its inputs during generation.

### Building the v1.6.2 release

Build all four XBEs as above. Use a clean staging directory and copy `release/README.md`, `release/install_instructions.txt`, `release/apply_patch.py` and `xdvdfs_extract.py` into it. Create the four subdirectories named in the install guide.

Here is the USA Rev 1 example in Bash. Start with a stock game partition and a copy containing only the new XBE at the original offset. Repeat for each revision with its own paths, region and disc name.

```sh
R=dist/SA-PS2Atmosphere-v1.6.2
F="$R/GTA SA (USA) Rev 1"
N="Grand Theft Auto - San Andreas (USA) (En,Es) (Rev 1) (PS2 Atmosphere v1.6.2)"
xdelta3 -e -9 -S none -A=default.xbe//default.xbe/ -s work/xbox/default.xbe dist/default_v1.6.2.xbe "$F/default.xbe.xdelta"
py tools/iso_xdelta.py work/xbox/gtasa_stock.xiso work/xbox/gtasa_v1.6.2.xiso "$F/xiso.xdelta" --name "$N.xiso"
py tools/iso_xdelta.py work/xbox/gtasa_stock.xiso work/xbox/gtasa_v1.6.2.xiso "$F/iso.xdelta" --redump --name "$N.iso"
```

Decode every patch with `xdelta3 -d -s ORIGINAL PATCH OUTPUT`. Compare the entire output to the expected file and check the XBE hashes against `release/apply_patch.py`. Run `py release/apply_patch.py --selftest` before packaging.

```sh
(cd dist && py -m zipfile -c SA-PS2Atmosphere-v1.6.2.zip SA-PS2Atmosphere-v1.6.2)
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

- **aap**, for [SkyGfx](https://github.com/aap/skygfx): that research into how the PS2 renders San Andreas is the reference this whole project is measured against.
- The [gta-reversed](https://github.com/gta-reversed/gta-reversed) project, for mapping the engine.
- [xemu](https://xemu.app) and [PCSX2](https://pcsx2.net), along with xbased and Xenia Edge, for emulator testing.
- [xdelta](https://github.com/jmacd/xdelta), for the patch format.
- [mkardi](https://github.com/mkardi) for the screenshots of [shadows covering the bodywork](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/6) and **NKane** for reporting the brown cast on white cars.
- [mkardi](https://github.com/mkardi) for spotting the [dim police bribe star](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/4) and [CHA0SHACKER](https://github.com/CHA0SHACKER) for suggesting [darker shadows](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/5).
- [CHA0SHACKER](https://github.com/CHA0SHACKER) for the screenshots of the [border lines](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/2) and [mkardi](https://github.com/mkardi) for spotting the [colour change at speed](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/3).
- [Rod-96](https://github.com/Rod-96) for reporting the [Xbox 360 freeze](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/1) fixed in v1.4.
- **NKane** for reproducing that freeze in more missions and reporting the black screen during the Los Santos riots.

## Legal

This is a fan project. It is not affiliated with or endorsed by Rockstar Games or Take-Two Interactive. *Grand Theft Auto* and *San Andreas* are their trademarks.

The repository and releases contain **no game code or assets**: the patch is a diff that only applies to your own legally dumped copy, and every tool refuses anything else. Screenshots are shown for comparison. The code in this repository is released under the [MIT License](LICENSE).

## Support

If this patch brought the PS2 look back for you, you can [buy me a coffee on Ko-fi](https://ko-fi.com/salustlab).

<a href="https://ko-fi.com/salustlab"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Support me on Ko-fi"></a>

<p align="center"><sub>Made solo by <b>SalustLab</b>, one patch at a time.</sub></p>

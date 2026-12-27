# GTA San Andreas (Xbox) — PS2 Atmosphere v1.7.1

On bicycles and motorbikes, CJ, other riders and passengers no longer cast separate shadows. The bike keeps its shadow, just as on PS2. When you get off, your shadow returns straight away.

The moon changes phase with the in-game date. You can still shoot it with the sniper rifle to change its size. The colour filter softens jagged edges on objects such as lamp posts and rooftops.

The game repairs 20 icons on the minimap and pause map when it loads the HUD. If you use custom 16×16 DXT1 icons in those slots, the repair also affects them. The texture files on disc stay untouched.

**Upgrading from v1.7.0 or earlier?** Restore the original `default.xbe` or disc image before applying v1.7.1. This package includes the previous fixes.

## Other features

- Soft-edged vehicle shadows from v1.6.3. Boats, trains and the Vortex keep their Xbox shadows.
- The [Los Santos riots fix from v1.6.1](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/releases/tag/v1.6.1) keeps the streets visible near the end of the story.
- The v1.6.2 lighting fix for cars that looked almost black or brown on the side facing away from the sun.
- Darker shadows under CJ and other pedestrians on foot.
- The bright yellow highlight on the police bribe star.
- Xbox vehicle reflections with PS2 paint and highlight settings.
- The PS2 colour filter, including the warm orange or green tint from `timecyc.dat`. The filter stays on during high-speed blur.
- The PS2 radiosity glow on bright areas.
- PS2-style building lighting: stronger ambient light, softer baked light.
- PS2 alpha test on foliage, so palms, trees and power lines look full and continuous.
- A neutral display gamma at the default brightness.
- Europe version only: region-free. The stock Europe disc quits on a console that isn't set to the Europe region; the patched one runs on any console.

**One file changes: `default.xbe`.** Everything else, `stream.ini` included, stays as it is. No game files are included.

## Requirements

- Your own copy of **GTA San Andreas, USA or Europe**, either revision:

  | Version | Title ID | Original `default.xbe` SHA1 |
  |---|---|---|
  | USA Rev 1 (Platinum Hits / *The Trilogy*) | `545400A3` | `10EFB868F13D6944AA6684A52CAC5156393F14C5` |
  | USA Rev 0 (original release) | `54540082` | `1CEAE5BE753B3675CE8C5C79D7F496DFC0AD597D` |
  | Europe Rev 1 | `545400A4` | `F0ED7D693C5B9B579FFEF38CF40AE0EFAE6A71D3` |
  | Europe Rev 0 (original release) | `54540086` | `7A424B08E79A4FEBA39EC8ACF2168C6C94BC0B5A` |

  Other regions or an already-modded file won't patch.

  The original Europe disc only runs on a console set to the Europe region. The patched Europe version drops that check, so it runs on any console (tested on an NTSC console and in xemu with a North American EEPROM).
- A softmodded or modchipped original Xbox, an RGH Xbox 360 (with hacked XeFu compatibility files), or an original-Xbox emulator ([xbased](https://github.com/crazyriddler/xbased), [xemu](https://xemu.app), or Xenia Edge + XeFu). The patched XBE is no longer retail-signed, so an unmodified console won't run it.

## Install with any xdelta GUI (easiest)

The patches are in four folders, one per version, with the same three files in each: `GTA SA (USA) Rev 1`, `GTA SA (USA) Rev 0`, `GTA SA (Europe) Rev 1` and `GTA SA (Europe) Rev 0`. Pick the folder for your version, then the patch for the file you have:

| Your file | Patch |
|---|---|
| `default.xbe` from a game folder (for example on the Xbox hard drive) | `default.xbe.xdelta` |
| Full game ISO, 7,825,162,240 bytes (Redump names: `Grand Theft Auto - San Andreas (USA) (En,Es) (Rev 1).iso`, `… (USA) (En,Es).iso`, `… (Europe) (En,Fr,De,Es,It) (Rev 1).iso`, `… (Europe) (En,Fr,De,Es,It).iso`) | `iso.xdelta` |
| XISO of the game partition (the full ISO minus its video partition), 7,419,363,328 bytes | `xiso.xdelta` |

The disc patches require the Redump layout. We checked both formats against original USA Rev 0 and European disc images. For USA Rev 1 we used the original XBE and synthetic data for the rest of the disc.

1. Open your xdelta patcher (Delta Patcher, xdelta UI, or any other). For `default.xbe` a web patcher such as [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/) also works; the ISOs are too big for a browser.
2. **Original file:** your file. **Patch file:** the matching `.xdelta`.
3. Save the output to a new file. Keep the original somewhere safe.

If you patched `default.xbe`, check its SHA1 before putting it back in the game folder.

| Version | Patched `default.xbe` SHA1 for v1.7.1 |
|---|---|
| USA Rev 1 | `1C5D050121F28F3B0A9FC51B16CE5E939C2CF0B6` |
| USA Rev 0 | `2E29E580CAC10C7BDE9ADE85A9EDE87E57CB2E9D` |
| Europe Rev 1 | `B156F8D30FA3605598BD24749F86D935F3261D77` |
| Europe Rev 0 | `81AE648723FBA1C91C9AF87A33AC2159329038B9` |

A patched full ISO keeps its format. Convert it the way you usually do (Repackinator, extract-xiso, ...); xemu doesn't boot the full ISO directly, but it boots the patched XISO as is.

The wrong file is rejected with *"checksum mismatch"*. An ISO that was rebuilt or trimmed (for example by extract-xiso or Repackinator) has a different layout, so the ISO patches won't fit it. For those, use the script below, or extract the ISO and patch `default.xbe`.

Command line equivalent:

```
xdelta3 -d -s default.xbe "GTA SA (USA) Rev 1/default.xbe.xdelta" default_patched.xbe    # or the folder of your version
```

## Install with the script (folders and ISO images)

Needs Python 3 and [`xdelta3.exe`](https://github.com/jmacd/xdelta-gpl/releases) in this folder (or pass `--xdelta <path>`).

```
py apply_patch.py "D:\Games\GTA San Andreas"
py apply_patch.py "D:\xemu\GTA San Andreas.iso"
```

- **A folder:** `default.xbe` is patched and the original is kept as `default.xbe.bak`.
- **An `.iso` / `.xiso`:** a full copy is saved as `<name>.iso.bak` first, so you need as much free space as the image takes. Then `default.xbe` is patched inside the image.

The script selects the patch by the SHA1 of `default.xbe`. It verifies the patched XBE's size and SHA1 before writing to your game. It preserves any existing `.bak`. Running it again on v1.7.1 reports `already patched`.

## Upgrading from an earlier version

If you used the script, copy the original `default.xbe.bak` over `default.xbe`, or restore the matching `.iso.bak` or `.xiso.bak` for a disc image. Apply v1.7.1 once to that original. This also applies to the withdrawn v1.5.1. If you used v1.0, you can leave its `stream.ini` entries in place.

## Options

- **Turn the radiosity glow off:** add the line `pe_bRadiosity 0` to `stream.ini`.
- The colour filter uses fixed blur offsets. Changing the blur settings in `stream.ini` has no effect.

## Recommended setting

Keep **Brightness** at its default. Saves store their own brightness, so reset it with the Display menu's restore-defaults option. The patch's neutral gamma is calibrated for the default; higher values only brighten the image.

## Uninstall

Put the original `default.xbe` back: rename `default.xbe.bak` → `default.xbe`, or `<name>.iso.bak` → `<name>.iso`.

## Credits

The PS2 rendering behaviour follows aap's [SkyGfx](https://github.com/aap/skygfx) research and the [gta-reversed](https://github.com/gta-reversed/gta-reversed) project. The Xbox patches are original x86 code.

Thanks to [MrEWhite](https://github.com/MrEWhite) for the [screenshots of CJ on a bike](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/9).

Thanks to CHA0SHACKER for reporting the [damaged radar icons](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/7) and to NKane for pointing out the jagged edges.

Thanks to mkardi for the screenshots and to CHA0SHACKER for pointing out how much the sharp edges stood out in [#8](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/8).

Thanks to mkardi for the [vehicle shadow screenshots](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/6) and to NKane for reporting the brown cast on white cars.

NKane also reported the black screen during the Los Santos riots and reproduced the Xbox 360 freeze first reported by Rod-96. CHA0SHACKER suggested darker shadows and sent screenshots of the border lines. mkardi also spotted the dim police bribe star and the colour change at speed.

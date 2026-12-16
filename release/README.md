# GTA San Andreas (Xbox) — PS2 Atmosphere v1.5.1

The police bribe star near Grove Street now has its bright yellow PS2 highlight. CJ's shadow is darker, too. It still follows his movements on Xbox. Vehicle shadows are unchanged.

This update includes the hybrid vehicle reflections, screen edge fix and high-speed blur fix from v1.5, along with the original atmosphere patches.

- The PS2 colour filter: the warm orange or green grade from `timecyc.dat`, which the Xbox washes out.
- The soft PS2 blur on that filter.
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

The disc patches require the Redump layout. I tested both formats against original USA Rev 0 and European disc images. For USA Rev 1, I had the original XBE and used synthetic data for the rest of the disc.

A patch for another version is rejected with *"checksum mismatch"*, so trying the wrong folder does no harm.

1. Open your xdelta patcher (Delta Patcher, xdelta UI, or any other). For `default.xbe` a web patcher such as [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/) also works; the ISOs are too big for a browser.
2. **Original file:** your file. **Patch file:** the matching `.xdelta`.
3. Apply. Keep the original somewhere safe.

If you patched `default.xbe`, put the patched file back in the game folder. The patched XBE has SHA1 `E421D5A0A27B89055ED5152BD67F5DA4AE2F41F3` (USA Rev 1), `B3B6FF3A3075B937C83E976E03A11F343D4B4FC7` (USA Rev 0), `D6ECF7861B5E683602C0B6A40ADA4C2E334EAD92` (Europe Rev 1) or `C27E5122CA139A50FD14ACA66DDB9A28476EDC94` (Europe Rev 0).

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

The script tells the four versions apart by the SHA1 of `default.xbe` and uses the matching patch. It checks the file before it writes anything and checks the result afterwards. An existing `.bak` is never overwritten. Running it again only reports `already patched`.

## Upgrading from v1.0 through v1.5

Restore the original `default.xbe` or disc image from your backup, then apply v1.5.1. If you used v1.0, you can leave its `stream.ini` entries in place.

## Options

- **Turn the radiosity glow off:** add the line `pe_bRadiosity 0` to `stream.ini`.
- The blur is fixed at the PS2 value. The `pe_*` lines in `stream.ini` are ignored.

## Recommended setting

Keep **Brightness** at its default. Saves store their own brightness, so reset it with the Display menu's restore-defaults option. The patch's neutral gamma is calibrated for the default; higher values only brighten the image.

## Uninstall

Put the original `default.xbe` back: rename `default.xbe.bak` → `default.xbe`, or `<name>.iso.bak` → `<name>.iso`.

## Credits

The PS2 rendering behaviour follows aap's [SkyGfx](https://github.com/aap/skygfx) research and the [gta-reversed](https://github.com/gta-reversed/gta-reversed) project. The Xbox patches are original x86 code.

Thanks to mkardi for spotting the dim star and the colour change at speed, and to CHA0SHACKER for suggesting darker shadows and documenting the border lines. Rod-96 reported the Xbox 360 freeze fixed in v1.4, and NKane reproduced it in more missions.

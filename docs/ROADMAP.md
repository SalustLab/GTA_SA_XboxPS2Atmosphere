# Roadmap

Ideas and open items collected after release, mostly from user feedback. Nothing here is committed to. Each item gets its own entry in `findings.md` once work starts. `PLAN.md` still covers the shipped atmosphere work.

## In development

- **Police bribe star (#4).** P11 restores the yellow highlight. The fix is in the source tree only.
- **Shadow opacity (#5, open).** P10 darkens CJ's shadow. Check which other objects use the same shadow maps and compare them with PS2. Vehicle shadows follow a separate path.

## Shipped in v1.5

Hybrid vehicle reflections keep the Xbox camera response. P2b fixes the right and bottom borders (#2), and P2c keeps the colour filter during SpeedFX (#3). Both US builds ran on hardware. The internal cause of the XeFu stall at the old P2c address remains unknown.

## Game versions

- ~~**USA Rev 0.**~~ Done 2026-10-16: `default.xbe` sha1 1ceae5be… is the Redump Rev 0 image; v1.1 is ported, released as `default_rev0.xbe.xdelta` / `rev0-xiso.xdelta` / `rev0-redump-iso.xdelta` (findings "USA Rev 0 port").
- ~~**Europe Rev 1 and Rev 0.**~~ Done 2026-10-20: ported with the same map (`--eu1` / `--eu0`), release v1.3 (findings "Europe Rev 1 / Rev 0 port"). Region-free (P8). Tested in xemu and on real hardware, user sign-off ✅.
- **Any other USA revisions.** Check the Redump list. A new close build can reuse `tools/rev0_map.py` (it maps Rev 1 VAs to another build by code alignment).

## Investigate

- **Every Xbox difference vs PS2 and PC.** Build a full list of what the Xbox port does differently from the other versions: rendering, HUD, assets, gameplay bugs and the like. Rank each one by how visible it is and how hard it would be to patch. This list feeds the fixes below.

## Candidate fixes

- **Map/radar blips.** On the Xbox, compression damages the blip icons. Find out whether the cause is the texture data or the way the game draws them.
- **Parachute placement.** The parachute sits in the wrong place on CJ's back on the Xbox.

## Testing gaps

- ~~**Xbox 360 (Aurora / backward compatibility).**~~ Done 2026-12-09 (v1.4): P4 rewritten in pure scalar SSE; tested on physical RGH Xbox 360 (XeFu 1) and Xenia Edge + XeFu 1 across *Ryder*, *Cleaning the Hood*, *Catalyst*, and *Robbing Uncle Sam* (Issue #1 resolved).
- **USA Rev 1 disc images.** Repeat the v1.5 ISO and XISO decode checks on original images. The release checks used synthetic data outside the original XBE.
- **GUI xdelta tools.** Delta Patcher and xdelta UI haven't been tested on the release patch.

# Roadmap

This page tracks work towards the next release, shipped changes and testing gaps. See [the lab notes](findings.md) for test results and [the project plan](PLAN.md) for the original scope.

## [v1.7.1](../release/README.md)

- **[Rider shadows](findings.md#p17-rider-shadows) ([#9](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/9)).** P17 keeps the bike shadow and hides separate shadows for riders and passengers. The change takes effect immediately when mounting or dismounting.
- **Testing.** All four executables ran in xemu and Xenia Edge with XeFu 1 using USA Rev 1 game data. The rider checks used USA Rev 1, including a passenger in xbased and a separate [Xbox 360 test](findings.md#v171-hardware). Testing on an original Xbox, forced dismounts and shadow map exhaustion remain open.

## Shipped in [v1.7.0](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/releases/tag/v1.7.0)

- **[Radar blips](findings.md#p15-radar-blips) ([#7](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/7)).** P15 repairs 52 damaged blocks in 20 minimap and pause map icons when the game loads the HUD.
- **[PS2 lunar cycle](PLAN.md#p16-lunar-cycle).** P16 restores the changing moon using the original Xbox textures. The sniper rifle still cycles through eight sizes.
- **[Colour filter](findings.md#p2-bilinear-builds).** P2 now samples at quarter- and half-texel offsets to soften jagged edges. Fine textures lose some contrast.

All four executables ran in xemu and Xenia Edge with XeFu 1. On USA Rev 1, both emulators passed all 12 month changes. The [hardware checks](findings.md#v170-hardware) covered all three changes on original Xbox (USA Rev 0) and Xbox 360 (USA Rev 1). Both European revisions have emulator coverage only.

## Shipped in [v1.6.3](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/releases/tag/v1.6.3)

- **[C] Softer vehicle shadows ([#8](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/8)).** P14 uses the native projector for cars, monster trucks, quads, trailers, bikes, helicopters and planes. Boats, trains, the Vortex and unlisted classes keep P12. [Compare the Stretch](media/vehicle_projection.png) or see the [lab notes](findings.md#p14-routing) for measurements across all four revisions.
- **[C] Trade-offs.** Car and bike shadows fade sooner. The projector can leave a thin gap at a kerb. **[S]** The lower bodywork can look lighter without the vehicle's own stencil shadow.
- **[H] Further tests.** Check sustained queue pressure in dense traffic, stacked roads, water edges and frame rates. Repeat gameplay, cutscenes and fallback checks on original Xbox and Xbox 360 hardware.

## Shipped in [v1.6.2](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/releases/tag/v1.6.2)

- **Vehicle shadows.** P12 restores Xbox shadow strength on the bodywork and keeps the darker shadow on the ground. Compare the Camper [before](media/vehicle_lighting_before.png) and [after](media/vehicle_lighting_after.png). We closed [mkardi's report (#6)](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/6#issuecomment-7841295353) after publishing v1.6.2 on 18 December 2026.
- **White paint and reflections.** NKane reported a brown cast on white cars. The Stretch tests isolated a separate lighting problem. P9 now prevents negative diffuse light from cancelling ambient light and highlights. The reflection maps and their camera response stay intact. The exact angle from NKane's report remains unverified.

### Shadow checks completed without a patch

- **CJ and vehicles.** More of CJ's silhouette reached the vehicle shadow on Xbox. After matching the strength of each shadow separately, the average intersection was slightly lighter on Xbox at all five times. Lightening the whole intersection would have increased that error. These tests used v1.6.2, before P14.
- **Other objects.** P10 also affects pedestrians and cutscene models, including the scripted taxi. The original gradient weakened nearby pedestrians. Scenery uses a separate stencil path. Keep the current opacity and Xbox distance limits. The [shadow tests](findings.md#shadow-composition-and-object-opacity) list the cases without a comparable PS2 projection.

## Shipped in [v1.6.1](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/releases/tag/v1.6.1)

- **Los Santos riots.** P13 fixes the [black screen](media/riot_blackout_fix.png) reported by NKane. It matches the PS2 minimum light level during the riots and preserves the second colour pass.

## Shipped in [v1.6](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/releases/tag/v1.6)

- **Police bribe star ([#4](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/4)).** P11 restores the [bright yellow highlight](media/bribe_star.png) without changing other pickups.
- **Shadow opacity ([#5](https://github.com/SalustLab/GTA_SA_XboxPS2Atmosphere/issues/5)).** P10 darkens [CJ's shadow](media/character_shadows.png) while keeping his moving outline. P12 darkens [vehicle shadows](media/vehicle_shadows.png) separately so scenery keeps its original opacity. Both changes ship on all four Xbox revisions.

## Shipped in v1.5

Hybrid vehicle reflections keep the Xbox camera response. P2b fixes the right and bottom borders (#2), and P2c keeps the colour filter during SpeedFX (#3). Both US builds ran on hardware. The internal cause of the XeFu stall at the old P2c address remains unknown.

## Game versions

- ~~**USA Rev 0.**~~ Done 2026-10-16: `default.xbe` sha1 1ceae5be… is the Redump Rev 0 image; v1.1 is ported, released as `default_rev0.xbe.xdelta` / `rev0-xiso.xdelta` / `rev0-redump-iso.xdelta` (findings "USA Rev 0 port").
- ~~**Europe Rev 1 and Rev 0.**~~ Done 2026-10-20: ported with the same map (`--eu1` / `--eu0`), release v1.3 (findings "Europe Rev 1 / Rev 0 port"). Region-free (P8). Tested in xemu and on real hardware, user sign-off ✅.
- **Any other USA revisions.** Check the Redump list. A new close build can reuse `tools/rev0_map.py` (it maps Rev 1 VAs to another build by code alignment).

## Investigate

- **Reflection visibility.** Check NKane's observation that reflections were only visible from the sides if a matching front or rear view becomes available. The v1.6.2 lighting tests isolated the brown cast on shaded panels.
- **Night vehicle shadows.** The Stretch still casts a lighter shadow at midnight with CJ's shadow disabled. Investigate the vehicle-only difference separately. The strongest overlaps and some scripted props also lack comparable PS2 samples.
- **Every Xbox difference vs PS2 and PC.** Build a full list of what the Xbox port does differently from the other versions: rendering, HUD, assets, gameplay bugs and the like. Rank each one by how visible it is and how hard it would be to patch. This list feeds the fixes below.

## Candidate fixes

- **Parachute placement.** The parachute sits in the wrong place on CJ's back on the Xbox.

## Testing gaps

- ~~**Xbox 360 (Aurora / backward compatibility).**~~ Done 2026-12-09 (v1.4): P4 rewritten in pure scalar SSE; tested on physical RGH Xbox 360 (XeFu 1) and Xenia Edge + XeFu 1 across *Ryder*, *Cleaning the Hood*, *Catalyst*, and *Robbing Uncle Sam* (Issue #1 resolved).
- **Final missions.** Play through *Los Desperados* and *End of the Line* with a late-game save. The v1.6.1 checks activated the riots directly and tested the mission's darkness effect separately.
- **USA Rev 1 disc images.** Repeat the ISO and XISO decode checks on original images. The current method uses the original XBE and synthetic data elsewhere. USA Rev 0 and both European revisions use original disc images.
- **GUI xdelta tools.** Delta Patcher and xdelta UI haven't been tested on the release patch.

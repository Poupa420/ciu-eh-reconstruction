# CIU Virtual Tour — EH Evidence

**TL;DR**
- **Scope:** the tour at https://www.ciu.edu.tr/virtualtour/ (3DVista, creator Aytaç Korkusuz) was used under **CIU authorisation as stated by the project owner on 2026-12-21**. The permission document is still to be filed. Images live in `data/raw/ciu_tour/` (gitignored) and are **not redistributed**. No Google content was touched.
- **The tour holds only 4 panoramas, all drone/aerial. There are no EH interior or EH ground-level panoramas**, so the estimated interior can't be corrected from this source.
- **EH is visible in 2 of them:**
  - `start12`: a high oblique view from the S, showing the SE facade, SW end and roof.
  - `CIU Arena`: a 360 from the NE, showing the **NE end and NW facade, seen for the first time in any lawful image**.
- **Main new facts:**
  - The **NW facade has no louver trays**: flush ribbon windows with a staggered pattern of solid white panels and glass, and horizontal spandrel bands.
  - The **NE end** is a solid wall with lettering at ground level, an open ground-floor area with a column, and **stacked recessed loggias on L1 and L2 at the NW corner**.
  - The **roof** has a raised longitudinal central volume, 2 small boxy overruns, and evenly spaced small items along the parapet.
- **COLMAP not run:** EH appears in only 2 panoramas, from opposite sides and at different times of day, so the ≥4 overlapping exterior views needed weren't available.

## Panorama inventory (`scripts/ciu_tour_fetch.py --list`)

| Id | Label | Type | Shows EH? | Local files |
|---|---|---|---|---|
| panorama_65F64E1B_74A3_2953_41AD_8808399022CB | start12 | Flat partial image, 15,360² canvas (content ≈ 4,100 × 2,200 px at level 0), high drone from the S, evening | **Yes**: SE facade + SW end + roof, ≈0.4 m/px | `…_flat_L0_r12-16_c10-19.jpg`, `start12_crop_EHcandidate.jpg`, `start12_EH_x4.jpg` |
| panorama_2D56B95F_318A_2886_41C0_D86455A50B10 | CIU Arena | Cube 360, 2,560 px faces, high drone NE of EH (≈330 m), daytime | **Yes**: NE end + NW facade + roof | `…_equirect.jpg`, `persp_arena_EH_NE_end_NW_facade.jpg`, `persp_arena_EH_wide.jpg`, `arena_EH_x4.jpg` |
| panorama_1052310F_3920_64E6_41C5_F9712398E8C2 | Student Services | Cube 360, low drone (~15 m) next to the rust-finned Student Services drum | No: trees/landscape block the view toward EH | `…_equirect.jpg`, `ss_crop_north.jpg` |
| panorama_224D79C2_3196_2BFE_41C8_DEDE19F96AF8 | Bilim ve Teknoloji Merkezi (ST) | Cube 360, low drone at ST | Only as a distant speck (~330 m) — no detail | `…_equirect.jpg` |

The tour also embeds a **Luma AI 3D capture "Ciu"** (Gaussian splat, user AytacKorkusuz, captured 2025-07-10). It is hosted on **cdn-luma.com, not by CIU**, so it is outside the stated scope; **not downloaded**. It could be a strong 3D source if the creator and CIU give explicit permission.

**Not used:** the earlier "Arena-view" building at the far left of that panorama (4–5 storeys, pilotis, rooftop solar water heaters) is the **dormitory north of EH, not EH**. It was checked and rejected.

## Facade-by-facade evidence (all dimensions are visual estimates, not measurements)

### NE end wall (Arena, `persp_arena_EH_NE_end_NW_facade.jpg`) — NEW
- **Solid white rendered end block**, nearly windowless on its NE face.
- **Lettering** is a dark text strip on the end wall at about L0/L1 level, left of centre.
- **Ground floor:** an open or recessed area under the L1 slab at the NW side of the end, with at least one **free-standing column**. It reads as an open terrace/undercroft at the corner.
- **NW corner, L1 and L2: stacked deep recessed loggias.** Each has a solid white parapet wall in front, about 1 m high, framed by the end-wall plane and the projecting slab edges ("protruding frames"). They are about 4–5 m wide and 2–3 m deep (estimate).
- **Rough proportion check:** width 14.93 m (OSM edge 9) ↔ ~470 px; parapet-to-ground ~410 px → **H ≈ 13 m (±1.5 m)**. This agrees with the model's 13.45 m estimate. It is a consistency check only.

### NW long facade (Arena) — NEW
- 3 storeys, **flush facade (no trays, no inclined louvers, no stepping)**.
- **Ribbon windows** per floor in a staggered/irregular rhythm of glass panes and **solid white panels** of similar size, so the opaque fraction looks like roughly 40–50 % of each band.
- **Continuous horizontal white spandrel bands** between floors, about 1.2–1.5 m (estimate).
- The facade **bends** about two-thirds along (facet change), matching the OSM NW outline (edges 10–12).
- The SW part beyond the bend continues the same pattern up to the SW end block.

### SE long facade (start12, `start12_EH_x4.jpg`; agrees with CIU photo 1 and the 2008 aerial)
- 3 glazed ribbon bands with **white slab-edge fascia/trays at each floor and inclined louvers**, faceted along the bent outline.
- **Mid-facade ground level:** a **recessed bay with columns**, likely a second entrance or glazed lobby, near the facade's central bend. The 2008 aerial shows the same.
- The cantilever step-out isn't measurable at this resolution (≈0.4 m/px).

### SW end (start12 + earlier evidence)
- A solid white box with recessed slot windows (one visible from the S side); details come from CIU photo 1 and the 2008 aerial (bands, porch); see `exterior_evidence.md`.

### Roof (start12 + Arena)
- Flat grey membrane with a white parapet.
- **A raised longitudinal central volume**, lighter grey, along the middle third (likely a skylight/clerestory over the corridor light well, or a plant enclosure; function unknown).
- **2 small boxy rooftop structures** (stair/lift overruns or plant).
- **Small evenly spaced items along the parapet edge** (drains or lights; unknown).
- A few small units (AC). There are **no solar panels on EH**, unlike the dormitory.

### Doors / entrances
- SW porch at the SW-end/SE-facade junction (CIU photo 1).
- A mid-SE-facade recessed bay with columns (start12, 2008 aerial).
- The open ground floor at the NE end/NW corner (Arena). Exact door leaves are not resolvable.

### Interior (corridors, rooms, stairs, light well)
**No evidence in this tour.** Interior evidence stays limited to CIU photo 2 (corridor + light well). The raised roof volume is a weak hint at the light-well position along the middle of the building.

## Photogrammetry
EH appears in 2 panoramas (S high, NE high), taken at different times (evening vs midday), with no common viewpoint redundancy. That's below the ≥4 overlapping views threshold, so COLMAP was not run. There's no metric scale either, beyond the rough proportion check above.

# Exterior Evidence — CIU EH Building (for Exterior V2 modelling)

**TL;DR**
- 2 usable exterior images exist: CIU photo 1 (© CIU, reference only) and a **2008 CC BY-SA 3.0 aerial** (Panoramio via Wikimedia Commons).
- Both show the **same corner: SW end wall + SE long facade**. The end-wall window pattern is identical in both, and the aerial's camera position (SW of the building, looking north at the Kyrenia range) puts the SE facade on the right of the end wall, as both images show.
- **The NW facade, the NE end wall and the roof are not shown in any lawful image.** Anything modelled there is an assumption.
- No overlapping multi-view set exists, so **photogrammetry is not possible**: 2 images, different epochs, uncalibrated.
- No dimension in either image is measurable. Proportions below are visual estimates relative to the 4.0 m storey assumption.

## Images

| File (local) | Source / licence | Shows |
|---|---|---|
| `data/raw/web/ciu_photos/ciu-education-humanities-1.jpg` (900×600) | CIU campus map, © CIU — private reference, not redistributed | SW end wall (with lettering) + SE facade, eye level, from the S |
| `data/raw/web/openverse/panoramio_204m_full.jpg` (3471×2616) | [Commons: Kıbrıs yakın doğu ünüversitesi by ismail soytekinoğlu – panoramio.jpg](https://commons.wikimedia.org/wiki/File:K%C4%B1br%C4%B1s_yak%C4%B1n_do%C4%9Fu_%C3%BCn%C3%BCversitesi_by_ismail_soytekino%C4%9Flu_-_panoramio.jpg), **CC BY-SA 3.0**, ismail soytekinoğlu. EXIF edit date 2007-04-12; Commons upload 2008-07-19. The title is wrong: this is the CIU campus, not Near East University | Elevated view from about 200 m SW. EH appears at the right edge, newly finished (bare ground, young lawn). Crops: `panoramio_crop_right.jpg`, `panoramio_zoom_endwall.jpg`, `panoramio_zoom_facade.jpg` |
| `data/raw/web/commons/CIU_Campus.jpg` | Commons CC BY-SA 4.0 (2019 drone) | Campus overview. EH is not clearly identifiable; not used |

## Feature-by-feature evidence

### SW end wall (seen in both)
- **Solid rendered block** (white/light grey), visibly a separate volume from the glazed long wing. It reads as a closed "box" bookending the ribbon facade.
- **Horizontal grey cladding bands** (photo 1): 2 broad grey bands at roughly L1 and L2 slab levels, plus a grey band/coping at the roof line. Each band is about 0.6–0.9 m tall (estimate). A further grey reveal frames the L0 window.
- **Recessed windows, asymmetric composition** (both images agree):
  - L2: one horizontal slot, left of centre, deep recess with grey reveal. About 25 % of the wall width.
  - L1: one larger horizontal window left of centre, plus a smaller one below-right at the same recess depth.
  - L0: one long low horizontal window at left, with a grey surround frame proud of the wall. About 40 % of the width.
  - Recess depth looks about 0.3–0.5 m.
- **Lettering** "EDUCATION AND HUMANITIES CENTER" sits on the L1 plain render panel, centre-right (photo 1).
- **A narrow vertical recess** runs at the far left corner of the end block (photo 1).

### SE long facade (seen in both)
- **3 continuous glazing bands**, one per storey, over almost the full length. Vertical mullions are regular; their spacing can't be resolved (1.2–1.5 m estimated from photo 1 at mid-distance). Frames look light grey/aluminium.
- **Thick white slab-edge fascia** at every floor and at the roof: a deep horizontal band about 0.5–0.8 m tall that projects beyond the glazing.
- **Inclined sunshade/louver** in front of the upper part of each glazing band, hung from the slab edge above:
  - It tilts outward and downward at roughly 30–45° from vertical (photo 1, L1 and L2).
  - It looks like glass or perforated metal panels in a light frame, divided at the mullion rhythm.
  - In the aerial, each floor shows one thin white blade/rail roughly at window mid/upper height.
- **Stepping:** each upper floor's slab edge projects further than the one below, so the facade leans outward with height (photo 1, clear at the corner).
  - The ground-floor glazing sits furthest back, under the L1 projection.
  - Step per floor is about 0.5–1.0 m, not measurable.
- **Plinth and steps:** the ground floor sits on a plinth about 0.45 m high. A continuous platform/step strip runs along the facade, and a lawn sits in front (photo 1).
- **Ground level near the middle** (aerial zoom): a glazed bay with vertical frames and slender columns. Likely a second entrance or a glazed lobby; low confidence.
- **Pilotis/columns** are visible at the right of the aerial zoom: slender ground-level columns under the projecting floor. Low confidence.

### Entrance (photo 1, SE facade at the SW corner)
- **Recessed porch** at L0, directly where the end block meets the glazed wing: a deep (about 3–5 m) open recess under the L1 slab, white soffit and walls, with the door/glazing at the back. A small device or intercom sits on the right.
- A low platform with 2–3 steps leads up from the paving, with a low parapet/plinth wall on the left.
- A red signboard ("FACULTY OF EDUCATION / …") stands on a post in front of the end wall (site furniture).

### Roof
- Flat, with a thin white coping/parapet line. Its height relative to the end block can't be told from the images; the end block may be slightly taller (aerial perspective, unconfirmed).
- **Roof equipment: NOT visible in any lawful image.** Don't model plant unless evidenced.

### Not visible anywhere (must stay assumptions)
- The whole NW facade (whether it has ribbon glazing, louvers, stepping).
- The NE end wall.
- Roof plant and skylights (the interior light well in photo 2 implies at least one skylight, location unknown).
- The real mullion spacing, real storey heights, and all dimensions.

## Photogrammetry verdict
Not feasible. There are only 2 lawful exterior images, roughly 15 years apart, from different viewpoints, with no overlap redundancy, no calibration, and occlusion by people. COLMAP needs about 20+ overlapping views. The CIU 3DVista virtual tour could supply spherical views, but only with CIU's written permission (see `IMAGE_SOURCE_LICENSES.md`).

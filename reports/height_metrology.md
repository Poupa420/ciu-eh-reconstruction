# Height & Dimension Metrology from Photos (single-view, fSpy-style)

**TL;DR**
- Overall height (outside grade → parapet top at the NE corner) is **≈13.2 m (12.9–14.0)**. The model's 13.45 m is **consistent**.
- Upper floor-to-floor is **≈4.2 m (3.95–4.4)**, versus 4.0 in the model. Recommend **4.2**.
- The ground storey is **shorter**: the L1 floor sits ≈3.9 m (3.6–4.2) above grade, against 4.45 in the model. The model's levels are about 0.5 m too high at L1 and about 0.35 m at L2.
- The NE terrace (undercroft) is **≈5.0 m (4.5–6.1)** deep along the SE facade, versus 7.0 in the model. Its soffit is ≈3.4 m above grade.
- Loggias are **5.0 m wide (4.8–5.2)**, matching the model. Their openings are 2.65 m high, above a ≈1.1 m solid upstand.
- The SW porch is a **corner cut-out open to both the SW and SE faces**, with no corner pier visible. The model has a 0.4 m corner pier and an opening on the SW face only. Its width is **not reliably measurable**, so 5.2 m stays an estimate.
- All values are photo-derived estimates. The absolute scale rests on the OSM NE end width (14.93 m, ±~3 %). **Not a survey.**

## Method
1. Points picked by eye on gridded 3× zooms, then verified with overlays: `data/processed/metrology_overlays/1_points.png`, `1111_points.png`. The folder is gitignored because it is derived from the user's photos.
2. **Photo 1111** (NE end, near-frontal): verticals are parallel and lower horizontals are level. The top-edge slope (5 px over 292 px) is mostly camera roll, with a vanishing point ≈11,000 px to the right, so the residual perspective is <3 %. Scale = wall width 292 px / 14.93 m = **19.56 px/m**.
3. **Photo 1** (ENE corner, the sharpest image):
   - Two horizontal vanishing points: SE tray/soffit edges at (−78, 213) and NE top/ground edges at (856, 201).
   - Principal point placed on the horizon at the image centre; verticals are parallel in the image.
   - Focal length solved from the known **plan angle 97.4°** between the SE edge and the NE end (OSM): **f ≈ 404 px** (386–422).
   - Points are back-projected onto the vertical corner line and the ground plane.
   - The far ground pier is the **intermediate terrace pier** at 0.644 × 14.93 m = 9.61 m from the SE corner (from 1111), not the NW corner. The loggia zone lies beyond it.
   - Scale-free ratios along the corner line are also given; they are independent of the reference length.
4. Uncertainty: 2,000 Monte Carlo runs with ±1.5 px on every point and ±25 px on the principal point (`scripts/photo_metrology.py`).
5. Lens check: long facade edges in 1, 11, 111 and 1111 are straight to within about 1 px over the measured spans, so no significant distortion over the regions used. The 360-viewer crops 11 and 111 were **not** used numerically; only their features were noted.

## Results

| Quantity | Photo 1111 | Photo 1 (own scale) | Photo 1 ratio × 13.14 | Combined (lo–best–hi) | Model |
|---|---|---|---|---|---|
| Parapet top above grade | **13.14** [12.92–13.39] | 14.61 [13.57–15.75] | — | 12.9 – **13.2** – 14.0 | 13.45 |
| Terrace soffit (L1 slab underside) | 3.37 [3.19–3.56] | 3.83 [3.55–4.15] | 3.45 (ratio 0.26 in both photos) | 3.2 – **3.4** – 3.9 | 4.15 |
| L1 FFL above grade (soffit + ~0.45 slab) | — | — | — | 3.6 – **3.9** – 4.2 | 4.45 |
| Upper floor-to-floor | 4.27 [4.13–4.40] (loggia repeat) | — | 3.95 (tray tops) / 4.35 (tray bottoms) | 3.95 – **4.2** – 4.4 | 4.0 |
| L2 FFL above grade | — | — | — | 7.7 – **8.1** – 8.4 | 8.45 |
| Roof slab top | — | — | roof fascia bottom 12.0 | 11.9 – **12.3** – 12.6 | 12.45 |
| Parapet above roof slab | ~0.9 | — | — | 0.8 – **0.9** – 1.1 | 1.0 |
| SE glazing height L1 / L2 (tray top → next tray bottom) | — | — | 2.73 / 2.97 | 2.5–3.2 | 2.6 |
| Solid upstand (tray / loggia balustrade) above FFL | ~1.1 | — | ~1.15 | 0.9 – **1.1** – 1.3 | (tray 0.6 + sill 0.6) |
| Loggia width / opening height | 4.96 [4.77–5.15] / 2.64 | — | — | **5.0** / **2.65** | 5.0 × 3.0 (depth not measurable) |
| Terrace depth along SE facade | — | 5.38 [4.69–6.11] | 4.86 | 4.5 – **5.0** – 6.1 | 7.0 |
| Intermediate terrace pier from SE corner | 9.61 | — | — | 9.3 – 9.6 – 9.9 | (columns at 0.55 L) |

SE corner stack from photo 1 ratios × 13.14 m (above grade):
- terrace soffit 3.45
- L1 tray top 5.07
- L2 tray bottom 7.80
- L2 tray top 9.02
- roof fascia bottom 12.00
- parapet top 13.14

## Verdict on the current model
| Model value | Verdict | Recommended |
|---|---|---|
| Parapet top 13.45 m | consistent (within range) | keep 13.2–13.45 |
| Floor-to-floor 4.0 m | slightly low | **4.2 m** |
| FFL0 0.45 m | not measurable from these photos (grade only); plinth steps seen in the CIU photo | keep 0.45 |
| L1 FFL 4.45 m | too high | **≈3.9 m** above grade, so a ground storey FFL0→FFL1 of ≈3.45 m. This is the least certain value: it depends on the slab thickness assumed under the soffit. |
| Roof slab top 12.45 m | consistent | 12.3 (3.9 + 2 × 4.2) |
| Glazing 2.6 m (long facades) | slightly short | 2.7–2.9 m |
| Terrace depth 7.0 m | too deep | **5.0 m** |
| Loggia 5.0 × 3.0 m | width consistent; depth unmeasured | keep |
| SW porch 5.2 m, corner pier, SW opening only | geometry type wrong | open the corner on both the SW and SE faces with no corner pier; width unmeasured |

**Consistency check:** with L1 FFL ≈ 3.9 m, roof ≈ 12.3 m and parapet ≈ 0.9 m, the stack closes at 13.2 m. That matches the independently measured 13.14 m (photo 1111).

**Caveats:**
- Grade is taken at the NE corner; the site may slope.
- FFL0 is not observed.
- Photo 1's own absolute scale reads about 10 % higher than 1111, a sensitivity of its calibration. The near-frontal 1111 is preferred for absolute values.

# pointcloud/

**No real point cloud of the EH building exists yet.** No scans, photogrammetry or LiDAR were found in any
public or local source.

| File | What it is |
|---|---|
| `eh_model_reference_sampled.ply` | **SYNTHETIC.** 259,842 points Poisson-sampled from the exterior of the *estimated* model (walls, windows, roof, parapet, shading) in `data/processed/eh_model.json`. Model frame: EPSG:32636 minus `meta.local_origin_utm`, metres, Z up. It is only an ICP target for registering future site data. It is not a measurement. |

Workflow once photos exist:

```bash
. scripts/env.sh
scripts/photogrammetry_pipeline.sh photos/exterior work/ext            # COLMAP CPU -> work/ext/sparse_points.ply
python scripts/register_pointcloud.py work/ext/sparse_points.ply \
       --scale-from measurements/site_distances.csv --out pointcloud/ext_registration.json
python scripts/register_pointcloud.py --make-reference                 # rebuild target after model changes
```

`site_distances.csv` columns are `x1,y1,z1,x2,y2,z2,measured_m`. The two points are picked in the raw cloud (CloudCompare
"point picking"); `measured_m` is the tape/laser distance between the same physical points on site. Use 3 or more pairs
spread across the building. The script reports the median scale and its spread.

Interpretation: after registration, residuals mix registration error with real model error (the model's heights and
openings are estimates). Large systematic residuals indicate where the model should be corrected.

## On-site capture protocol

**Exterior photos (photogrammetry)**
1. Overcast or even light. Avoid hard noon shadows and wet surfaces. Fixed focal length (no zoom), focus locked if possible, ≥12 MP.
2. Walk 2 rings around the whole building:
   - Ring A at ~10–15 m from the facade.
   - Ring B at ~25–35 m, to include the roofline.
   - Step 1–2 m along the facade so consecutive photos overlap **70–80 %**.
3. At every corner, take 5+ photos turning around the corner. Corners tie the facades together.
4. Glass and plain white render have little texture. Include ground, kerbs, trees and signage in the frame.
   Take extra photos of the end walls and the entrance.
5. Place 2+ scale references: a scale bar or A4 checkerboard on the ground near each long facade.
   Also tape-measure 3–5 long distances between sharp, photographed points (window corners, plinth corners)
   and record them in `site_distances.csv`.
6. GPS: leave phone GPS **on**. EXIF positions give rough georeferencing (±5 m) only. The accurate frame comes
   from registration to the footprint plus measured distances.
7. Keep each set in its own folder (`photos/exterior`, `photos/corridor_L0`, …). The pipeline uses one camera model per folder.

**Interior photos** (accessible areas only; respect room/privacy restrictions)
- One walk per corridor per floor, in both directions, with 70–80 % overlap.
- Photograph every stair and the light well from each floor.
- Doorways are good tie points.

**Measurements to take (laser distance meter + tape), record with photo reference**
- Storey heights:
  - Finished floor to finished floor at a stair.
  - Ground-floor FFL above outside grade at each entrance.
- Clear ceiling height in a corridor and in 2–3 classrooms.
- Windows on each facade type:
  - Sill and head heights above FFL.
  - Ribbon length and mullion spacing.
  - Glazing type: count the panes and check for a low-e tint.
- Wall thickness at window/door reveals: exterior walls and the corridor wall.
- Parapet height above the roof.
- Cantilever/overhang depth at each floor on both long facades. Note how far each upper floor projects past the one below.
- Positions of exterior doors and entrances: distance from the nearest building corner.
- Positions of stairs, lifts, toilets and the light well: distance along the corridor from an end wall.
- Corridor width and the depth of 2–3 typical classrooms (EH1xx/2xx/3xx). Check against the FIBAA net areas.

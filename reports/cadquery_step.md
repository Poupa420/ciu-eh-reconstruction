# CadQuery exterior STEP — `models/EH_Massing_cadquery.step`

**What it is:** a CAD (B-rep) representation of the **ESTIMATED** exterior geometry in `data/processed/eh_model.json`, with the same provenance: verified footprint plan, estimated heights and estimated facade dimensions. It is not a survey.
Built headlessly through the `cadquery` MCP server (`inspect`, `export`, `render`) from `scripts/cadquery_exterior.py`. That source reads the model JSON, so rebuilding is one call: `exec(open('scripts/cadquery_exterior.py').read())`.

## Contents (assembly of 63 named solids, local metres, EPSG:32636 minus model origin)
| Part | Count | Source in eh_model.json |
|---|---|---|
| Envelope (footprint extruded 0 → 12.45 m, entrance porch recess cut 5.2 × 4.0 × 3.9 m) | 1 | `footprint.local`, `OP-L0-ENTR` on `W-L0-E00`, `meta.params.entrance` |
| Slab-edge trays L1 / L2 / roof (0.6 / 0.8 / 1.0 m projection) | 6 | type `shading` (kind `tray`) |
| Parapets | 13 | type `parapet` (`plan_quad`, z0..z1) |
| End-wall cladding bands + SW window boxes | 18 | type `cladding` |
| Entrance landing + 2 steps | 3 | types `landing`, `step` |
| Inclined glass louvers (section swept along each facade edge) | 22 | type `louver` (`section`, `s0..s1`, host wall edge) |

Parts are kept as an assembly instead of one boolean union. This is robust, and the names survive into STEP. Frames, mullions, brackets, coping and lettering are not in the STEP; they are in the Blender, GLB and OBJ models.

## Inspect results (cadquery MCP `inspect`)
- Bounding box: X −55.647 → 54.552 (110.20 m), Y −47.123 → 42.132 (89.25 m), Z 0 → 13.45 m.
  - Expected axis-aligned plan 108.8 × 87.4 m plus tray projections (≤ 1.0 m each side) → **matches**. Top = parapet 13.45 m → **matches**.
- Volume 35,171.9 m³. This is the envelope 34,784.2 m³ (footprint 2,793.9 m² × 12.45 m) minus the porch recess (~83 m³), plus trays, parapets, cladding, porch and louvers. Overlapping parts are counted twice, as in any assembly sum.
- Surface area 13,414.7 m². Topology: 63 solids, 446 faces, 960 edges, 640 vertices. The STEP file contains 63 `MANIFOLD_SOLID_BREP`.

## Files
- `models/EH_Massing_cadquery.step` (1.45 MB, assembly STEP)
- `models/EH_Exterior_cadquery.svg` (isometric line drawing, hidden lines off)
- `models/EH_Exterior_cadquery.png` (isometric shaded, MCP offscreen render)
> Regenerated after the louver-clearance fix (lean capped so the louver top stays ≥10 cm off the wall face); 63 solids, area 13,414.7 m².

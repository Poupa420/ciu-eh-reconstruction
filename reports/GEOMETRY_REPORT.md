# Geometry report (V3)

> **TL;DR**
> 1. Footprint (verified plan, not surveyed): 2,793.9 m², perimeter 284.2 m, 119.3 m long, 15–28.5 m wide, long axis 50.0° true.
> 2. Levels (image-derived by single-view photo metrology, ±0.3 m): FFL 0.45 / 3.90 / 8.10 m. Roof 12.30 m. Parapet top 13.20 m (range 12.9–14.0).
> 3. Per-storey enclosed area 2,665 + 2,778 + 2,778 = **8,221 m²** vs 8,286 m² reported (−0.8 %).
> 4. Glazing 1,980 m², WWR 56.7 % of gross wall (model count; NW glazing continuous per user photo 2).
> 5. CRS EPSG:32636, origin E 538041 N 3897717, grid convergence 0.241°. All element meshes are watertight.

## Footprint evidence
| Source | Area m² | vs OSM |
|---|---|---|
| OSM way 690488226 (primary) | 2,793.9 | — |
| Microsoft ML footprint | 2,816.9 | IoU 0.641, Hausdorff 6.85 m, centroid 6.17 m |
| CIU campus map `build-20` | 4,309.9 | 76.1 m offset (schematic); IoU 0.569 after shifting |
| Yandex POI | point | inside |
| Sentinel-2 10 m roof brightness | 254 inside vs 180 in the ring | confirms position |

## Levels — `reports/height_metrology.md`
| Level | FFL m | Storey height m | Basis |
|---|---|---|---|
| L0 Ground | 0.45 | 3.45 | FFL0 from entrance steps (estimated). L1 from terrace soffit 3.4 m + slab |
| L1 First | 3.90 (3.6–4.2) | 4.2 | Photo metrology, scale = NE end 14.93 m (OSM) |
| L2 Second | 8.10 (7.7–8.4) | 4.2 (3.95–4.4) | Photo metrology |
| Roof | 12.30 (11.9–12.6) | parapet 0.9 (0.8–1.1) | Photo metrology |

## Facades (user photos: corner 1 = ENE, corner 2 = WSW; reference only, not in repo)
| Facade | True azimuth | What the model has | Class |
|---|---|---|---|
| SE (8 segments, ≈119 m) | 128–155° | White slab-edge trays stepping out (0.6 / 0.8 / 1.0 m) + inclined glass louvers; upper glazing sill 1.0 m, height 2.8 m; recessed mid-facade bay with 3 columns | image-derived, depths estimated |
| NW (3 segments, 53.1 + 44.2 + 24.7 m) | 312–335° | Flush ribbon with panelled spandrels; continuous glazing (the drone-view 'opaque panels' are internal blinds; rejected after user photo 2) | image-derived |
| NE end (14.9 m) | 51° | Solid white wall, Turkish lettering "EĞİTİM VE İNSANİ BİLİMLER MERKEZİ"; 5.0 m deep open terrace on columns (pier at 9.6 m from the SE corner); stacked 5 × 3 m loggias at the NW corner with 1 m solid parapets + protruding frames | image-derived |
| SW end (28.5 m) | 226° | Grey bands + boxes, English lettering; porch = open corner cut-out (no pier), width estimated | image-derived / estimated |
| Roof | — | Flat, 0.9 m parapet, raised central volume (function unknown) + 2 rooftop boxes (positions estimated from CIU-tour drone panoramas) | image-derived / estimated |

## Element counts (`data/processed/eh_model.json`)
Exterior: 49 walls · 40 windows · 21 cladding · 16 louvers · 16 brackets · 40 frames · 7 columns · 13 parapets + 13 copings · 1 roof + 3 roof volumes · 2 signage · 3 slabs.
Interior (estimated arrangement): 46 rooms · 49 partitions · 48 doors · 6 stairs · 3 toilets · 3 light wells · 11 unallocated zones.
IFC (`models/EH_DigitalTwin.ifc`): 111 IfcWall · 40 IfcWindow · 48 IfcDoor · 5 IfcSlab · 1 IfcRoof · 69 IfcSpace · 6 IfcStair · 19 IfcShadingDevice.

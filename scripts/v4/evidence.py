#!/usr/bin/env python3
"""V4 evidence: OSM vs Microsoft footprint, adopted outline, registers.   .venv/bin/python scripts/v4/evidence.py

Needs no private file: traced plan points are pixel coordinates below, and tour_registration.json (register_tour.py) holds the
pixel -> frame transform. Nothing here moves the building.
"""
import csv, json, pathlib
import numpy as np
from pyproj import Transformer
from scipy.optimize import least_squares, minimize
from shapely.affinity import translate
from shapely.geometry import LineString, Point, Polygon

P = pathlib.Path(__file__).resolve().parents[2]
V4 = P / "data/processed/v4"
O0 = np.array([538041.0, 3897717.0])
UTM = Transformer.from_crs(4326, 32636, always_xy=True)
OSM_WAY, WALL = 690488226, 0.32
KINK = 2  # OSM vertex (-22.09, -30.42), moved to ADOPTED_KINK
ADOPTED_KINK = (-19.7, -29.8)  # rounded from kink_evidence(); checked against it in __main__
V4_CORNER, V4_XY = 4, (3.30, -16.15)  # OSM vertex (3.06, -15.93); photo 1 gives the direction of the short wall before it
loc = lambda ll: np.column_stack(UTM.transform(*np.array(ll, float).T)) - O0


def layers():
    """EH and neighbour outlines in the local frame: OSM ways, Microsoft polygons."""
    j = json.load(open(P / "data/raw/osm/buildings_400m.json"))
    osm = {e["id"]: Polygon(loc([(q["lon"], q["lat"]) for q in e["geometry"]])) for e in j["elements"]
           if e["type"] == "way" and "building" in e.get("tags", {}) and len(e.get("geometry", [])) > 3}
    if OSM_WAY not in osm:
        j = json.load(open(P / "data/raw/osm/near_buildings_detail.json"))
        w = next(e for e in j["elements"] if e["type"] == "way" and e["id"] == OSM_WAY)
        osm[OSM_WAY] = Polygon(loc([(q["lon"], q["lat"]) for q in w["geometry"]]))
    ms = [Polygon(loc(f["geometry"]["coordinates"][0])).buffer(0)
          for f in json.load(open(P / "data/raw/msbuildings/ms_buildings_ciu_400m.geojson"))["features"]]
    return osm, ms


iou = lambda a, b: a.intersection(b).area / a.union(b).area


def align(a, b):
    """Translation of a that maximises IoU with b -> (dx, dy), IoU."""
    q = min((minimize(lambda t: -iou(translate(a, *t), b), x0, method="Nelder-Mead")
             for x0 in ([0, 0], [b.centroid.x - a.centroid.x, b.centroid.y - a.centroid.y])), key=lambda q: q.fun)
    return q.x, -q.fun


def adopted(osm):
    """OSM ring with the first SE kink and corner v4 moved; every other vertex is the OSM one."""
    ring = np.array(osm.exterior.coords)[:-1]
    new = ring.copy(); new[KINK], new[V4_CORNER] = ADOPTED_KINK, V4_XY
    return ring, new


def footprint(version, extra=None):
    osm, ms = layers(); O = osm[OSM_WAY]; M = max(ms, key=lambda q: q.intersection(O).area)
    t, i = align(M, O); Ma = translate(M, *t)
    tour = json.load(open(V4 / "tour_registration.json"))["polygons_local"]
    ring, new = adopted(O); A = Polygon(new)
    verts = []
    for k, (p, q) in enumerate(zip(ring, new)):
        dm = Ma.exterior.distance(Point(p)); moved = bool(np.hypot(*(p - q)) > 1e-6)
        v = dict(index=k, xy=q.round(3).tolist(), osm_xy=p.round(3).tolist(), moved_m=round(float(np.hypot(*(p - q))), 2),
                 confidence="INFERRED" if moved else "IMAGE-DERIVED", sources=["OSM-EH", "MS-EH"] + {KINK: ["TOUR-PLAN", "CIU-PHOTOS"], V4_CORNER: ["CIU-PHOTOS"]}.get(k, []),
                 aligned_ms_distance_m=round(dm, 2), uncertainty_m=1.0 if moved else round(max(1.0, dm), 1))
        if moved:
            v["adopted_to_aligned_ms_m"] = round(Ma.exterior.distance(Point(q)), 2)
            v["reason"] = ("Photo 1 shows the wall between v3 and v4 running at 46.6-47.2 deg; the OSM vertices give 50.4 deg. Moving v4 by 0.33 m "
                           "gives 47.0 deg. Only the direction is evidence; the split between v3 and v4 is a choice.") if k == V4_CORNER else ("Three signs put this kink about 2.5 m NE of the OSM one. (a) The far wall of stair SE2 runs at 44 deg in the registered tour plan, "
                           "like the SW facade segment (50 deg) and unlike the next one (25 deg), so the kink is at or beyond the wall's NE end, outer face "
                           "(-19.98, -29.53). (b) The corridor kink plus the mean corridor-to-facade offset at the other three kinks gives (-19.2, -29.6), "
                           "SD (0.9, 1.4) m. (c) The aligned Microsoft outline passes 0.4 m from the adopted point. The exterior photo solve is weaker "
                           "(+/-2.5 m) and falls slightly further E.")
        verts.append(v)
    r = lambda poly: np.round(np.array(poly.exterior.coords)[:-1], 3).tolist()
    out = dict(version=version, frame="EPSG:32636 minus (538041, 3897717), m", note="Shape uncertainty is per vertex. Absolute position is separate: see position.",
               supersedes="v1 and v2 moved the first SE kink to (-18.00, -30.91) because of a tour registration rotated by 1.6 deg; withdrawn.",
               osm=dict(outline=r(O), area_m2=round(O.area, 1), role="reference and georeference", licence="ODbL 1.0"),
               microsoft=dict(outline=r(M), area_m2=round(M.area, 1), role="reference only", licence="ODbL 1.0"),
               v4_adopted=dict(outline=new.round(3).tolist(), area_m2=round(A.area, 1), perimeter_m=round(A.length, 1), vertices=verts),
               osm_vs_microsoft=dict(raw_iou=round(iou(O, M), 3), raw_hausdorff_m=round(O.exterior.hausdorff_distance(M.exterior), 2),
                                     best_shift_ms_to_osm_m=t.round(2).tolist(), iou_after_shift=round(float(i), 3),
                                     hausdorff_after_shift_m=round(O.exterior.hausdorff_distance(Ma.exterior), 2)), **(extra or {}))
    assert A.is_valid and A.exterior.is_simple and len(new) == len(ring)
    for k, p in tour.items():
        assert Polygon(p).difference(A).area < 1.0, f"{k} outside adopted outline"   # registration rms is 1.1 m
    assert A.exterior.distance(LineString(tour["stair_SE2"][2:4])) > WALL and A.contains(LineString(tour["stair_SE2"][2:4]))
    json.dump(out, open(V4 / "footprint.json", "w"), indent=1)
    return out


def campus_offsets(osm, ms):
    """Microsoft -> OSM best shift for every building with a one-to-one match and IoU > 0.8 after the shift."""
    out = []
    for i, q in osm.items():
        c = [m for m in ms if m.intersection(q).area > .2 * max(q.area, m.area)]
        if len(c) == 1:
            t, s = align(c[0], q)
            if s > .8:
                out.append([i, *t.round(2).tolist(), round(float(s), 3)])
    return out


def sentinel_shift(poly, band, sat=254.0):
    """Shift of poly that best explains 10 m Sentinel-2 brightness (blurred roof mask, linear, clipped). Coarse: a few metres."""
    import rasterio
    from affine import Affine
    from rasterio.features import rasterize
    from scipy.ndimage import gaussian_filter
    with rasterio.open(P / "data/raw/imagery/S2B_36SWD_20260820_0_L2A_TCI_crop600m.tif") as s:
        img, tr = s.read(band).astype(float), s.transform
    h, k = img.shape[0], 10
    x0, y0 = tr.c - O0[0], tr.f - O0[1]
    near = np.array([[poly.distance(Point(x0 + 10 * (c + .5), y0 - 10 * (r + .5))) < 25 for c in range(h)] for r in range(h)])

    def cost(t):
        m = rasterize([(translate(poly, *t), 1)], (h * k, h * k), transform=Affine(1, 0, x0, 0, -1, y0)).astype(float)
        m = gaussian_filter(m, 4.5).reshape(h, k, h, k).mean((1, 3))[near]
        y, A = img[near], np.c_[m, np.ones(m.size)]
        c = np.linalg.lstsq(A, y, rcond=None)[0]
        for _ in range(8):
            c = np.linalg.lstsq(A, np.where((y >= sat) & (A @ c > sat), A @ c, y), rcond=None)[0]
        return ((np.minimum(A @ c, sat) - y) ** 2).mean() ** .5
    g = min((cost((x, y)), x, y) for x in range(-12, 13, 3) for y in range(-12, 13, 3))
    return minimize(cost, g[1:], method="Nelder-Mead").x


def tour_refit(osm, use):
    """Rigid fit of the traced tour plan to the OSM facades using only the SE kinks in `use`; returns predicted kink, rms."""
    T = json.load(open(V4 / "tour_registration.json"))["affine_px_to_local"]
    f = lambda p: np.array(p, float) @ np.array([T["dx"], T["dy"]]) + T["origin"]
    O = np.array(osm.exterior.coords)[:-1]
    kin, ko = f([(1161.5, 905), (1060, 696), (900.5, 523), (798, 318)]), np.array([O[2], O[3], O[6], [33.1, 8.7]])
    W = [(f([(599, 322), (617, 364)]), O[11], O[10], WALL), (f([(790, 183), (712, 104)]), O[8], O[9], WALL),
         (f([(1165, 1221), (1281, 1125), (1340, 1091), (1470, 1010)]), O[0], O[1], 0)]
    c0, n = kin.mean(0), np.array([np.sin(np.radians(37.2)), -np.cos(np.radians(37.2))])
    M = lambda p, x: (p - c0) @ np.array([[np.cos(x[0]), np.sin(x[0])], [-np.sin(x[0]), np.cos(x[0])]]) + c0 + x[1:3]

    swc = f([(1165, 1221), (1412, 1045)])  # both ends of the SW wall fix the rotation

    def res(x):
        r = [(M(swc, x) - O[:2]).ravel(), (M(kin, x) + x[3] * n - ko)[use].ravel()]
        for p, a, b, w in W:
            d = (b - a) / np.linalg.norm(b - a); r.append((M(p, x) - a) @ np.array([d[1], -d[0]]) + w)
        return np.concatenate(r)
    x = least_squares(res, [0, 0, 0, 8.8], loss="soft_l1").x
    return (M(kin, x) + x[3] * n)[0], float((res(x) ** 2).mean() ** .5)


def kink_evidence(osm):
    """Direction of stair SE2's far wall against the two OSM segments, and the kink predicted from the other three offsets."""
    T = json.load(open(V4 / "tour_registration.json")); a = T["affine_px_to_local"]
    f = lambda p: np.array(p, float) @ np.array([a["dx"], a["dy"]]) + a["origin"]
    O = np.array(osm.exterior.coords)[:-1]; deg = lambda u: float(np.degrees(np.arctan2(u[1], u[0])) % 180)
    c, b = np.array(T["polygons_local"]["stair_SE2"])[2:4]; u = (c - b) / np.linalg.norm(c - b)
    kin, ko = f([(1161.5, 905), (1060, 696), (900.5, 523), (798, 318)]), np.array([O[2], O[3], O[6], [33.1, 8.7]])
    d = (ko - kin)[1:]
    return dict(stair_wall_deg=round(deg(u), 1), osm_segment_deg=[round(deg(O[2] - O[1]), 1), round(deg(O[3] - O[2]), 1)],
                stair_wall_outer_ne_end=(c + WALL * np.array([u[1], -u[0]])).round(2).tolist(),
                from_corridor_offset=(kin[0] + d.mean(0)).round(2).tolist(), offset_sd=d.std(0, ddof=1).round(2).tolist(),
                sw_wall_length_tour_m=round(float(np.linalg.norm(np.diff(f([(1165, 1221), (1412, 1045)]), axis=0))), 1),
                sw_wall_length_osm_m=round(float(np.linalg.norm(O[1] - O[0])), 2))


def position(new_kink):
    osm, ms = layers(); O = osm[OSM_WAY]; M = max(ms, key=lambda q: q.intersection(O).area)
    c = campus_offsets(osm, ms); d = np.array([r[1:3] for r in c])
    s2 = {n: np.mean([sentinel_shift(q, b) for b in (1, 2, 3)], 0).round(1).tolist() for n, q in (("osm", O), ("microsoft", M))}
    ll = np.array([33.41781, 35.22182])
    dat = {n: (loc([Transformer.from_crs(e, 4326, always_xy=True).transform(*ll)])[0] - loc([ll])[0]).round(1).tolist()
           for n, e in (("ED50", 4230), ("CGRS93", 6311), ("WGS72", 4322))}
    k, rms = tour_refit(O, [1, 2, 3]); ke = kink_evidence(O)
    t = json.load(open(V4 / "tour_registration.json"))["translation_m"]
    return dict(position=dict(
        decision="Frame stays on OSM. Nothing is moved. Absolute position uncertainty 6 m (E and N), independent of the per-vertex shape uncertainty.",
        campus_ms_to_osm=dict(columns=["osm_way", "dx", "dy", "iou_after"], rows=c, mean=d.mean(0).round(2).tolist(), sd=d.std(0, ddof=1).round(2).tolist()),
        sentinel2_shift_needed_m=s2, tour_gps_to_osm_m=np.round(t, 2).tolist(), datum_shift_if_mislabelled_m=dat,
        tour_refit_without_kink=dict(predicted=k.round(2).tolist(), distance_to_adopted_m=round(float(np.hypot(*(k - new_kink))), 2), rms_m=round(rms, 2)),
        first_se_kink=ke,
        hypotheses=[
            dict(h="Different building or building part", predicts="shapes disagree after any shift", verdict="REJECTED: IoU 0.64 -> 0.94 after a pure translation"),
            dict(h="Datum or projection error (ED50, WGS72, grid convergence)", predicts="one constant, known shift for all buildings",
                 verdict="REJECTED for ED50 (117 m), WGS72 (14 m) and convergence (0.25 m at 60 m). CGRS93 mislabelling (3.8 m E-W) has the right size and sign but not the "
                         "building-to-building scatter; not excluded as a part of the offset"),
            dict(h="Imagery georeferencing offset between the two sources, plus roof lean", predicts="same direction on all buildings, metres of scatter",
                 verdict="SUPPORTED: Microsoft lies west of OSM on every matched building"),
            dict(h="Digitising error", predicts="local residuals after the shift", verdict="SUPPORTED locally: up to 2.4 m Hausdorff after the shift, and the first SE kink")],
        unresolved=["Which source has the right absolute position. Sentinel-2 (10 m pixels, saturated roof) sits closer to OSM; the tour's GPS-level "
                    "georeference sits on the other side, towards Microsoft, and is itself metres off elsewhere on campus. One GNSS corner fix settles it.",
                    "DLS cannot help: orthophoto is empty at the site, EH is absent from the buildings layer, parcels are legacy plans.",
                    "Panorama and Yandex points do not separate the two: they fall on the same side of both outlines.",
                    "NE end width: OSM 14.9 m, Microsoft 12.7 m. V3 photo heights used the OSM value; V4 levels no longer depend on it.",
                    "SW end length: OSM 28.49 m and tour plan 27.8 m agree; the photo camera solve asks for 24.8 m."]))


# ---------------------------------------------------------------- registers (pipe-separated, one record per line)
SOURCES = """
OSM-EH|OpenStreetMap way 690488226|vector outline|version 2, 2019-05-22|ODbL 1.0|Plan shape and georeference of the frame|Not a survey; no height, storeys or roof; trace imagery unknown|public|USED
OSM-CTX|OpenStreetMap extract, 400 m|vector outlines|2026-12-21|ODbL 1.0|Neighbour outlines; campus-wide offset test|Neighbour heights|public|USED
MS-EH|Microsoft Global ML Building Footprints|vector outline from imagery|release 2026-02-03|ODbL 1.0|Independent check of plan shape|Absolute position (about 5 m west of OSM campus-wide); no height|public|USED
OVERTURE|Overture Maps buildings|vector outline|release 2026-12-16|ODbL 1.0|Nothing new: it is a copy of the OSM way|Must not be counted as a second confirmation|public|DUPLICATE
CIU-MAP|CIU campus map polygon build-20|schematic polygon|accessed 2026-12-21|(c) CIU, not redistributed|Building name|Position (76 m off) and size|public web page|IDENTITY ONLY
YANDEX|Yandex organisation point|point|accessed 2026-12-21|Yandex terms|Building name at this location|Position to better than the building width|public web page|IDENTITY ONLY
GOOGLE-PANO|Google panoramas (2)|point metadata|2025|Google terms|Identity check only|Never a modelling source; imagery not downloaded|public web page|IDENTITY ONLY
S2|Sentinel-2 L2A, tile 36SWD|10 m raster|2026-08-20|Copernicus open licence|Coarse roof position|Shape, or position better than a few metres|public|USED
COP-DEM|Copernicus DEM GLO-30|30 m raster|2021 release|Copernicus DEM licence|Site elevation about 129 m|Building height|public|USED
DLS|Cyprus DLS INSPIRE services|orthophoto, parcels, buildings|queried 2026-12-21|DLS INSPIRE terms|That no usable DLS data exists for EH|EH outline or position: orthophoto empty at the site, EH absent, parcels are legacy plans|public|NOT USABLE
OAM|OpenAerialMap|catalogue query|2026-12-21|CC BY 4.0|That it holds 0 scenes here|Anything about EH|public|EMPTY
STREET|Mapillary and KartaView|catalogue query|2026-12-21|CC BY-SA 4.0|KartaView holds 0 photos within 200 m; Mapillary not queried (needs a token)|Anything about EH|public|EMPTY
CIU-PHOTOS|CIU web photos of EH (3)|photographs|undated|(c) CIU, not redistributed|Storeys, finishes, corridor hall, SW end and SE facade|Dimensions, except by single-view metrology|public web page|USED
CIU-TOUR360|CIU 360 tour, drone panoramas|panoramas|accessed 2026-12-21|(c) CIU, not redistributed|Roof volumes, SE facade as a smooth zigzag|Dimensions; ground-level detail|public web page|USED
CIU-SDG7|CIU SDG 7 report with audit images|RGB and thermal images|2021 audit|(c) CIU, not redistributed|NW facade glazing; envelope defects|Geometry; thermal images are never used for it|public web page|USED
COMMONS|Wikimedia Commons and Panoramio|photographs|2006-2019|per file|Campus context; SE facade when new|Dimensions; the 2006 photos predate EH|public|CONTEXT
FIBAA|FIBAA accreditation report, room table|table|decision 2024-06-14|(c) FIBAA, facts cited|46 rooms with net area and seats|Room positions; offices, WC and stairs are not listed|public|USED
JSP2023|Akhgar et al. 2023, doi:10.14710/jsp.2023.20714|journal paper|2023|CC BY-SA 4.0 per PDF|Year 2008, 8,286 m2, roof U, lamp count, HVAC|How the area was measured; its storey count (2) conflicts with photos (3)|public|USED
CIU-ENERGY|CIU sustainability documents|reports|various|(c) CIU, not redistributed|Campus energy figures|EH sub-metered consumption|public web page|USED
WEATHER|OneBuilding TMYx Lefkosa and Ercan|hourly weather|2011-2025|CC BY 4.0|Typical climate near the site|On-site weather|public|USED
TOUR-PLAN|Campus 3D tour, floor-plan view and label coordinates|scan-derived plan|2025-07 to 2025-08|third party, no open licence|Ground-floor corridor, six stairs, SW end wall, EH111 and EH114 in metres|Upper floors, facades, rooms not entered; survey-grade position|private pixels, derived values public|USED
TOUR-WALK|Campus 3D tour, eye-level views of the ground floor|panorama views|2025-07 to 2025-08|third party, no open licence|Finishes, doors, stairs, voids, glazed corridor ends, order of rooms|Dimensions; upper floors except what is seen through the voids|private pixels, observations public|USED
TOUR-MEAS|One width clicked in the tour measure tool|measurement|undated|as TOUR-PLAN|One corridor width, 9.19 m|Its exact end points|private|USED
SCAN-A|Phone LiDAR walk-through A|depth and colour frames|not recorded here|project team|Clear height, windows, size and wall angle of one classroom|Room number; whole-building geometry; storey height|private|USED
SCAN-B|Phone LiDAR walk-through B|depth and colour frames|not recorded here|project team|Hall, corridor and one classroom: clear heights, door, windows, wall angle|Room number; corridor width; stairs; a direct floor-to-floor height|private|USED
TEAM-SURVEY|Audit-team site measurements and room counts|notes and tables|undated|project team|Wall 0.32 m, corridor 110 +/- 2 m, wall sections 21/21/19 m, first-floor room states|Second floor (not surveyed); stair areas are rounded; stair count (4) conflicts with the tour (6)|private|USED
TEAM-SKETCH|Sketch and plan drawn from it|sketch|undated|project team|Order of spaces along the corridor|Scale; values marked ~ are estimates|private|CONTEXT
TEAM-PHOTOS|Corridor walk photos (11)|photographs|undated|project team, tour images|Finishes, skylight void, seating area|Dimensions|private|USED
USER-PHOTOS|Exterior corner photos used for V3|photographs|undated|owner, not stored in the repo|NE end, loggias, SE and NW facades, heights by metrology|Files are absent, so the V3 metrology cannot be re-run here|private|USED IN V3
CHAT-EXPORT|inputs/whatsapp|chat archive|-|-|Nothing: the folder is empty|Everything it was expected to hold|private|MISSING
SITE-INPUTS|inputs/exterior, inputs/interior, inputs/paper_notes|photographs and notes|-|-|Nothing: the folders are empty|Everything they were expected to hold|private|MISSING
AUDIT-SHEET|Online audit spreadsheet named in the team package|spreadsheet|-|project team|Nothing here: not opened in this work|Its contents|private|NOT PROCESSED
"""
S_COLS = "id name type date licence proves does_not_prove access status".split()

D_COLS = "element value unit source_ids class uncertainty conflicts".split()
DIMS = """
Footprint area, OSM|{osm}|m2|OSM-EH|IMAGE-DERIVED|about +/-3 %|Microsoft {ms} m2; V3 called this verified
Footprint area, V4 adopted|{v4}|m2|OSM-EH;TOUR-PLAN|INFERRED|about +/-3 %|{dA} m2 more than OSM, from two moved corners
First SE kink, V4|{kink}|m (x, y)|TOUR-PLAN;OSM-EH;CIU-PHOTOS|INFERRED|1.0 m|OSM (-22.09, -30.42), moved {mv} m; photo solve x about -18, +/-2.5 m; withdrawn v2 value (-18.00, -30.91)
SE corner v4, V4|(3.30, -16.15)|m (x, y)|CIU-PHOTOS;OSM-EH|INFERRED|1.0 m|OSM (3.06, -15.93); photo 1 direction 46.6-47.2 deg against 50.4 deg in OSM
Other outline vertices|see footprint.json|m (x, y)|OSM-EH;MS-EH|IMAGE-DERIVED|1.0-{umax} m per vertex|Distance to aligned Microsoft outline
Absolute position|0, 0|m offset|OSM-EH|IMAGE-DERIVED|6 m|Microsoft needs {shift} m to reach OSM
Tour registration|{rot}|deg|TOUR-PLAN;OSM-EH|INFERRED|rms {rms} m|Version 1 used +0.28 deg: wrong, SW wall ends were left out
Tour plan scale|10.92|px/m|TOUR-PLAN|IMAGE-DERIVED|0.5 %|Two EH labels 10.920; nine campus labels 10.927
Overall length|119.3|m|OSM-EH|IMAGE-DERIVED|3 m|Microsoft 122.4 m
Bounding width|30.7|m|OSM-EH|IMAGE-DERIVED|1 m|Microsoft 30.5 m
SW end length|{sw_osm}|m|OSM-EH;TOUR-PLAN|IMAGE-DERIVED|1 m|Tour plan {sw_tour} m supports OSM; photo camera solve 24.8 m does not
NE end width|14.93|m|OSM-EH|IMAGE-DERIVED|2.3 m|Microsoft 12.66 m
Facade kink spacing (one module)|42.1-42.4|m|TOUR-PLAN|IMAGE-DERIVED|0.4 m|OSM 44.2-44.4 m, about 5 % longer
Storey height|{storey}|m|SCAN-A;SCAN-B;CIU-PHOTOS;TOUR-PLAN|INFERRED|{u_storey} m|V3 3.45 m ground and 4.20 m upper; not measured directly
FFL L0 / L1 / L2|{ffl}|m|SCAN-B;CIU-PHOTOS|INFERRED|L0 {u_ffl0} m, storey {u_storey} m|V3 0.45 / 3.90 / 8.10
Roof slab top|{roof}|m|SCAN-B;CIU-PHOTOS|INFERRED|{u_roof} m|V3 12.30 m
Parapet top|{parapet}|m|SCAN-B;CIU-PHOTOS|INFERRED|{u_parapet} m|V3 13.20 m
Hall void ceiling above lower hall ceiling|{void_rise_B}|SCAN-B|VERIFIED|{u_void_rise_B} m|Equals the storey height only if both ceilings hang equally below their slabs
Classroom clear height, room A|{ceil_room_A}|SCAN-A|VERIFIED|{u_ceil_room_A} m|V3 assumed 3.00 m; rules out a 3.45 m storey
Classroom clear height, room B|{ceil_room_B}|SCAN-B|VERIFIED|{u_ceil_room_B} m|As above
Corridor clear height|{ceil_corridor_B}|SCAN-B|VERIFIED|{u_ceil_corridor_B} m|V3 assumed 3.00 m
Entrance hall clear height, lower ceiling|{ceil_hall_B}|SCAN-B|VERIFIED|{u_ceil_hall_B} m|none
Window sill above floor, room A|{win_sill_A}|SCAN-A|VERIFIED|{u_win_sill_A} m|V3 0.50 m on the ground floor
Window sill above floor, room B|{win_sill_B}|SCAN-B|VERIFIED|{u_win_sill_B} m|As above
Window head above floor, room A|{win_head_A}|SCAN-A|VERIFIED|{u_win_head_A} m|V3 2.50 m on the ground floor
Window head above floor, room B|{win_head_B}|SCAN-B|VERIFIED|{u_win_head_B} m|As above; rooms A and B differ by 0.14 m
Window transom, room A, bottom|{win_transom_bottom_A}|SCAN-A|VERIFIED|{u_win_transom_bottom_A} m|none
Window transom, room B, bottom|{win_transom_bottom_B}|SCAN-B|VERIFIED|{u_win_transom_bottom_B} m|none
Sill depth, room A|{win_depth_A}|SCAN-A|VERIFIED|{u_win_depth_A} m|Parapet face to window frame, not the full wall; team wall 0.32 m
Door height, over frame|{door_height_B}|SCAN-B|VERIFIED|{u_door_height_B} m|none
Door width, over frame|{door_frame_width_B}|SCAN-B|VERIFIED|{u_door_frame_width_B} m|none
Angle between side walls and window wall|about 80|deg|SCAN-A;SCAN-B|VERIFIED|2 deg|V3 used right angles; one recess measured 88 deg
Room A, depth x width|7.36 x 5.02|m|SCAN-A|ESTIMATED|0.15 x 0.17 m|37.5 m2 as reported by the scan; no published ground-floor classroom is below 49.1 m2
Room B, depth x width|7.40 x 4.89|m|SCAN-B|ESTIMATED|0.30 x 0.07 m|36.8 m2 as reported by the scan; as above, cause unknown, nothing adjusted
Corridor length|110.8|m|TOUR-PLAN|IMAGE-DERIVED|1 m|Team 110 +/- 2 m: agrees; an earlier reading of the tour gave about 112 m
Corridor area, ground floor|689.8|m2|TOUR-PLAN|IMAGE-DERIVED|15 m2|Team plan estimate 698 m2; interior model {m_cor} m2; excludes stairs
Corridor widest section|9.19|m|TOUR-MEAS|VERIFIED|0.2 m|Traced plan 9.5 m
Corridor narrow sections|3.4-3.5|m|TOUR-PLAN|IMAGE-DERIVED|0.3 m|Team sketch 3.8-4.4 m (estimates); V3 model parameter 3.6 m
Corridor SE wall sections|21, 21, 19|m|TEAM-SURVEY|VERIFIED|1 m|Traced plan 18.4-21 m, section match not confirmed
Ground-floor stairs|6|count|TOUR-PLAN|IMAGE-DERIVED|0|Team counted 4; upper flights not seen
Ground-floor stair area, model|{m_st}|m2|TOUR-PLAN|INFERRED|30 m2|Team 180 m2 for four stairs (50, 50, 50, 30), entry included
Lower stair flights|10-11|risers|TOUR-PLAN|IMAGE-DERIVED|1|22 risers per storey is a fit to the storey height, not a count
EH114 net area|28.4|m2|FIBAA|INFERRED|published value|Traced 27.7 m2: agrees
EH111 net area|98.1|m2|FIBAA|INFERRED|published value|Traced 84.4 m2, model {m_111} m2: does not fit
EH101-103 net area|49.1 each|m2|FIBAA|INFERRED|published value|About 18 m2 short each in the model between stair SE2 and the porch
Exterior wall thickness|0.32|m|TEAM-SURVEY|VERIFIED|0.02 m|V3 used 0.30 m
Window frame depth|0.05|m|TEAM-SURVEY|VERIFIED|0.01 m|none
Slab thickness|0.30|m|none|ESTIMATED|0.2-0.4 m|none
NE terrace depth|5.0|m|USER-PHOTOS|IMAGE-DERIVED|4.5-6.1 m|Exterior model 6 m (5.0-6.9), from the drone view
Loggia width|5.0|m|USER-PHOTOS|IMAGE-DERIVED|4.8-5.2 m|Depth 3.0 m is ESTIMATED
Storeys|3|count|CIU-PHOTOS;FIBAA|IMAGE-DERIVED|0|JSP2023 says 2
Reported floor area|8286|m2|JSP2023|INFERRED|method unknown|3 x V4 outline = {gfa3} m2; 3 x OSM outline = 8,382 m2; both before cut-outs
Listed room area, 46 rooms|3203.3|m2|FIBAA|INFERRED|published value|Level of AMFI4 (353.7 m2) unconfirmed
"""

U_COLS = "rank item range geometry_effect energy_effect class how_to_close".split()
UNC = """
1|Wall and glazing U-values, SHGC|wall 0.6-2.2, glazing 1.8-5.7 W/m2K; team: no insulation|none|HIGH: heating and cooling loads|ESTIMATED|Window label or frame photo; wall build-up at an opening
2|Conditioned area: corridor, stairs, lobby|unconditioned {m_u0:.0f}-{m_u1:.0f} m2 on the ground floor, without or with stairs|none|HIGH: conditioned area and intensity|INFERRED|Confirm which stairs, lobbies and upper corridors have no conditioning
3|Upper-floor layout|unknown|HIGH: interior|MEDIUM: zoning and gains|ESTIMATED|Walk both upper floors with a plan; the second floor is not surveyed
4|Room sizes against the published list|scanned rooms about 24 % below 49.1 m2; EH101-103 short by 18 m2 each|HIGH: ground-floor partitions|MEDIUM: room areas and loads|ESTIMATED|Read the numbers of the two scanned rooms; tape one 49.1 m2 room
5|Window sizes away from the two scanned rooms|sill and head +/-0.2 m; upper floors not scanned|MEDIUM: facades|HIGH: solar gain|IMAGE-DERIVED|Tape one window bay per facade and storey
6|Storey height|{u_storey} m per storey; roof {u_roof} m, parapet {u_parapet} m|HIGH: all levels|MEDIUM: volume, facade area|INFERRED|Laser one floor-to-floor height in a stair
7|Ground-floor setbacks (terrace, porch, SE bay)|depths +/-1-1.5 m; {m_out} m2 of traced corridor falls outside the walls|MEDIUM|MEDIUM: exposed floors|IMAGE-DERIVED|Tape the depths
8|Stair count|6 in the tour, 4 in the team survey|MEDIUM: cores and landings|LOW: 33 m2 of unconditioned area|IMAGE-DERIVED|Count on site
9|OSM kink spacing 5 % longer than the tour|2 m per module|MEDIUM: position of stairs and bays|LOW|IMAGE-DERIVED|Tape two kinks on the SE facade
10|Shading depth on the SE facade|0.4-1.5 m|LOW|MEDIUM: solar gain|IMAGE-DERIVED|Tape one shelf per level
11|SW end length|24.8-28.5 m|MEDIUM|LOW|IMAGE-DERIVED|Tape measure
12|NE end width|12.7-14.9 m|MEDIUM|LOW|IMAGE-DERIVED|Tape measure
13|First SE kink|1.0 m; {dA} m2 per floor against OSM|LOW|LOW: under 1 % of floor area|INFERRED|Tape SW corner to first kink
14|Other outline vertices|1.0-{umax} m|LOW|LOW|IMAGE-DERIVED|Facade tape
15|Slab build-up|0.2-0.4 m|LOW|LOW|ESTIMATED|Measure at a stair opening
16|Exterior wall thickness|0.02 m|LOW|LOW|VERIFIED|Closed
17|Absolute position|6 m|none on shape|none|IMAGE-DERIVED|One GNSS fix on a building corner
"""


def rows(txt, n, **kw):
    """Records of a register text; {name} fields are filled from kw."""
    r = [l.split("|") for l in txt.format(**kw).strip().splitlines()]
    assert all(len(x) == n for x in r), [x for x in r if len(x) != n]
    return r



def registers(f):
    a = f["v4_adopted"]; k = a["vertices"][KINK]
    kw = dict(osm=f["osm"]["area_m2"], ms=f["microsoft"]["area_m2"], v4=a["area_m2"], dA=round(a["area_m2"] - f["osm"]["area_m2"], 1),
              kink="({:.2f}, {:.2f})".format(*k["xy"]), mv=k["moved_m"], gfa3=f"{3 * a['area_m2']:,.0f}",
              umax=max(v["uncertainty_m"] for v in a["vertices"]), shift="({}, {})".format(*f["osm_vs_microsoft"]["best_shift_ms_to_osm_m"]))
    lv, tr = json.load(open(V4 / "levels.json")), json.load(open(V4 / "tour_registration.json"))
    im = json.load(open(V4 / "interior.json")); L0 = im["meta"]["summary"]["L0"]   # rerun after interior.py
    m_u0 = L0["corridor_m2"] + L0["other_open_m2"]
    kw |= dict(m_cor=L0["corridor_m2"], m_st=L0["stairs_m2"], m_u0=m_u0, m_u1=m_u0 + L0["stairs_m2"],
               m_111=next(e["net_area_m2"] for e in im["elements"] if e["id"] == "INT-L0-SPACE-EH111"),
               m_out=round(sum(q["m2"] for q in im["meta"]["corridor_trace_outside_exterior_walls_m2"]), 1))
    ke, u = f["position"]["first_se_kink"], lv["uncertainty_m"]
    kw |= dict(rot=round(tr["rotation_deg"], 2), rms=tr["rms_m"], sw_osm=ke["sw_wall_length_osm_m"], sw_tour=ke["sw_wall_length_tour_m"],
               storey=lv["storey_height"], ffl=" / ".join(f"{v:.2f}" for v in lv["ffl"].values()), roof=lv["roof_slab_top"], parapet=lv["parapet_top"],
               u_storey=u["storey"], u_roof=u["roof"], u_parapet=u["parapet"], u_ffl0=u["ffl_L0"])
    def scan_rows(o):
        if isinstance(o, dict):
            if "value_m" in o:
                yield o
            o = o.values()
        elif not isinstance(o, list):
            return
        for v in o:
            yield from scan_rows(v)
    for r in scan_rows(json.load(open(V4 / "scan_metrology.json"))):
        kw[r["id"]], kw["u_" + r["id"]] = f"{r['value_m']:.2f}|m", f"{r['u_total_m']:.2f}"
    src = [dict(zip(S_COLS, r)) for r in rows(SOURCES, len(S_COLS))]
    dim, unc = rows(DIMS, len(D_COLS), **kw), rows(UNC, len(U_COLS), **kw)
    ids = {s["id"] for s in src}
    assert len(ids) == len(src)
    assert all(i in ids | {"none"} for r in dim for i in r[3].split(";")), "unknown source id"
    assert {r[4] for r in dim} | {r[5] for r in unc} <= {"VERIFIED", "IMAGE-DERIVED", "INFERRED", "ESTIMATED", "ILLUSTRATIVE", "MISSING"}
    json.dump(dict(meta=dict(generated_by="scripts/v4/evidence.py"), sources=src), open(V4 / "source_register.json", "w"), indent=1, ensure_ascii=False)
    for path, cols, data in ((V4 / "dimension_register.csv", D_COLS, dim), (P / "reports/V4_DIMENSION_REGISTER.csv", D_COLS, dim),
                             (P / "reports/V4_UNCERTAINTY_REGISTER.csv", U_COLS, unc)):
        with open(path, "w", newline="") as h:
            w = csv.writer(h, lineterminator="\n"); w.writerow(cols); w.writerows(data)
    q, o = f["position"], f["osm_vs_microsoft"]
    md = ["# V4 source register", "", "Generated by `scripts/v4/evidence.py`. Private sources carry neutral ids; only derived values are published.", "",
          "| Id | Source | Type | Date | Licence | Proves | Does not prove | Access | Status |", "|" + "---|" * 9]
    md += ["| " + " | ".join(s.values()) + " |" for s in src]
    md += ["", "## OSM and Microsoft outlines", "",
           f"The two outlines have the same shape but different positions. Raw IoU is {o['raw_iou']}; after moving Microsoft by "
           f"{tuple(o['best_shift_ms_to_osm_m'])} m it is {o['iou_after_shift']}, with {o['hausdorff_after_shift_m']} m Hausdorff distance left.",
           f"On {len(q['campus_ms_to_osm']['rows'])} matched campus buildings the mean shift is {tuple(q['campus_ms_to_osm']['mean'])} m "
           f"(SD {tuple(q['campus_ms_to_osm']['sd'])} m).", "", "| Explanation | It predicts | Result |", "|---|---|---|"]
    md += [f"| {h['h']} | {h['predicts']} | {h['verdict']} |" for h in q["hypotheses"]]
    md += ["", f"**Decision.** {q['decision']}", "", "**Unresolved**", ""] + [f"- {u}" for u in q["unresolved"]]
    (P / "reports/V4_SOURCE_REGISTER.md").write_text("\n".join(md) + "\n")


if __name__ == "__main__":
    f = footprint(4, position(np.array(ADOPTED_KINK)))
    registers(f)
    o, q = f["osm_vs_microsoft"], f["position"]
    assert o["iou_after_shift"] > .9 > o["raw_iou"]
    assert all(r[1] > 0 for r in q["campus_ms_to_osm"]["rows"]), "offset direction is not campus-wide"
    ke, k = q["first_se_kink"], np.array(ADOPTED_KINK)
    sw, nxt = ke["osm_segment_deg"]
    assert abs(ke["stair_wall_deg"] - sw) < abs(ke["stair_wall_deg"] - nxt), "SE2 wall is not parallel to the SW facade segment"
    assert max(np.hypot(*(k - ke[n])) for n in ("stair_wall_outer_ne_end", "from_corridor_offset")) < 1.0, "adopted kink left its evidence"
    print(json.dumps({**o, "area": f["v4_adopted"]["area_m2"], **{k: q[k] for k in list(q)[1:5]}, "refit": q["tour_refit_without_kink"], "kink": ke}, default=float))

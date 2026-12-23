#!/usr/bin/env python3
"""CIU Education & Humanities (EH) building: evidence -> model spec -> IFC + EnergyPlus (+ Blender).

    . scripts/env.sh
    python scripts/reconstruct.py              # geometry, registers, IFC, IDFs, Blender file + renders
    python scripts/reconstruct.py --simulate   # ...and run the EnergyPlus scenarios

Every element carries a confidence class:
  verified      - plan geometry agreed by >=2 independent datasets (not surveyed on site)
  image-derived - existence/shape seen in photographs; dimensions estimated
  estimated     - dimension not observed; explicit engineering estimate with range
  provisional   - interior framework placeholder; arrangement NOT evidenced
  missing       - known to exist (or likely) but no usable geometry evidence
"""
import argparse, csv, json, math, os, pathlib, shutil, sqlite3, subprocess, sys
import numpy as np
import shapely
import shapely.ops
from shapely.geometry import LineString, Point, Polygon, mapping
from shapely.geometry.polygon import orient
from pyproj import Transformer

P = pathlib.Path(__file__).resolve().parents[1]
RAW, PROC = P / "data" / "raw", P / "data" / "processed"
EPSG = 32636  # WGS 84 / UTM zone 36N
TO_UTM = Transformer.from_crs(4326, EPSG, always_xy=True)
TO_LL = Transformer.from_crs(EPSG, 4326, always_xy=True)
OSM_WAY = 690488226
REF_PT = ("user reference point", 33.41755796722664, 35.222038192597694)
PANOS = [("Google pano CIABIhB4f8Tl2c4HiZP1_VoJEvqM", 33.417745, 35.2217997),
         ("Google pano CIABIhAonOy38N3HNsDLrHYsC-mL", 33.4181235, 35.2216754)]
YANDEX_PT = ("Yandex org 102156342898", 33.418025, 35.221797)

# name: (value, low, high, confidence, basis)
PARAM = {
    "storeys": (3, 3, 3, "image-derived", "CIU photo 1 shows ground + 2 upper floors; FIBAA room numbers EH1xx/EH2xx/EH3xx; "
                "JSP 2023 text says '2-story' (logged as discrepancy D2)"),
    "ffl_ground": (0.45, 0.15, 0.75, "estimated", "raised entrance with steps visible in CIU photo 1; not measured"),
    "ffl_levels": ((0.45, 3.90, 8.10), (0.15, 3.60, 7.80), (0.75, 4.20, 8.50), "image-derived", "single-view metrology of user photos 1111 + 1, scale = OSM NE end width 14.93 m (reports/height_metrology.md); not surveyed; ground FFL 0.45 from entrance steps"),
    "roof_slab_top": (12.30, 12.00, 12.80, "image-derived", "single-view metrology of user photos 1111 + 1, scale = OSM NE end width 14.93 m (reports/height_metrology.md); not surveyed"),
    "floor_to_floor": (4.20, 3.95, 4.40, "image-derived", "upper storeys; single-view metrology of user photos 1111 + 1, scale = OSM NE end width 14.93 m (reports/height_metrology.md); not surveyed"),
    "ceiling_clear": (3.00, 2.70, 3.50, "estimated", "typical classroom clear height; not measured"),
    "slab_t": (0.30, 0.20, 0.40, "estimated", "typical RC slab incl. finishes; not measured"),
    "wall_t": (0.30, 0.20, 0.40, "estimated", "typical RC frame + infill + render; not measured"),
    "parapet_h": (0.90, 0.60, 1.20, "image-derived", "parapet top 13.2 m (12.9-14.0) single-view metrology of user photos 1111 + 1, scale = OSM NE end width 14.93 m (reports/height_metrology.md); not surveyed"),
    "win_sill": (1.00, 0.80, 1.20, "image-derived", "upper storeys: solid upstand ~1.1 m (trays/louvers) below the glazing; single-view metrology of user photos 1111 + 1, scale = OSM NE end width 14.93 m (reports/height_metrology.md); not surveyed"),
    "win_h_long": (2.80, 2.60, 3.00, "image-derived", "upper glazing 2.7-2.95 m; single-view metrology of user photos 1111 + 1, scale = OSM NE end width 14.93 m (reports/height_metrology.md); not surveyed"),
    "win_l0": ((0.50, 2.50), (0.3, 2.2), (0.7, 2.8), "estimated", "ground-floor ribbon (storey 3.45 m); proportions from user photos 2/111"),
    "mullion_spacing": (1.30, 1.10, 1.60, "image-derived", "glazing panel width ~ half its height in photo 1 zoom; spacing not measured"),
    "tray_proj": ((0.6, 0.8, 1.0), (0.4, 0.5, 0.6), (0.9, 1.2, 1.5), "image-derived",
                  "white slab-edge trays at L1 / L2 / roof stepping OUT with height (photo 1, 2008 aerial); depths estimated; "
                  "thermal envelope kept on the footprint line so floor area still matches the reported 8,286 m2"),
    "tray_t": (0.60, 0.40, 0.80, "estimated", "thick white tray band in photo 1; thickness not measured"),
    "louver": ((0.55, 0.85), (0.4, 0.6), (0.8, 1.1), "image-derived",
               "inclined glass louvers on brackets at each upper tray (photo 1 zoom); (lean, rise) in m estimated"),
    "undercroft": (5.0, 4.5, 6.1, "image-derived",
                   "open covered terrace under the NE end bay on columns, wrapping onto the SE facade (user photos 1/11/111/1111); depth estimated"),
    "loggia": ((5.0, 3.0), (4.0, 2.0), (6.0, 4.0), "image-derived",
               "stacked open loggias at the NW corner of the NE end (L1, L2) with white frames protruding past the NW facade "
               "(user photos 1/11/111/1111); (width, depth) estimated"),
    "se_bay": (3.0, 2.0, 4.5, "image-derived", "recessed ground-floor bay with columns at the SE facade's central bend (CIU 3DVista tour drone panoramas (start12, CIU Arena; used under CIU permission stated by the user) + 2008 aerial); depth estimated"),
    "roof_volume": ((6.0, 1.4), (4.0, 1.0), (8.0, 2.0), "image-derived", "raised longitudinal central roof volume along the middle third (CIU 3DVista tour drone panoramas (start12, CIU Arena; used under CIU permission stated by the user)); function unknown; (width, height) estimated"),
    "nw_opaque": (0.0, 0.0, 0.45, "image-derived", "user photo 2 (ground level, close range) shows CONTINUOUS ribbon glazing on the NW facade; the "
                  "~40-50 % 'solid white panels' seen in the 330 m drone pano are interpreted as internal blinds -> no opaque infill modelled"),
    "transom_low": (1.0, 0.7, 1.3, "image-derived", "two-tier glazing: lower row of panes below tall upper panes on both long facades (user photos 2, 111)"),
    "entrance": ((5.2, 4.0, 3.9), (4.0, 3.0, 3.4), (7.0, 6.0, 4.1), "image-derived",
                 "open corner cut-out (porch) at the SW-end / SE-facade junction, open on both faces, 2 steps + landing (CIU photo 1, 2008 aerial, metrology: no corner pier); (width, depth, height) estimated"),
    "end_win_h": (1.20, 0.80, 1.80, "estimated", "end-wall window height"),
    "end_win_sill": (1.20, 0.90, 1.50, "estimated", "end-wall window sill"),
    "corridor_w": (3.60, 3.00, 4.80, "provisional", "V3 QA: CIU photo 2 shows a wide HALL (~7-10 m) under the light well narrowing to a corridor "
                   "at the back; corridor width itself not measurable -> provisional; position = footprint mid-line (not surveyed)"),
}
V = {k: v[0] for k, v in PARAM.items()}
CLASSES = ["verified", "image-derived", "estimated", "provisional", "missing"]


# ----------------------------------------------------------------------------- evidence
def ll2local(lon, lat, origin):
    e, n = TO_UTM.transform(lon, lat)
    return e - origin[0], n - origin[1]


def load_evidence():
    osm = json.load(open(RAW / "osm" / "near_buildings_detail.json"))
    way = next(e for e in osm["elements"] if e["type"] == "way" and e["id"] == OSM_WAY)
    osm_utm = Polygon([TO_UTM.transform(p["lon"], p["lat"]) for p in way["geometry"]])
    origin = (round(osm_utm.centroid.x), round(osm_utm.centroid.y))
    loc = lambda poly_ll: orient(Polygon([ll2local(x, y, origin) for x, y in poly_ll]), 1.0)
    osm_poly = loc([(p["lon"], p["lat"]) for p in way["geometry"]])

    ms = json.load(open(RAW / "msbuildings" / "ms_buildings_ciu_400m.geojson"))["features"]
    ms_polys = [loc(f["geometry"]["coordinates"][0]) for f in ms]
    ms_poly = max(ms_polys, key=lambda q: q.intersection(osm_poly).area)

    ciu = json.load(open(RAW / "web" / "ciu_map_building_polygons.json"))
    ciu_poly = loc(ciu["build-20"]["coords_lonlat"])

    allb = json.load(open(RAW / "osm" / "buildings_400m.json"))
    neigh = []
    for e in allb["elements"]:
        if e["type"] == "way" and "building" in e.get("tags", {}) and e["id"] != OSM_WAY:
            q = loc([(p["lon"], p["lat"]) for p in e["geometry"]])
            if q.is_valid and q.centroid.distance(osm_poly.centroid) < 300:
                neigh.append({"osm_id": e["id"], "name": e["tags"].get("name"), "poly": q,
                              "levels": e["tags"].get("building:levels")})
    pts = {n: ll2local(x, y, origin) for n, x, y in [REF_PT, YANDEX_PT, *PANOS]}
    return dict(origin=origin, osm=osm_poly, ms=ms_poly, ciu=ciu_poly, neighbours=neigh, points=pts,
                osm_timestamp=osm["osm3s"]["timestamp_osm_base"])


def hausdorff(a, b):
    return a.exterior.hausdorff_distance(b.exterior)


def cross_checks(ev):
    osm, ms, ciu = ev["osm"], ev["ms"], ev["ciu"]
    iou = lambda a, b: a.intersection(b).area / a.union(b).area
    shifted = shapely.affinity.translate(ciu, osm.centroid.x - ciu.centroid.x, osm.centroid.y - ciu.centroid.y)
    pts = {k: {"local_xy": [round(v[0], 2), round(v[1], 2)], "inside_footprint": osm.contains(Point(v)),
               "dist_to_footprint_m": round(osm.exterior.distance(Point(v)), 2)} for k, v in ev["points"].items()}
    return {
        "osm_area_m2": osm.area, "ms_area_m2": ms.area, "ciu_map_area_m2": ciu.area,
        "osm_vs_ms_iou": iou(osm, ms), "osm_vs_ms_hausdorff_m": hausdorff(osm, ms),
        "osm_vs_ms_centroid_offset_m": osm.centroid.distance(ms.centroid),
        "ciu_vs_osm_centroid_offset_m": osm.centroid.distance(ciu.centroid),
        "ciu_vs_osm_raw_iou": iou(osm, ciu), "ciu_vs_osm_iou_after_centroid_shift": iou(osm, shifted),
        "points": pts,
    }


def convergence_deg(origin):
    """Clockwise angle from TRUE north to GRID north (+Y of the local frame)."""
    lon, lat = TO_LL.transform(*origin)
    e0, n0 = TO_UTM.transform(lon, lat)
    e1, n1 = TO_UTM.transform(lon, lat + 0.01)
    true_north_in_grid = math.degrees(math.atan2(e1 - e0, n1 - n0))  # cw from grid N
    return -true_north_in_grid


def principal_axis(poly):
    r = list(poly.minimum_rotated_rectangle.exterior.coords)
    sides = [(np.subtract(r[i + 1], r[i])) for i in range(2)]
    long_side = max(sides, key=np.linalg.norm)
    short = min(sides, key=np.linalg.norm)
    u = long_side / np.linalg.norm(long_side)
    return u, float(np.linalg.norm(long_side)), float(np.linalg.norm(short))


def bearing(vec):
    return math.degrees(math.atan2(vec[0], vec[1])) % 360


# ----------------------------------------------------------------------------- remote rasters (optional)
def sentinel_check(ev, cc):
    """Crop a cloud-free Sentinel-2 10 m true-colour scene; compare mean brightness in candidate polygons."""
    import rasterio
    from rasterio.features import geometry_mask
    from rasterio.windows import from_bounds
    s2 = json.load(open(RAW / "imagery" / "s2_query.json"))["features"]
    item = next(f for f in s2 if "36SWD" in f["id"])
    out_tif = RAW / "imagery" / f"{item['id']}_TCI_crop600m.tif"
    ox, oy = ev["origin"]
    if not out_tif.exists():
        with rasterio.open(item["assets"]["visual"]["href"]) as src:
            win = from_bounds(ox - 300, oy - 300, ox + 300, oy + 300, src.transform)
            arr = src.read(window=win)
            prof = src.profile | {"height": arr.shape[1], "width": arr.shape[2],
                                  "transform": src.window_transform(win), "driver": "GTiff", "compress": "deflate"}
            prof.pop("blockxsize", None); prof.pop("blockysize", None); prof["tiled"] = False
            with rasterio.open(out_tif, "w", **prof) as dst:
                dst.write(arr)
    with rasterio.open(out_tif) as src:
        arr = src.read().astype(float).mean(axis=0)
        tr = src.transform
        world = lambda poly: shapely.affinity.translate(poly, ox, oy)

        def mean_in(poly):
            m = ~geometry_mask([mapping(world(poly))], arr.shape, tr, all_touched=False)
            return float(arr[m].mean()), int(m.sum())
        ring = ev["osm"].buffer(40).difference(ev["osm"].buffer(10))
        res = {"scene": item["id"], "datetime": item["properties"]["datetime"], "gsd_m": 10,
               "cloud_cover_pct": item["properties"]["eo:cloud_cover"], "crop": str(out_tif.relative_to(P))}
        for k, poly in [("osm_footprint", ev["osm"]), ("ms_footprint", ev["ms"]), ("ciu_map_polygon", ev["ciu"]),
                        ("ring_10_40m_around_osm", ring)]:
            res[k + "_mean_brightness"], res[k + "_pixels"] = mean_in(poly)
        # PNG for Blender ground texture (north-up, covers local [-300,300]^2)
        import matplotlib.image as mpimg
        rgb = np.moveaxis(src.read(), 0, -1)
        mpimg.imsave(PROC / "s2_ground_texture.png", rgb)
        res["texture_extent_local"] = [tr.c - ox, tr.c + tr.a * src.width - ox, tr.f + tr.e * src.height - oy, tr.f - oy]
    cc["sentinel2"] = res


def dem_check(ev, cc):
    """Copernicus GLO-30 DSM: ground elevation near the site; DSM bump over the footprint is NOT a height measurement."""
    import rasterio
    from rasterio.windows import from_bounds
    url = ("https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N35_00_E033_00_DEM/"
           "Copernicus_DSM_COG_10_N35_00_E033_00_DEM.tif")
    ox, oy = ev["origin"]
    lon, lat = TO_LL.transform(ox, oy)
    with rasterio.open(url) as src:
        d = 0.003
        win = from_bounds(lon - d, lat - d, lon + d, lat + d, src.transform)
        arr = src.read(1, window=win).astype(float)
        tr = src.window_transform(win)
    ins, out = [], []
    for r in range(arr.shape[0]):
        for c in range(arr.shape[1]):
            x, y = tr * (c + 0.5, r + 0.5)
            lx, ly = ll2local(x, y, ev["origin"])
            pt = Point(lx, ly)
            if ev["osm"].contains(pt):
                ins.append(arr[r, c])
            elif ev["osm"].distance(pt) > 30:
                out.append(arr[r, c])
    cc["dem"] = {"source": "Copernicus DEM GLO-30 (DSM, EGM2008)", "gsd_m": 30,
                 "ground_elev_median_m": float(np.median(out)), "ground_elev_p10_p90": [float(np.percentile(out, 10)), float(np.percentile(out, 90))],
                 "dsm_mean_over_footprint_m": float(np.mean(ins)) if ins else None, "n_pixels_inside": len(ins),
                 "note": "30 m DSM pixels mix roof and ground; the difference is NOT used as building height"}


# ----------------------------------------------------------------------------- mesh helpers
def cap_tris(poly):
    return [list(t.exterior.coords)[:3] for t in shapely.constrained_delaunay_triangles(poly).geoms]


def prism(poly, z0, z1):
    """Closed triangle-mesh prism of a simple polygon (CCW)."""
    if not poly.is_valid or poly.area < 1e-9:  # ponytail: bow-tie jamb at reflex mitre -> hull (tiny overlap, visual only)
        poly = poly.convex_hull
    poly = orient(shapely.set_precision(poly, 1e-6), 1.0)
    ring = list(poly.exterior.coords)[:-1]
    n = len(ring)
    verts = [(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring]
    key = {(round(x, 6), round(y, 6)): i for i, (x, y) in enumerate(ring)}
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces += [(i, j, n + j), (i, n + j, n + i)]
    for t in cap_tris(poly):
        idx = [key[(round(x, 6), round(y, 6))] for x, y in t]
        a, b, c = idx if Polygon(t).exterior.is_ccw else idx[::-1]
        faces += [(n + a, n + b, n + c), (c, b, a)]
    return {"v": [list(map(float, p)) for p in verts], "f": faces}


def fix_winding(mesh):
    v = np.array(mesh["v"]); f = np.array(mesh["f"])
    if np.einsum("ij,ij->i", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() < 0:
        mesh["f"] = [tuple(t[::-1]) for t in mesh["f"]]
    return mesh


def section_prism(a, u, n_out, sec, s0, s1):
    """Extrude a 2-D section (o = offset outward from the wall face, z) along an edge between stations s0..s1."""
    sec = [tuple(p) for p in orient(Polygon(sec), 1.0).exterior.coords][:-1]
    m = len(sec)
    pt = lambda s, o, z: [float(a[0] + u[0] * s + n_out[0] * o), float(a[1] + u[1] * s + n_out[1] * o), float(z)]
    v = [pt(s0, o, z) for o, z in sec] + [pt(s1, o, z) for o, z in sec]
    key = {(round(o, 6), round(z, 6)): i for i, (o, z) in enumerate(sec)}
    f = []
    for i in range(m):
        j = (i + 1) % m
        f += [(i, m + j, j), (i, m + i, m + j)]
    for t in (t if Polygon(t).exterior.is_ccw else t[::-1] for t in cap_tris(Polygon(sec))):
        ia, ib, ic = [key[(round(x, 6), round(y, 6))] for x, y in t]
        f += [(ia, ib, ic), (m + ic, m + ib, m + ia)]
    return fix_winding({"v": v, "f": f})


def mitre_ring(R, t):
    """Inward offset (distance t) of a CCW ring with mitred corners; vertex i of the result belongs to R[i]."""
    out, n = [], len(R)
    for i in range(n):
        p0, p1, p2 = R[i - 1], R[i], R[(i + 1) % n]
        u1 = (p1 - p0) / np.linalg.norm(p1 - p0); u2 = (p2 - p1) / np.linalg.norm(p2 - p1)
        n1 = np.array([-u1[1], u1[0]]); n2 = np.array([-u2[1], u2[0]])
        A = np.array([u1, -u2]).T
        if abs(np.linalg.det(A)) < 1e-6:
            out.append(p1 + n1 * t); continue
        sol = np.linalg.solve(A, (p1 + n2 * t) - (p0 + n1 * t))
        out.append(p0 + n1 * t + u1 * sol[0])
    return out


def wall_mesh(a, b, ia, ib, n_in, wt, z0, z1, openings):
    """Wall solid between z0..z1 with rectangular openings [(s0, s1, zs, zh), ...] (mitred plan ends)."""
    L = float(np.linalg.norm(b - a)); u = (b - a) / L
    cuts = sorted({0.0, L} | {float(x) for o in openings for x in o[:2]})
    inn = lambda s: ia if s <= 1e-9 else ib if s >= L - 1e-9 else a + u * s + n_in * wt
    pieces = []
    for lo, hi in zip(cuts[:-1], cuts[1:]):
        poly = Polygon([tuple(a + u * lo), tuple(a + u * hi), tuple(inn(hi)), tuple(inn(lo))])
        op = [o for o in openings if o[0] - 1e-9 <= (lo + hi) / 2 <= o[1] + 1e-9]
        if op:
            zs, zh = op[0][2], op[0][3]
            if zs > z0 + 1e-6: pieces.append(prism(poly, z0, zs))
            if zh < z1 - 1e-6: pieces.append(prism(poly, zh, z1))
        else:
            pieces.append(prism(poly, z0, z1))
    return merge(pieces)


def quad(a, b, n_in, s0, s1, t0, t1):
    """Plan quad along edge a->b between stations s0..s1 and depths t0..t1 (toward n_in)."""
    u = (b - a) / np.linalg.norm(b - a)
    p = lambda s, t: tuple(a + u * s + n_in * t)
    return Polygon([p(s0, t0), p(s1, t0), p(s1, t1), p(s0, t1)])


# ----------------------------------------------------------------------------- model
def build_model(ev, cc):
    fp = ev["osm"]
    wt = V["wall_t"]
    inner = orient(fp.buffer(-wt, join_style="mitre"), 1.0)
    ring = [np.array(c) for c in list(fp.exterior.coords)[:-1]]
    iring = [np.array(c) for c in list(inner.exterior.coords)[:-1]]
    # mitred inner ring must keep a 1:1 vertex correspondence with the outline
    assert len(iring) == len(ring), "inner offset changed vertex count; reduce wall_t"
    # rotate inner ring so iring[i] is the mitre point of ring[i]
    k = min(range(len(iring)), key=lambda s: np.linalg.norm(iring[s] - ring[0]))
    iring = iring[k:] + iring[:k]
    u_ax, L, W = principal_axis(fp)
    conv = convergence_deg(ev["origin"])
    n = len(ring)
    _s = [float(np.dot(np.array(cc), u_ax)) for cc in fp.exterior.coords]; _v = np.array([-u_ax[1], u_ax[0]]); _m = []
    for st_ in np.arange(min(_s) + 2, max(_s) - 2, 2.0):
        cut_ = LineString([tuple(u_ax * st_ - _v * 200), tuple(u_ax * st_ + _v * 200)]).intersection(inner)
        if not cut_.is_empty:
            _m.append(max(getattr(cut_, "geoms", [cut_]), key=lambda g: g.length).interpolate(0.5, normalized=True).coords[0])
    spine_pre = LineString(_m).simplify(1.0)  # building mid-line (same construction as the corridor spine below)

    ffl = list(V["ffl_levels"])
    roof_top = V["roof_slab_top"]
    H = [ffl[1] - ffl[0], ffl[2] - ffl[1], roof_top - ffl[2]]  # storey heights (ground storey is lower: terrace soffit 3.4 m)
    levels = [{"code": f"L{i}", "name": nm, "ffl": round(z, 3), "height": round(H[i], 3), "confidence": "image-derived"}
              for i, (z, nm) in enumerate(zip(ffl, ["Ground Floor", "First Floor", "Second Floor"]))]
    levels.append({"code": "RF", "name": "Roof", "ffl": round(roof_top, 3), "height": 0, "confidence": "image-derived"})

    edges = []
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        d = b - a
        Lg = float(np.linalg.norm(d))
        u = d / Lg
        n_in = np.array([-u[1], u[0]])  # left normal = inward for CCW outline
        axis_angle = math.degrees(math.acos(min(1, abs(float(np.dot(u, u_ax))))))
        out_az = (bearing(-n_in) - conv) % 360  # true azimuth of outward normal
        edges.append({"i": i, "a": a, "b": b, "len": Lg, "u": u, "n_in": n_in,
                      "kind": "end" if axis_angle > 60 else "long", "out_az_true": out_az})

    E = []  # elements

    def add(id_, typ, cls, mesh, level=None, src="", **kw):
        E.append({"id": id_, "type": typ, "confidence": cls, "level": level, "source": src, "mesh": mesh, **kw})

    # footprint outlines (verified / discrepancy layers)
    add("FP-OSM", "footprint", "verified", prism(fp, 0.0, 0.02), src="OSM way 690488226 (ODbL) - primary",
        outline=[list(c) for c in fp.exterior.coords])
    add("FP-MS", "footprint", "verified", prism(ev["ms"], 0.03, 0.05), src="Microsoft ML footprint (ODbL) - independent check",
        outline=[list(c) for c in ev["ms"].exterior.coords])
    add("FP-CIUMAP", "footprint", "missing", prism(ev["ciu"], 0.0, 0.02),
        src="CIU campus-map polygon build-20 as published (schematic; 76 m offset) - discrepancy layer",
        outline=[list(c) for c in ev["ciu"].exterior.coords])

    # ======================================================================== facade V3 (per-storey footprints)
    # Evidence: SW end + SE facade = CIU photo 1 + 2008 CC BY-SA aerial; NE end + SE facade = user photos 1/11/111/1111
    # (from the ENE corner); NW facade = user photo 2 (from the WSW corner). User photos are reference-only.
    sw_end = next(e["i"] for e in edges if e["kind"] == "end" and 180 <= e["out_az_true"] < 270)
    ne_end = next(e["i"] for e in edges if e["kind"] == "end" and e["i"] != sw_end)
    facade = lambda e: ("SW" if e["i"] == sw_end else "NE" if e["i"] == ne_end else
                        "SE" if 90 <= e["out_az_true"] < 180 else "NW")
    SRC = {"SE": "SE facade: CIU photo 1 (trays, louvers) + user photos 1/11/111",
           "NW": "NW facade: user photo 2 (flush ribbons, panelled spandrels, no trays/louvers)",
           "SW": "SW end: CIU photo 1 + 2008 CC BY-SA aerial (cladding bands, window boxes, porch)",
           "NE": "NE end: user photos 1/11/111/1111 (solid white end, open ground-floor terrace on columns, NW-corner loggias)"}
    ent_w, ent_d, ent_h = V["entrance"]
    eS, eN = edges[sw_end], edges[ne_end]
    big_ = lambda g: max(getattr(g, "geoms", [g]), key=lambda q: q.area)

    def band_behind(e, s0, s1, d0, d1):
        return Polygon([tuple(e["a"] + e["u"] * s0 + e["n_in"] * d0), tuple(e["a"] + e["u"] * s1 + e["n_in"] * d0),
                        tuple(e["a"] + e["u"] * s1 + e["n_in"] * d1), tuple(e["a"] + e["u"] * s0 + e["n_in"] * d1)])
    undercroft = big_(fp.intersection(band_behind(eN, -40, eN["len"] + 40, -1, V["undercroft"])))
    porch = big_(fp.intersection(band_behind(eS, eS["len"] - ent_w, eS["len"] + 5, -1, ent_d)))  # corner cut-out, open on SW + SE faces
    se_edges = [e for e in edges if facade(e) == "SE"]
    cxy_ = np.array(fp.centroid.coords[0])
    eB = min((e for e in se_edges if e["len"] >= 8), key=lambda e: np.linalg.norm((e["a"] + e["b"]) / 2 - cxy_))
    sebay = big_(fp.intersection(band_behind(eB, 0.5, eB["len"] - 0.5, -1, V["se_bay"])))
    lw, ld = V["loggia"]
    loggia = big_(fp.intersection(band_behind(eN, eN["len"] - lw, eN["len"] + 5, -1, ld)))
    # exact booleans; a 1 mm mitred open removes micron slivers (cuts touching the outline must become notches, not holes)
    clean = lambda g: orient(Polygon(big_(g.buffer(-0.001, join_style="mitre").buffer(0.001, join_style="mitre")).exterior)
                             .simplify(0.002, preserve_topology=True), 1.0)
    lvl_poly = [clean(fp.difference(undercroft).difference(porch).difference(sebay)), clean(fp.difference(loggia)), clean(fp.difference(loggia))]
    lvl_inner = [orient(big_(p.buffer(-wt, join_style="mitre")), 1.0) for p in lvl_poly]
    cut_of = lambda pt: ("undercroft" if undercroft.boundary.distance(Point(pt)) < 0.05 else
                         "porch" if porch.boundary.distance(Point(pt)) < 0.05 else
                         "loggia" if loggia.boundary.distance(Point(pt)) < 0.05 else
                         "sebay" if sebay.boundary.distance(Point(pt)) < 0.05 else "cut")

    def orig_edge(p, q):
        for e in edges:
            ln = LineString([tuple(e["a"]), tuple(e["b"])])
            if ln.distance(Point(p)) < 0.05 and ln.distance(Point(q)) < 0.05:
                return e
        return None

    for li, z in enumerate(ffl):
        z0 = 0.0 if li == 0 else z
        z1 = z + H[li]
        c = levels[li]["code"]
        R = [np.array(cc) for cc in list(lvl_poly[li].exterior.coords)[:-1]]
        I = mitre_ring(R, wt)
        for k in range(len(R)):
            a, b, ia, ib = R[k], R[(k + 1) % len(R)], I[k], I[(k + 1) % len(R)]
            Ls = float(np.linalg.norm(b - a))
            if Ls < 0.02:  # only drop numerically degenerate segments (short walls still close the zone)
                continue
            u = (b - a) / Ls; n_in = np.array([-u[1], u[0]]); n_out = -n_in
            e = orig_edge(a, b)
            if e is not None:
                fac, s_off, cls = facade(e), float(np.dot(a - e["a"], e["u"])), "image-derived"
            else:
                fac, s_off, cls = cut_of((a + b) / 2), 0.0, "image-derived"
            wq = Polygon([tuple(a), tuple(b), tuple(ib), tuple(ia)])
            wid = f"W-{c}-S{k:02d}"
            # ---- openings per facade rule
            win = None  # (s0, s1, zs, zh, kind)
            if fac in ("SE", "NW") and Ls > 1.5:
                sl_, hh_ = V["win_l0"] if li == 0 else (V["win_sill"], V["win_h_long"])
                win = (min(0.3, Ls / 4), Ls - min(0.3, Ls / 4), z + sl_, z + sl_ + hh_, "ribbon")
            elif fac == "SW":
                Lo = e["len"]
                so0, so1 = 0.08 * Lo, 0.08 * Lo + (0.42 if li == 0 else 0.32) * Lo
                a0, a1 = max(so0 - s_off, 0.2), min(so1 - s_off, Ls - 0.2)
                if a1 - a0 > 0.5:
                    zs_ = z + (0.9 if li == 0 else V["end_win_sill"])
                    win = (a0, a1, zs_, zs_ + V["end_win_h"], "box")
            elif fac in ("undercroft", "porch", "loggia", "sebay") and Ls > 2.5:
                ref = {"porch": eS, "sebay": eB}.get(fac, eN)
                par = abs(float(np.dot(u, ref["u"]))) > 0.9  # back wall (parallel to the face it is recessed from)
                if par:
                    win = (0.2, Ls - 0.2, z, z + (3.2 if fac != "loggia" else 2.7), "storefront")
            openings = [win[:4]] if win else []
            add(wid, "wall", "estimated", wall_mesh(a, b, ia, ib, n_in, wt, z0, z1, openings), c,
                src="plan from verified footprint / per-storey cut (%s); height & thickness estimated" % fac,
                facade=fac, kind=(e["kind"] if e else "cut"), edge=(e["i"] if e else None),
                plan_quad=[list(map(float, p)) for p in wq.exterior.coords][:-1], z0=z0, z1=z1, thickness=wt,
                length=Ls, out_az_true=round((bearing(n_out) - conv) % 360, 1),
                material="panel_white" if fac == "NW" else "render_white")
            if not win:
                continue
            s0, s1, zs, zh, wkind = win
            add(f"G-{c}-S{k:02d}", "window", cls if fac in SRC else "estimated", prism(quad(a, b, n_in, s0, s1, 0.13, 0.17), zs, zh), c,
                src=SRC.get(fac, f"glazing in the {fac} cut-out wall: the opening is seen in photos, its glazing is NOT observed") + "; sizes estimated", host=wid, facade=fac, s0=s0, s1=s1, sill=zs, head=zh,
                width=s1 - s0, height=zh - zs, out_az_true=round((bearing(n_out) - conv) % 360, 1), material="glass")
            # frames: mullions; lower transom (two-tier glazing) on long facades; door transom on storefronts
            fw, w_ = 0.06, s1 - s0
            spacing = V["mullion_spacing"] if wkind in ("ribbon", "storefront") else 1.8
            nb = max(1, round(w_ / spacing))
            bars = [(quad(a, b, n_in, s0, s0 + fw, 0.10, 0.20), zs, zh), (quad(a, b, n_in, s1 - fw, s1, 0.10, 0.20), zs, zh)]
            bars += [(quad(a, b, n_in, s0 + j * w_ / nb - 0.03, s0 + j * w_ / nb + 0.03, 0.10, 0.20), zs, zh) for j in range(1, nb)]
            hz = [zs, zh - fw]
            if wkind == "ribbon":
                hz.append(zs + V["transom_low"])
            if wkind == "storefront":
                hz.append(zs + 2.4)
            bars += [(quad(a, b, n_in, s0, s1, 0.10, 0.20), zz, zz + fw) for zz in hz]
            add(f"FR-{c}-S{k:02d}", "frame", cls, merge([prism(q_, za, zb_) for q_, za, zb_ in bars]), c,
                src="aluminium frames, mullions ~%.1f m, two-tier glazing (photos); not measured" % V["mullion_spacing"],
                host=wid, n_mullions=nb - 1, material="alu")
            if fac == "NW" and wkind == "ribbon" and V["nw_opaque"] > 0:  # optional opaque infill (off: contradicted by user photo 2)
                pans_ = [prism(quad(a, b, n_in, s0 + j * w_ / nb + 0.03, s0 + (j + 1) * w_ / nb - 0.03, 0.08, 0.12), zs + fw, zh - fw)
                         for j in range(nb) if (j + li) % 9 in (0, 2, 4, 7)]  # 4 of 9 bays ~ 44 % opaque, shifted per storey
                if pans_:
                    add(f"IP-{c}-S{k:02d}", "infill_panel", "image-derived", merge(pans_), c,
                        src="staggered opaque white panels in the NW ribbon bands (CIU tour drone pano + user photo 2); pattern estimated",
                        host=wid, opaque_fraction=len(pans_) / nb, material="panel_white")
                    E[-3]["glazed_fraction"] = 1 - len(pans_) / nb  # the window element added above
            if wkind == "box":  # projecting grey window surround (SW end, CIU photo 1)
                for j, (q_, za, zb_) in enumerate([(quad(a, b, n_in, s0 - 0.12, s1 + 0.12, -0.35, 0), zh, zh + 0.12),
                                                   (quad(a, b, n_in, s0 - 0.12, s1 + 0.12, -0.35, 0), zs - 0.12, zs),
                                                   (quad(a, b, n_in, s0 - 0.12, s0, -0.35, 0), zs, zh),
                                                   (quad(a, b, n_in, s1, s1 + 0.12, -0.35, 0), zs, zh)]):
                    add(f"BX-{c}-S{k:02d}-{j}", "cladding", "image-derived", prism(q_, za, zb_), c, src=SRC["SW"] + "; depth estimated",
                        host=wid, polygon=[list(p) for p in orient(q_, 1.0).exterior.coords][:-1], z0=za, z1=zb_, material="cladding_grey")
            if fac == "SE" and li > 0 and Ls >= 3.0:  # inclined glass louvers on the tray lip + steel brackets
                d = V["tray_proj"][li - 1]
                zt = z + 0.15
                lean, rise = V["louver"]
                o0 = d - 0.08
                lean = min(lean, o0 - 0.10)  # louver top stays >=10 cm off the wall face
                sec = [(o0 + 0.012, zt), (o0 - 0.012, zt), (o0 - lean - 0.012, zt + rise), (o0 - lean + 0.012, zt + rise)]
                st0, st1 = 0.4, Ls - 0.4
                npan = max(1, round((st1 - st0) / 2.5))
                pans = [section_prism(a, u, n_out, sec, st0 + j * (st1 - st0) / npan + 0.03, st0 + (j + 1) * (st1 - st0) / npan - 0.03) for j in range(npan)]
                brk = [section_prism(a, u, n_out, [(o0, zt), (o0 - lean, zt + rise), (o0 - lean, zt)],
                                     st0 + j * (st1 - st0) / npan - 0.006, st0 + j * (st1 - st0) / npan + 0.006) for j in range(npan + 1)]
                p3 = lambda s_, o_, z_: [float(a[0] + u[0] * s_ + n_out[0] * o_), float(a[1] + u[1] * s_ + n_out[1] * o_), float(z_)]
                add(f"LV-{c}-S{k:02d}", "louver", "image-derived", merge(pans), c, src=SRC["SE"], host=wid, section=sec, s0=st0, s1=st1,
                    quad3d=[p3(st0, o0 - lean, zt + rise), p3(st0, o0, zt), p3(st1, o0, zt), p3(st1, o0 - lean, zt + rise)], material="glass_louver")
                add(f"BR-{c}-S{k:02d}", "bracket", "image-derived", merge(brk), c, src=SRC["SE"], host=wid, material="steel")
            if fac == "SW" and li > 0:  # grey cladding band at the slab level
                q_ = quad(a, b, n_in, 0, Ls, -0.08, 0)
                add(f"CL-{c}-S{k:02d}", "cladding", "image-derived", prism(q_, z - 0.6, z + 0.9), c, src=SRC["SW"], host=wid,
                    polygon=[list(p) for p in orient(q_, 1.0).exterior.coords][:-1], z0=z - 0.6, z1=z + 0.9, material="cladding_grey")

    # SW cladding bands on window-less SW wall pieces (L1/L2) + roof band: done per SW original edge for continuity
    for li in (1, 2):
        z = ffl[li]
        q_ = quad(eS["a"], eS["b"], eS["n_in"], 0, eS["len"], -0.08, 0)
        if not any(x.get("id", "").startswith(f"CL-L{li}-") for x in E):
            add(f"CL-L{li}-SW", "cladding", "image-derived", prism(q_, z - 0.6, z + 0.9), f"L{li}", src=SRC["SW"],
                polygon=[list(p) for p in orient(q_, 1.0).exterior.coords][:-1], z0=z - 0.6, z1=z + 0.9, material="cladding_grey")

    # slab-edge trays stepping out with height: SE facade ONLY (NW is flush - user photo 2)
    se_lines = [LineString([tuple(e["a"]), tuple(e["b"])]) for e in edges if facade(e) == "SE"]
    nw_lines = [LineString([tuple(e["a"]), tuple(e["b"])]) for e in edges if facade(e) == "NW"]
    end_cut = [Polygon([tuple(e["a"] - e["u"] * 5), tuple(e["b"] + e["u"] * 5), tuple(e["b"] + e["u"] * 5 - e["n_in"] * 5),
                        tuple(e["a"] - e["u"] * 5 - e["n_in"] * 5)]) for e in edges if e["kind"] == "end"]
    for k, (lvl, ztop) in enumerate([("L1", ffl[1]), ("L2", ffl[2]), ("RF", roof_top)]):
        d = V["tray_proj"][k]
        band = fp.buffer(d, join_style="mitre", mitre_limit=10).difference(fp)
        for cut in end_cut:
            band = band.difference(cut)
        band = shapely.set_precision(shapely.set_precision(band, 0.001), 0).difference(fp)
        zb_, zt_ = (ztop - 0.45, ztop + 0.15) if lvl != "RF" else (ztop - 0.45, ztop + 0.25)
        for j, part in enumerate(getattr(band, "geoms", [band])):
            if part.geom_type != "Polygon" or part.area < 2:
                continue
            if min(l.distance(part) for l in se_lines) > d + 0.1 or min(l.distance(part) for l in nw_lines) < d + 0.1:
                continue  # keep SE trays only
            part = orient(part, 1.0)
            add(f"TR-{lvl}-{j}", "shading", "image-derived", prism(part, zb_, zt_), lvl, src=PARAM["tray_proj"][4], kind="tray",
                z=zt_, z0=zb_, z1=zt_, depth=d, polygon=[list(p) for p in part.exterior.coords][:-1], material="render_white")

    # slabs (L0 = ground-floor enclosure; L1/L2 full: they roof the terrace / porch and floor the loggias), roof, parapet
    for li, z in enumerate(ffl):
        sp = lvl_inner[0] if li == 0 else inner
        add(f"SL-{levels[li]['code']}", "slab", "estimated", prism(sp, z - V["slab_t"], z), levels[li]["code"],
            src="floor slab; plan from footprint / ground-floor enclosure; elevation estimated", z_top=z, thickness=V["slab_t"],
            polygon=[list(cc) for cc in sp.exterior.coords][:-1])
    add("RF-SLAB", "roof", "image-derived", prism(inner, roof_top - V["slab_t"], roof_top), "RF",
        src="flat roof (photos show roof edge only); outline from verified footprint; elevation estimated",
        z_top=roof_top, thickness=V["slab_t"], polygon=[list(cc) for cc in inner.exterior.coords][:-1], material="roof_membrane")
    pin = orient(fp.buffer(-0.2, join_style="mitre"), 1.0)
    pr = [np.array(cc) for cc in list(pin.exterior.coords)[:-1]]
    kk = min(range(len(pr)), key=lambda s_: np.linalg.norm(pr[s_] - ring[0])); pr = pr[kk:] + pr[:kk]
    for i in range(n):
        q = Polygon([tuple(ring[i]), tuple(ring[(i + 1) % n]), tuple(pr[(i + 1) % n]), tuple(pr[i])])
        add(f"PP-E{i:02d}", "parapet", "image-derived", prism(q, roof_top, roof_top + V["parapet_h"]), "RF",
            src="parapet seen in photos; height estimated", edge=i, plan_quad=[list(cc) for cc in q.exterior.coords][:-1],
            z0=roof_top, z1=roof_top + V["parapet_h"], material="panel_white" if facade(edges[i]) == "NW" else "render_white")
        qc = q.buffer(0.03, join_style="mitre")
        add(f"CP-E{i:02d}", "coping", "estimated", prism(orient(qc, 1.0), roof_top + V["parapet_h"], roof_top + V["parapet_h"] + 0.05), "RF",
            src="aluminium parapet coping (profile not resolvable in photos)", edge=i,
            polygon=[list(p) for p in orient(qc, 1.0).exterior.coords][:-1], z0=roof_top + V["parapet_h"],
            z1=roof_top + V["parapet_h"] + 0.05, material="alu")
    q_ = quad(eS["a"], eS["b"], eS["n_in"], 0, eS["len"], -0.08, 0)
    add("CL-RF-SW", "cladding", "image-derived", prism(q_, roof_top - 0.6, roof_top + V["parapet_h"]), "RF", src=SRC["SW"],
        polygon=[list(p) for p in orient(q_, 1.0).exterior.coords][:-1], z0=roof_top - 0.6, z1=roof_top + V["parapet_h"], material="cladding_grey")

    # NE terrace (undercroft): raised deck + columns (user photos 1/11/1111)
    deck = orient(undercroft, 1.0)
    add("NE-TERRACE", "landing", "image-derived", prism(deck, 0.0, ffl[0]), "L0", src=SRC["NE"] + "; raised deck height assumed = FFL",
        polygon=[list(p) for p in deck.exterior.coords][:-1], z0=0.0, z1=ffl[0], material="paving", exterior=True)
    col_top = ffl[1] - V["slab_t"]
    back_line = LineString([tuple(eN["a"] - eN["u"] * 40 + eN["n_in"] * V["undercroft"]), tuple(eN["b"] + eN["u"] * 40 + eN["n_in"] * V["undercroft"])])
    se_hit = min((back_line.intersection(l) for l in se_lines if not back_line.intersection(l).is_empty), key=lambda g: g.distance(Point(tuple(eN["a"]))), default=None)
    cols = [eN["a"] + eN["u"] * 0.35 + eN["n_in"] * 0.35, eN["a"] + eN["u"] * 9.6 + eN["n_in"] * 0.35,  # pier 9.6 m from SE corner (metrology)
            eN["b"] - eN["u"] * 0.35 + eN["n_in"] * 0.35]
    if se_hit is not None and se_hit.geom_type == "Point":
        e8 = min((e for e in edges if facade(e) == "SE"), key=lambda e: LineString([tuple(e["a"]), tuple(e["b"])]).distance(se_hit))
        cols.append(np.array(se_hit.coords[0]) + e8["n_in"] * 0.35 - eN["n_in"] * 0.35)  # just outside the glazed back line
    for j, cxy in enumerate(cols):
        sq = Point(tuple(cxy)).buffer(0.25, cap_style="square")
        add(f"COL-NE-{j}", "column", "image-derived", prism(orient(sq, 1.0), ffl[0], col_top), "L0",
            src=SRC["NE"] + "; column positions/size estimated", polygon=[list(p) for p in orient(sq, 1.0).exterior.coords][:-1],
            z0=ffl[0], z1=col_top, material="render_white", exterior=True)
    # NW-corner loggias: glass balustrade at the opening + white frames protruding past the NE face and the NW facade
    for li in (1, 2):
        z = ffl[li]
        rail = orient(quad(eN["a"], eN["b"], eN["n_in"], eN["len"] - lw, eN["len"], 0.0, 0.2), 1.0)
        add(f"RL-L{li}-LOGGIA", "railing", "image-derived", prism(rail, z, z + 1.0), f"L{li}",
            src=SRC["NE"] + "; solid white ~1 m loggia parapet (CIU tour drone pano)",
            polygon=[list(p) for p in rail.exterior.coords][:-1], z0=z, z1=z + 1.0, material="render_white", exterior=True)
        for j, (sa, sb, za, zb_) in enumerate([(eN["len"] - lw - 0.3, eN["len"] + 0.6, z + H[li] - 0.6, z + H[li] - 0.3),
                                               (eN["len"] - lw - 0.3, eN["len"] + 0.6, z - 0.3, z),
                                               (eN["len"] - lw - 0.3, eN["len"] - lw, z, z + H[li] - 0.6)]):
            q_ = orient(quad(eN["a"], eN["b"], eN["n_in"], sa, sb, -0.4, ld if j < 2 else 0.0), 1.0)
            add(f"LF-L{li}-{j}", "cladding", "image-derived", prism(q_, za, zb_), f"L{li}", src=SRC["NE"] + "; frame size estimated",
                polygon=[list(p) for p in q_.exterior.coords][:-1], z0=za, z1=zb_, material="render_white", exterior=True)
    # SW porch: landing + 2 steps (CIU photo 1)
    for pid, (sa, sb, ta, tb), za, zb_ in [("EN-LANDING", (eS["len"] - ent_w, eS["len"], -1.2, ent_d), 0.0, ffl[0]),
                                           ("EN-STEP-1", (eS["len"] - ent_w, eS["len"], -1.55, -1.2), 0.0, ffl[0] - 0.15),
                                           ("EN-STEP-2", (eS["len"] - ent_w, eS["len"], -1.90, -1.55), 0.0, ffl[0] - 0.30)]:
        q_ = orient(quad(eS["a"], eS["b"], eS["n_in"], sa, sb, ta, tb), 1.0)
        add(pid, "landing" if "LANDING" in pid else "step", "image-derived", prism(q_, za, zb_), "L0", src=SRC["SW"] + "; dims estimated",
            polygon=[list(p) for p in q_.exterior.coords][:-1], z0=za, z1=zb_, material="concrete_light", exterior=True)
    for j, sj in enumerate(np.linspace(0.5 + 0.2, eB["len"] - 0.5 - 0.2, 3)):  # SE mid-facade bay columns on the facade line
        sq = Point(tuple(eB["a"] + eB["u"] * sj + eB["n_in"] * 0.2)).buffer(0.2, cap_style="square")
        add(f"COL-SE-{j}", "column", "image-derived", prism(orient(sq, 1.0), ffl[0], ffl[1] - V["slab_t"]), "L0",
            src="recessed SE bay columns (CIU 3DVista tour drone panoramas (start12, CIU Arena; used under CIU permission stated by the user) + 2008 aerial); positions/size estimated",
            polygon=[list(p) for p in orient(sq, 1.0).exterior.coords][:-1], z0=ffl[0], z1=ffl[1] - V["slab_t"], material="render_white", exterior=True)
    rw, rh = V["roof_volume"]
    sp_len = spine_pre.length
    mid3 = shapely.ops.substring(spine_pre, sp_len / 3, 2 * sp_len / 3)
    rv = orient(big_(mid3.buffer(rw / 2, cap_style="flat").intersection(inner)), 1.0)
    add("RF-VOLUME", "roof_volume", "image-derived", prism(rv, roof_top, roof_top + rh), "RF",
        src="raised central roof volume (CIU 3DVista tour drone panoramas (start12, CIU Arena; used under CIU permission stated by the user)); function unknown (skylight/plant?); width/height estimated",
        polygon=[list(p) for p in rv.exterior.coords][:-1], z0=roof_top, z1=roof_top + rh, material="roof_light")
    for j, frac in enumerate((0.30, 0.70)):  # 2 boxy overruns flanking the central volume (tour drone views; V3 QA), positions/size estimated
        pt_ = spine_pre.interpolate(frac, normalized=True)
        bx = orient(Point(pt_.coords[0]).buffer(1.6, cap_style="square"), 1.0)
        add(f"RF-OVERRUN-{j}", "roof_volume", "image-derived", prism(bx, roof_top, roof_top + 2.4), "RF",
            src="small boxy rooftop structure (CIU 3DVista tour drone panoramas (start12, CIU Arena; used under CIU permission stated by the user)); position/size estimated", polygon=[list(p) for p in bx.exterior.coords][:-1],
            z0=roof_top, z1=roof_top + 2.4, material="render_white")
    # lettering: English on the SW end (CIU photo 1), Turkish on the NE end above the terrace (user photo 1111)
    add("SIGN-SW", "signage", "image-derived", None, "L2", src=SRC["SW"], text="EDUCATION AND HUMANITIES CENTER", height=0.32,
        pos=[float(x) for x in (eS["a"] + eS["u"] * (0.70 * eS["len"]) - eS["n_in"] * 0.03)] + [ffl[1] + 2.0],
        normal=[float(x) for x in -eS["n_in"]], along=[float(x) for x in eS["u"]], material="sign_black")
    add("SIGN-NE", "signage", "image-derived", None, "L1", src=SRC["NE"], text="EĞİTİM VE İNSANİ BİLİMLER MERKEZİ", height=0.30,
        pos=[float(x) for x in (eN["a"] + eN["u"] * (0.33 * eN["len"]) - eN["n_in"] * 0.03)] + [ffl[1] + 0.35],
        normal=[float(x) for x in -eN["n_in"]], along=[float(x) for x in eN["u"]], material="sign_black")
    # paving: SE side + ends (photos 1/11/111, CIU photo); NW side is bare ground (user photo 2)
    ring_pav = fp.buffer(4.0, join_style="mitre").difference(fp)
    v_ax = np.array([-u_ax[1], u_ax[0]]); cxy0 = np.array(fp.centroid.coords[0])
    se_sign = np.sign(np.mean([np.dot(np.array(l.centroid.coords[0]) - cxy0, v_ax) for l in se_lines]))
    cutter = LineString([tuple(cxy0 - v_ax * 100), tuple(cxy0 + v_ax * 100)]).buffer(0.01)
    halves = list(getattr(ring_pav.difference(cutter), "geoms", []))
    side_cut = Polygon([tuple(cxy0 - u_ax * 300), tuple(cxy0 + u_ax * 300), tuple(cxy0 + u_ax * 300 + v_ax * se_sign * 300),
                        tuple(cxy0 - u_ax * 300 + v_ax * se_sign * 300)])
    for j, part in enumerate(halves):
        part = part.intersection(side_cut)
        for jj, pp in enumerate(getattr(part, "geoms", [part])):
            if pp.geom_type == "Polygon" and pp.area > 5:
                add(f"GR-PAVING-{j}{jj}", "paving", "image-derived", prism(orient(pp, 1.0), -0.03, 0.0), None,
                    src="paved apron/paths along the SE facade (photos); NW side bare ground (user photo 2); width 4 m assumed", material="paving")
    level_polys = [{"code": levels[li]["code"], "polygon": [list(cc) for cc in lvl_poly[li].exterior.coords][:-1],
                    "inner": [list(cc) for cc in lvl_inner[li].exterior.coords][:-1]} for li in range(len(ffl))]

    # interior framework: provisional corridor spine + unknown remainder
    s = [float(np.dot(np.array(c), u_ax)) for c in fp.exterior.coords]
    v_ax = np.array([-u_ax[1], u_ax[0]])
    mids = []
    for st in np.arange(min(s) + 2, max(s) - 2, 2.0):
        line = LineString([tuple(u_ax * st + v_ax * -200), tuple(u_ax * st + v_ax * 200)])
        cut = line.intersection(inner)
        if not cut.is_empty:
            seg = max(getattr(cut, "geoms", [cut]), key=lambda g: g.length)
            mids.append(seg.interpolate(0.5, normalized=True).coords[0])
    spine = LineString(mids).simplify(1.0)
    sc = [np.array(c) for c in spine.coords]  # extend through both end walls so the corridor splits the floor
    sc = [sc[0] + (sc[0] - sc[1]) / np.linalg.norm(sc[0] - sc[1]) * 15] + sc + [sc[-1] + (sc[-1] - sc[-2]) / np.linalg.norm(sc[-1] - sc[-2]) * 15]
    spine = LineString([tuple(c) for c in sc])
    corridor = spine.buffer(V["corridor_w"] / 2, cap_style="flat").intersection(inner)
    corridor = max(getattr(corridor, "geoms", [corridor]), key=lambda g: g.area)
    remainder = inner.difference(corridor)
    for li, z in enumerate(ffl):
        c = levels[li]["code"]
        cor_l = orient(max(getattr(corridor.intersection(lvl_inner[li]), "geoms", [corridor.intersection(lvl_inner[li])]), key=lambda g: g.area), 1.0)
        add(f"SP-{c}-CORR", "space", "provisional", prism(cor_l, z, z + V["ceiling_clear"]), c,
            src=PARAM["corridor_w"][4], polygon=[list(p) for p in cor_l.exterior.coords][:-1], area=cor_l.area)
        add(f"SP-{c}-GFA", "space_gross", "provisional", None, c, src="gross storey zone (storey enclosure inset by wall thickness)",
            polygon=[list(p) for p in lvl_inner[li].exterior.coords][:-1], area=lvl_inner[li].area, z0=z, z1=z + H[li])
    not_placed = interior_layout(lvl_inner, spine.buffer(V["corridor_w"] / 2, cap_style="flat"), u_ax, ffl, levels, add)

    # context
    for nb in ev["neighbours"]:
        add(f"CTX-{nb['osm_id']}", "context", "verified", prism(orient(nb["poly"], 1.0), 0.0, 0.3),
            src=f"OSM way {nb['osm_id']} footprint ({nb['name'] or 'unnamed'}); height unknown -> 0.3 m marker",
            outline=[list(c) for c in nb["poly"].exterior.coords])

    gfa = sum(e["area"] for e in E if e["type"] == "space_gross")
    model = {
        "meta": {
            "project": "CIU Education and Humanities Building (EH) - evidence-based reconstruction",
            "units": "metre", "crs": f"EPSG:{EPSG}", "local_origin_utm": list(ev["origin"]),
            "local_origin_lonlat": list(TO_LL.transform(*ev["origin"])),
            "local_axes": "X = UTM grid east, Y = UTM grid north, Z = up; Z=0 at assumed finished grade",
            "grid_convergence_deg": conv, "energyplus_north_axis_deg": conv,
            "true_north_local_xy": [math.sin(math.radians(-conv)), math.cos(math.radians(-conv))],
            "osm_timestamp": ev["osm_timestamp"], "params": PARAM, "classes": CLASSES,
        },
        "footprint": {"local": [list(c) for c in fp.exterior.coords], "area_m2": fp.area, "perimeter_m": fp.length,
                      "principal_axis_len_m": L, "principal_axis_wid_m": W,
                      "principal_axis_bearing_true_deg": (bearing(u_ax) - conv) % 180},
        "levels": levels, "edges": [{"i": e["i"], "len": e["len"], "kind": e["kind"], "out_az_true": e["out_az_true"]} for e in edges],
        "elements": E, "gross_floor_area_model_m2": gfa, "points": {k: list(v) for k, v in ev["points"].items()},
        "cross_checks": cc, "spine": [list(c) for c in spine.coords], "rooms_not_placed": not_placed, "level_polys": level_polys,
    }
    return model


LAYOUT_SRC = ("ESTIMATED LAYOUT - room list and net areas are real (FIBAA 2024) but their POSITIONS are an assumed "
              "double-loaded arrangement along the provisional corridor; not surveyed, no floor plan available")


def interior_layout(inners, corridor_full, u_ax, ffl, levels, add):
    """Estimated, editable arrangement of the real FIBAA rooms per floor.
    ponytail: greedy 1-D packing along the principal axis; replace with surveyed plans when available."""
    from shapely.ops import substring
    v_ax = np.array([-u_ax[1], u_ax[0]])
    st = lambda p: float(np.dot(np.array(p), u_ax))
    band = lambda s0, s1: Polygon([tuple(u_ax * s0 - v_ax * 500), tuple(u_ax * s1 - v_ax * 500),
                                   tuple(u_ax * s1 + v_ax * 500), tuple(u_ax * s0 + v_ax * 500)])

    def big(g):
        return max(getattr(g, "geoms", [g]), key=lambda q: q.area) if not g.is_empty else g

    def split(inner):
        cor = big(corridor_full.intersection(inner))
        sd = [p for p in getattr(inner.difference(corridor_full), "geoms", []) if p.area > 50]
        sd.sort(key=lambda p: float(np.dot(np.array(p.centroid.coords[0]) - np.array(cor.centroid.coords[0]), v_ax)))
        return cor, sd

    def free(a0, a1, reserved):
        out, cur = [], a0
        for r0, r1 in sorted(reserved):
            if r0 > cur:
                out.append((cur, min(r0, a1)))
            cur = max(cur, r1)
        if cur < a1:
            out.append((cur, a1))
        return [x for x in out if x[1] - x[0] > 1.0]
    # vertical cores fixed from the ground floor (smallest storey) so stairs/toilets/light well stack
    cor0, sides0 = split(inners[0])
    ext0 = [(min(st(p) for p in sd.exterior.coords), max(st(p) for p in sd.exterior.coords)) for sd in sides0]
    RES = [[(ext0[0][0], ext0[0][0] + 6, "stair", "ST-{c}-1")],
           [(ext0[1][1] - 6, ext0[1][1], "stair", "ST-{c}-2"), ((ext0[1][0] + ext0[1][1]) / 2 - 4, (ext0[1][0] + ext0[1][1]) / 2 + 4, "toilet", "WC-{c}")]]
    cmid = (min(st(p) for p in cor0.exterior.coords) + max(st(p) for p in cor0.exterior.coords)) / 2
    rooms = read_rooms()
    not_placed = []
    ch = V["ceiling_clear"]
    for li, z in enumerate(ffl):
        c = levels[li]["code"]
        fh = levels[li]["height"]
        inner = inners[li]
        corridor, sides = split(inner)
        cor_walls = big(corridor.exterior.difference(inner.exterior.buffer(0.05)).buffer(0.075, cap_style="flat", join_style="mitre"))

        def put(typ, poly, ident, top=None, **kw):
            poly = big(shapely.remove_repeated_points(shapely.set_precision(big(poly), 0.001), 0.01))
            if poly.is_empty or poly.area < 0.05:  # sliver from packing -> not a real element
                return poly
            poly = orient(poly.simplify(0.01), 1.0)
            add(ident, typ, "estimated", prism(big(poly.buffer(-0.05, join_style="mitre")) if typ in ("room", "toilet", "unallocated") else poly, z, top or z + ch), c,
                src=LAYOUT_SRC, polygon=[list(p) for p in poly.exterior.coords][:-1], z0=z, z1=top or z + ch, area=poly.area, **kw)
            return poly

        # free segments per side, with reserved cores (estimated: 2 stairs for egress at the ends, toilets mid-length)
        segs = []
        for k, side in enumerate(sides[:2]):
            s_ = [st(p) for p in side.exterior.coords]; a0, a1 = min(s_), max(s_)
            for r0, r1, typ, ident in RES[k]:
                put(typ, side.intersection(band(r0, r1)), ident.format(c=c), top=(z + fh) if typ == "stair" else None)
            segs += [(side, f0, f1) for f0, f1 in free(a0, a1, [(r0, r1) for r0, r1, _, _ in RES[k]])]
        put("lightwell", corridor.intersection(band(cmid - 3, cmid + 3)), f"LW-{c}", top=z + fh)

        queue = [r for r in rooms if r["level"].rstrip("?") == c]
        cuts = []
        for side, s0, s1 in segs:
            cur = s0
            while queue:
                target = float(queue[0]["net_area_m2"]) * 1.05  # net -> cell incl. partitions
                if big(side.intersection(band(cur, s1))).area < target * 0.85:
                    break
                lo, hi = cur, s1
                for _ in range(40):  # bisection on station
                    md = (lo + hi) / 2
                    if big(side.intersection(band(cur, md))).area < target: lo = md
                    else: hi = md
                r = queue.pop(0)
                cell = put("room", side.intersection(band(cur, hi)), f"RM-{c}-{r['room']}", room=r["room"],
                           room_type=r["type"], net_area_fibaa=float(r["net_area_m2"]), capacity=int(r["student_capacity"]))
                cuts.append(side.intersection(LineString([tuple(u_ax * hi - v_ax * 500), tuple(u_ax * hi + v_ax * 500)])))
                edge = shapely.line_merge(shapely.unary_union(cell.boundary.intersection(corridor.buffer(0.1))))
                edge = max(getattr(edge, "geoms", [edge]), key=lambda g: g.length)  # longest piece (lines have no area)
                if edge.geom_type == "LineString" and edge.length > 1.4:
                    d = substring(edge, edge.length / 2 - 0.5, edge.length / 2 + 0.5).buffer(0.1, cap_style="flat")
                    put("door", d, f"DR-{c}-{r['room']}", top=z + 2.1, exterior=False)
                cur = hi
            rest = side.intersection(band(cur, s1))
            if not rest.is_empty and big(rest).area > 5:
                put("unallocated", rest, f"UA-{c}-{len(cuts)}-{int(cur)}")
        not_placed += [r["room"] for r in queue]
        walls = [cor_walls] + [g.buffer(0.075, cap_style="flat") for g in cuts if not g.is_empty]
        for j, w in enumerate(walls):
            w = big(w.intersection(inner))
            if w.area > 0.1:
                put("partition", w, f"PT-{c}-{j:02d}", top=z + fh - V["slab_t"])
        if li == 0:  # estimated entrances: where the corridor meets the end walls
            for j, g in enumerate((lambda g: list(getattr(g, "geoms", [g])))(corridor.boundary.intersection(inner.exterior.buffer(0.05)))):
                if g.length > 2:
                    d = substring(g, g.length / 2 - 0.9, g.length / 2 + 0.9).buffer(0.15, cap_style="flat")
                    put("door", d, f"DR-{c}-EXT{j}", top=z + 2.4, exterior=True)
    return not_placed


def merge(meshes):
    v, f = [], []
    for m in meshes:
        o = len(v)
        v += m["v"]; f += [tuple(i + o for i in t) for t in m["f"]]
    return {"v": v, "f": f}


# ----------------------------------------------------------------------------- registers
def read_rooms():
    return list(csv.DictReader(open(PROC / "room_program_fibaa.csv")))


def write_registers(m):
    fpd = m["footprint"]; cc = m["cross_checks"]; lv = m["levels"]
    rooms = read_rooms()
    gfa_paper = 8286.0
    rows = [
        ("footprint_area", fpd["area_m2"], "m2", "verified", "OSM way 690488226; MS ML footprint "
         f"{cc['ms_area_m2']:.0f} m2, IoU {cc['osm_vs_ms_iou']:.3f}", "+/- MS-OSM difference"),
        ("footprint_perimeter", fpd["perimeter_m"], "m", "verified", "OSM way 690488226", ""),
        ("overall_length_principal_axis", fpd["principal_axis_len_m"], "m", "verified", "min. rotated rectangle of footprint", ""),
        ("overall_width_principal_axis", fpd["principal_axis_wid_m"], "m", "verified", "min. rotated rectangle (bounding width; real width varies 15-28 m)", ""),
        ("long_axis_bearing_true", fpd["principal_axis_bearing_true_deg"], "deg", "verified", "footprint min. rotated rectangle, grid convergence applied", ""),
        ("grid_convergence", m["meta"]["grid_convergence_deg"], "deg", "verified", "pyproj UTM 36N", ""),
        ("storeys_above_grade", 3, "-", "image-derived", PARAM["storeys"][4], ""),
        ("gross_floor_area_model", m["gross_floor_area_model_m2"], "m2", "estimated", "3 x inset footprint", ""),
        ("gross_floor_area_3x_outline", 3 * fpd["area_m2"], "m2", "verified", "3 x footprint outline", ""),
        ("floor_area_reported_JSP2023", gfa_paper, "m2", "reported", "Akhgar et al. 2023", ""),
        ("year_built_reported", 2008, "-", "reported", "Akhgar et al. 2023", ""),
        ("teaching_room_net_area_total_FIBAA", sum(float(r["net_area_m2"]) for r in rooms), "m2", "reported", "FIBAA 2024 room table", "incl. AMFI4"),
        ("teaching_room_count_FIBAA", len(rooms), "-", "reported", "FIBAA 2024 room table", "incl. AMFI4"),
        ("seat_capacity_FIBAA", sum(int(r["student_capacity"]) for r in rooms), "-", "reported", "FIBAA 2024 room table", "incl. AMFI4 210"),
    ]
    for l in lv:
        rows.append((f"ffl_{l['code']}", l["ffl"], "m above grade", "image-derived", "photo metrology (reports/height_metrology.md)", ""))
    rows.append(("parapet_top", lv[-1]["ffl"] + V["parapet_h"], "m", "estimated", "roof + parapet_h", ""))
    for e in m["edges"]:
        rows.append((f"edge_{e['i']:02d}_length", e["len"], "m", "verified", f"{e['kind']} wall, outward azimuth {e['out_az_true']:.0f} deg true", ""))
    with open(P / "measurements" / "building_dimensions.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["quantity", "value", "unit", "confidence", "source_or_method", "note"])
        w.writerows([(r[0], round(r[1], 3) if isinstance(r[1], float) else r[1], *r[2:]) for r in rows])

    unc = [(k, v[0], v[1], v[2], v[3], v[4]) for k, v in PARAM.items()]
    unc += [
        ("footprint_position", 0, -round(cc["osm_vs_ms_hausdorff_m"], 2), round(cc["osm_vs_ms_hausdorff_m"], 2), "verified",
         "max outline disagreement OSM vs Microsoft (Hausdorff); neither surveyed"),
        ("upper_floor_cantilever_depth", "unknown", 0, 2.0, "missing", "photo shows floors stepping out; footprint = roof outline; ground-floor setback unknown"),
        ("interior_layout", "unknown", "", "", "missing", "no floor plans found; FIBAA gives room list + net areas only"),
        ("stairs_lifts_toilets_locations", "unknown", "", "", "missing", "not in any accessible source"),
        ("light_well_position", "unknown", "", "", "missing", "seen in CIU photo 2; location unknown"),
        ("exterior_door_positions", "unknown", "", "", "missing", "recessed entrance seen near an end wall in photo 1; which end/facade unconfirmed"),
        ("wall_construction_U", "scenario 0.6/1.5/2.2", 0.6, 2.2, "estimated", "not reported; scenarios only"),
        ("glazing_U_SHGC", "scenario", "1.8/0.40", "5.7/0.80", "estimated", "not reported; scenarios only"),
        ("roof_U_pre_ECM", 1.867, "", "", "reported", "Akhgar et al. 2023 Table 1"),
        ("roof_U_post_ECM", 0.335, "", "", "reported", "Akhgar et al. 2023 Table 1 (recommended; ECM listed as implemented)"),
        ("site_ground_elevation", round(m["cross_checks"].get("dem", {}).get("ground_elev_median_m", float("nan")), 1), "", "", "estimated", "Copernicus GLO-30 DSM median >30 m from footprint"),
    ]
    with open(P / "measurements" / "uncertainty_register.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["parameter", "value_used", "low", "high", "confidence", "basis"])
        w.writerows(unc)


# ----------------------------------------------------------------------------- IFC
INTERIOR_IFC = {"roof_volume": ("IfcBuildingElementProxy", None),
                "column": ("IfcColumn", "COLUMN"), "railing": ("IfcRailing", "GUARDRAIL"),
                "cladding": ("IfcCovering", "CLADDING"), "coping": ("IfcCovering", "COPING"),
                "entrance_wall": ("IfcWall", "SOLIDWALL"), "entrance_soffit": ("IfcCovering", "CEILING"),
                "landing": ("IfcSlab", "LANDING"), "step": ("IfcStairFlight", "STRAIGHT"), "entrance_door": ("IfcDoor", "DOOR"),
                "room": ("IfcSpace", None), "toilet": ("IfcSpace", None), "unallocated": ("IfcSpace", None),
                "lightwell": ("IfcSpace", None), "stair": ("IfcStair", "STRAIGHT_RUN_STAIR"),
                "partition": ("IfcWall", "PARTITIONING"), "door": ("IfcDoor", "DOOR")}
MESH_IFC = {"slab": ("IfcSlab", "FLOOR"), "roof": ("IfcRoof", "FLAT_ROOF"), "roof_volume": ("IfcBuildingElementProxy", None),
            "partition": ("IfcWall", "PARTITIONING"), "door": ("IfcDoor", "DOOR"), "door_frame": ("IfcMember", "USERDEFINED"),
            "stair_flight": ("IfcStairFlight", "STRAIGHT"), "stair_landing": ("IfcSlab", "LANDING"), "railing": ("IfcRailing", "GUARDRAIL"),
            "ceiling": ("IfcCovering", "CEILING"), "floor_finish": ("IfcCovering", "FLOORING"), "trim": ("IfcCovering", "MOLDING"),
            "shaft_lining": ("IfcCovering", "CLADDING"), "skylight": ("IfcWindow", "SKYLIGHT"),
            "light_fixture": ("IfcLightFixture", "NOTDEFINED"), "furniture": ("IfcFurniture", "NOTDEFINED"),
            "sanitary": ("IfcSanitaryTerminal", "NOTDEFINED")}  # context_massing deliberately not exported


def build_ifc(m, path):
    import importlib, ifcopenshell, ifcopenshell.api as api, ifcopenshell.util.geolocation as geo
    for sub in ("project", "root", "unit", "context", "georeference", "aggregate", "geometry", "spatial", "pset", "feature"):
        importlib.import_module("ifcopenshell.api." + sub)
    f = api.project.create_file(version="IFC4")
    proj = api.root.create_entity(f, ifc_class="IfcProject", name="CIU EH Building - evidence-based reconstruction")
    units = [api.unit.add_si_unit(f, unit_type=t) for t in ("LENGTHUNIT", "AREAUNIT", "VOLUMEUNIT")]
    units.append(api.unit.add_si_unit(f, unit_type="PLANEANGLEUNIT"))
    api.unit.assign_unit(f, units=units)
    ctx = api.context.add_context(f, context_type="Model")
    body = api.context.add_context(f, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=ctx)
    tn = m["meta"]["true_north_local_xy"]
    ctx.TrueNorth = f.createIfcDirection((float(tn[0]), float(tn[1])))
    api.georeference.add_georeferencing(f)
    elev = m["cross_checks"].get("dem", {}).get("ground_elev_median_m", 0.0)
    api.georeference.edit_georeferencing(f, projected_crs={"Name": f"EPSG:{EPSG}", "Description": "WGS 84 / UTM zone 36N"},
        coordinate_operation={"Eastings": float(m["meta"]["local_origin_utm"][0]), "Northings": float(m["meta"]["local_origin_utm"][1]),
                              "OrthogonalHeight": float(elev), "XAxisAbscissa": 1.0, "XAxisOrdinate": 0.0, "Scale": 1.0})

    site = api.root.create_entity(f, ifc_class="IfcSite", name="CIU campus, Haspolat")
    lon, lat = m["meta"]["local_origin_lonlat"]
    site.RefLatitude, site.RefLongitude, site.RefElevation = tuple(int(v) for v in geo.dd2dms(lat)), tuple(int(v) for v in geo.dd2dms(lon)), float(elev)
    bldg = api.root.create_entity(f, ifc_class="IfcBuilding", name="Education and Humanities Center (EH)")
    api.aggregate.assign_object(f, products=[site], relating_object=proj)
    api.aggregate.assign_object(f, products=[bldg], relating_object=site)
    for o in (site, bldg):
        api.geometry.edit_object_placement(f, product=o)
    storeys = {}
    for l in m["levels"]:
        s = api.root.create_entity(f, ifc_class="IfcBuildingStorey", name=l["name"])
        s.Elevation = float(l["ffl"]); s.LongName = f"{l['code']} (elevation {l['confidence']})"
        api.aggregate.assign_object(f, products=[s], relating_object=bldg)
        mat = np.eye(4); mat[2, 3] = l["ffl"]
        api.geometry.edit_object_placement(f, product=s, matrix=mat)
        storeys[l["code"]] = s

    def prov(el, e):
        ps = api.pset.add_pset(f, product=el, name="CIU_Provenance")
        api.pset.edit_pset(f, pset=ps, properties={"ConfidenceClass": e["confidence"], "Source": e["source"][:250],
                                                    "ModelElementId": e["id"]})

    def place(el, mat, storey):
        api.spatial.assign_container(f, products=[el], relating_structure=storey)
        api.geometry.edit_object_placement(f, product=el, matrix=mat)

    def extruded(el, poly2d, depth, z):
        rep = api.geometry.add_slab_representation(f, context=body, depth=float(depth), polyline=[tuple(map(float, p)) for p in poly2d])
        api.geometry.assign_representation(f, product=el, representation=rep)
        return z

    by_id = {e["id"]: e for e in m["elements"]}
    walls = {}
    for e in m["elements"]:
        st = storeys.get(e["level"] or "L0")
        mz = np.eye(4)
        if e.get("mesh_rep"):  # V3 detail (scripts/v3_detail.py): triangulated body in global coordinates
            if e["type"] not in MESH_IFC:
                continue
            cls, pdt = MESH_IFC[e["type"]]
            el = api.root.create_entity(f, ifc_class=cls, name=e["id"], **({"predefined_type": pdt} if pdt else {}))
            place(el, np.eye(4), st)
            rep = api.geometry.add_mesh_representation(f, context=body, vertices=[[tuple(v) for v in e["mesh"]["v"]]],
                                                       faces=[[tuple(t) for t in e["mesh"]["f"]]])
            api.geometry.assign_representation(f, product=el, representation=rep)
            prov(el, e)
            continue
        if e["type"] in ("wall", "parapet"):
            el = api.root.create_entity(f, ifc_class="IfcWall", name=e["id"],
                                        predefined_type="PARAPET" if e["type"] == "parapet" else "SOLIDWALL")
            mz[2, 3] = e["z0"]; place(el, mz, st); extruded(el, e["plan_quad"], e["z1"] - e["z0"], e["z0"])
            ps = api.pset.add_pset(f, product=el, name="Pset_WallCommon")
            api.pset.edit_pset(f, pset=ps, properties={"IsExternal": True, "LoadBearing": False})
            walls[e["id"]] = el
        elif e["type"] in ("slab", "roof"):
            cls = "IfcSlab" if e["type"] == "slab" else "IfcRoof"
            el = api.root.create_entity(f, ifc_class=cls, name=e["id"],
                                        predefined_type="FLOOR" if cls == "IfcSlab" else "FLAT_ROOF")
            mz[2, 3] = e["z_top"] - e["thickness"]; place(el, mz, st); extruded(el, e["polygon"], e["thickness"], 0)
        elif e["type"] == "shading":  # cantilevered slab-edge tray (acts as shading)
            el = api.root.create_entity(f, ifc_class="IfcShadingDevice", name=e["id"], predefined_type="SHADING")
            mz[2, 3] = e["z0"]; place(el, mz, st); extruded(el, e["polygon"], e["z1"] - e["z0"], 0)
        elif e["type"] == "louver":  # inclined section extruded along the facade edge
            el = api.root.create_entity(f, ifc_class="IfcShadingDevice", name=e["id"], predefined_type="LOUVER")
            ed = next(x for x in m["elements"] if x["id"] == e["host"])
            a_ = np.array(ed["plan_quad"][0]); b_ = np.array(ed["plan_quad"][1]); u_ = (b_ - a_) / np.linalg.norm(b_ - a_)
            no = np.array([u_[1], -u_[0]])
            mz[:3, 0] = [no[0], no[1], 0]; mz[:3, 1] = [0, 0, 1]; mz[:3, 2] = [-u_[0], -u_[1], 0]
            mz[:3, 3] = [*(a_ + u_ * (e["s1"] - 0.03)), 0]  # panels start/end 3 cm in from s0/s1
            place(el, mz, st); extruded(el, e["section"], e["s1"] - e["s0"] - 0.06, 0)
        elif e["type"] in ("frame", "bracket", "infill_panel"):  # mesh representation (many small parts per element)
            el = (api.root.create_entity(f, ifc_class="IfcPlate", name=e["id"], predefined_type="CURTAIN_PANEL") if e["type"] == "infill_panel"
                  else api.root.create_entity(f, ifc_class="IfcMember", name=e["id"], predefined_type="MULLION" if e["type"] == "frame" else "BRACE"))
            place(el, np.eye(4), st)
            rep = api.geometry.add_mesh_representation(f, context=body, vertices=[[tuple(v) for v in e["mesh"]["v"]]],
                                                       faces=[[tuple(t) for t in e["mesh"]["f"]]])
            api.geometry.assign_representation(f, product=el, representation=rep)
        elif e["type"] in ("space", "space_gross"):
            el = api.root.create_entity(f, ifc_class="IfcSpace", name=e["id"])
            el.LongName = {"provisional": "PROVISIONAL", "missing": "UNKNOWN LAYOUT"}.get(e["confidence"], "") + " " + e["type"]
            api.aggregate.assign_object(f, products=[el], relating_object=st)
            z0 = next(l["ffl"] for l in m["levels"] if l["code"] == e["level"])
            h = (e.get("z1", 0) - e.get("z0", 0)) if e["type"] == "space_gross" else V["ceiling_clear"]
            mz[2, 3] = z0; api.geometry.edit_object_placement(f, product=el, matrix=mz)
            extruded(el, e["polygon"], h, 0)
        elif e["type"] in INTERIOR_IFC:
            cls, pdt = INTERIOR_IFC[e["type"]]
            el = api.root.create_entity(f, ifc_class=cls, name=e["id"], **({"predefined_type": pdt} if pdt else {}))
            mz[2, 3] = e["z0"]
            if cls == "IfcSpace":
                el.LongName = "ESTIMATED " + e.get("room_type", e["type"])
                api.aggregate.assign_object(f, products=[el], relating_object=st)
                api.geometry.edit_object_placement(f, product=el, matrix=mz)
            else:
                place(el, mz, st)
            extruded(el, e["polygon"], e["z1"] - e["z0"], 0)
            if e["type"] == "room":
                ps = api.pset.add_pset(f, product=el, name="CIU_RoomProgram")
                api.pset.edit_pset(f, pset=ps, properties={"NetArea_m2_FIBAA": e["net_area_fibaa"], "StudentCapacity": e["capacity"],
                                                            "ModelCellArea_m2": round(e["area"], 1), "Located": "ESTIMATED position"})
        else:
            continue  # windows handled with their host walls; footprints/context are not building elements
        prov(el, e)

    for e in m["elements"]:
        if e["type"] not in ("window", "opening"):
            continue
        w = by_id[e["host"]]; wall = walls[e["host"]]
        a = np.array(w["plan_quad"][0]); b = np.array(w["plan_quad"][1])
        u = (b - a) / np.linalg.norm(b - a); n_in = np.array([-u[1], u[0]])
        st = storeys[e["level"]]

        def mat_at(t, z):
            mm = np.eye(4); mm[:3, 0] = [u[0], u[1], 0]; mm[:3, 1] = [n_in[0], n_in[1], 0]
            mm[:3, 3] = [*(a + u * e["s0"] + n_in * t), z]; return mm
        op = api.root.create_entity(f, ifc_class="IfcOpeningElement", name="OP-" + e["id"])
        rep = api.geometry.add_wall_representation(f, context=body, length=float(e["width"]), height=float(e["height"]), thickness=w["thickness"] + 0.2)
        api.geometry.assign_representation(f, product=op, representation=rep)
        api.geometry.edit_object_placement(f, product=op, matrix=mat_at(-0.1, e["sill"]))
        api.feature.add_feature(f, feature=op, element=wall)
        if e["type"] == "opening":
            continue
        win = api.root.create_entity(f, ifc_class="IfcWindow", name=e["id"], predefined_type="WINDOW")
        win.OverallWidth, win.OverallHeight = float(e["width"]), float(e["height"])
        rep = api.geometry.add_wall_representation(f, context=body, length=float(e["width"]), height=float(e["height"]), thickness=0.06)
        api.geometry.assign_representation(f, product=win, representation=rep)
        place(win, mat_at(0.12, e["sill"]), st)
        api.feature.add_filling(f, opening=op, element=win)
        prov(win, e)

    # FIBAA room programme: spaces WITHOUT geometry (location unknown)
    placed = {e.get("room") for e in m["elements"] if e["type"] == "room"}
    for r in read_rooms():
        if r["room"] in placed:
            continue
        sp = api.root.create_entity(f, ifc_class="IfcSpace", name=r["room"])
        sp.LongName = r["type"]
        api.aggregate.assign_object(f, products=[sp], relating_object=storeys[r["level"].rstrip("?")])
        ps = api.pset.add_pset(f, product=sp, name="CIU_RoomProgram")
        api.pset.edit_pset(f, pset=ps, properties={"NetArea_m2": float(r["net_area_m2"]), "StudentCapacity": int(r["student_capacity"]),
                                                    "Located": False, "Source": r["source"]})
    ps = api.pset.add_pset(f, product=bldg, name="CIU_BuildingFacts")
    api.pset.edit_pset(f, pset=ps, properties={"YearBuilt_reported": 2008, "FloorArea_reported_m2": 8286.0,
        "Sources": "OSM way 690488226; MS GlobalMLBuildingFootprints; FIBAA 2024; Akhgar et al. 2023 doi:10.14710/jsp.2023.20714",
        "Disclaimer": "Reconstruction from public sources. Heights, thicknesses, openings are ESTIMATES. Not a survey."})
    f.write(str(path))
    return path


# ----------------------------------------------------------------------------- EnergyPlus
SCEN = {  # name: (roof U, wall U, window U, SHGC, lamp W, COP, note)
    "S0_baseline_as_audited": (1.867, 1.5, 3.0, 0.60, 18.0, 2.0, "roof U and chiller COP from Akhgar 2023; wall/glass/lamp W assumed"),
    "S1_post_ECM": (0.335, 1.5, 3.0, 0.60, 9.0, 4.0, "roof U, LED switch and VRF COP>4 from Akhgar 2023; others as S0"),
    "S2_envelope_low": (0.335, 0.6, 1.8, 0.40, 9.0, 4.0, "sensitivity: better-than-assumed walls/glass"),
    "S3_envelope_high": (0.335, 2.2, 5.7, 0.80, 9.0, 4.0, "sensitivity: uninsulated walls, single glazing"),
}
N_LAMPS, N_APPLIANCES, W_APPLIANCE = 1148, 200, 150.0  # counts from Akhgar 2023; W per appliance assumed


def idf_obj(name, *fields):
    return name + ",\n" + ",\n".join(f"    {x}" for x in fields) + ";\n"


def nomass_r(U, rsi, rse, mass_r):
    return max(0.001, 1.0 / U - rsi - rse - mass_r)


def build_idf(m, scen, epw, ddy):
    roofU, wallU, winU, shgc, lampW, cop, note = SCEN[scen]
    rooms = read_rooms()
    gfa = m["gross_floor_area_model_m2"]
    seats = {l: sum(int(r["student_capacity"]) for r in rooms if r["level"].rstrip("?") == l) for l in ("L0", "L1", "L2")}
    lpd = N_LAMPS * lampW / gfa
    epd = N_APPLIANCES * W_APPLIANCE / gfa
    hdr = open(epw).readline().split(",")
    elev = m["cross_checks"].get("dem", {}).get("ground_elev_median_m", float(hdr[9]))
    o = [f"! CIU EH building - EnergyPlus readiness model, scenario {scen}\n! {note}\n"
         "! Geometry: generated by scripts/reconstruct.py from the evidence model (see reports/). NOT CALIBRATED.\n"]
    o.append(idf_obj("Version", "26.2"))
    o.append(idf_obj("SimulationControl", "No", "No", "No", "No", "Yes", "No", "1"))
    o.append(idf_obj("Building", "CIU EH", f"{m['meta']['energyplus_north_axis_deg']:.3f}", "City", "0.04", "0.4", "FullExterior", "25", "6"))
    o.append(idf_obj("Timestep", "6"))
    o.append(idf_obj("Site:Location", "CIU Haspolat (weather: " + hdr[1] + ")", f"{m['meta']['local_origin_lonlat'][1]:.5f}",
                     f"{m['meta']['local_origin_lonlat'][0]:.5f}", "2.0", f"{elev:.1f}"))
    import re
    dd = re.sub(r"!.*", "", open(ddy).read())  # comments contain ";"
    import re
    for pat in (r"Ann Htg 99\.6% Condns DB", r"Ann Clg \.4% Condns DB=>MWB"):
        mm = re.search(r"SizingPeriod:DesignDay,\s*\n\s*[^,]*" + pat + r".*?;", dd, re.S)
        if mm:
            o.append(mm.group(0) + "\n")
    o.append(idf_obj("RunPeriod", "Annual", "1", "1", "", "12", "31", "", "", "Yes", "Yes", "No", "Yes", "Yes"))
    o.append(idf_obj("GlobalGeometryRules", "UpperLeftCorner", "Counterclockwise", "Relative"))
    o.append(idf_obj("ScheduleTypeLimits", "Fraction", "0", "1", "Continuous"))
    o.append(idf_obj("ScheduleTypeLimits", "Temperature", "-60", "200", "Continuous"))
    o.append(idf_obj("ScheduleTypeLimits", "Any Number"))
    # academic calendar scenario (ASSUMPTION): term Sep 15-Jun 15, summer school at 20 %
    term = ["For: Weekdays", "Until: 08:00", "0.0", "Until: 09:00", "0.3", "Until: 12:00", "0.8", "Until: 13:00", "0.5",
            "Until: 17:00", "0.8", "Until: 20:00", "0.3", "Until: 24:00", "0.0", "For: AllOtherDays", "Until: 24:00", "0.02"]
    summer = ["For: Weekdays", "Until: 09:00", "0.0", "Until: 16:00", "0.2", "Until: 24:00", "0.0", "For: AllOtherDays", "Until: 24:00", "0.0"]
    o.append(idf_obj("Schedule:Compact", "OCC_ACADEMIC", "Fraction", "Through: 6/15", *term, "Through: 9/14", *summer, "Through: 12/31", *term))
    lit = [x if not x.replace(".", "").isdigit() else str(max(0.05, float(x))) for x in term]
    o.append(idf_obj("Schedule:Compact", "LIGHT_ACADEMIC", "Fraction", "Through: 6/15", *lit, "Through: 9/14",
                     *[x if not x.replace(".", "").isdigit() else str(max(0.05, float(x))) for x in summer], "Through: 12/31", *lit))
    eqp = [x if not x.replace(".", "").isdigit() else str(max(0.15, float(x))) for x in term]  # standby floor (JSP: standby losses)
    o.append(idf_obj("Schedule:Compact", "EQUIP_ACADEMIC", "Fraction", "Through: 6/15", *eqp, "Through: 9/14",
                     *[x if not x.replace(".", "").isdigit() else str(max(0.15, float(x))) for x in summer], "Through: 12/31", *eqp))
    o.append(idf_obj("Schedule:Compact", "ACTIVITY", "Any Number", "Through: 12/31", "For: AllDays", "Until: 24:00", "120"))
    o.append(idf_obj("Schedule:Compact", "ALWAYS_ON", "Fraction", "Through: 12/31", "For: AllDays", "Until: 24:00", "1"))
    o.append(idf_obj("Schedule:Compact", "HTG_SP", "Temperature", "Through: 12/31", "For: Weekdays", "Until: 07:00", "15",
                     "Until: 20:00", "20", "Until: 24:00", "15", "For: AllOtherDays", "Until: 24:00", "15"))
    o.append(idf_obj("Schedule:Compact", "CLG_SP", "Temperature", "Through: 12/31", "For: Weekdays", "Until: 07:00", "30",
                     "Until: 20:00", "24", "Until: 24:00", "30", "For: AllOtherDays", "Until: 24:00", "30"))
    # constructions: thermal-mass layer + no-mass layer sized to hit the scenario U-value
    conc = lambda name, t: idf_obj("Material", name, "MediumRough", f"{t}", "1.7", "2300", "900", "0.9", "0.7", "0.7")
    o += [conc("RC_200", 0.20), conc("RC_250", 0.25), conc("RC_300", 0.30)]
    o.append(idf_obj("Material:NoMass", "WALL_R", "MediumRough", f"{nomass_r(wallU, 0.13, 0.04, 0.2 / 1.7):.4f}", "0.9", "0.6", "0.6"))
    o.append(idf_obj("Material:NoMass", "ROOF_R", "MediumRough", f"{nomass_r(roofU, 0.10, 0.04, 0.25 / 1.7):.4f}", "0.9", "0.6", "0.6"))
    o.append(idf_obj("Material:NoMass", "FINISH_R", "Smooth", "0.15", "0.9", "0.6", "0.6"))
    o.append(idf_obj("Material:NoMass", "GROUND_R", "Rough", "0.50", "0.9", "0.6", "0.6"))
    o.append(idf_obj("WindowMaterial:SimpleGlazingSystem", "GLAZ", f"{winU}", f"{shgc}", f"{min(0.85, shgc + 0.1):.2f}"))
    o.append(idf_obj("Construction", "EXT_WALL", "WALL_R", "RC_200"))
    o.append(idf_obj("Construction", "ROOF", "ROOF_R", "RC_250"))
    o.append(idf_obj("Construction", "INT_FLOOR", "FINISH_R", "RC_300"))
    o.append(idf_obj("Construction", "INT_CEIL", "RC_300", "FINISH_R"))
    o.append(idf_obj("Construction", "GROUND_FLOOR", "GROUND_R", "RC_300"))
    o.append(idf_obj("Construction", "WINDOW", "GLAZ"))
    # ground temps: EPW 0.5 m undisturbed monthly values (approximation, labelled)
    gl = next(l for l in open(epw) if l.startswith("GROUND TEMPERATURES")).split(",")
    o.append(idf_obj("Site:GroundTemperature:BuildingSurface", *gl[6:18]))

    lvp = [Polygon(x["polygon"]) for x in m["level_polys"]]
    walls = [e for e in m["elements"] if e["type"] == "wall"]
    win = {e["host"]: e for e in m["elements"] if e["type"] == "window"}
    shd = [e for e in m["elements"] if e["type"] == "shading"]
    lv = [l for l in m["levels"] if l["code"] != "RF"]
    vstr = lambda pts: [f"{x:.4f},{y:.4f},{z:.4f}" for x, y, z in pts]

    def tri_parts(g):
        out = []
        for part in getattr(g, "geoms", [g]):
            if part.geom_type == "Polygon" and part.area > 0.05:
                out += [t if Polygon(t).exterior.is_ccw else t[::-1] for t in cap_tris(orient(part, 1.0)) if Polygon(t).area > 1e-3]
        return out
    # horizontal surfaces: shared parts are triangulated once and used by both zones (matching vertices)
    shared = [tri_parts(lvp[i].intersection(lvp[i + 1])) for i in range(len(lv) - 1)]
    for li, l in enumerate(lv):
        z, zt, zn = l["ffl"], l["ffl"] + l["height"], f"Z_{l['code']}"
        o.append(idf_obj("Zone", zn, "0", "0", "0", "0", "1", "1", "autocalculate", "autocalculate"))
        for w in (w for w in walls if w["level"] == l["code"]):
            a, b = w["plan_quad"][0], w["plan_quad"][1]
            sname = f"{zn}_{w['id']}"
            o.append(idf_obj("BuildingSurface:Detailed", sname, "Wall", "EXT_WALL", zn, "", "Outdoors", "", "SunExposed", "WindExposed",
                             "autocalculate", "4", *vstr([(a[0], a[1], zt), (a[0], a[1], z), (b[0], b[1], z), (b[0], b[1], zt)])))
            g = win.get(w["id"])
            if g:
                ua = np.subtract(b, a) / np.linalg.norm(np.subtract(b, a))
                gf = g.get("glazed_fraction", 1.0)  # opaque infill panels (NW) -> area-equivalent narrower window
                sm_, half = (g["s0"] + g["s1"]) / 2, (g["s1"] - g["s0"]) * gf / 2
                p0, p1 = np.add(a, ua * (sm_ - half)), np.add(a, ua * (sm_ + half))
                sill, head = max(g["sill"], z + 0.01), min(g["head"], zt - 0.01)
                o.append(idf_obj("FenestrationSurface:Detailed", f"{sname}_WIN", "Window", "WINDOW", sname, "", "", "", "", "4",
                                 *vstr([(p0[0], p0[1], head), (p0[0], p0[1], sill), (p1[0], p1[1], sill), (p1[0], p1[1], head)])))
        dn = lambda t, zz: [(x, y, zz) for x, y in t[::-1]]
        up = lambda t, zz: [(x, y, zz) for x, y in t]
        if li == 0:
            for k, t in enumerate(tri_parts(lvp[0])):
                o.append(idf_obj("BuildingSurface:Detailed", f"{zn}_FLOOR_G{k:02d}", "Floor", "GROUND_FLOOR", zn, "", "Ground", "",
                                 "NoSun", "NoWind", "autocalculate", "3", *vstr(dn(t, z))))
        else:
            for k, t in enumerate(shared[li - 1]):
                o.append(idf_obj("BuildingSurface:Detailed", f"{zn}_FLOOR_{k:02d}", "Floor", "INT_FLOOR", zn, "", "Surface",
                                 f"Z_{lv[li-1]['code']}_CEIL_{k:02d}", "NoSun", "NoWind", "autocalculate", "3", *vstr(dn(t, z))))
            for k, t in enumerate(tri_parts(lvp[li].difference(lvp[li - 1]))):  # over the terrace / porch: exposed floor
                o.append(idf_obj("BuildingSurface:Detailed", f"{zn}_FLOOR_X{k:02d}", "Floor", "ROOF", zn, "", "Outdoors", "",
                                 "NoSun", "WindExposed", "autocalculate", "3", *vstr(dn(t, z))))
        if li == len(lv) - 1:
            for k, t in enumerate(tri_parts(lvp[li])):
                o.append(idf_obj("BuildingSurface:Detailed", f"{zn}_ROOF_{k:02d}", "Roof", "ROOF", zn, "", "Outdoors", "",
                                 "SunExposed", "WindExposed", "autocalculate", "3", *vstr(up(t, zt))))
        else:
            for k, t in enumerate(shared[li]):
                o.append(idf_obj("BuildingSurface:Detailed", f"{zn}_CEIL_{k:02d}", "Ceiling", "INT_CEIL", zn, "", "Surface",
                                 f"Z_{lv[li+1]['code']}_FLOOR_{k:02d}", "NoSun", "NoWind", "autocalculate", "3", *vstr(up(t, zt))))
            for k, t in enumerate(tri_parts(lvp[li].difference(lvp[li + 1]))):  # under a loggia: exposed ceiling
                o.append(idf_obj("BuildingSurface:Detailed", f"{zn}_ROOF_X{k:02d}", "Roof", "ROOF", zn, "", "Outdoors", "",
                                 "SunExposed", "WindExposed", "autocalculate", "3", *vstr(up(t, zt))))
        o.append(idf_obj("People", f"{zn}_PEOPLE", zn, "OCC_ACADEMIC", "People", f"{seats[l['code']]}", "", "", "0.3", "autocalculate", "ACTIVITY"))
        o.append(idf_obj("Lights", f"{zn}_LIGHTS", zn, "LIGHT_ACADEMIC", "Watts/Area", "", f"{lpd:.3f}", "", "0", "0.42", "0.18", "1"))
        o.append(idf_obj("ElectricEquipment", f"{zn}_EQUIP", zn, "EQUIP_ACADEMIC", "Watts/Area", "", f"{epd:.3f}", "", "0", "0.3", "0"))
        o.append(idf_obj("ZoneInfiltration:DesignFlowRate", f"{zn}_INF", zn, "ALWAYS_ON", "AirChanges/Hour", "", "", "", "0.5", "1", "0", "0", "0"))
        o.append(idf_obj("HVACTemplate:Zone:IdealLoadsAirSystem", zn, "THERMOSTAT"))
    o.append(idf_obj("HVACTemplate:Thermostat", "THERMOSTAT", "HTG_SP", "", "CLG_SP", ""))
    for s in shd:  # slab-edge trays: triangulated (convex) horizontal shading at tray top
        for k, t in enumerate(cap_tris(Polygon(s["polygon"]))):
            o.append(idf_obj("Shading:Building:Detailed", f"{s['id']}_{k:02d}", "", "3", *vstr([(x, y, s["z"]) for x, y in t])))
    o.append(idf_obj("Schedule:Compact", "LOUVER_TRANS", "Fraction", "Through: 12/31", "For: AllDays", "Until: 24:00", "0.5"))
    for e in m["elements"]:  # inclined glass louvers, 50 % transmittance (ASSUMPTION: glass type unknown)
        if e["type"] == "louver":
            o.append(idf_obj("Shading:Building:Detailed", e["id"], "LOUVER_TRANS", "4", *vstr([tuple(p) for p in e["quad3d"]])))
    for e in m["elements"]:
        if e["type"] == "parapet":
            q = e["plan_quad"]
            o.append(idf_obj("Shading:Building:Detailed", e["id"], "", "4",
                             *vstr([(q[1][0], q[1][1], e["z1"]), (q[1][0], q[1][1], e["z0"]), (q[0][0], q[0][1], e["z0"]), (q[0][0], q[0][1], e["z1"])])))
    o.append(idf_obj("Output:VariableDictionary", "IDF"))
    o.append(idf_obj("Output:Surfaces:Drawing", "DXF"))
    o.append(idf_obj("Output:Table:SummaryReports", "AllSummary"))
    o.append(idf_obj("OutputControl:Table:Style", "CommaAndHTML"))
    o.append(idf_obj("Output:SQLite", "SimpleAndTabular"))
    for mtr in ("DistrictCooling:Facility", "DistrictHeatingWater:Facility", "Electricity:Facility", "InteriorLights:Electricity", "InteriorEquipment:Electricity"):
        o.append(idf_obj("Output:Meter", mtr, "Monthly"))
    return "".join(o)


def run_energyplus(idf, epw, outdir):
    eplus = shutil.which("energyplus") or str(pathlib.Path(os.environ.get("ENERGYPLUS_DIR", "")) / "energyplus")
    outdir.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([eplus, "-x", "-w", str(epw), "-d", str(outdir), str(idf)], capture_output=True, text=True)
    err = (outdir / "eplusout.err").read_text() if (outdir / "eplusout.err").exists() else r.stderr
    summ = {"returncode": r.returncode, "severe": err.count("** Severe  **"), "fatal": err.count("**  Fatal  **"),
            "warnings": err.count("** Warning **")}
    sql = outdir / "eplusout.sql"
    if sql.exists():
        con = sqlite3.connect(sql)
        q = ("SELECT d.Name, SUM(r.Value) FROM ReportData r JOIN ReportDataDictionary d "
             "ON r.ReportDataDictionaryIndex=d.ReportDataDictionaryIndex WHERE d.IsMeter=1 GROUP BY d.Name")
        summ["annual_meters_kWh"] = {n: v / 3.6e6 for n, v in con.execute(q)}
    return summ


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--simulate", action="store_true", help="run EnergyPlus for every scenario")
    ap.add_argument("--no-blender", action="store_true")
    ap.add_argument("--offline", action="store_true", help="skip Sentinel-2/DEM network checks")
    args = ap.parse_args()

    ev = load_evidence()
    cc = cross_checks(ev)
    if not args.offline:
        for fn in (sentinel_check, dem_check):
            try:
                fn(ev, cc)
            except Exception as e:
                cc[fn.__name__ + "_error"] = repr(e)
    m = build_model(ev, cc)
    PROC.mkdir(parents=True, exist_ok=True)
    json.dump(m, open(PROC / "eh_model.json", "w"), default=float)
    # GeoJSON of footprint candidates (WGS84) for GIS users
    gj = {"type": "FeatureCollection", "features": []}
    for e in m["elements"]:
        if e["type"] == "footprint":
            ll = [list(TO_LL.transform(x + ev["origin"][0], y + ev["origin"][1])) for x, y in e["outline"]]
            gj["features"].append({"type": "Feature", "properties": {"id": e["id"], "source": e["source"], "confidence": e["confidence"]},
                                   "geometry": {"type": "Polygon", "coordinates": [ll]}})
    json.dump(gj, open(PROC / "eh_footprint_candidates.geojson", "w"), indent=1)
    write_registers(m)
    print("model:", len(m["elements"]), "elements; footprint %.1f m2; GFA(model) %.1f m2" % (m["footprint"]["area_m2"], m["gross_floor_area_model_m2"]))

    (P / "models").mkdir(exist_ok=True)
    print("IFC ->", build_ifc(m, P / "models" / "EH_DigitalTwin.ifc"))
    link = P / "ifc" / "CIU_EH_Building.ifc"  # single canonical file; old path kept as symlink
    if link.is_symlink() or link.exists():
        link.unlink()
    link.symlink_to("../models/EH_DigitalTwin.ifc")

    w = P / "energy" / "weather" / "CYP_NI_Lefkosa.175150_TMYx.2011-2025"
    epw, ddy = w / (w.name + ".epw"), w / (w.name + ".ddy")
    results = {}
    for s in SCEN:
        idf = P / "energy" / "scenarios" / f"CIU_EH_{s}.idf"
        idf.write_text(build_idf(m, s, epw, ddy))
        if args.simulate:
            results[s] = run_energyplus(idf, epw, P / "energy" / "model" / "runs" / s)
            results[s]["scenario"] = dict(zip(["roof_U", "wall_U", "win_U", "SHGC", "lamp_W", "COP_postproc", "note"], SCEN[s]))
            print(s, {k: v for k, v in results[s].items() if k != "scenario"})
    shutil.copy(P / "energy" / "scenarios" / "CIU_EH_S0_baseline_as_audited.idf", P / "energy" / "model" / "CIU_EH_base.idf")
    if results:
        json.dump(results, open(P / "energy" / "model" / "scenario_results.json", "w"), indent=1)

    if not args.no_blender:
        r = subprocess.run(["blender", "-b", "--factory-startup", "--python", str(P / "scripts" / "blender_build.py")],
                           capture_output=True, text=True)
        (P / "reports" / "blender_build_log.txt").write_text(r.stdout[-20000:] + r.stderr[-5000:])
        print("blender exit", r.returncode)


if __name__ == "__main__":
    main()

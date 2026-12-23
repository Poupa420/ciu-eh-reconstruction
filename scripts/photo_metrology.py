#!/usr/bin/env python3
"""Single-view metrology of the EH building from reference photos (fSpy-style, headless).

Photo 1 (/home/.../Desktop/EH/1.jpg, ENE corner): 2 horizontal vanishing points (SE facade, NE end) + known plan angle
(97.4 deg, OSM) -> focal length; principal point on the horizon; scale from the NE end width 14.93 m (OSM).
Photo 1111 (near-frontal NE end): ratios scaled by the same 14.93 m width.
CIU photo (SW end + SE facade): 2 VPs + plan angle 83.7 deg -> camera; scale from the floor pitch found above.
Image points were picked by eye on gridded zooms (overlays in data/processed/metrology_overlays/, gitignored).
Uncertainty: Monte Carlo, +-1.5 px on every picked point, +-25 px on the principal point.

    .venv/bin/python scripts/photo_metrology.py
"""
import json, pathlib
import numpy as np

P = pathlib.Path(__file__).resolve().parents[1]
RNG = np.random.default_rng(0)
NE_W = 14.930  # OSM edge 9 length (m)
PIER = (366 - 178) / (470 - 178)  # photo 1111: intermediate terrace pier at this fraction of the NE end width
REF1 = NE_W * PIER  # photo 1: the far ground pier is that intermediate pier (the loggia zone lies beyond it)


def line(p, q):
    return np.cross([*p, 1.0], [*q, 1.0])


def vp(l1, l2):
    v = np.cross(line(*l1), line(*l2)); return v[:2] / v[2]


def focal(v1, v2, pp, cos_t):
    """f such that the angle between the directions to v1 and v2 equals acos(cos_t)."""
    a, b = v1 - pp, v2 - pp
    fs = np.linspace(50, 3000, 6000)
    c = (a @ b + fs ** 2) / np.sqrt((a @ a + fs ** 2) * (b @ b + fs ** 2))
    return fs[np.argmin(abs(c - cos_t))]


def ray(px, pp, f):
    d = np.array([px[0] - pp[0], px[1] - pp[1], f]); return d / np.linalg.norm(d)


def camera(pts, pp_y_from_horizon=True, cos_t=None, pp_jit=(0, 0)):
    v1, v2 = vp(*pts["A"]), vp(*pts["B"])
    pp = np.array([pts["W"] / 2 + pp_jit[0], (v1[1] + v2[1]) / 2 + pp_jit[1]])  # pp on the horizon (verticals ~parallel)
    f = focal(v1, v2, pp, cos_t)
    d1, d2 = ray(v1, pp, f), ray(v2, pp, f)
    up = np.cross(d2, d1); up /= np.linalg.norm(up)
    if up[1] > 0:  # image y points down; "up" must point to negative image y
        up = -up
    return pp, f, d1, d2, up


def on_line(px, O, axis, pp, f):
    """Parameter t of the point on line O + t*axis closest to the camera ray through px."""
    r = ray(px, pp, f)
    A = np.array([axis, -r]).T
    return np.linalg.lstsq(A, -O, rcond=None)[0][0]


def photo1(jit):
    J = lambda p: np.array(p) + RNG.normal(0, 1.5, 2) * jit
    pts = {"W": 640,
           "A": ((J((300, 111.7)), J((493.3, 60.0))), (J((300, 270.0)), J((486.7, 298.3)))),   # SE facade horizontals
           "B": ((J((497, 58.3)), J((615, 105.0))), (J((497, 381.7)), J((583.3, 338.3))))}    # NE end horizontals
    pp, f, dSE, dNE, up = camera(pts, cos_t=-0.1287, pp_jit=RNG.normal(0, 25, 2) * jit)
    base, far = J((497, 381.7)), J((583.3, 338.3))
    rb, rf = ray(base, pp, f), ray(far, pp, f)
    # scale: base corner O = s*rb ; far corner = O + NE_W*dNE must lie on ray rf  -> solve s (and depth along rf)
    A = np.array([rb, -rf]).T
    s, _ = np.linalg.lstsq(A, -REF1 * dNE, rcond=None)[0]
    O = s * rb
    z = lambda px: on_line(J(px), O, up, pp, f)
    out = {"f_px": f, "parapet_top": z((497, 58.3)), "roof_fascia_bottom": z((495, 86.7)), "L2_tray_bottom": z((495, 190)),
           "L2_tray_top": z((495, 160)), "L1_tray_top": z((495, 257)), "undercroft_soffit": z((497, 297))}
    # far end (NE plane): vertical line through the far corner
    Of = O + REF1 * dNE
    H = out["parapet_top"]  # scale-free ratios along the near corner (independent of the reference length)
    out.update({"ratio_" + k: out[k] / H for k in ("roof_fascia_bottom", "L2_tray_top", "L2_tray_bottom", "L1_tray_top", "undercroft_soffit")})
    # undercroft extent along the SE facade: column base on the ground plane, distance from the corner along -dSE
    rc = ray(J((400, 351.7)), pp, f)
    t = (up @ O) / (up @ rc)  # intersection with ground plane through O (normal up)
    out["undercroft_depth_SE"] = float(np.linalg.norm(t * rc - O))
    out["ratio_undercroft_depth_SE"] = out["undercroft_depth_SE"] / H
    return out


def photo1111(jit):
    J = lambda v: v + RNG.normal(0, 1.5) * jit
    roll = np.arctan2(73 - 68, 470 - 178)  # top edge slope (mostly camera roll; near-frontal wall)
    width = J(470) - J(178)
    s = width / np.cos(roll) / NE_W  # px per m
    g = J(328)
    return {"px_per_m": s, "parapet_top": (g - J(70.9)) / s, "L1_soffit(right opening top)": (g - J(262)) / s,
            "loggia_pitch": ((J(233) - J(150)) + (J(182) - J(98))) / 2 / s, "loggia_open_h": ((J(233) - J(182)) + (J(150) - J(98))) / 2 / s,
            "loggia_width": (J(470) - J(373)) / s}


def stats(runs):
    keys = runs[0].keys()
    return {k: [float(np.percentile([r[k] for r in runs], q)) for q in (5, 50, 95)] for k in keys}


if __name__ == "__main__":
    nom1, nom2 = photo1(0), photo1111(0)
    mc1 = stats([photo1(1) for _ in range(2000)])
    mc2 = stats([photo1111(1) for _ in range(2000)])
    res = {"photo1_nominal": nom1, "photo1_mc_p5_p50_p95": mc1, "photo1111_nominal": nom2, "photo1111_mc_p5_p50_p95": mc2}
    out = P / "data" / "processed" / "height_metrology.json"
    prev = json.load(open(out)) if out.exists() else {}
    prev.update(res)
    json.dump(prev, open(out, "w"), indent=1)
    for k, v in mc1.items():
        print(f"photo1    {k:28s} {v[1]:7.2f}  [{v[0]:.2f}, {v[2]:.2f}]")
    for k, v in mc2.items():
        print(f"photo1111 {k:28s} {v[1]:7.2f}  [{v[0]:.2f}, {v[2]:.2f}]")
    assert 10 < nom1["parapet_top"] < 17 and 10 < nom2["parapet_top"] < 17, "implausible height -> point picking broken"

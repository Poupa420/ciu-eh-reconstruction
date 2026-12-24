#!/usr/bin/env python3
"""Metrology from the two decoded LiDAR walk-throughs (see reports/V4_SCAN_METROLOGY.md).

usage: scan_metrology.py test | track A|B CACHE_DIR | solve CACHE_DIR | measure CACHE_DIR     (in that order)
Pixels: image -x is up (phone held portrait).  World frame here is a local frame per chain, NOT EPSG.
"""
import functools, json, pickle, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation as Rot

ROOT = Path(__file__).resolve().parents[2]
SCANS = {"A": ("kf_A_115440", 148), "B": ("kf_B_114526", 226)}
F, CX, CY = 440.0, 321.0, 241.0        # self-calibrated, sd ~3 px: see calibration note in the report


def load(s, i):
    d = ROOT / "inputs/private/scans" / SCANS[s][0]
    z = np.load(d / f"{i:04d}.npz")["raw"].astype(np.float32) / 1000
    g = np.asarray(Image.open(d / f"{i:04d}_rgb.png").convert("L"), np.float32)
    return z, g


def points(D, step):
    v, u = np.mgrid[2:480:step, 2:640:step]; z = D[v, u]; ok = (z > .25) & (z < 4.9)
    u, v, z = u[ok], v[ok], z[ok]
    return np.c_[(u - CX) / F * z, (v - CY) / F * z, z], u, v


def fit_plane(P, w=None):
    """total least squares plane n.x = d, d >= 0"""
    c = np.average(P, axis=0, weights=w); Q = P - c
    n = np.linalg.eigh((Q * (1 if w is None else w[:, None])).T @ Q)[1][:, 0]; d = n @ c
    return (n, d) if d >= 0 else (-n, -d)


def planes(P, rng, tol=.012, minfrac=.05, maxp=6):
    """sequential RANSAC -> [(n, d, inlier index, rms)], n points away from the camera"""
    left = np.arange(len(P)); out = []
    while len(left) > max(120, minfrac * len(P)) and len(out) < maxp:
        T = P[left[rng.integers(len(left), size=(250, 3))]]
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(n, axis=1); k = L > 1e-3
        n, T = n[k] / L[k, None], T[k]; t = tol * np.maximum(1, P[left, 2] / 2)
        c = [(np.abs(P[left] @ a - a @ b) < t).sum() for a, b in zip(n, T[:, 0])]
        n, d = n[np.argmax(c)], n[np.argmax(c)] @ T[np.argmax(c), 0]
        for _ in range(4):
            I = np.abs(P[left] @ n - d) < t
            n, d = fit_plane(P[left][I], 1 / np.maximum(1, P[left][I][:, 2]) ** 2)
        I = np.abs(P[left] @ n - d) < t
        if I.sum() < max(120, minfrac * len(P)): break
        out.append((n, d, left[I], float(np.std(P[left][I] @ n - d)))); left = left[~I]
    return out


def agreement(P, gray, T, D, g):
    """share of points of frame i that land on the surface seen in frame j, times grey-level agreement"""
    Q = P @ T[:3, :3].T + T[:3, 3]; z = np.maximum(Q[:, 2], 1e-3)
    u, v = np.rint(Q[:, 0] / z * F + CX).astype(int), np.rint(Q[:, 1] / z * F + CY).astype(int)
    k = (Q[:, 2] > .25) & (u >= 0) & (u < 640) & (v >= 0) & (v < 480)
    if k.sum() < 100: return 0
    d = D[v[k], u[k]]; ok = d > 0; e = np.abs(d - z[k])[ok] < .02 + .012 * z[k][ok]
    if ok.sum() < 100: return 0
    a, b = gray[k][ok][e], g[np.minimum(v[k] // 2, 239), np.minimum(u[k] // 2, 319)][ok][e]
    ncc = np.corrcoef(a, b)[0, 1] if e.sum() > 50 and a.std() > 1 and b.std() > 1 else 0
    return e.mean() * min(1, ok.sum() / (.35 * len(P))) * (1 + max(ncc, 0)) / 2


def tracker(s):
    """register(i, j) -> (T taking frame i into frame j, score): many-start point-to-plane ICP, best depth+grey agreement"""
    import open3d as o3d
    R = o3d.pipelines.registration
    @functools.lru_cache(8)
    def cloud(i):
        D, g = load(s, i); out = [D, g]
        for st in (10, 4):
            P, u, v = points(D, st); c = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(P))
            c.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(.25 if st == 10 else .12, 20))
            out += [c, P, g[v // 2, u // 2]]
        return out
    def icp(a, b, T, dists):
        for d in dists:
            T = R.registration_icp(a, b, d, T, R.TransformationEstimationPointToPlane(R.TukeyLoss(k=d)),
                                   R.ICPConvergenceCriteria(1e-6, 1e-6, 25)).transformation
        return T
    starts = [Rot.from_rotvec(np.radians(a) * np.array(x)).as_matrix() for a in (-40, -20, 20, 40)
              for x in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (.7, .7, 0), (.7, -.7, 0))]
    def register(i, j, extra=()):
        cur, prev = cloud(i), cloud(j); I = [np.eye(4), *extra]
        for r in starts: T = np.eye(4); T[:3, :3] = r; I.append(T)
        C = [icp(cur[2], prev[2], T, (.4, .15)) for T in I]
        C = sorted(C, key=lambda T: -agreement(cur[3], cur[4], T, prev[0], prev[1]))[:4]
        C = [icp(cur[5], prev[5], T, (.1, .04)) for T in C]
        q = [agreement(cur[6], cur[7], T, prev[0], prev[1]) for T in C]
        return C[int(np.argmax(q))], max(q)
    return register


def track(s):
    """{(i, j): (T, score)} for consecutive frames; weak links (<0.55) also get bridges that skip bad frames"""
    reg, L, last = tracker(s), {}, np.eye(4); n = SCANS[s][1]
    for i in range(1, n):
        L[i, i - 1] = reg(i, i - 1, (last,)); last = L[i, i - 1][0]
    for i in [i for i in range(1, n) if L[i, i - 1][1] < .55]:
        for a in range(i, min(i + 3, n)):
            for b in range(i - 1, max(i - 4, -1), -1):
                if (a, b) not in L: L[a, b] = reg(a, b)
    return L


def frame_planes(s):
    rng = np.random.default_rng(0); out = []
    for i in range(SCANS[s][1]):
        P, _, _ = points(load(s, i)[0], 6)
        out.append([(n, d, len(I), rms, P[I].mean(0)) for n, d, I, rms in planes(P, rng)])
    return out


def snap(R, pl, D, weak=60., tol=12.):
    """align plane normals within tol deg of a building direction (rows of D: wall 1, wall 2, up) with it; prediction = weak prior"""
    A, B, W = list(np.eye(3)), list(R.T), [weak] * 3
    for n, _, m, _, _ in pl:
        c = D @ (R @ n); k = np.abs(c).argmax()
        if abs(c[k]) > np.cos(np.radians(tol)): A.append(n); B.append(np.sign(c[k]) * D[k]); W.append(m)
    return Rot.align_vectors(B, A, weights=W)[0].as_matrix()


def solve(L, PL, seed, theta, qmin=.55, gate=.045):
    """one connected chain grown from seed (frame, index of a horizontal plane, +1 ceiling / -1 floor).  Wall directions are two
    families theta degrees apart (rooms here are NOT rectangular).  Then a robust linear adjustment of all positions over links and
    shared planes.  -> R {i}, p {i}, landmarks [(direction, sign, offset)], obs [(frame, landmark, distance, points)], misfit deg"""
    adj = {}
    for (i, j), (T, q) in L.items():
        if q >= qmin: adj.setdefault(i, []).append((j, np.linalg.inv(T), q)); adj.setdefault(j, []).append((i, T, q))
    D = directions(theta)
    i0, k0, sg = seed; z = sg * PL[i0][k0][0]; w = [a[0] for k, a in enumerate(PL[i0]) if k != k0 and abs(a[0] @ z) < .1]
    x = w[0] if w else np.array([0., 1, 0]); x = x - z * (x @ z); x /= np.linalg.norm(x)
    R, p, queue, marks, obs = {i0: snap(np.array([x, np.cross(z, x), z]), PL[i0], D)}, {i0: np.zeros(3)}, [i0], [], []
    while queue:
        i = queue.pop(0); A, b, W = [np.eye(3)], [np.zeros(3)], [np.full(3, 30.)]
        for a, d, m, _, _ in PL[i]:                                # landmark association against the running position
            c = D @ (R[i] @ a); k = int(np.abs(c).argmax()); g = np.sign(c[k])
            if abs(c[k]) < .9976: continue                        # 4 deg
            v = g * d + D[k] @ p[i]; hit = [q for q, M in enumerate(marks) if M[:2] == (k, g) and abs(np.median(M[2]) - v) < gate]
            if hit: q = min(hit, key=lambda q: abs(np.median(marks[q][2]) - v)); A.append(D[k][None]); b.append([np.median(marks[q][2]) - v]); W.append([m])
            else: marks.append((k, g, [])); q = len(marks) - 1
            marks[q][2].append(v); obs.append((i, q, g * d, m))
        A, b, W = np.vstack(A), np.concatenate(b), np.concatenate(W); p[i] = p[i] + np.linalg.solve(A.T @ (A * W[:, None]), A.T @ (b * W))
        for j, T, q in sorted(adj.get(i, []), key=lambda t: -t[2]):  # T takes frame j into frame i
            if j not in R: R[j] = snap(R[i] @ T[:3, :3], PL[j], D); p[j] = p[i] + R[i] @ T[:3, 3]; queue.append(j)
    F_ = sorted(R); ix = {i: 3 * n for n, i in enumerate(F_)}; n = 3 * len(F_); E = []
    for (i, j), (T, q) in L.items():
        if q >= qmin and i in R and j in R: E += [({ix[i] + k: 1, ix[j] + k: -1}, (R[j] @ T[:3, 3])[k], .02) for k in range(3)]
    for i, q, v, m in obs: E.append(({n + q: 1, **{ix[i] + k: -D[marks[q][0]][k] for k in range(3) if D[marks[q][0]][k]}}, v, .004 + 2 / m))
    A = np.zeros((len(E), n + len(marks))); b = np.array([e[1] for e in E]); sd = np.array([e[2] for e in E])
    for r, e in enumerate(E):
        for c, v in e[0].items(): A[r, c] = v
    P0 = 1e-6 * np.eye(A.shape[1]); ii = [ix[i0] + k for k in range(3)]; P0[ii, ii] = 1e6; W = np.ones(len(E))
    for _ in range(12):
        x = np.linalg.solve(A.T @ (A * (W / sd ** 2)[:, None]) + P0, A.T @ (b * W / sd ** 2)); W = 1 / (1 + ((A @ x - b) / sd / 2) ** 2)
    mis = [np.degrees(np.arccos(min(1, np.abs(D @ (R[i] @ a[0])).max()))) for i in F_ for a in PL[i] if a[2] > 800]
    return R, {i: x[ix[i]:ix[i] + 3] for i in F_}, [(M[0], M[1], x[n + q]) for q, M in enumerate(marks)], obs, float(np.mean(np.minimum(mis, 10)))


def levels(s, i, up, f=F):
    """horizontal planes of one frame: [(height rel. camera, points, median range, grazing deg, tilt deg, xyz)], low to high"""
    P, _, _ = points(load(s, i)[0], 3); P = P * [F / f, F / f, 1]; out = []
    for n, d, _, _ in planes(P[::3], np.random.default_rng(0), minfrac=.02, maxp=8):
        if abs(n @ up) < .985: continue
        A = P[np.abs(P @ n - d) < .012 * np.maximum(1, P[:, 2] / 2)]
        out.append((float((A @ up).mean()), len(A), float(np.median(A[:, 2])), float(np.degrees(np.arcsin(np.median(np.abs(A @ up) / np.linalg.norm(A, axis=1))))),
                    float(np.degrees(np.arccos(min(1, abs(n @ up))))), A))
    return sorted(out, key=lambda a: a[0])


def separation(a, b):
    """distance between two horizontal patches of one frame, fitted with one common normal (absorbs any error of `up`)"""
    C = sum((Q - Q.mean(0)).T @ (Q - Q.mean(0)) / len(Q) for Q in (a[5], b[5])); n = np.linalg.eigh(C)[1][:, 0]
    return abs(float((a[5] @ n).mean() - (b[5] @ n).mean()))


def clear_heights(s, R, f=F):
    """floor-to-ceiling from single frames that show both: {frame: (H, floor depth below camera, points, tilts)}"""
    out = {}
    for i, r in sorted(R.items()):
        L = [a for a in levels(s, i, r[2], f) if a[1] > 550 and a[3] > 15 and a[4] < 4.5]
        if len(L) > 1 and L[0][0] < -1.15 and L[-1][0] > .9:
            c = max((a for a in L if a[0] > .9), key=lambda a: a[1]) if L[-1][0] < 3 else L[-1]
            out[i] = (separation(L[0], c), L[0][0], c[0], L[0][1], c[1], L[0][4], c[4])
    return out


def rectify(s, i, R, N, d, cam, h, z):
    """luminance resampled on the vertical plane N.x = d (metres from the camera); h along the plane (0 = foot of the normal,
    + to the right when facing it), z above floor, cam = camera height above floor"""
    from scipy.ndimage import map_coordinates
    H = np.cross(N, [0, 0, 1.]); X = N * d + h[None, :, None] * H + (z - cam)[:, None, None] * np.array([0, 0, 1.]); C = X @ R
    with np.errstate(divide="ignore", invalid="ignore"): u, v = C[..., 0] / C[..., 2] * F + CX, C[..., 1] / C[..., 2] * F + CY
    bad = ~((C[..., 2] > .1) & (u > 3) & (u < 636) & (v > 3) & (v < 476)); g = load(s, i)[1]
    im = map_coordinates(g, [(np.where(bad, 0, v) - .5) / 2, (np.where(bad, 0, u) - .5) / 2], order=1, mode="nearest"); im[bad] = np.nan
    return im


def edge(im, h, z, lo, hi, sign):
    """height of the strongest dark-to-bright (sign +1, going up) edge between lo and hi: robust line over columns -> (z at h nearest 0, slope, columns)"""
    k = (z >= lo) & (z <= hi); g = sign * np.gradient(im[k], axis=0) / (z[1] - z[0]); ok = np.isfinite(g).all(0)
    if ok.sum() < 30: return None
    zz, hh, s_ = z[k][g[:, ok].argmax(0)], h[ok], g[:, ok].max(0); c = np.polyfit(hh, zz, 1); w = np.ones(len(hh), bool)
    for _ in range(8):
        r = np.abs(zz - np.polyval(c, hh)); w = r < max(.012, 1.5 * np.median(r)); c = np.polyfit(hh[w], zz[w], 1)
    h0 = np.clip(0, hh.min(), hh.max()); return float(np.polyval(c, h0)), float(c[0]), int(w.sum())


# chains: name -> (scan, first, last, (seed frame, plane index, +1 ceiling / -1 floor or sill), angle between wall families,
#                  window wall as (direction, sign) or None)
CHAINS = {"A1": ("A", 0, 21, (12, 0, 1), 80, (1, 1)), "A2": ("A", 22, 35, (24, 2, -1), 100, (0, 1)), "A3": ("A", 36, 79, (66, 1, 1), 80, (1, -1)),
          "A4": ("A", 82, 147, (90, 3, 1), 80, (1, 1)), "B1": ("B", 0, 31, (20, 0, 1), 100, None), "B2": ("B", 32, 83, (43, 1, -1), 90, None),
          "B3": ("B", 84, 96, (95, 1, -1), 90, None), "B4": ("B", 97, 126, (107, 1, -1), 100, None), "B5": ("B", 154, 201, (172, 3, -1), 80, (0, -1)),
          "B6": ("B", 148, 153, (150, 1, 1), 100, None)}


def directions(theta):
    t = np.radians(theta); return np.array([[1, 0, 0], [np.cos(t), np.sin(t), 0], [0, 0, 1.]])


U_REL = .012            # focal length 0.7 % (heights scale 1:1 with it) and an assumed 1 % LiDAR range scale, in quadrature
OUT = ROOT / "data/processed/v4/scan_metrology.json"


META = {
    "sources": {"A": "scan_A_115440", "B": "scan_B_114526"}, "units": "m", "value": "median over frames; sd_m = spread between frames; u_total_m adds the systematic part",
    "intrinsics": {"model": "pinhole, 640x480 depth", "fx=fy": F, "cx": CX, "cy": CY, "sd_px": 3, "method": "301 wall/floor and wall/ceiling plane pairs forced to 90 deg (439.3 +- 1.5); scan A alone 443, scan B alone 436"},
    "room_numbers": "unidentified in both scans",
    "storey": {"B": "ground storey: the walk starts inside the glazed entrance doors and reaches the classroom with no stair or level change seen in the frames",
               "A": "INFERRED ground storey: tree and road bases outside lie only 1.5-4.5 deg below the camera horizon; see report"},
    "not_measured": ["stair riser and tread (stair only seen beyond the 5 m depth limit)", "corridor and hall width (no frame shows both side walls)", "glazed entrance doors", "window opening of the hall"],
    "floor_to_floor": "not measured directly; no frame shows two floors. See void_rise_B and the bounds in the report"}


def row(id, quantity, vals, method, scan, cls=None, frames=(), note=""):
    v = np.asarray(vals, float); m = float(np.median(v)); sd = float(v.std(ddof=1)) if len(v) > 1 else None
    cls = cls or ("VERIFIED" if len(v) >= 3 and sd < max(.035, .02 * abs(m)) else "ESTIMATED")
    return {"id": id, "quantity": quantity, "value_m": round(m, 3), "sd_m": None if sd is None else round(sd, 3), "n": len(v),
            "u_total_m": round(float(np.hypot(U_REL * m, sd if sd is not None else .03)), 3), "method": method, "class": cls, "scan": scan,
            "frames": [int(f) for f in frames], "note": note}


# mullion / pane positions along the window wall (m, foot of the camera normal = 0), read by eye on 5 mm rectified frames, reading error 1-2 cm
SIDE_PANE = {103: 1.555, 104: 1.56, 105: 1.565, 106: 1.60, 88: 1.665, 89: 1.67, 13: 1.685, 15: 1.71}
MIDDLE_PANE = {104: 1.92, 105: 1.915, 16: 1.985}
UPPER_PANE = {104: 2.505, 22: 2.51, 88: 2.68, 15: 2.735}
SIDE_PANE_B, MIDDLE_PANE_B = {183: 1.46, 194: 1.505, 182: 1.61}, {183: 1.99, 182: 1.98, 196: 1.95}
DOOR_W, DOOR_LEAF = {43: 1.00, 45: .99, 58: .96, 59: .955}, {43: .86, 45: .857, 58: .81, 59: .815}          # corridor doors, outer frame / between frame faces
DOOR_H = {43: 2.14, 45: 2.16, 52: 2.125, 58: 2.155, 59: 2.13, 171: 2.155, 172: 2.15}
DADO = {58: 1.00, 59: 1.00, 72: 1.00}
# far (door) wall of room A: (range at which the frame was rectified, apparent height between its floor and ceiling lines)
FAR_WALL = {126: (6.84, 3.52), 128: (6.79, 3.57), 129: (6.74, 3.60), 131: (6.51, 3.45)}
MULLION = {17: .095, 16: .095, 105: .09, 104: .09}


# search bands set after looking at rectified frames of each room (the two rooms have different windows)
BANDS = {"A": (.33, (1.85, 2.1), (2.12, 2.36), (3.2, 3.46)), "B": (.38, (1.92, 2.08), (2.08, 2.24), (3.1, 3.4))}


def windows(name, sol, PL, hc):
    """levels above floor of parapet top, transom bottom/top and glass head, and parapet-face to frame-face depth, per frame"""
    s, _, _, _, th, (k, g) = CHAINS[name]; N = g * directions(th)[k]; rec, b0, b1, b2 = BANDS[s]; h, z = np.arange(-3, 4, .01), np.arange(.7, 3.7, .005)
    out = {n: {} for n in ("sill", "transom_bottom", "transom_top", "head", "depth")}
    for i, R in sorted(sol[name][0].items()):
        ds = [(d, m) for n, d, m, _, _ in PL[s][i] if N @ (R @ n) > .9945 and m > 200]
        if not ds: continue
        dw = min(d for d, _ in ds if d > max(ds)[0] - .6); deep = [d - dw for d, _ in ds if .2 < d - dw < .5]
        if deep: out["depth"][i] = min(deep)
        L = levels(s, i, R[2]); fl = [a for a in L if a[0] < -1.1 and a[1] > 500 and a[4] < 3]; ce = [a for a in L if a[0] > 1.2 and a[1] > 1000 and a[4] < 3]
        if not fl and not ce: continue
        cam = -max(fl, key=lambda a: a[1])[0] if fl else hc - max(ce, key=lambda a: a[1])[0]
        im = rectify(s, i, R, N, dw + rec, cam, h, z)
        for n, w in (("transom_bottom", (*b0, -1)), ("transom_top", (*b1, 1)), ("head", (*b2, -1))):
            e = edge(im, h, z, *w)
            if e and abs(e[1]) < .04 and e[2] > 100: out[n][i] = e[0]
        e = edge(rectify(s, i, R, N, dw, cam, h, z), h, z, .92, 1.15, 1)
        if e and abs(e[1]) < .04 and e[2] > 100: out["sill"][i] = e[0]
    return out


def measure(cache):
    sol, PL = pickle.load(open(Path(cache) / "sol.pkl", "rb")); rows = []
    up = {s: {i: R for n, c in CHAINS.items() if c[0] == s for i, R in sol[n][0].items()} for s in SCANS}
    H = {s: clear_heights(s, up[s]) for s in SCANS}; one = "single frames showing floor and ceiling, parallel-plane fit"
    for id, q, s, a, b in (("ceil_room_A", "classroom clear height floor to ceiling", "A", 0, 148), ("ceil_room_B", "classroom clear height floor to ceiling", "B", 97, 226),
                           ("ceil_hall_B", "entrance hall clear height under the lower ceiling", "B", 0, 32), ("ceil_corridor_B", "corridor clear height", "B", 32, 97)):
        f = [i for i in H[s] if a <= i < b and not (id.startswith("ceil_room") and H[s][i][0] < 3)]   # < 3 m in a classroom = chair tablets, not floor
        rows.append(row(id, q, [H[s][i][0] for i in f], one, s, frames=f))
    f, v = [], []
    for i in range(20, 32):
        L = [a for a in levels("B", i, up["B"][i][2]) if a[0] > .9 and a[1] > 900 and a[4] < 4.5]
        if len(L) > 1 and L[-1][0] > 3: f.append(i); v.append(separation(L[0], L[-1]))
    rows.append(row("void_rise_B", "void ceiling above the lower hall ceiling", v, "single frames showing both ceilings, parallel-plane fit", "B", frames=f,
                    note="equals the storey height ONLY IF both ceilings hang at the same height above their floors; upper ceiling at 4.3-4.6 m range, near the 5 m sensor limit"))
    rows.append(row("void_top_B", "void ceiling above the hall floor", [rows[2]["value_m"] + x for x in v], "ceil_hall_B + void_rise_B", "B", "INFERRED", f))
    for s, names in (("A", ("A1", "A4")), ("B", ("B5",))):
        W = [windows(n, sol, PL, rows[0 if s == "A" else 1]["value_m"]) for n in names]; m = "edge on frames rectified to the window plane, height from the floor (or ceiling) plane of the same frame"
        for n, q in (("sill", "window sill: top of parapet / underside of sill slab edge above floor"), ("transom_bottom", "thick transom, bottom above floor"),
                     ("transom_top", "thick transom, top above floor"), ("head", "top of upper glazing above floor"), ("depth", "sill depth, parapet face to window frame face")):
            d = {i: v for w in W for i, v in w[n].items()}
            if len(d) > 1: rows.append(row(f"win_{n}_{s}", q, list(d.values()), m if n != "depth" else "two parallel planes in one frame", s, frames=list(d)))
    m = "read on frames rectified to the window plane"
    for id, q, d in (("pane_lower_side_B", "lower tier, side pane, room wall to mullion centre", SIDE_PANE_B), ("pane_lower_middle_B", "lower tier, middle pane, mullion centre to centre", MIDDLE_PANE_B),
                     ("door_height_B", "corridor/classroom door, top of frame above floor", DOOR_H), ("door_frame_width_B", "corridor door, over the frame", DOOR_W),
                     ("door_leaf_width_B", "corridor door, between frame faces", DOOR_LEAF), ("dado_height_B", "corridor painted dado, top above floor", DADO)):
        rows.append(row(id, q, list(d.values()), "read on frames rectified to the wall or window plane", "B", None if id in ("door_height_B", "door_frame_width_B", "pane_lower_middle_B", "dado_height_B") else "ESTIMATED", list(d)))
    for id, q, d in (("pane_lower_side_A", "lower tier, side pane, room wall to mullion centre (two of these)", SIDE_PANE), ("pane_lower_middle_A", "lower tier, middle pane, mullion centre to centre", MIDDLE_PANE),
                     ("pane_upper_A", "upper tier, pane, room wall to mullion centre (two equal panes, mullion centred)", UPPER_PANE), ("mullion_width_A", "mullion face width", MULLION)):
        rows.append(row(id, q, list(d.values()), m, "A", "ESTIMATED" if id != "pane_lower_middle_A" else None, list(d)))
    def wall(n, k, g, lo, hi):                                     # landmark offset seen from the given frames, most points first
        c = {j: sum(o[3] for o in sol[n][3] if o[1] == j and lo <= o[0] <= hi) for j, M in enumerate(sol[n][2]) if M[:2] == (k, g)}; return sol[n][2][max(c, key=c.get)][2]
    rows.append(row("room_depth_A_chain", "classroom depth, parapet face to door wall, perpendicular", [wall("A3", 1, 1, 63, 67) - wall("A3", 1, -1, 37, 43)], "odometry along frames 37-67, no loop closure", "A", "ESTIMATED", (37, 67)))
    y = {i: wall("A4", 1, 1, 114, 119) - directions(80)[1] @ sol["A4"][1][i] for i in FAR_WALL}; hc = rows[0]["value_m"]
    rows.append(row("room_depth_A_optical", "classroom depth, same", [d * hc / a + y[i] for i, (d, a) in FAR_WALL.items()], "range of the far wall from its apparent height in single frames, plus camera to window wall", "A", "ESTIMATED", list(FAR_WALL)))
    rows.append(row("room_depth_B_chain", "classroom depth, parapet face to door wall, perpendicular", [wall("B5", 0, 1, 164, 172) - wall("B5", 0, -1, 192, 201)], "odometry along frames 164-201; optical check of frames 154/155 gives 7.0-7.6", "B", "ESTIMATED", (164, 201)))
    rows.append(row("room_width_A", "classroom width between side walls, perpendicular", [wall("A4", 0, 1, 89, 128) - wall("A4", 0, -1, 106, 109), wall("A1", 0, 1, 10, 14) - wall("A1", 0, -1, 2, 8),
                    (2 * np.median(list(SIDE_PANE.values())) + np.median(list(MIDDLE_PANE.values()))) * np.sin(np.radians(80))], "two odometry chains and the sum of the window panes", "A", "ESTIMATED"))
    rows.append(row("room_width_B", "classroom width between side walls, perpendicular", [wall("B5", 1, 1, 173, 179) - wall("B5", 1, -1, 166, 195),
                    (2 * np.median(list(SIDE_PANE_B.values())) + np.median(list(MIDDLE_PANE_B.values()))) * np.sin(np.radians(80))], "one odometry chain and the sum of the window panes", "B", "ESTIMATED"))
    for r in rows:                                                 # a single chain has no spread: use the disagreement with the optical range instead
        if r["id"].endswith("_chain"): r["u_total_m"] = .15 if "_A_" in r["id"] else .3
    return rows


def corner_angles(sol, PL):
    """acute angle between two wall planes seen in one frame, per chain"""
    out = {}
    for n, c in CHAINS.items():
        for i, R in sol[n][0].items():
            W = [a for a, _, m, _, _ in PL[c[0]][i] if m > 600 and abs(R[2] @ a) < .15]
            out.setdefault(n, []).extend((i, float(np.degrees(np.arccos(abs(a @ b))))) for j, a in enumerate(W) for b in W[:j] if abs(a @ b) < .64)
    return out


def self_check():
    """synthetic room corner rendered through the camera model: 3 planes, 90 deg, distances within 2 mm + noise"""
    rng = np.random.default_rng(1); Rm = Rot.align_vectors([[1, .8, 1.1]], [[0, 0, 1]])[0].as_matrix()
    v, u = np.mgrid[0:480, 0:640]; ray = np.stack([(u - CX) / F, (v - CY) / F, np.ones(u.shape)], -1) @ Rm.T
    dist = np.array([1.9, 1.4, 2.3]); z = np.where(ray > 1e-6, dist / np.maximum(ray, 1e-6), 9).min(-1)
    P, _, _ = points((z + rng.normal(0, .004, z.shape)).astype(np.float32), 4)
    pl = planes(P, rng); assert len(pl) == 3, len(pl)
    N = np.array([p[0] for p in pl]) @ Rm.T; k = np.abs(N).argmax(1)
    assert sorted(k) == [0, 1, 2] and np.abs(N).max(1).min() > .9999
    assert np.abs(np.array([p[1] for p in pl]) - dist[k]).max() < .003
    print("self-check ok")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "test"
    if cmd == "test": self_check()
    elif cmd == "track":
        L = track(sys.argv[2]); pickle.dump(L, open(Path(sys.argv[3]) / f"track_{sys.argv[2]}.pkl", "wb"))
        print(sys.argv[2], "links < .55 or skipping:", " ".join(f"{i}-{j}:{q:.2f}" for (i, j), (_, q) in L.items() if q < .55 or i - j > 1))
    elif cmd == "solve":
        PL = {s: frame_planes(s) for s in SCANS}; T = {s: pickle.load(open(Path(sys.argv[2]) / f"track_{s}.pkl", "rb")) for s in SCANS}
        sol = {n: solve({k: v for k, v in T[s].items() if min(k) >= a and max(k) <= b}, PL[s], seed, th) for n, (s, a, b, seed, th, _) in CHAINS.items()}
        pickle.dump((sol, PL), open(Path(sys.argv[2]) / "sol.pkl", "wb"))
    elif cmd == "measure":
        rows = measure(sys.argv[2]); C = corner_angles(*pickle.load(open(Path(sys.argv[2]) / "sol.pkl", "rb"))); V = {r["id"]: r["value_m"] for r in rows}
        META["corner_angle_deg"] = {k: {"median": round(float(np.median(a)), 1), "sd": round(float(np.std(a)), 1), "n": len(a), "frames": len({i for i, _ in v})} for k, v in C.items() if len(v) > 1 for a in [[x for _, x in v]]}
        META["area_m2"] = {r: round(V[f"room_depth_{r}_chain"] * V[f"room_width_{r}"] / np.sin(np.radians(80)), 1) for r in "AB"}; print(META["corner_angle_deg"], META["area_m2"]); OUT.write_text(json.dumps({"meta": META, "measurements": rows}, indent=1) + "\n")
        for r in rows: print(r["id"], r["value_m"], "sd", r["sd_m"], "n", r["n"], "u", r["u_total_m"], r["class"])

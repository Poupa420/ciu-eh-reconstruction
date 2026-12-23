#!/usr/bin/env python3
"""Scale + register a site point cloud (COLMAP sparse/dense, scan) to the EH model frame.

    python scripts/register_pointcloud.py cloud.ply [--scale-from distances.csv] [--init init.json] [--out reg.json]
    python scripts/register_pointcloud.py --make-reference      # (re)build pointcloud/eh_model_reference_sampled.ply

Model frame = EPSG:32636 minus data/processed/eh_model.json meta.local_origin_utm, metres, Z up.
distances.csv: x1,y1,z1,x2,y2,z2,measured_m  (two points picked in the cloud's coords + tape/laser distance on site)
init.json (optional): 4x4 rough transform (e.g. from 3+ picked control points); default = PCA/centroid alignment.
The reference cloud is SYNTHETIC (sampled from the estimated model) - residuals measure model-vs-site
disagreement, not registration error alone.
"""
import argparse, csv, json, pathlib, sys
import numpy as np
import open3d as o3d

P = pathlib.Path(__file__).resolve().parents[1]
REF = P / "pointcloud" / "eh_model_reference_sampled.ply"
EXTERIOR = ("wall", "window", "roof", "parapet", "shading")


def make_reference(spacing=0.25):
    m = json.load(open(P / "data" / "processed" / "eh_model.json"))
    mesh = o3d.geometry.TriangleMesh()
    for e in m["elements"]:
        if e["type"] in EXTERIOR and e.get("mesh"):
            t = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(e["mesh"]["v"]), o3d.utility.Vector3iVector(e["mesh"]["f"]))
            mesh += t
    n = int(mesh.get_surface_area() / spacing ** 2)
    pc = mesh.sample_points_poisson_disk(n) if n < 300000 else mesh.sample_points_uniformly(n)
    o3d.io.write_point_cloud(str(REF), pc)
    return pc


def scale_factor(csv_path):
    rows = [list(map(float, r)) for r in csv.reader(open(csv_path)) if r and not r[0].startswith(("#", "x1"))]
    s = [r[6] / np.linalg.norm(np.subtract(r[3:6], r[0:3])) for r in rows]
    return float(np.median(s)), float(np.std(s)), len(s)


def pca_init(src, tgt):
    """Centroid + principal-axis alignment (4 sign flips tried, best by ICP fitness). ponytail: fails on symmetric clouds -> pass --init."""
    def frame(pc):
        x = np.asarray(pc.points); c = x.mean(0)
        w, v = np.linalg.eigh(np.cov((x - c).T)); v = v[:, ::-1]
        if np.linalg.det(v) < 0: v[:, 2] *= -1
        return c, v
    cs, vs = frame(src); ct, vt = frame(tgt)
    best = None
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        R = vt @ np.diag([sx, sy, sx * sy]) @ vs.T
        T = np.eye(4); T[:3, :3] = R; T[:3, 3] = ct - R @ cs
        fit = o3d.pipelines.registration.evaluate_registration(src, tgt, 2.0, T).fitness
        if best is None or fit > best[0]:
            best = (fit, T)
    return best[1]


def register(cloud_path, scale_csv=None, init=None, voxel=0.25):
    src = o3d.io.read_point_cloud(str(cloud_path))
    tgt = o3d.io.read_point_cloud(str(REF)) if REF.exists() else make_reference()
    out = {"source": str(cloud_path), "n_source": len(src.points)}
    if scale_csv:
        s, sd, k = scale_factor(scale_csv)
        src.scale(s, center=(0, 0, 0)); out.update(scale=s, scale_std=sd, scale_pairs=k)
    src_d, tgt_d = src.voxel_down_sample(voxel), tgt.voxel_down_sample(voxel)
    T0 = np.array(json.load(open(init))) if init else pca_init(src_d, tgt_d)
    reg = None
    for dist in (3.0, 1.0, 0.4):  # coarse-to-fine point-to-point ICP
        reg = o3d.pipelines.registration.registration_icp(src_d, tgt_d, dist, T0 if reg is None else reg.transformation,
              o3d.pipelines.registration.TransformationEstimationPointToPoint(),
              o3d.pipelines.registration.ICPConvergenceCriteria(max_iteration=200))
    # fine stage: point-to-plane on 0.1 m voxels
    src_f, tgt_f = src.voxel_down_sample(0.1), tgt.voxel_down_sample(0.1)
    tgt_f.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=0.5, max_nn=30))
    reg = o3d.pipelines.registration.registration_icp(src_f, tgt_f, 0.2, reg.transformation,
          o3d.pipelines.registration.TransformationEstimationPointToPlane(),
          o3d.pipelines.registration.ICPConvergenceCriteria(max_iteration=100))
    out.update(transform=reg.transformation.tolist(), fitness=reg.fitness, inlier_rmse_m=reg.inlier_rmse, icp_max_dist_m=0.2)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cloud", nargs="?")
    ap.add_argument("--scale-from"); ap.add_argument("--init"); ap.add_argument("--out")
    ap.add_argument("--make-reference", action="store_true")
    a = ap.parse_args()
    if a.make_reference:
        print(REF, len(make_reference().points), "points"); sys.exit()
    if not a.cloud:
        ap.error("cloud required")
    res = register(a.cloud, a.scale_from, a.init)
    js = json.dumps(res, indent=1)
    print(js)
    if a.out:
        pathlib.Path(a.out).write_text(js)

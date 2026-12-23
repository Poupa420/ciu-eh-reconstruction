# Photogrammetry / registration toolchain test (synthetic data)

Date: 2026-12-21.

**Purpose:** prove that the installed toolchain (COLMAP 4.2.1 CPU, Open3D 0.20, Blender 5.2.3) runs end to end on
this laptop before real site photos exist.

**All inputs were synthetic.** Nothing here is a measurement of the EH building.

## 1. COLMAP sparse SfM — `scripts/photogrammetry_pipeline.sh`

| Item | Value |
|---|---|
| Input | 36 Blender Cycles (CPU) renders, 960×640: a two-box "building" + ground with high-contrast procedural texture. Cameras on 2 rings (r = 20 m / 24 m, h = 3 m / 10 m). |
| Render time | 1 min 46 s (32 samples; the Blender denoiser appears unavailable in this build, so the renders keep visible noise) |
| Pipeline | feature_extractor (CPU) → exhaustive_matcher (CPU) → mapper → model_converter (PLY) → image_undistorter |
| Run time | ≈ 42 s, 16 threads |
| Registered images | **36 / 36** (1 camera) |
| Sparse points | 1,769 points; 8,131 observations; mean track length 4.6 |
| Mean reprojection error | **0.50 px** |
| Camera centres vs ground truth (7-DoF similarity fit) | mean **0.11 m**, max 0.67 m (scene ≈ 50 m across) |

First attempt failed honestly: the texture was too coarse and the renders noisy, giving 150–260 keypoints per image and
"No good initial image pair found". Texture contrast decides SfM success. The plain white render and glass of the
real EH facades will behave like that first attempt, so the capture protocol in `pointcloud/README.md` asks for
context-rich framing and scale references.

**Dense MVS was not run.** `patch_match_stereo` needs CUDA. The conda-forge COLMAP here is CPU-only: its CUDA builds
target CUDA 13.x, while the GTX 1650 Ti driver 550 supports ≤ 12.4. Options:
- Build COLMAP with CUDA 12.4.
- Run OpenMVS `DensifyPointCloud` on `<workspace>/dense` (undistorted output is produced).

## 2. Scale + registration — `scripts/register_pointcloud.py`

Target: `pointcloud/eh_model_reference_sampled.ply`, a SYNTHETIC cloud of 259,842 points sampled from the estimated
model exterior.

Test setup:
- Source: 60,000 points from the target, transformed with a known similarity: rotation 23°, translation
  (412, −93, 7.5) m, scale 0.137 (arbitrary SfM-like scale).
- Gaussian noise of 2 cm (at true scale) added.
- 3 "tape measurements" with 1 cm noise.

| Item | Value |
|---|---|
| Recovered scale | 7.2988 (true 7.2993; −0.006 %), spread 0.024 over 3 pairs |
| ICP | PCA/centroid initialisation → point-to-point at 3.0 / 1.0 / 0.4 m → point-to-plane at 0.2 m |
| Fitness / inlier RMSE | 1.00 / **0.035 m** |
| Point error vs truth | mean **0.032 m**, max 0.10 m |
| Run time | ≈ 3 s |

Before the point-to-plane stage was added, the mean error was 0.215 m (bias from the 0.25 m voxel grid). The fine stage removed it.

## Limits

- The registration test used the reference geometry itself, so it shows the algorithm recovers a transform. It does
  not show that a real SfM cloud of EH will match the estimated model. Real residuals will include model error
  (heights and openings are estimates).
- PCA initialisation can flip on near-symmetric clouds. If fitness is low, pass `--init` with a rough 4×4 transform
  from 3 or more picked control points.
- Test scripts and renders are in the session scratchpad (`.../scratchpad/pg/`). They are not deliverables.

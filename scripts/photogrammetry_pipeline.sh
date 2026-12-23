#!/usr/bin/env bash
# COLMAP 4.2.1 CPU sparse reconstruction for on-site EH photos.
#   scripts/photogrammetry_pipeline.sh <image_dir> <workspace> [exhaustive|sequential]
# Output: <workspace>/sparse/0 (COLMAP model), <workspace>/sparse_points.ply, <workspace>/dense/ (undistorted images)
# Dense MVS (patch_match_stereo) needs CUDA. The conda-forge build here is CPU-only (CUDA builds target
# CUDA 13.x; driver 550 supports <= 12.4). For dense clouds either build COLMAP with CUDA 12.4, or run
# OpenMVS (DensifyPointCloud) on <workspace>/dense after this script.
set -euo pipefail
IMG="$(realpath "$1")"; WS="$(realpath -m "$2")"; MATCH="${3:-exhaustive}"
COLMAP=(conda run --no-capture-output -n ciu-colmap colmap)
mkdir -p "$WS/sparse"
DB="$WS/database.db"

"${COLMAP[@]}" feature_extractor --database_path "$DB" --image_path "$IMG" \
  --ImageReader.camera_model SIMPLE_RADIAL --ImageReader.single_camera_per_folder 1 \
  --FeatureExtraction.use_gpu 0 --FeatureExtraction.max_image_size 2400
"${COLMAP[@]}" "${MATCH}_matcher" --database_path "$DB" --FeatureMatching.use_gpu 0
"${COLMAP[@]}" mapper --database_path "$DB" --image_path "$IMG" --output_path "$WS/sparse"

MODEL="$WS/sparse/0"
[ -d "$MODEL" ] || { echo "mapper produced no model (too little overlap/texture?)" >&2; exit 2; }
"${COLMAP[@]}" model_analyzer --path "$MODEL" || true
"${COLMAP[@]}" model_converter --input_path "$MODEL" --output_path "$WS/sparse_points.ply" --output_type PLY
"${COLMAP[@]}" image_undistorter --image_path "$IMG" --input_path "$MODEL" --output_path "$WS/dense" --output_type COLMAP
echo "Sparse cloud: $WS/sparse_points.ply  (arbitrary scale/frame -> scale + register with scripts/register_pointcloud.py)"

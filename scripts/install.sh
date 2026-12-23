#!/usr/bin/env bash
# Reproducible tool setup for the CIU EH reconstruction project.
# Idempotent: re-running skips anything already installed.
# Needs: curl, tar, uv (https://docs.astral.sh/uv/), conda/mamba (miniforge). No root needed
# except for the optional CloudCompare apt step at the bottom.
set -euo pipefail

PROJ="$(cd "$(dirname "$0")/.." && pwd)"
OPT="${CIU_OPT:-$HOME/.local/opt}"
mkdir -p "$OPT"

EPLUS_VER=26.2.0
EPLUS_TAR="EnergyPlus-26.2.0-4bd7a1f26f-Linux-Ubuntu24.04-x86_64.tar.gz"
EPLUS_URL="https://github.com/NatLabRockies/EnergyPlus/releases/download/v${EPLUS_VER}/${EPLUS_TAR}"
EPLUS_DIR="$OPT/EnergyPlus-${EPLUS_VER}"

echo "== 1. Python venv (uv, CPython 3.12) -> $PROJ/.venv"
if [ ! -x "$PROJ/.venv/bin/python" ]; then
  uv venv --python 3.12 "$PROJ/.venv"
fi
uv pip install --python "$PROJ/.venv/bin/python" -r "$PROJ/scripts/requirements.txt"

echo "== 2. EnergyPlus ${EPLUS_VER} (official Linux tarball) -> $EPLUS_DIR"
if [ ! -x "$EPLUS_DIR/energyplus" ]; then
  tmp="$(mktemp -d)"
  curl -fL --retry 3 -o "$tmp/$EPLUS_TAR" "$EPLUS_URL"
  tar -xzf "$tmp/$EPLUS_TAR" -C "$tmp"
  mv "$tmp"/EnergyPlus-*-x86_64 "$EPLUS_DIR"
  rm -rf "$tmp"
fi

echo "== 3. COLMAP 4.2.1 (conda-forge, CPU build) -> conda env ciu-colmap"
# CPU build on purpose: conda-forge CUDA builds target CUDA 13.x, the GTX 1650 Ti
# driver here (550.x) only supports CUDA <= 12.4.
if ! conda env list | grep -q '^ciu-colmap '; then
  mamba create -y -n ciu-colmap -c conda-forge "colmap=4.2.1=cpu*"
fi

echo "== 4. Blender / FreeCAD (system packages, verify only)"
command -v blender >/dev/null && blender --version | head -1 || echo "Blender missing: sudo apt install blender"
command -v freecadcmd >/dev/null && freecadcmd --version | head -1 || echo "FreeCAD missing: sudo apt install freecad"

echo "== 5. Bonsai (IFC add-on for Blender) - optional, GUI viewing of the IFC"
echo "   In Blender: Edit > Preferences > Get Extensions > search 'Bonsai' > Install."
echo "   The IFC itself is generated headlessly with IfcOpenShell in the venv."

echo "== 6. CloudCompare - optional GUI (needs root; not on conda-forge, no AppImage upstream)"
if ! command -v CloudCompare >/dev/null && ! command -v cloudcompare >/dev/null; then
  echo "   Run manually:  sudo apt install cloudcompare   (Kali candidate 2.13.2)"
fi

cat > "$PROJ/scripts/env.sh" <<EOF
# source this file: . scripts/env.sh
export CIU_PROJ="$PROJ"
export ENERGYPLUS_DIR="$EPLUS_DIR"
export PATH="$PROJ/.venv/bin:$EPLUS_DIR:\$PATH"
alias colmap='conda run -n ciu-colmap colmap'
EOF
echo "Done. Next: . scripts/env.sh && python scripts/reconstruct.py"

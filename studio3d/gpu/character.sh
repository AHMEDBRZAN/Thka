#!/usr/bin/env bash
# bash character.sh صورة.png الاسم : صورة ← مجسّم ملوّن ← هيكل عظمي. الناتج out/الاسم.glb و out/الاسم_rig.glb
set -euo pipefail; [ $# -ge 2 ] || { echo "الاستعمال: bash character.sh صورة.png name"; exit 2; }
I=$(realpath "$1"); N=$2; [[ "$N" =~ ^[a-z0-9_-]+$ ]] || { echo "الاسم بحروف إنجليزية صغيرة وأرقام"; exit 2; }
cd "$(dirname "$0")"; mkdir -p out; O=$PWD/out
tools/TRELLIS/.venv/bin/python shape.py "$I" "$O/$N.glb" "${3:-1}"
(cd tools/SkinTokens && .venv/bin/python demo.py --input "$O/$N.glb" --output "$O/${N}_rig.glb" --use_transfer)
ls -la "$O/$N.glb" "$O/${N}_rig.glb"

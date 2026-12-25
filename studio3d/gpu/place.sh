#!/usr/bin/env bash
# bash place.sh مجلد_صور الاسم : صور مكان حقيقي من زوايا مختلفة ← مجسّم بقياساته. الناتج out/الاسم_place.glb
set -euo pipefail; [ $# -eq 2 ] || { echo "الاستعمال: bash place.sh مجلد_الصور name"; exit 2; }
D=$(realpath "$1"); N=$2; [[ "$N" =~ ^[a-z0-9_-]+$ ]] || { echo "الاسم بحروف إنجليزية صغيرة وأرقام"; exit 2; }
cd "$(dirname "$0")"; mkdir -p out
tools/map-anything/.venv/bin/python tools/map-anything/scripts/demo_images_only_inference.py --image_folder "$D" --apache --save_glb --output_path "$PWD/out/${N}_place.glb"
ls -la "out/${N}_place.glb"

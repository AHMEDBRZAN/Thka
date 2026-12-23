#!/usr/bin/env bash
# ينحت كل الشخصيات في الخلفية، ويترك المعالج للاستوديو كلما كان يصنع فيديو.   bash tools3d/cast.sh
cd "$(dirname "$0")"; T="${TOOLS3D:-/workspaces/tools3d}"; export HF_HOME="${HF_HOME:-/tmp/hf}"; mkdir -p "$T/cast"; n=0
while [ $n -lt 40 ]; do nice -n 5 "$T/venv/bin/python" mesh.py "$T/cast" cast; r=$?; [ $r -eq 0 ] && break; [ $r -eq 75 ] || n=$((n+1)); [ "$(ls "$T"/cast/*.glb 2>/dev/null | wc -l)" -ge "$(ls -d ../cast/*/ | wc -l)" ] && break; sleep 45; done; echo CAST-DONE

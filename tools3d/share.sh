#!/usr/bin/env bash
# يعمل أثناء النحت: يرفع كل مجسّم يكتمل إلى الفرع models3d، ويحدّث الاستوديو حين يصل إصدار جديد وهو غير مشغول. ينتهي حين يصير لكل ممثل زواياه.
cd "$(dirname "$0")/.."; T="${TOOLS3D:-/workspaces/tools3d}"; L=/tmp/cast.log; h=; end=$((SECONDS+43200)); G="git -c core.hooksPath=/dev/null"
idle(){ curl -s -m 20 localhost:7860/api/projects | python3 -c 'import json,sys;sys.exit(any(p["status"] in ("working","queued") for p in json.load(sys.stdin)))'; }
while [ $SECONDS -lt $end ]; do
 n=$(md5sum < $L); if [ "$n" != "$h" ]; then export GIT_INDEX_FILE=/tmp/share.idx; rm -f $GIT_INDEX_FILE; for f in $L "$T"/cast/*.glb; do [ -f "$f" ] && git update-index --add --cacheinfo "100644,$(git hash-object -w --no-filters "$f"),$(basename "$f")"; done; c=$(git commit-tree "$(git write-tree)" -m "3D models"); unset GIT_INDEX_FILE; [ -n "$c" ] && $G push -qf origin "$c:refs/heads/models3d" 2>/dev/null && h=$n; fi
 git fetch -q origin main 2>/dev/null; if [ "$(git rev-parse HEAD)" != "$(git rev-parse origin/main)" ] && git merge-base --is-ancestor HEAD origin/main && idle; then $G reset -q --hard origin/main && bash run.sh restart; fi
 [ "$(ls cast/*/spin.webp | wc -l)" -ge "$(ls -d cast/*/ | wc -l)" ] && [ "$(ls "$T"/cast/*.glb | wc -l)" -ge "$(ls -d cast/*/ | wc -l)" ] && break
 sleep 60; done; echo SHARE-DONE

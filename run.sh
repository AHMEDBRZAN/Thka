#!/usr/bin/env bash
# يجهّز كل شيء في أول مرة، ثم يفتح الاستوديو
set -e
cd "$(dirname "$0")"
PY=$(command -v python3 || command -v python) || { echo "ثبّت Python 3.10 أو أحدث أولاً"; exit 1; }
"$PY" -c 'import sys; sys.exit(sys.version_info < (3,10))' || { echo "إصدار Python قديم؛ المطلوب 3.10 أو أحدث"; exit 1; }
if ! command -v ffmpeg >/dev/null; then
  if command -v apt-get >/dev/null && { [ "$(id -u)" = 0 ] || command -v sudo >/dev/null; }; then S=$([ "$(id -u)" = 0 ] || echo sudo); $S apt-get update -qq && $S apt-get install -y -qq ffmpeg
  elif command -v brew >/dev/null; then brew install ffmpeg
  else echo "ثبّت ffmpeg ثم أعد التشغيل"; exit 1; fi
fi
[ -x .venv/bin/python ] || "$PY" -m venv .venv
H=$(cksum requirements.txt | cut -d' ' -f1)
if [ ! -f ".venv/.ok-$H" ]; then
  .venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt
  .venv/bin/python -m studio setup
  touch ".venv/.ok-$H"
fi
# المتصفح خارج هذا المجلد، وقد يُمسح وحده؛ نفحصه في كل تشغيل
.venv/bin/python -m studio browser || true
exec .venv/bin/python -m studio serve "$@"

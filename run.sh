#!/usr/bin/env bash
# يجهّز كل شيء في أول مرة، ثم يفتح الاستوديو
set -e
cd "$(dirname "$0")"
# في Codespaces يعمل الخادم في الخلفية: إغلاق الصفحة أو فتحها من جديد لا يوقفه.
# bash run.sh = شغّل إن لم يكن يعمل | restart = أعد التشغيل | stop = أوقف | log = تابع السجل
BG=""; [ -n "$CODESPACE_NAME" ] && BG=1; PF=data/server.pid; LG=data/server.log
alive() { [ -f "$PF" ] && kill -0 "$(cat "$PF")" 2>/dev/null && grep -qa "studio" "/proc/$(cat "$PF")/cmdline" 2>/dev/null; }
# الخادم ومتصفحات الرسم مجموعة واحدة؛ تُغلق كلها حتى لا تأكل ذاكرة التشغيل الجديد
halt() { alive && { P=$(cat "$PF"); kill "$P"; for _ in $(seq 20); do alive || break; sleep .3; done; kill -9 -- "-$P" 2>/dev/null || kill -9 "$P" 2>/dev/null; }; rm -f "$PF"; return 0; }
case "$1" in
  stop) halt; echo "توقف الاستوديو"; exit 0;;
  log) exec tail -n 40 -f "$LG";;
  blender)  # تثبيت Blender مرة واحدة ثم تجربة عنوان عربي مجسم
    if ! command -v blender >/dev/null; then
      command -v apt-get >/dev/null || { echo "نزّل Blender من blender.org ثم أعد الأمر"; exit 1; }
      S=$([ "$(id -u)" = 0 ] || echo sudo); $S apt-get update -qq || true; $S apt-get install -y -qq --no-install-recommends blender fonts-dejavu-core
    fi
    exec .venv/bin/python -m studio blender;;
  restart) BG=1; halt; shift;;
esac
if [ -n "$BG" ] && alive; then echo "الاستوديو يعمل فعلاً. افتح تبويب Ports ثم رابط 7860"; exit 0; fi
# في Codespaces: كل تشغيل يبدأ بآخر نسخة، فتدخل كل الإصلاحات قبل أول فيديو. بلا شبكة يعمل بما عنده. ALF_FRESH=1 يتخطاه
if [ -n "$CODESPACE_NAME" ] && [ -z "$ALF_FRESH" ] && command -v git >/dev/null; then
  V=$(git rev-parse HEAD 2>/dev/null || true); GIT_TERMINAL_PROMPT=0 timeout 40 git pull -q --ff-only >/dev/null 2>&1 || true
  [ "$V" = "$(git rev-parse HEAD 2>/dev/null || true)" ] || { echo "وصل تحديث جديد للاستوديو"; ALF_FRESH=1 exec bash run.sh "$@"; }
fi
PY=$(command -v python3 || command -v python) || { echo "ثبّت Python 3.10 أو أحدث أولاً"; exit 1; }
"$PY" -c 'import sys; sys.exit(sys.version_info < (3,10))' || { echo "إصدار Python قديم؛ المطلوب 3.10 أو أحدث"; exit 1; }
if ! command -v ffmpeg >/dev/null; then
  if command -v apt-get >/dev/null && { [ "$(id -u)" = 0 ] || command -v sudo >/dev/null; }; then S=$([ "$(id -u)" = 0 ] || echo sudo); $S apt-get update -qq && $S apt-get install -y -qq ffmpeg
  elif command -v brew >/dev/null; then brew install ffmpeg
  else echo "ثبّت ffmpeg ثم أعد التشغيل"; exit 1; fi
fi
[ -x .venv/bin/python ] || "$PY" -m venv .venv
H=$(cat requirements.txt run.sh | cksum | cut -d' ' -f1)
if [ ! -f ".venv/.ok-$H" ]; then
  .venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt
  .venv/bin/python -m pip install -q --disable-pip-version-check 'onnxruntime>=1.18' || echo 'التشكيل المحلي غير متاح على هذا الجهاز؛ يكمل النظام بالعقول وحدها'
  .venv/bin/python -m studio setup
  touch ".venv/.ok-$H"
fi
# المتصفح خارج هذا المجلد، وقد يُمسح وحده؛ نفحصه في كل تشغيل
.venv/bin/python -m studio browser || true
[ -n "$BG" ] || exec .venv/bin/python -m studio serve "$@"
mkdir -p data
setsid nohup .venv/bin/python -u -m studio serve "$@" >"$LG" 2>&1 </dev/null &
echo $! >"$PF"
for _ in $(seq 40); do sleep .5; grep -q "Ctrl+C" "$LG" 2>/dev/null && break; alive || { echo "لم يعمل الخادم:"; tail -n 20 "$LG"; exit 1; }; done
echo "استوديو ألف يعمل في الخلفية. تستطيع إغلاق هذه الصفحة. للسجل: bash run.sh log"

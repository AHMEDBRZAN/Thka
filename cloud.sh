#!/usr/bin/env bash
# تشغيل الاستوديو على Lightning AI Studio (أو أي جهاز سحابي بلا بيئة وهمية). أمر واحد: bash cloud.sh
# يثبّت الناقص مرة واحدة، ويحمي الصفحة بكلمة دخول عشوائية، ويشغّل نفسه مع كل إقلاع.
{ set -e  # القوسان: يُقرأ الملف كاملاً قبل أن يحدّث نفسه
cd "$(dirname "$0")"; PORT=7860; mkdir -p data; PW=data/.password; LG=data/server.log; PF=data/server.pid
# Lightning يمنع البيئات الوهمية فنستعمل بايثون الجهاز، وغيره (Google Cloud Shell مثلاً) له بيئة خاصة
if [ ! -d "$HOME/.lightning_studio" ] && [ ! -d /teamspace ]; then [ -n "$ALF_SYS" ] || { [ -x .venv/bin/python ] || python3 -m venv .venv; export PATH="$PWD/.venv/bin:$PATH"; }; fi
command -v python >/dev/null || python() { python3 "$@"; }
alive() { [ -f "$PF" ] && kill -0 "$(cat "$PF")" 2>/dev/null && grep -qa studio "/proc/$(cat "$PF")/cmdline" 2>/dev/null; }
show() { echo; echo "الاستوديو يعمل. الرابط: ${URL:-افتح Port viewer وأضف المنفذ $PORT}"; if [ -f "$OPEN" ]; then echo "بلا كلمة دخول. أبقِ المنفذ في Port viewer على: Owner of this Studio"; elif [ -n "$MINE" ]; then echo "كلمة الدخول: التي كتبتها أنت"; else echo "كلمة الدخول: $(cat "$PW")"; echo "لا ترسل الرابط مع كلمة الدخول لأحد."; fi; }
link() { URL=$(python - "$PORT" 2>/dev/null <<'P' || true
import sys
from lightning_sdk import Studio
p = Studio().add_ports(int(sys.argv[1])); print(p[0].urls[0])
P
); }
OPEN=data/.open  # nopass = بلا كلمة دخول | pass = أرجعها
[ "$1" = nopass ] && { touch "$OPEN"; set -- restart; }
[ "$1" = pass ] && { rm -f "$OPEN" "$PW"; set -- restart; }
if [ "$1" = setpass ]; then  # كلمة تختارها أنت، ولا تظهر وأنت تكتبها
  read -rsp "اكتب كلمة الدخول الجديدة ثم Enter: " W; echo; W=$(printf %s "$W" | tr -d '\r\n ')
  [ "${#W}" -ge 6 ] || { echo "قصيرة. ستة أحرف على الأقل"; exit 1; }
  (umask 077; printf '%s\n' "$W" > "$PW"); unset W; rm -f "$OPEN"; MINE=1; set -- restart
fi
[ "$1" = stop ] && { alive && kill "$(cat "$PF")"; rm -f "$PF"; echo "توقف الاستوديو"; exit 0; }
[ -s "$PW" ] || (umask 077; python -c 'import secrets; print(secrets.token_urlsafe(12))' > "$PW")
if [ "$1" != restart ] && alive; then link; show; exit 0; fi
# ننتظر الخادم القديم حتى يتوقف فعلاً، ونوقف أي نسخة منه بقيت على المنفذ، وإلا ردّ القديم بإعداده القديم
for P in $( [ -f "$PF" ] && alive && cat "$PF"; pgrep -f "studio serve --host 0.0.0.0 --port $PORT" || true ); do
  kill "$P" 2>/dev/null || true; for _ in $(seq 20); do kill -0 "$P" 2>/dev/null || break; sleep .3; done; kill -9 "$P" 2>/dev/null || true
done
python -c 'import sys; sys.exit(sys.version_info < (3,10))' || { echo "المطلوب Python 3.10 أو أحدث"; exit 1; }
[ -n "$ALF_NOPULL" ] || GIT_TERMINAL_PROMPT=0 timeout 40 git pull -q --ff-only >/dev/null 2>&1 || true
if ! command -v ffmpeg >/dev/null; then echo "أثبّت ffmpeg…"; S=$([ "$(id -u)" = 0 ] || echo sudo); $S apt-get update -qq && $S apt-get install -y -qq ffmpeg >/dev/null; fi
OK="data/.ready-$(cksum < requirements.txt | cut -d' ' -f1)"
if [ ! -f "$OK" ]; then echo "أثبّت مكونات الاستوديو، بضع دقائق في أول مرة…"; python -m pip install -q --disable-pip-version-check -r requirements.txt; python -m pip install -q --disable-pip-version-check 'onnxruntime>=1.18' || true; python -m studio setup || true; touch "$OK"; fi
python -m studio browser || true
# مجلد node_modules لا يبقى على Lightning بين التشغيلات، فنعيد أدوات العقول إن كانت مربوطة
if command -v npm >/dev/null; then
  [ -f data/codex_home/auth.json ] && [ ! -d data/tools/codex/node_modules ] && npm install --silent --no-fund --no-audit --prefix data/tools/codex @openai/codex || true
  [ -f data/claude_home/.credentials.json ] && [ ! -d data/tools/claude/node_modules ] && npm install --silent --no-fund --no-audit --prefix data/tools/claude @anthropic-ai/claude-code || true
fi
if [ -f "$OPEN" ]; then export ALF_OPEN=1 ALF_PASSWORD=; else export ALF_PASSWORD="$(cat "$PW")"; unset ALF_OPEN; fi
setsid nohup "$(command -v python3)" -u -m studio serve --host 0.0.0.0 --port "$PORT" --no-browser >"$LG" 2>&1 </dev/null &
echo $! >"$PF"
for _ in $(seq 60); do sleep .5; curl -s -o /dev/null "http://127.0.0.1:$PORT/login" && alive && break; alive || { echo "لم يعمل الخادم:"; tail -n 20 "$LG"; exit 1; }; done
A="$HOME/.lightning_studio/on_start.sh"  # يشتغل وحده بعد كل إعادة تشغيل
if [ -d "$HOME/.lightning_studio" ] && ! grep -q "cloud.sh" "$A" 2>/dev/null; then printf '\nbash "%s/cloud.sh" > "%s/data/start.log" 2>&1 &\n' "$PWD" "$PWD" >> "$A"; fi
link; show
exit; }

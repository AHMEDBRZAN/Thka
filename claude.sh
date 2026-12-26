#!/usr/bin/env bash
# يشغّل Claude على هذا الجهاز لتتحكم به من تطبيق Claude: تبويب Code. أمر واحد: bash claude.sh
{ set -e
cd "$(dirname "$0")"; D="$PWD/data"; B="$D/tools/claude/node_modules/.bin/claude"
unset ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN CLAUDE_CODE_OAUTH_TOKEN CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC CLAUDE_CODE_DISABLE_FEATURE_FLAGS
if [ ! -x "$B" ]; then echo "أثبّت Claude Code، دقيقة تقريباً…"; mkdir -p "$D/tools/claude"; npm install --silent --no-fund --no-audit --prefix "$D/tools/claude" @anthropic-ai/claude-code; fi
mkdir -p "$D/claude_home"; chmod 700 "$D/claude_home"; export CLAUDE_CONFIG_DIR="$D/claude_home" BROWSER=true
if ! "$B" auth status >/dev/null 2>&1; then
  echo; echo "تسجيل الدخول: افتح الرابط الذي يظهر، ووافق، ثم الصق الرمز كاملاً هنا واضغط Enter."; echo "لفتح الرابط من الهاتف: اكتب في المربع العلوي  >Terminal: Open Detected Link"; echo
  "$B" auth login --claudeai
  "$B" auth status >/dev/null 2>&1 || { echo "لم يكتمل الدخول. أعد الأمر: bash claude.sh"; exit 1; }
fi
echo; echo "مربوط. إن سألك Trust فاكتب y ثم Enter."; echo "بعدها: تطبيق Claude ← Code ← «استوديو ألف». لا تغلق هذه الطرفية."; echo
RC=("$B" remote-control --name "استوديو ألف" --spawn same-dir --permission-mode default)
if command -v tmux >/dev/null && [ -z "$TMUX" ]; then exec tmux new-session -A -s claude -e CLAUDE_CONFIG_DIR="$CLAUDE_CONFIG_DIR" "${RC[@]}"; fi
exec "${RC[@]}"
}

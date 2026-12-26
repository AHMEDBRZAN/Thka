#!/usr/bin/env bash
# يثبّت Claude Code الرسمي داخل data، ثم يفتح دخول Anthropic نفسه. لا يمر شيء من الدخول عبر الاستوديو.
set -e
cd "$(dirname "$0")/.."
D="${ALF_DATA:-$PWD/data}"; B="$D/tools/claude/node_modules/.bin/claude"
if [ ! -x "$B" ]; then
  echo "Installing Claude Code (about a minute)..."
  mkdir -p "$D/tools/claude"; npm install --silent --no-fund --no-audit --prefix "$D/tools/claude" @anthropic-ai/claude-code
fi
mkdir -p "$D/claude_home"; chmod 700 "$D/claude_home"
unset ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN CLAUDE_CODE_OAUTH_TOKEN
export CLAUDE_CONFIG_DIR="$D/claude_home"
[ "$1" = "--check" ] && { "$B" auth status; exit; }
"$B" auth login --claudeai
"$B" auth status --text && echo "OK - go back to the studio settings"

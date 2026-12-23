#!/usr/bin/env bash
# ينزّل أدوات العالم المجسّم الخمس خارج المستودع: /workspaces/tools3d
set -u; T="${TOOLS3D:-/workspaces/tools3d}"; HERE="$(cd "$(dirname "$0")" && pwd)"; mkdir -p "$T"; cd "$T"; R="$T/report.txt"; : > "$R"
say(){ echo "$1" | tee -a "$R"; }
for r in facebookresearch/map-anything ahujasid/mcp-for-blender Tencent-Hunyuan/Hunyuan3D-2 VAST-AI-Research/UniRig; do n=${r#*/}; [ -d "$n/.git" ] || git clone -q --depth 1 "https://github.com/$r"; [ -d "$n/.git" ] && say "OK code $n" || say "FAIL code $n"; done
export PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1 TMPDIR=/tmp
# 2) Blender MCP في بيئة مستقلة
[ -x venv-mcp/bin/python ] || python3 -m venv venv-mcp
venv-mcp/bin/pip install -q ./mcp-for-blender && say "OK install blender-mcp" || say "FAIL install blender-mcp"
{ ldconfig -p | grep -q libOpenGL.so.0 && command -v xauth && /usr/bin/python3 -c "import requests, numpy"; } >/dev/null || (sudo -n apt-get update -qq && sudo -n apt-get install -y -qq libopengl0 xauth xvfb blender python3-requests python3-numpy) >/dev/null 2>&1
# 1 و3) بيئة واحدة، PyTorch للمعالج
[ -x venv/bin/python ] || python3 -m venv venv
venv/bin/pip install -q torch torchvision --index-url https://download.pytorch.org/whl/cpu && say "OK torch cpu" || say "FAIL torch"
venv/bin/pip install -q "transformers<5" diffusers accelerate einops omegaconf opencv-python-headless pyyaml trimesh pymeshlab scikit-image safetensors huggingface_hub pillow scipy tqdm && say "OK deps hunyuan" || say "FAIL deps hunyuan"
venv/bin/pip install -q --no-deps -e ./Hunyuan3D-2 && say "OK install hunyuan3d" || say "FAIL install hunyuan3d"
venv/bin/pip install -q -e ./map-anything --extra-index-url https://download.pytorch.org/whl/cpu && say "OK install map-anything" || say "FAIL install map-anything"
# 5) Poly Haven
python3 "$HERE/haven.py" "$T/polyhaven" && say "OK polyhaven" || say "FAIL polyhaven"
# 4) UniRig لا يعمل بلا CUDA
command -v nvidia-smi >/dev/null && say "GPU found: UniRig can be installed by its README" || say "SKIP install UniRig: needs CUDA GPU 8GB"
df -h "$T" | tail -1 | tee -a "$R"; echo INSTALL-DONE

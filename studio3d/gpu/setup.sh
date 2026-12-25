#!/usr/bin/env bash
# أدوات الذكاء ثلاثية الأبعاد على جهاز فيه كرت NVIDIA (16GB أو أكثر، مثل RTX 4090 على RunPod). لا تعمل على GitHub.
# bash setup.sh character = صورة إلى شخصية بهيكل | place = صور مكان إلى مجسّم | all
set -euo pipefail; cd "$(dirname "$0")"; W=${1:-all}; mkdir -p tools
[[ "$W" =~ ^(character|place|all)$ ]] || { echo "اختر: character أو place أو all"; exit 2; }
command -v nvidia-smi >/dev/null || { echo "لا يوجد كرت NVIDIA على هذا الجهاز. شغّل هذا على RunPod."; exit 1; }
M=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -1); [ "$M" -ge 15000 ] || { echo "ذاكرة الكرت ${M}MB، والمطلوب 16GB"; exit 1; }
command -v uv >/dev/null || python3 -m pip install -q uv
get() { [ -d "tools/$1" ] || { git init -q "tools/$1"; git -C "tools/$1" remote add origin "https://github.com/$2"; git -C "tools/$1" fetch -q --depth 1 origin "$3"; git -C "tools/$1" checkout -q FETCH_HEAD; }; }  # نسخة ثابتة راجعنا رخصتها
if [ "$W" != place ]; then
  # TRELLIS (MIT): نحذف منه كل ما رخصته غير تجارية (مصيّرات nvdiffrast و Gaussian من Inria) ونأخذ الشكل الملوّن مباشرة
  get TRELLIS microsoft/TRELLIS 193e0502b5cb3eb5997ec457d5340e95d09b158e; git -C tools/TRELLIS submodule update -q --init --depth 1 trellis/representations/mesh/flexicubes
  T=tools/TRELLIS/trellis; rm -rf $T/renderers $T/representations/gaussian; mkdir -p $T/renderers $T/representations/gaussian; : > $T/renderers/__init__.py
  printf 'class Gaussian:\n    """محذوف عمداً: رخصته غير تجارية، ولا نحتاجه."""\n' > $T/representations/gaussian/__init__.py
  [ -x tools/TRELLIS/.venv/bin/python ] || uv venv -q --python 3.10 tools/TRELLIS/.venv; P=tools/TRELLIS/.venv/bin/python
  uv pip install -q -p $P torch==2.4.0 torchvision==0.19.0 --index-url https://download.pytorch.org/whl/cu121
  uv pip install -q -p $P xformers==0.0.27.post2 --index-url https://download.pytorch.org/whl/cu121 --no-deps
  uv pip install -q -p $P 'numpy<2' pillow tqdm easydict opencv-python-headless scipy rembg onnxruntime trimesh plyfile open3d igraph 'transformers<4.50' huggingface_hub spconv-cu121 'git+https://github.com/EasternJournalist/utils3d.git@9a4eb15e4021b67b12c460c7057d642626897ec8'
  # SkinTokens (MIT): الهيكل العظمي
  get SkinTokens VAST-AI-Research/SkinTokens 273b691d35989d71cd17ff2895fdc735097b92d1
  [ -x tools/SkinTokens/.venv/bin/python ] || uv venv -q --python 3.11 tools/SkinTokens/.venv; P=$PWD/tools/SkinTokens/.venv/bin/python
  uv pip install -q -p $P torch==2.7.0 torchvision==0.22.0 torchaudio==2.7.0 --index-url https://download.pytorch.org/whl/cu128
  uv pip install -q -p $P -r tools/SkinTokens/requirements.txt; uv pip install -q -p $P setuptools psutil ninja packaging wheel; uv pip install -q -p $P flash-attn --no-build-isolation
  (cd tools/SkinTokens && $P download.py --model)
fi
if [ "$W" != character ]; then
  # MapAnything (الكود Apache 2.0): نستعمل نموذج apache فقط، لأن الأساسي CC-BY-NC
  get map-anything facebookresearch/map-anything b9e220cd778b8559e8a868a553bc6890e684ae94
  [ -x tools/map-anything/.venv/bin/python ] || uv venv -q --python 3.12 tools/map-anything/.venv; P=tools/map-anything/.venv/bin/python; uv pip install -q -p $P -e tools/map-anything
fi
echo "جاهز: $W"

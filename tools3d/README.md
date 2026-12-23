# أدوات العالم المجسّم

| الأداة | الحالة على Codespace (8GB، بلا بطاقة رسوم) | التشغيل |
|---|---|---|
| MapAnything | تعمل، نحو دقيقتين للصورة | `world.py خرج.ply صورة.png` |
| Blender MCP | تعمل عبر xvfb | `mcp_check.py` يتأكد منها |
| Hunyuan3D-2mini Turbo | تعمل ببطء، نحو 35 دقيقة للشخصية، شكل بلا خامات | `mesh.py صورة.png خرج.glb` |
| UniRig | الكود فقط: يلزمها CUDA بذاكرة 8GB | — |
| Poly Haven | 8 خامات و4 إضاءات CC0 | `haven.py مجلد` |

التثبيت: `bash tools3d/install.sh`. التشغيل بـ `/workspaces/tools3d/venv/bin/python`. النماذج تُحفظ حيث يشير `HF_HOME`.

الرخص: MapAnything Apache-2.0 (نموذج map-anything-apache)، Blender MCP GPL-3.0، UniRig MIT، Poly Haven CC0. Hunyuan3D برخصة Tencent ولا تسري في الاتحاد الأوروبي وبريطانيا وكوريا الجنوبية.

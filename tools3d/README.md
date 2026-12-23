# أدوات العالم المجسّم

| الأداة | الحالة على Codespace (8GB، بلا بطاقة رسوم) | التشغيل |
|---|---|---|
| MapAnything | تعمل، نحو دقيقتين للصورة | `world.py خرج.ply صورة.png` |
| Blender MCP | تعمل عبر xvfb | `mcp_check.py` يتأكد منها |
| Hunyuan3D-2mini Turbo | تعمل، نحو 9 دقائق للشخصية | `bash cast.sh` لكل الممثلين، ثم `paint.py مجلد` |
| UniRig | الكود فقط: يلزمها CUDA بذاكرة 8GB | — |
| Poly Haven | 8 خامات و4 إضاءات CC0 | `haven.py مجلد` |

المسار: `mesh.py` ينحت الشكل، و`paint.py` يلبسه رسومه الأصلية ويصوّر 24 زاوية في `cast/<id>/spin.webp`، والمحرك (`engine/puppet.js`) يمر بها عند الالتفات. النحت يتوقف وحده ما دام الاستوديو يصنع فيديو. المجسّمات نفسها في الفرع `models3d`.

التثبيت: `bash tools3d/install.sh`. التشغيل بـ `/workspaces/tools3d/venv/bin/python`. النماذج تُحفظ حيث يشير `HF_HOME`.

الرخص: MapAnything Apache-2.0 (نموذج map-anything-apache)، Blender MCP GPL-3.0، UniRig MIT، Poly Haven CC0. Hunyuan3D برخصة Tencent ولا تسري في الاتحاد الأوروبي وبريطانيا وكوريا الجنوبية.

## المفاصل (rig.py)
`python tools3d/rig.py ahmed` يقص الذراع والساق من رسوم الشخصية ويكتب مواضع الكتف والكوع والورك والركبة في `meta.json`. الشخصية التي لها `rig` تمشي بركبة وكوع، وتشير بيدها مع الكلمات، وتلتفت برسومها الأصلية. الشخصيات الـ19 كلها لها مفاصل، وحدود أطرافها في `RIGS`. الثوب والفستان والبنطال القصير تتسع مع الخطوة (`skirt`).

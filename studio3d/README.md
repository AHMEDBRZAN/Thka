# النظام ثلاثي الأبعاد

مشاهد Blender التي يستعملها خيار «ثلاثي الأبعاد 3D» في صفحة الصنع. كان في مستودع AI---1 ثم دُمج هنا مع تاريخه.

- `show/film1.mp4`: اللقطات الجاهزة. منها يأخذ `studio/film3d.py` لقطات كل فيديو، فلا يحتاج الاستوديو إلى Blender عند الصنع.
- `show/talk/`: الولد المتكلم: 40 إطاراً لجسمه ويديه (`b_`)، ومربع فمه بأربعة أشكال لكل إطار (`m_`)، ومكانه (`box.json`). يركّبها `studio/film3d.py` على صوت كل مشهد. تُرسم بـ `blender -b -P scenes/talk.py -- still 1,2,…,40 out/talk 46 12`.
- `scenes/`: كود المشاهد (`watch.py` الساعة، `boy.py` الولد، `kit.py` الأدوات المشتركة).
- `bash setup.sh`: ينزّل Blender والمجسمات الحرة (Poly Haven، CC0) مرة واحدة. لا تُرفع إلى المستودع.
- `bash tools/preview.sh boy 120 40 16` ثم `bash tools/join.sh film1 watch boy`: يعيد رسم اللقطات.
- `.claude/skills/`: مهارات Blender Skills (رخصة MIT، من arjun988/blender-skills).
- `gpu/`: صورة ← شخصية بهيكل عظمي، وصور مكان ← مجسّم. تحتاج كرت شاشة. اقرأ `gpu/README.md`.

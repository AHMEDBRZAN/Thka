# مصادر الطرف الثالث
## كود مدمج من غيرنا
أسلوب «كرتون التاريخ» مبني على محرّك الشخصيات والأماكن في مهارة sawweeha-cartoon (سوّيها) برخصة MIT، ونص الرخصة وصاحبها في `engine/history/LICENSE`. أضفنا إليه: الليل وأوقات اليوم، سوق بغداد، المجلس، الأدوات باليد، الجلوس والقراءة، والربط بالاستوديو. الملف المبني `engine/history.js` يضم React وReact DOM (رخصة MIT، ‏Meta). لا يُستعمل فيه Remotion. خط Lalezar برخصة SIL OFL، ونصها في `engine/history/OFL.txt`.

لوحة الأدلة وبطاقة الفكرة وأدلة المخرج الجديدة رسمناها وكتبناها بأنفسنا بعد الاطلاع على مهارات أخرى، بلا نسخ من كودها أو نصوصها.

حدود الخريطة وأسماء المدن في `engine/world.json` من Natural Earth، وهي ملك عام. فكرة «علّم الاستوديو من فيديو» من مهارة watch في bradautomates/claude-video (رخصة MIT)، وكودها هنا مكتوب من جديد.

`studio3d/.claude/skills` هي Blender Skills لصاحبها arjun988 برخصة MIT، ونصها في `LICENSE-blender-skills`. مجسمات الساعة والفانوس والكتب والخشب في لقطات 3D من Poly Haven برخصة CC0. شخصية الولد من تصميمنا.

أدوات `studio3d/gpu` لا يُنسخ كودها هنا، بل تُنزَّل عند التثبيت: TRELLIS و SkinTokens برخصة MIT، و MapAnything برخصة Apache 2.0 مع نموذجه المسموح تجارياً. حُذفت من TRELLIS أجزاؤه غير التجارية.

مهارات «خام» مجانية للاستعمال ولا يُسمح بإعادة نشرها، فلا توجد ملفاتها في هذا المستودع. ارفعها من صفحة «المهارات» فتبقى على جهازك وحدك.

## المهارات
عدا ما سبق، لا يحتوي هذا المستودع على كود أو نصوص من المهارات الخارجية. تُنزَّل من مصادرها عند التثبيت إلى مجلد `data/` الذي لا يُرفع إلى GitHub، وتبقى كل واحدة برخصتها:

| المهارة | الرخصة | ملاحظة |
|---|---|---|
| lemo-opuscar | نصوص CC BY-NC 4.0 مع إذن إضافي لصنع أفلامك، حتى التجارية | لا تنشر نصوصه ولا تضعها داخل خدمة تجارية |
| manim، pixelfx، react-three-rapier | MIT | خط Patch Pixel في pixelfx مستثنى، ولا يُستعمل هنا |
| librosa | ISC | |
| video-shotcraft | Apache-2.0 | أصوات المستودع برخص منفصلة، ولا تُستعمل هنا |
| motion-skills، gsap-skills، claude-video-vision، trader-skill | MIT | تُقرأ كمرجع |
| impeccable | Apache-2.0 | تُقرأ كمرجع |
| reel-studio | كما في ملف LICENSE داخل مستودعه | يُقرأ دليله فقط، ولا يُستعمل كوده أو أصواته |
| mcp-for-blender | GPL-3.0 | نصه مرجع فقط؛ لا يُدمج كوده |

الخطان Cairo وTajawal برخصة SIL OFL، ويُنزَّلان عند الإعداد. مكتبة edge-tts تتصل بخدمة صوت من Microsoft بطريقة غير رسمية؛ راجع الشروط قبل الاستخدام التجاري.

أفكار أدلة «الوجه الآخر» و«خرافة أم حقيقة» و«تاريخ طريف» وتقصير وقفات التسجيل مستوحاة من مهارات GrowEdge المجانية، والبحث عن المهارات من فكرة find-skills (vercel-labs/skills، رخصة MIT). كلها مكتوبة هنا من جديد، ولا يوجد منها ملف في المستودع.

`studio/softkit.py` من [Resolui motion-sound](https://github.com/Aymendjmax/Resol-ui-motion-sound-skill) (رخصة MIT، ونصها في آخر الملف). منه أصوات الظهور والنقر والجرس والنجاح والانتقال.

## الكتب
`studio/library.json` فهرس بعناوين كتب ملك عام مع روابطها ووصف بكلماتنا. لا نصوص كتب في هذا المستودع. المصدر: Project Gutenberg (gutenberg.org) وويكي مصدر العربية (نصوصها المضافة CC BY-SA).

## Three.js
`engine/three/three.module.js` و`three.core.js` من [Three.js](https://github.com/mrdoob/three.js) الإصدار r188 برخصة MIT، ونص الرخصة في `engine/three/LICENSE`. الملف `model.html` من كتابتنا.

## Libtashkeel
`studio/tashkeel_model/model.onnx` وخرائط حروفه من [Libtashkeel](https://github.com/mush42/libtashkeel) برخصة MIT، ونص الرخصة بجانبه. يشكّل الكلمة التي أخطأ الصوت الآلي في نطقها. الملف `studio/tashkeel.py` من كتابتنا.

## الحيوانات
`engine/beasts/*.webp` صور رسمناها من مجسمات متحركة في مكتبة [html-anime لصاحبها nrknithin](https://github.com/nrknithin/html-anime) (الكود برخصة MIT، وحقوقه لـ blixvip) بألوان معدّلة:
- **CC0:** الحصان والحمار الوحشي والبقرة والخروف والخنزير والسمكة والحوت والقرش والدلفين والضفدع والأفعى والعنكبوت والخفاش والديناصورات من Quaternius، والغزال والدجاجة والأرنب من CDmir، والسلحفاة من Heathal، والتمساح من br-n518، والغراب من Teh_Bucket.
- **MIT:** الحمار من المكتبة نفسها.
- **CC BY 4.0:** الثعلب من PixelMannen (المجسم) وtomkranis (الحركة) و@AsoboStudio و@scurest (التحويل). يُضاف ذكرهم تلقائياً إلى وصف الفيديو.
`engine/beasts.js` و`tools/beasts` من كتابتنا.

## skill-scout
`.claude/skills/skill-scout` من alihadidai365-ops/skill-scout، رخصة MIT، حقوق علي حديد 2026. نُسخ كما هو.

## Animated Drawings
`studio/motions.json` زوايا حركة مستخرجة من ملفات BVH في [Animated Drawings](https://github.com/facebookresearch/AnimatedDrawings) لشركة Meta، رخصة MIT، ونص الرخصة في `studio/motions.LICENSE`. حركة القفز بالذراعين من مجموعة CMU وحركة الرقص من Rokoko كما وردتا في المستودع نفسه. الملف `studio/moving.py` من كتابتنا، ويتبع الفكرة نفسها بلا نماذجهم.

## Codex
`studio/codex.py` من كتابتنا، ويشغّل أداة Codex الرسمية من OpenAI. الأداة لا تأتي مع المستودع، وتُثبَّت عند الربط من npm.

## Claude Code
`studio/claudecode.py` من كتابتنا، ويشغّل Claude Code الرسمي من Anthropic كما هو باشتراك صاحب الجهاز نفسه. الأداة لا تأتي مع المستودع، وتُثبَّت من npm عند تشغيل `tools/claude-login.sh`.

## الراوي وفن الحكي والصور الحيّة
- شخصية «الراوي» وغرفته ورسّامها (`studio3d/narrator`) من صنع هذا المشروع: كود أصلي بلا مجسمات أو صور خارجية.
- فكرة خطوط الشعر المرشدة ولمعته مأخوذة كمبدأ عام من أبحاث منشورة (Kajiya & Kay 1989، ومذكرات Pixar التقنية عن الشعر). لا كود منقول.
- أدلة الحكي والنهايات مكتوبة بكلامنا بعد قراءة: Marie L. Shedlock, *The Art of the Story-Teller* (1915، ملك عام، Project Gutenberg 5957)، وتقاليد الحكواتي (Middle East Eye)، ودراسة جامعة بافالو عن النهايات المعلّقة (2023)، ومقال revise.net عن أنواع النهايات.
- «الصور الحيّة» (`studio/alive.py`) كود أصلي. لم نستعمل LivePortrait ولا Wav2Lip، لأن نماذج فيهما تمنع الاستعمال التجاري.
- صور ChatGPT يولّدها حساب صاحب القناة، وتخضع لشروط OpenAI.

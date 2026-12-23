"""قصة تجريبية لأسلوب «كرتون التاريخ». الحقائق من ترجمة الجاحظ لخليل مردم بك، والجزيرة، وويكيبيديا. الحوار تمثيلي."""
CH = [{"id": "j", "name": "الجاحظ", "voice": "m", "look": {"hat": "turban", "beard": "short", "top": "#3f6f6a", "skin": "dark"}},
      {"id": "w", "name": "الورّاق", "voice": "m", "look": {"hat": "ghutra", "beard": "long", "hair": "#eeeeee", "top": "#8a5a3c", "skin": "medium"}},
      {"id": "k", "name": "الفتى", "voice": "m", "look": {"scale": .8, "top": "#c98a2c", "skin": "dark", "hat": "cap", "hatColor": "#7a2f2f"}},
      {"id": "f", "name": "الزبونة", "voice": "f", "look": {"top": "#7a2f2f", "hatColor": "#3f6150", "skin": "light"}}]
def S(n, sp, place, tm, actors, **k): return {"type": "story", "narration": n, "speaker": sp, "set": {"name": place, "time": tm}, "actors": actors, **k}
A = lambda i, x, *acts, **k: {"id": i, "x": x, "actions": list(acts), **k}
BOARD = {"title": "الرجل الذي استأجر دكان الكتب لينام فيه", "style": "history", "music": "oriental", "exact": True, "characters": CH, "scenes": [
    S("رجل يدفع أجرة دكان كامل، لا ليبيع، بل ليُحبس فيه ليلاً!", "narrator", "library", "night", [A("j", 38, {"do": "enter", "from": "left"}, carry="lantern"), A("w", 70, {"do": "shrug", "on": "ليُحبس"}, emotion="surprised")], key=["ليُحبس"], camera=[{"shot": "wide"}, {"shot": "close", "target": "w", "on": "ليُحبس", "cut": True}]),
    S("أقفل الباب عليّ، وارجع مع الفجر.", "j", "library", "night", [A("j", 38, emotion="determined", carry="lantern"), A("w", 70, emotion="surprised")]),
    S("في البصرة، قبل ذلك بسنين، كان فتى فقير يبيع الخبز والسمك قرب نهر سيحان.", "narrator", "village", "day", [A("k", 22, {"do": "walk", "to": 48}, carry="bread"), A("f", 80, {"do": "look"})], text="البصرة · القرن الثاني الهجري", key=["فقير"]),
    S("بكم الرغيف يا ولد؟", "f", "village", "day", [A("k", 32, {"do": "read", "prop": "openbook"}), A("f", 66)]),
    S("لحظة! بقيت صفحة واحدة.", "k", "village", "day", [A("k", 32, {"do": "read", "prop": "openbook"}, emotion="happy"), A("f", 66, emotion="angry")]),
    S("ما وقع في يده كتاب إلا قرأه إلى آخره. لكن الكتب كانت غالية، وجيبه فارغ.", "narrator", "room", "dusk", [A("k", 48, {"do": "sit"}, {"do": "shrug", "on": "وجيبه"}, emotion="sad")], props=[{"name": "book", "x": 74}, {"name": "candle", "x": 24}], key=["غالية"]),
    S("فخطرت له حيلة: استأجر دكاكين بائعي الكتب، وبات فيها يقرأ حتى الصباح.", "narrator", "library", "night", [A("j", 50, {"do": "think"}, {"do": "read", "prop": "openbook", "on": "يقرأ"})], props=[{"name": "candle", "x": 76}, {"name": "book", "x": 24}], key=["حيلة"]),
    S("ألم تنم؟ قرأت الدكان كله؟!", "w", "library", "dawn", [A("j", 34, {"do": "read", "prop": "openbook"}, emotion="tired"), A("w", 68, emotion="surprised")]),
    S("بقي الرف الأعلى. أراك الليلة!", "j", "library", "dawn", [A("j", 34, {"do": "wave", "on": "أراك"}, emotion="happy", carry="scroll"), A("w", 68, emotion="tired")]),
    S("كبر بائع السمك، ورحل إلى بغداد، وصار اسمه على كل لسان: الجاحظ.", "narrator", "city", "day", [A("j", 20, {"do": "walk", "to": 50}, carry="book"), A("w", 82, {"do": "wave"}), A("f", 96, {"do": "cheer"})], text="بغداد · العصر العباسي", key=["الجاحظ"]),
    S("وكتب نحو مئتي كتاب، أشهرها كتاب الحيوان، والبخلاء.", "narrator", "palace", "day", [A("j", 50, {"do": "write", "prop": "scroll"}, emotion="proud")], props=[{"name": "book", "x": 22}, {"name": "chest", "x": 80}], key=["مئتي"]),
    S("ويُروى أنه مات شيخاً تجاوز التسعين، حين سقطت عليه رفوف كتبه.", "narrator", "library", "night", [A("w", 50, {"do": "cry"}, carry="candle")], props=[{"name": "book", "x": 74}, {"name": "openbook", "x": 26}], key=["يُروى"]),
    S("مات بين ما أحب. وما زلنا نقرؤه بعد ألف ومئة سنة. فأي كتاب تتمنى أن تُحبس معه ليلة؟", "narrator", "shore", "dawn", [A("k", 46, {"do": "read", "prop": "openbook"}, {"do": "look", "dir": "camera", "on": "فأي"}, emotion="happy")], key=["ألف"])]}

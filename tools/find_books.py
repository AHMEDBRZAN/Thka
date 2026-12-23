"""أداة المطوّر: تفحص كتب المصادر وتكتب ما وُجد في tools/found.json. لا تستعمل مفاتيح."""
import json, pathlib, re, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from studio import books, net
IDS = "34956 4018 1210 29939 43629 7128 6145 22373 12851 29672 8933 30973 128 7885 7439 7488 14241 23634 2198 49947 31481 38339 34655 37472 7386 12814 3833 22072 28932 21066 20552 42981 32217 34902 18442 6489 24518 17034 19090 19207 67098 2591 27200 21 11339 18450 25855 503 641 640 3454 30580 5160 14421 14916 22248 22381 24737 25502 22175 35853 24811 20748 12545 4357 26073 5615 22396 7871 20096 24569 9368 29287 13015 39592 33571 22885 22693 677 7277 8653 36668 40686 43372 18674 8130 16464 9313 8394 5910 4928 3697 16537 24614 16976 14526 16693 23462 1974 7841 22656 31431 37708 38488 37381 35862 35377 52719 51002 41006 14875 8599 26710 19993 22420 13623 15164 25545 6622 11938 2435 6746 23184 3282 10056 18155 4099 33887".split()
AR = ["البخلاء", "أخبار الحمقى والمغفلين", "كتاب الأذكياء", "الأذكياء لابن الجوزي", "الفرج بعد الشدة (التنوخي)", "المستطرف", "حي بن يقظان", "المحاسن والمساوئ", "المحاسن والأضداد", "المكافأة وحسن العقبى", "الاعتبار", "مصارع العشاق", "ثمرات الأوراق", "أخبار الظراف والمتماجنين", "رحلة ابن جبير", "رحلة ابن فضلان", "عجائب الهند", "سلسلة التواريخ", "ألف ليلة وليلة/الجزء الأول", "مقامات بديع الزمان الهمذاني", "قصص الأطفال", "كامل كيلاني", "حكايات أندرسن", "جحا", "عقلاء المجانين", "المستجاد من فعلات الأجواد", "نهاية الأرب", "رسالة الغفران", "طوق الحمامة"]
if __name__ == "__main__":
    out = {"gut": [], "ar": {}}
    for i in sys.argv[1:] or IDS:
        r = {"id": i}
        try:
            t = books.gutenberg(i); r["title"] = re.sub(r"\s+", " ", (re.search(r"(?is)<title[^>]*>(.*?)</title>", t) or ["", ""])[1])[:140]; S = books.split(t); r["n"] = len(S); r["s"] = [[h, len(x)] for h, x in S][:60]; r["x"] = S[1][1][:160] if len(S) > 1 else ""
        except Exception as e: r["err"] = str(e)[:120]
        out["gut"].append(r); print(i, r.get("title", "")[:60], r.get("n"), r.get("err", ""), flush=True); time.sleep(.8)
    for t in AR:
        time.sleep(4)
        try:
            m = books.wiki("ar", action="query", titles=t, prop="info", redirects=1)["query"]["pages"][0]; time.sleep(3); P = books.subpages("ar", m["title"]); r = {"title": m["title"], "n": len(P), "len": m.get("length"), "s": P[:40]}
            if (m.get("length") or 0) > 20000: time.sleep(3); S = books.split(books.wiki("ar", action="parse", page=m["title"], prop="text", redirects=1)["parse"]["text"], lo=500); r["w"] = [[h, len(x)] for h, x in S][:60]; r["wn"] = len(S)
            if m.get("missing"): time.sleep(3); r["find"] = [x["title"] for x in books.wiki("ar", action="query", list="search", srsearch=t, srlimit=5)["query"]["search"]]
            out["ar"][t] = r; print(t, len(P), m.get("length"), r.get("wn"), flush=True)
        except Exception as e: print("!", t, str(e)[:90])
    pathlib.Path(__file__).with_name("found.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), "utf8"); print("DONE")

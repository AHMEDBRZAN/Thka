"""«من الكتب»: يستورد حكاية حقيقية من كتاب مفتوح، ويلخص أحداثها بالعربية، ويعطيها للمخرج مع مصدرها."""
from __future__ import annotations
import html, re, statistics, urllib.parse
from html.parser import HTMLParser
from . import config, net
from .net import ApiError

SKIP = re.compile(r"(?i)^(the )?(preface|foreword|contents|table of contents|introduct|prefatory|notes?\b|index|list of|illustrations|glossary|footnotes?|appendix|transcriber|bibliograph|dedication|advertis|acknowledg|errata|by the same|publisher|copyright|vocabulary|pronunci|references|about the|title page|books? by|editor|translator|author'?s|to the reader|to my|credits|colophon|map\b|the end|full project|new books|the full project)|project gutenberg|المقدمة|الفهرس|مقدمة")
BLOCK = {"p", "div", "br", "li", "tr", "blockquote", "h1", "h2", "h3", "h4", "h5", "h6", "pre", "section", "dd", "dt"}
VOID = {"br", "img", "hr", "meta", "link", "input", "area", "base", "col", "source", "wbr", "embed", "param", "track"}
DROP = re.compile(r"(?i)\b(pagenum|page-?num|pageno|footnote|fnanchor|footnotes|toc\b|noprint|navigation|navbox|mw-editsection|reference|ws-noexport|header_?template|licenseContainer|mw-cite|catlinks|sidenote|caption|figcenter|figright|figleft|illus|transnote|tnote)\b")


class Page(HTMLParser):
    """صفحة ← قائمة (مستوى العنوان، العنوان، النص)."""
    def __init__(self):
        super().__init__(convert_charrefs=True); self.S = [[0, "", []]]; self.stack = []; self.off = 0; self.head = None
    def handle_starttag(self, t, a):
        d = dict(a); bad = t in ("script", "style", "head", "nav", "footer", "table") or (d.get("id") or "") in ("pg-header", "pg-footer", "pg-machine-header") or bool(DROP.search((d.get("class") or "") + " " + (d.get("role") or "")))
        if t not in VOID:
            self.stack.append((t, bad)); self.off += bad
        if self.off: return
        if re.fullmatch(r"h[1-5]", t): self.head = [int(t[1]), []]
        elif t in BLOCK: (self.head[1] if self.head else self.S[-1][2]).append(" " if self.head else "\n")
    def handle_endtag(self, t):
        if not any(x == t for x, _ in self.stack): return
        while self.stack:
            x, bad = self.stack.pop(); self.off -= bad
            if x == t: break
        if self.head and t == f"h{self.head[0]}":
            h = re.sub(r"\s+", " ", "".join(self.head[1])).strip(" .:*"); L = self.head[0]; self.head = None
            if h: self.S.append([L, h[:140], []])
        elif t in BLOCK and not self.off and not self.head: self.S[-1][2].append("\n")
    def handle_data(self, d):
        if self.off: return
        (self.head[1] if self.head else self.S[-1][2]).append(d)
    @classmethod
    def read(cls, t):
        p = cls(); p.feed(t); p.close(); return [(l, h, re.sub(r"\n\s*\n+", "\n\n", re.sub(r"[ \t\xa0]+", " ", "".join(x))).strip()) for l, h, x in p.S]


def split(t, lo=900, hi=60000):
    """الكتاب ← حكاياته: نختار مستوى العناوين الذي يعطي أكبر عدد من القصص المعقولة الطول."""
    S = Page.read(t); best = []
    for L in (1, 2, 3, 4, 5):
        G = []
        for l, h, x in S:
            if l and l <= L:
                if G and not G[-1][1].strip() and len(G[-1][0]) < 40 and re.fullmatch(r"(?i)(chapter|story|tale|no\.?|book|part)?\s*[ivxlcd\d]+\.?", G[-1][0]): G[-1][0] = h  # رقم فوق العنوان
                else: G.append([h, ""])
            elif l and G: G[-1][1] += f"\n\n{h}\n\n"
            if G: G[-1][1] += x
        N = [(name(h), x.strip()) for h, x in G if lo <= len(x.strip()) <= hi and not SKIP.search(h)]
        if len(N) >= 4 and len(N) > len(best) * 1.3: best = N
    return best


def name(h):
    h = re.sub(r"^(?:(?:chapter|story|tale|no\.?)\s*)?(?:[IVXLCD]+|\d+)\s*[.:)\-–—]+\s*", "", h, flags=re.I).strip() or h; h = re.sub(r"\[\w{1,4}\]", "", h).strip(" .")
    return h.title().replace("'S", "'s").replace("’S", "’s") if h.isupper() else h


def gutenberg(i): return net.call("GET", f"https://www.gutenberg.org/cache/epub/{int(i)}/pg{int(i)}-images.html", "Gutenberg", timeout=90).content.decode("utf8", "ignore")


def wiki(lang, **k): return net.call("GET", f"https://{lang}.wikisource.org/w/api.php", "ويكي مصدر", timeout=40, params={"format": "json", "formatversion": 2, "maxlag": 5, **k}).json()
def subpages(lang, title):
    out, go = [], {}
    while len(out) < 1500:
        r = wiki(lang, action="query", list="allpages", apprefix=title + "/", apfilterredir="nonredirects", aplimit=500, **go); out += [p["title"] for p in r.get("query", {}).get("allpages", [])]; go = r.get("continue") or {}
        if not go: break
    return out

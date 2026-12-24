"""الشبكة: إعادة المحاولة، احترام مهلة الخادم، ومنع الاتصال بعناوين الشبكة الداخلية."""
from __future__ import annotations
import ipaddress, re, socket, threading, time, urllib.parse
import requests
from . import config

UA = "AlfStudio/1.0 (personal video studio)"


class ApiError(RuntimeError):
    def __init__(self, msg, status=0, retry_after=0, fatal=False):
        super().__init__(config.redact(msg)); self.status, self.retry_after, self.fatal = status, retry_after, fatal


LOCAL = threading.local()  # دالة الإيقاف الخاصة بالعمل الجاري


def cancelled():
    f = getattr(LOCAL, "cancel", None)
    if f: f()


def nap(sec):
    """انتظار يقطعه زر الإيقاف."""
    end = time.monotonic() + sec
    while (left := end - time.monotonic()) > 0: cancelled(); time.sleep(min(.5, left)) if left > 0 else None
    cancelled()


def _send(method, url, kw, timeout):
    """يرسل الطلب في خيط جانبي، فيعمل زر الإيقاف فوراً، وللطلب كله مهلة قصوى حقيقية."""
    if not getattr(LOCAL, "cancel", None): return requests.request(method, url, timeout=(15, timeout), **kw)
    box = {}
    def go():
        try: box["r"] = requests.request(method, url, timeout=(15, timeout), **kw)
        except BaseException as e: box["e"] = e
    t = threading.Thread(target=go, daemon=True); t.start(); end = time.monotonic() + timeout + 5
    while t.is_alive():
        t.join(.4); cancelled()
        if time.monotonic() > end: raise requests.Timeout()
    if "e" in box: raise box["e"]
    return box["r"]


def explain(status, who, body=""):
    m = {400: "رفض الطلب (قد يكون الوصف مرفوضاً أو اسم النموذج تغيّر)", 401: "المفتاح غير صحيح", 402: "انتهى الرصيد المجاني", 403: "المفتاح لا يملك الصلاحية أو الخدمة لا تعمل في بلدك",
         404: "النموذج أو العنوان غير موجود", 413: "الملف أكبر من المسموح", 429: "بلغت الحد المجاني الآن"}.get(status)
    return f"{who}: {m or ('عطل مؤقت في الخادم' if status >= 500 else 'خطأ')} ({status}) {'' if status >= 500 else body[:160]}".strip()


def daily(text, headers, now=None):
    """هل انتهت حصة اليوم كلها، لا حصة الدقيقة؟ يعيد الثواني حتى تتجدد، أو صفراً."""
    t = str(text)[:6000]; now = now or time.time()
    if not re.search(r"(?i)per[ _-]?day|daily|PerDay|\bTPD\b|\bRPD\b", t): return 0
    m = re.search(r"(?i)try again in (?:(\d+)h)?(?:(\d+)m)?([\d.]+)s", t)
    if m: return max(60, int(m[1] or 0) * 3600 + int(m[2] or 0) * 60 + float(m[3]))
    try: x = float(headers.get("x-ratelimit-reset") or 0)
    except (ValueError, AttributeError): x = 0
    x = x / 1000 if x > 1e11 else x
    if now < x < now + 90000: return x - now
    if "PerDay" in t:  # Gemini يتجدد عند منتصف الليل بتوقيت كاليفورنيا
        import datetime, zoneinfo
        try: z = datetime.datetime.fromtimestamp(now, zoneinfo.ZoneInfo("America/Los_Angeles"))
        except Exception: return 3600
        return 86400 - (z.hour * 3600 + z.minute * 60 + z.second) + 60
    return 86400 - now % 86400 + 60  # الباقون عند منتصف الليل العالمي


def call(method, url, who, *, tries=3, timeout=90, ok=(200, 201, 202), max_wait=25, **kw):
    kw.setdefault("headers", {}); kw["headers"].setdefault("User-Agent", UA)
    last = None
    for i in range(tries):
        try:
            cancelled(); r = _send(method, url, kw, timeout)
        except requests.RequestException as e:
            last = ApiError(f"{who}: لم يردّ خلال {timeout} ثانية" if isinstance(e, requests.Timeout) else f"{who}: تعذّر الاتصال ({type(e).__name__})"); nap(1.5 * 2 ** i if i < tries - 1 else 0); continue
        if r.status_code in ok: return r
        try: ra = float(r.headers.get("retry-after") or 0)
        except ValueError: ra = 0
        last = ApiError(explain(r.status_code, who, r.text), r.status_code, ra, fatal=r.status_code in (400, 401, 402, 403, 404, 413))
        if r.status_code == 429 and (d := daily(r.text, r.headers)): last = ApiError(f"{who}: انتهت حصة اليوم المجانية، تتجدد بعد نحو {max(1, round(d / 3600))} ساعة (429)", 429, max(ra, d)); last.daily = True
        if last.fatal or i == tries - 1 or ra > max_wait: raise last
        nap(ra or 2 * 2 ** i)
    raise last


def public_host(url):
    """يمنع تنزيل رابط يشير إلى جهازك أو شبكتك الداخلية."""
    u = urllib.parse.urlparse(url)
    if u.scheme != "https" or not u.hostname: return False
    try: ips = {i[4][0] for i in socket.getaddrinfo(u.hostname, 443)}
    except OSError: return False
    return all(ipaddress.ip_address(i.split("%")[0]).is_global for i in ips)


def download(url, limit=30_000_000, who="التنزيل", hosts=None, headers=None):
    for _ in range(5):
        h = urllib.parse.urlparse(url).hostname or ""
        if hosts and not any(h == x or h.endswith("." + x) for x in hosts): raise ApiError(f"{who}: عنوان غير مسموح ({h})", fatal=True)
        if not hosts and not public_host(url): raise ApiError(f"{who}: عنوان غير آمن", fatal=True)
        r = call("GET", url, who, stream=True, allow_redirects=False, ok=(200, 301, 302, 303, 307, 308), headers=dict(headers or {}))
        if r.status_code == 200: break
        url = urllib.parse.urljoin(url, r.headers.get("location", "")); r.close()
    else: raise ApiError(f"{who}: تحويلات كثيرة", fatal=True)
    buf = bytearray()
    for ch in r.iter_content(1 << 16):
        buf += ch
        if len(buf) > limit: r.close(); raise ApiError(f"{who}: الملف أكبر من {limit // 1_000_000}MB", fatal=True)
    return bytes(buf)


class Cooldown:
    """يتذكر المزوّد المتعثر فلا يعيد سؤاله كل مرة."""
    def __init__(self): self.until, self.why, self.slow, self.lock = {}, {}, {}, threading.Lock()
    def ready(self, k):
        with self.lock: return time.time() >= self.until.get(k, 0)
    def fail(self, k, e):
        s = getattr(e, "status", 0); w = max(getattr(e, "retry_after", 0), {401: 900, 402: 3600, 403: 900, 404: 900, 429: 60, 400: 0}.get(s, 45))
        with self.lock: self.until[k] = time.time() + w; self.why[k] = str(e)
    def ok(self, k):
        with self.lock: self.until.pop(k, None); self.why.pop(k, None)
    def clear(self):
        with self.lock: self.until.clear(); self.why.clear(); self.slow.clear()
COOL = Cooldown()

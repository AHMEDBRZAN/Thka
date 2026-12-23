"""«ألوف»: ستيك مان أصلي للقناة، مرسوم كله بالكود: أوجهه ووضعياته ومفاصله.   python tools3d/stickman.py"""
import io, json, math, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
OUT = ROOT / "cast" / "alouf"; INK, RIM, GOLD, GOLD2, SHOE = "#17101f", "#fff4dc", "#ffcf57", "#d99a22", "#ff6b57"
W, H, CX, R, HY, NECK, HIP = 460, 1000, 230, 160, 262, 425, 650
LA, LB, TA, TB = 108, 100, 146, 138
S, C, rad = math.sin, math.cos, math.radians


def line(ps, w=26, rim=1, skip=30):
    """خط أسود سميك بحافة عاجية رفيعة، ليظهر حتى في مشاهد الليل."""
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in ps); (a, b), (c, e) = ps[:2]; L = math.hypot(c - a, e - b) or 1; k = min(.8, skip / L)
    q = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in [(a + (c - a) * k, b + (e - b) * k)] + list(ps[1:])); s = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'
    return (f'<path d="{q}" {s} stroke="{RIM}" stroke-width="{w + 11}"/>' if rim else "") + f'<path d="{d}" {s} stroke="{INK}" stroke-width="{w}"/>'
def hand(x, y, a=0, side=1, kind=""):
    """قفاز أبيض مستدير بإبهام. a = دوران اليد."""
    th = {"up": f'<ellipse cx="0" cy="-36" rx="12" ry="22"/>', "point": f'<ellipse cx="0" cy="38" rx="11" ry="26"/>', "peace": '<ellipse cx="-13" cy="36" rx="10" ry="25" transform="rotate(12 -13 36)"/><ellipse cx="13" cy="36" rx="10" ry="25" transform="rotate(-12 13 36)"/>'}.get(kind, f'<ellipse cx="{side * 25}" cy="-3" rx="11" ry="17" transform="rotate({side * -32} {side * 25} -3)"/>')
    g = f'{th}<circle r="29"/>'
    return f'<g transform="translate({x:.1f} {y:.1f}) rotate({a:.1f})"><g fill="{RIM}" stroke="{RIM}" stroke-width="19">{g}</g><g fill="{INK}" stroke="{INK}" stroke-width="9">{g}</g><g fill="#fbfaf6">{g}</g><path d="M-14 13 Q0 21 14 13" fill="none" stroke="#cfcac0" stroke-width="5" stroke-linecap="round"/></g>'
def shoe(x, y, d=1, a=0):
    b = 'M-34 -16 Q-40 26 -30 30 L62 30 Q80 26 70 6 Q54 -10 26 -14 Q8 -30 -34 -16Z' if d else 'M-36 -14 Q-46 26 -34 32 L34 32 Q46 26 36 -14 Q0 -34 -36 -14Z'
    sole = 'M-35 20 L74 20 Q78 30 62 34 L-28 34 Q-38 32 -35 20Z' if d else 'M-42 20 L42 20 Q44 34 32 36 L-32 36 Q-44 34 -42 20Z'
    return f'<g transform="translate({x:.1f} {y:.1f}) rotate({a}) scale({-1 if d < 0 else 1} 1)"><path d="{b}" fill="{RIM}" stroke="{RIM}" stroke-width="21" stroke-linejoin="round"/><path d="{b}" fill="{SHOE}" stroke="{INK}" stroke-width="9" stroke-linejoin="round"/><path d="{sole}" fill="#fff4dc" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/><path d="M-20 -4 Q4 -14 24 0" fill="none" stroke="#ffb1a3" stroke-width="7" stroke-linecap="round"/></g>'


def tuft(x, y, lean=0):
    """خصلة على شكل ألف، وهمزتها كوكب ذهبي صغير."""
    p = 'M-26 14 C-34 -30 -16 -66 14 -84 C6 -52 26 -30 24 14 Z'
    return f'<g transform="translate({x} {y}) rotate({lean})"><path d="{p}" fill="{RIM}" stroke="{RIM}" stroke-width="19" stroke-linejoin="round"/><path d="{p}" fill="{INK}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/><path d="M-12 4 C-16 -26 -6 -48 4 -58" fill="none" stroke="#5a4a78" stroke-width="7" stroke-linecap="round"/><g transform="translate(46 -76)"><circle r="25" fill="{RIM}"/><circle r="19" fill="{GOLD}" stroke="{INK}" stroke-width="5"/><ellipse rx="31" ry="7" fill="none" stroke="{INK}" stroke-width="8" transform="rotate(-20)"/><ellipse rx="31" ry="7" fill="none" stroke="{RIM}" stroke-width="4" transform="rotate(-20)"/></g></g>'
def skull(x, y): return f'<circle cx="{x}" cy="{y}" r="{R + 10}" fill="{RIM}"/><circle cx="{x}" cy="{y}" r="{R}" fill="url(#hg)" stroke="{INK}" stroke-width="13"/>'
def scarf(x, y, tail=-1, back=0):
    t = f'M{x + tail * 34} {y + 6} q{tail * 50} 18 {tail * 78} 88 l{tail * 34} -6 q{tail * -4} -66 {tail * -60} -112z'
    b = f'M{x - 66} {y - 24} Q{x} {y + 10} {x + 66} {y - 24} Q{x + 82} {y + 8} {x + 58} {y + 26} Q{x} {y + 50} {x - 58} {y + 26} Q{x - 82} {y + 8} {x - 66} {y - 24}Z'
    f = f'<path d="M{x + tail * 88} {y + 74} l{tail * 26} -5" stroke="{GOLD2}" stroke-width="7"/><path d="M{x + tail * 78} {y + 52} l{tail * 26} -8" stroke="{GOLD2}" stroke-width="7"/>'
    k = f'<circle cx="{x + tail * 34}" cy="{y + 12}" r="17" fill="{GOLD}" stroke="{INK}" stroke-width="7"/>' if not back else ""
    return f'<path d="{t} {b}" fill="{RIM}" stroke="{RIM}" stroke-width="19" stroke-linejoin="round"/><path d="{t}" fill="{GOLD}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>{f}<path d="{b}" fill="{GOLD}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/><path d="M{x - 46} {y + 8} Q{x} {y + 30} {x + 46} {y + 8}" fill="none" stroke="{GOLD2}" stroke-width="7" stroke-linecap="round"/>{k}'
def eye(x, y, rx=15, ry=21, k=1): return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{INK}"/><circle cx="{x + 5}" cy="{y - 8}" r="{rx * .36:.1f}" fill="#fff"/>'
def cheek(x, y, rx=22): return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="12" fill="#ff8f7d" opacity=".42"/>'
def browp(x, y, w=22, t=0): return f'<path d="M{x - w} {y + 4 + t} Q{x} {y - 9} {x + w} {y + 4 - t}" fill="none" stroke="{INK}" stroke-width="10" stroke-linecap="round"/>'
# الوجه: (العينان، الحاجبان، الفم) لكل جهة
FACE = {"front": dict(e=[(CX - 52, HY + 4, 15, 21), (CX + 52, HY + 4, 15, 21)], b=[(CX - 54, HY - 42), (CX + 54, HY - 42)], m=(CX, HY + 62, 30), k=[(CX - 92, HY + 48), (CX + 92, HY + 48)]),
        "q": dict(e=[(CX - 4, HY + 4, 15, 21), (CX + 88, HY + 4, 13, 21)], b=[(CX - 6, HY - 42), (CX + 90, HY - 42)], m=(CX + 44, HY + 62, 28), k=[(CX - 44, HY + 48), (CX + 122, HY + 46)]),
        "side": dict(e=[(CX + 90, HY + 4, 13, 21)], b=[(CX + 92, HY - 42)], m=(CX + 112, HY + 62, 20), k=[(CX + 56, HY + 48)])}
def head(v, x=CX, y=HY, full=None):
    """full = تعبير مرسوم للوضعيات الثابتة؛ وبدونه يترك الحاجبين والفم للمحرك."""
    dx, dy = x - CX, y - HY; o = tuft(x - 6 + (12 if v == "q" else 0), y - R + 4, {"side": -10}.get(v, 0)) + skull(x, y)
    if v == "back": return o
    F = FACE[v]; o += "".join(cheek(a + dx, b + dy, 16 if v != "front" and i else 22) for i, (a, b) in enumerate(F["k"]))
    if full != "sleep" and full != "laugh": o += "".join(eye(a + dx, b + dy, c, d) for a, b, c, d in F["e"])
    else: o += "".join(f'<path d="M{a + dx - 20} {b + dy + (0 if full == "sleep" else 8)} q20 {18 if full == "sleep" else -26} 40 0" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>' for a, b, _, _ in F["e"])
    if full:
        o += "".join(browp(a + dx, b + dy) for a, b in F["b"]); mx, my, w = F["m"]; mx += dx; my += dy
        o += {"smile": f'<path d="M{mx - w} {my - 6} Q{mx} {my + 24} {mx + w} {my - 6}" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>', "sleep": f'<ellipse cx="{mx}" cy="{my + 2}" rx="10" ry="8" fill="#5c1a20" stroke="{INK}" stroke-width="6"/>'}.get(full, f'<path d="M{mx - w} {my - 12} Q{mx} {my + 2} {mx + w} {my - 12} Q{mx + w * .8} {my + 40} {mx} {my + 40} Q{mx - w * .8} {my + 40} {mx - w} {my - 12}Z" fill="#5c1a20" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/><ellipse cx="{mx}" cy="{my + 28}" rx="{w * .5}" ry="9" fill="#e0626a"/>')
    return o


def fk(p, a, b, L1, L2): x, y = p[0] + S(rad(a)) * L1, p[1] + C(rad(a)) * L1; return [p, (x, y), (x + S(rad(a + b)) * L2, y + C(rad(a + b)) * L2)]
def arm(p, a, b, side=1, kind="", ha=None):
    q = fk(p, a, b, LA, LB); t = a + b; h = (q[2][0] + S(rad(t)) * 18, q[2][1] + C(rad(t)) * 18); return line(q) + hand(*h, -t if ha is None else ha, side, kind)
def leg(p, a, b, d=1, sa=0, skip=30): q = fk(p, a, b, TA, TB); return line(q, 28, skip=skip) + shoe(q[2][0] + (6 * d), q[2][1] + 28, d, sa)
def torso(a=(CX, NECK + 8), b=(CX, HIP)): return line([a, b], 30, skip=0)
SH = (CX, NECK + 40)
BOX = (0, 0, W, H)


def pose(n):
    """وضعيات كاملة بوجه مرسوم. ترجع الرسم وحدوده على نفس المقياس."""
    sh, hp = SH, (CX, HIP); std = leg(hp, 8, 0, 1) + leg(hp, -9, 0, -1)
    if n == "wave": return std + arm(sh, -26, 6, -1) + torso() + scarf(CX, NECK + 8) + head("q", full="grin") + arm(sh, 98, 44, 1, "", 180), (-40, 0, 560, H)
    if n == "point": return std + arm(sh, -24, 8, -1) + torso() + scarf(CX, NECK + 8) + head("q", full="smile") + arm(sh, 92, 2, 1, "point"), (-40, 0, 560, H)
    if n == "thumb": return std + arm(sh, -24, 8, -1) + torso() + scarf(CX, NECK + 8) + head("q", full="grin") + arm(sh, 40, 92, 1, "up", 0), (-20, 0, 500, H)
    if n == "cross": return std + torso() + arm(sh, -34, 108, 1) + scarf(CX, NECK + 8) + head("q", full="smile") + arm(sh, 46, 116, 1, "", 150), (-20, 0, 500, H)
    if n == "cheer": return leg((CX, HIP - 20), 34, -62, 1, 8) + leg((CX, HIP - 20), -20, -16, 1, 14) + torso((CX, NECK - 12), (CX, HIP - 20)) + scarf(CX, NECK - 12) + head("front", y=HY - 20, full="laugh") + arm((CX - 8, NECK + 22), -106, -44, -1, "", 180) + arm((CX + 8, NECK + 22), 106, 44, 1, "", 180), (-60, -30, 580, H - 20)
    if n == "run": return arm(sh, -58, 96, 1) + leg(hp, -40, -62, 1, 60) + leg(hp, 52, -50, 1, 0) + torso((CX + 30, NECK + 8), hp) + scarf(CX + 30, NECK + 8) + head("q", x=CX + 40, full="grin") + arm((CX + 24, sh[1]), 44, 92, 1), (-60, 0, 600, H - 30)
    if n == "sit":
        y = 905; return leg((CX, y), 82, 4, 1, -78) + leg((CX - 6, y + 14), 70, 20, 1, -78) + arm((CX, y - 185), -26, 14, -1) + torso((CX, y - 217), (CX, y)) + scarf(CX, y - 217) + head("q", y=y - 388, full="smile") + arm((CX, y - 185), 30, 34, 1), (-10, 200, 660, 1070)
    if n == "crouch": return leg((CX - 60, 730), 70, -96, 1) + leg((CX - 66, 730), 40, -92, 1, 20) + torso((CX + 10, 540), (CX - 60, 730)) + scarf(CX + 14, 534) + head("q", x=CX + 40, y=372, full="smile") + arm((CX, 572), 26, 14, 1), (-40, 80, 560, 1070)
    if n == "lie":
        g = leg(hp, 4, 0, 1, 0) + leg(hp, -6, 2, 1, 0) + arm(sh, -14, 6, -1) + torso() + scarf(CX, NECK + 8) + head("front", full="sleep") + arm(sh, 14, -6, 1); return f'<g transform="translate(0 {W}) rotate(-90)">{g}</g>', (-20, 0, H + 40, W)
    if n == "book":
        bk = f'<g transform="translate({CX + 62} 640)"><path d="M-104 -40 Q-52 -62 0 -36 Q52 -62 104 -40 L104 44 Q52 24 0 48 Q-52 24 -104 44Z" fill="{RIM}" stroke="{RIM}" stroke-width="20" stroke-linejoin="round"/><path d="M-104 -40 Q-52 -62 0 -36 Q52 -62 104 -40 L104 44 Q52 24 0 48 Q-52 24 -104 44Z" fill="#4b2472" stroke="{INK}" stroke-width="9" stroke-linejoin="round"/><path d="M-90 -44 Q-48 -58 0 -34 Q48 -58 90 -44" fill="none" stroke="#fff" stroke-width="8"/><path d="M0 -34 V46" stroke="{INK}" stroke-width="7"/><path d="M46 -26 v44 M36 -34 q10 -10 20 0" stroke="{GOLD}" stroke-width="8" stroke-linecap="round" fill="none"/></g>'
        return std + arm(sh, -4, 40, -1) + torso() + scarf(CX, NECK + 8) + head("q", full="smile") + bk + arm(sh, 60, -10, 1), (-20, 0, 520, H)
    if n == "kick": return leg(hp, -10, -6, 1) + arm(sh, -60, -20, -1) + torso((CX - 20, NECK + 8), hp) + scarf(CX - 20, NECK + 8) + head("q", x=CX - 26, full="grin") + leg(hp, 82, -4, 1, -70) + arm((CX - 16, sh[1]), 70, 30, 1), (-60, 0, 640, H)
    if n == "fire": return leg(hp, 24, 0, 1) + leg(hp, -25, 0, -1) + torso() + scarf(CX, NECK + 8) + head("front", full="grin") + arm(sh, -104, -40, -1, "", 180) + arm(sh, 104, 40, 1, "", 180), (-70, 0, 600, H)


def parts():
    """كل قطعة على لوحتها، ومعها مواضع المفاصل."""
    sq, A = (CX, NECK + 40), []; legs = leg((CX, HIP), 9, 0, 1) + leg((CX, HIP), -11, 0, -1); back = arm(sq, -24, 8, -1), arm(sq, 24, -8, 1)
    body = lambda v, t=-1: torso() + scarf(CX, NECK + 8, t, v == "back") + head(v)
    p = {"front": legs + "".join(back) + body("front"), "q": legs + back[1] + body("q") + back[0], "back": legs + "".join(back) + body("back", 1), "q_body": legs + body("q"), "q_arm0": back[0], "q_arm1": back[1]}
    sl, sa = leg((CX, HIP), 0, 0, 1), arm(sq, 0, 0, 1); p |= {"side": sl + body("side") + sa, "side_body": body("side"), "side_leg": sl, "side_arm": sa}
    def J(q, b, **k): return dict(root=[round(q[0][0], 1), round(q[0][1], 1)], axis=[round(x, 1) for x, _ in q], j=[round(q[1][1], 1), round(q[2][1], 1)], b=b, hinge=0, **k)
    rig = dict(stand="q", parts=["q_arm0", "q_arm1", "q_body", "side_arm", "side_leg", "side_body"], q_arm0=J(fk(sq, -24, 8, LA, LB), [22, 6]), q_arm1=J(fk(sq, 24, -8, LA, LB), [22, 6]),
               side_leg=J(fk((CX, HIP), 0, 0, TA, TB), [26, 7], toe=80, stride=1.0, amp=1), side_arm=J(fk(sq, 0, 0, LA, LB), [22, 6], at=list(sq), k=1)); return p, rig


def main():
    from playwright.sync_api import sync_playwright
    from PIL import Image
    from studio.render import ensure_browser
    exe = ensure_browser(); OUT.mkdir(parents=True, exist_ok=True); P, rig = parts(); V = {}
    defs = '<defs><radialGradient id="hg" cx=".36" cy=".3" r=".8"><stop offset="0" stop-color="#fff"/><stop offset=".62" stop-color="#f6f2ea"/><stop offset="1" stop-color="#d6cfc2"/></radialGradient></defs>'
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=exe); pg = b.new_page(viewport=dict(width=900, height=1100))
        def shot(name, g, box=BOX, trim=0):
            x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0; pg.set_viewport_size(dict(width=w, height=h)); pg.set_content(f'<style>body{{margin:0}}svg{{display:block}}</style><svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{x0} {y0} {w} {h}">{defs}{g}</svg>')
            im = Image.open(io.BytesIO(pg.screenshot(omit_background=True))).convert("RGBA")
            if trim: im = im.crop(im.getbbox())
            im.save(OUT / f"{name}.webp", quality=92, method=6); return im
        for n, g in P.items(): shot(n, g)
        for v in ("front", "q", "side", "back"):
            V[v] = dict(w=W, h=H, cx=CX, hip=HIP, neck=NECK)
            if v in FACE:
                F = FACE[v]; V[v]["face"] = dict(eyes=[list(e) for e in F["e"]], brows=[[x, y, 32, 18] for x, y in F["b"]], mouth=list(F["m"]), lid=["#f6f2ea"] * 2, mc=INK, lash=INK, robot=False)
                for i in range(len(F["b"])): shot(f"{v}_b{i}", browp(32, 20), (0, 0, 64, 36))
        for n in "wave point thumb cross cheer run sit crouch lie book kick fire".split():
            g, box = pose(n); im = shot(n, g, box, 1); V[n] = dict(w=im.width, h=im.height, cx=im.width / 2, hip=im.height, neck=1, r=round(im.height / H, 3))
        b.close()
    m = dict(name="ألوف", voice="m", age="child", h=430, solo=1, about="ستيك مان القناة: رأس أبيض كبير ووشاح ذهبي وخصلة على شكل ألف؛ يصلح للكوميديا والمواقف اليومية والشرح", v=V, rig=rig)
    (OUT / "meta.json").write_text(json.dumps(m, ensure_ascii=False, separators=(",", ":")), "utf8"); print("alouf", len(V))
if __name__ == "__main__": main()

"""مفاصل للشخصيات المصوّرة: يقص الذراع والساق من الرسم الأصلي، ويملأ ما خلفهما، ويكتب مواضع المفاصل في meta.json.
الاستعمال: python tools3d/rig.py ahmed        (الإحداثيات بكسلات رسوم الشخصية نفسها)"""
import json, pathlib, sys
import cv2, numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent / "cast"
RIGS = {"ahmed": {
    "q": {"arm0": [(20, 335), (62, 322), (88, 332), (97, 350), (99, 390), (92, 425), (80, 452), (84, 482), (79, 502), (71, 520), (70, 540), (76, 560), (90, 585), (96, 612), (72, 634), (20, 634), (-5, 520), (-5, 400)],
          "arm1": [(238, 345), (250, 345), (300, 440), (300, 634), (246, 634), (246, 545), (249, 520), (247, 492), (240, 455), (236, 400)],
          "edge0": [(20, 338), (46, 348), (70, 376), (84, 415), (84, 450), (80, 500), (72, 545), (72, 566), (66, 600), (60, 640)], "edge1": [(238, 345), (238, 400), (241, 455), (247, 500), (247, 640)],
          "j0": {"root": (54, 356), "axis": [54, 46, 52], "j": [462, 536], "b": [36, 12], "hinge": -14}, "j1": {"root": (250, 366), "axis": [250, 262, 262], "j": [462, 536], "b": [28, 10]}},
    "side": {"leg": [(20, 640), (54, 560), (57, 525), (66, 500), (88, 484), (118, 478), (150, 484), (176, 502), (184, 525), (178, 555), (165, 590), (156, 630), (151, 690), (136, 722), (122, 742), (127, 760), (117, 776), (108, 788), (111, 803), (124, 822), (142, 838), (160, 851), (178, 863), (182, 882), (160, 899), (10, 899), (10, 800)],
             "sleeve": [(58, 288), (95, 284), (126, 305), (128, 345), (120, 385), (137, 425), (139, 468), (158, 500), (152, 515), (126, 534), (105, 503), (72, 478), (50, 448), (28, 400), (40, 330)],
             "back": [(54, 338), (61, 370), (63, 410), (61, 450), (52, 488), (-5, 488), (-5, 338)], "hem": 511, "hip": {"root": (112, 512), "axis": [112, 98, 86], "j": [668, 800], "b": [40, 14], "hinge": 34}, "shoulder": (90, 318), "arm_scale": .9}}}


def poly(shape, pts, blur=1.0):
    m = np.zeros(shape[:2], np.uint8); cv2.fillPoly(m, [np.int32(np.array(pts, float) * 16)], 255, cv2.LINE_AA, 4)
    return cv2.GaussianBlur(m, (0, 0), blur) if blur else m


def fill(im, hole):
    """يملأ مكان الطرف المقصوص من لون القماش حوله."""
    rgb = im[..., :3].copy(); bad = ((hole > 8) | (im[..., 3] < 250)).astype(np.uint8); need = ((hole > 8) & (im[..., 3] > 0)).astype(np.uint8)
    sm = cv2.inpaint(rgb, cv2.dilate(bad, np.ones((3, 3))), 5, cv2.INPAINT_TELEA); sm = cv2.GaussianBlur(sm, (0, 0), 3)
    k = cv2.GaussianBlur(need * 255, (0, 0), 1.2)[..., None] / 255.; out = im.copy(); out[..., :3] = rgb * (1 - k) + sm * k; return out


def part(im, m):
    o = im.copy(); o[..., 3] = (im[..., 3].astype(int) * m // 255).astype(np.uint8); return o
def save(p, im): cv2.imwrite(str(p), im, [cv2.IMWRITE_WEBP_QUALITY, 92])


def build(who):
    d, R = ROOT / who, RIGS[who]; Q, S = (cv2.imread(str(d / f"{v}.webp"), -1) for v in ("q", "side")); meta = json.loads((d / "meta.json").read_text("utf8")); rig = {}
    r = R["q"]; body = Q.copy(); H, W = Q.shape[:2]
    for i, side in ((0, -1), (1, 1)):
        m = poly(Q.shape, r[f"arm{i}"]); ys = np.flatnonzero(m.any(1)); arm = part(Q, m); c = r[f"j{i}"]["j"][1]
        sk = cv2.GaussianBlur(cv2.dilate(((Q[..., 2] > 105) & (Q[..., 3] > 0)).astype(np.uint8) * 255, np.ones((3, 3))), (0, 0), .8); arm[c + 4:, :, 3] = np.minimum(arm[c + 4:, :, 3], sk[c + 4:])  # اليد وحدها بلا قماش البنطال خلفها
        save(d / f"q_arm{i}.webp", arm)
        e = r[f"edge{i}"]; body = fill(body, m); out = poly(Q.shape, e + [(W * (i), e[-1][1]), (W * i, e[0][1])] if i else e + [(-5, e[-1][1]), (-5, e[0][1])], .8)
        cut = (out.astype(int) * (cv2.dilate(m, np.ones((5, 5))) > 0)); body[..., 3] = (body[..., 3] * (255 - cut) // 255).astype(np.uint8); rig[f"q_arm{i}"] = r[f"j{i}"]
    save(d / "q_body.webp", body)
    r = R["side"]; body = fill(S, poly(S.shape, r["sleeve"], 0)); m = poly(S.shape, r["leg"]); save(d / "side_leg.webp", part(body, m)); h = r["hem"]
    top = body.copy(); top[h:, :, 3] = 0; top[..., 3] = (top[..., 3].astype(int) * (255 - poly(S.shape, r["back"], 1.5)) // 255).astype(np.uint8); save(d / "side_body.webp", top)
    pel = np.zeros(S.shape[:2], np.uint8); cv2.ellipse(pel, (118, h), (66, 44), 0, 0, 360, 255, -1, cv2.LINE_AA); save(d / "side_pelvis.webp", part(body, pel))
    rig.update(side_leg=r["hip"], side_arm={**R["q"]["j0"], "at": r["shoulder"], "k": r["arm_scale"]}); meta["rig"] = rig
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), "utf8")


if __name__ == "__main__":
    for w in sys.argv[1:] or RIGS: build(w); print(w)

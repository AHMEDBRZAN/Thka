"""خامات وإضاءات ومجسّمات Poly Haven (رخصة CC0). Powered by Poly Haven — https://polyhaven.com"""
import json, pathlib, sys, urllib.request
OUT = pathlib.Path(sys.argv[1]); H = {"User-Agent": "alf-studio/1.0 (github.com/AHMEDBRZAN/Thka)"}
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60).read()
api = lambda p: json.loads(get("https://api.polyhaven.com/" + p))
WANT = {"textures": ("wood", "brick", "stone", "sand", "grass", "fabric", "plaster", "metal"), "hdris": ("sunset", "night", "studio", "forest")}; bad = 0
for kind, cats in WANT.items():
    A = api("assets?t=" + kind)
    for c in cats:
        L = sorted((i for i, a in A.items() if c in " ".join(a.get("categories", []) + a.get("tags", [])).lower()), key=lambda i: -A[i].get("download_count", 0))
        if not L: print("لا يوجد", c); bad += 1; continue
        i = L[0]; d = OUT / kind / c; d.mkdir(parents=True, exist_ok=True); F = api("files/" + i)
        U = [F["hdri"]["1k"]["hdr"]["url"]] if kind == "hdris" else [F[k]["1k"]["jpg"]["url"] for k in ("Diffuse", "nor_gl", "Rough") if k in F]
        for u in U:
            f = d / u.split("/")[-1]
            if not f.exists(): f.write_bytes(get(u))
        print(kind, c, "→", A[i]["name"], len(U))
(OUT / "CREDITS.txt").write_text("Assets: Poly Haven (CC0). Powered by Poly Haven — https://polyhaven.com\n"); sys.exit(bad > 3)

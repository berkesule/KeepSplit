"""WSLA-Kal serisinde (841–845) kayıpların baskın girişimci uzaklığına göre ayrımı ve Kal kararlarının sayımı. Yalnız arşiv okur.

Ön protokolde yoktur, keşif amaçlıdır. Yöntem analiz/makale1_ikiz/ayrisim.py ile aynı (kayıtların yeniden oynatılması).
"""
import gzip
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "makale1_ikiz"))
import ayrisim  # noqa: E402

KOL, TOHUM = ("LA99", "WSLA99", "A4", "KAL", "KALA4"), range(841, 846)
ayrisim.Y.update({k: "kal/seri/" + k + "-{}" for k in KOL})
D = ayrisim.K / "kal/seri"
ALAN = ("kayip", "yakin", "uzak", "hd", "yayilim")


def olc(a):
    kol, t = a
    _, _, top, _, _, E = ayrisim.kos(a)
    f = top["firsat"]
    o = dict(kayip=100 * top["kayip"] / f, hd=100 * top["hd"] / f, yayilim=100 * top["yayilim"] / f,
             yakin=100 * sum(x[3] for x in E if x[5] < 300) / f, uzak=100 * sum(x[3] for x in E if x[5] >= 300) / f)
    gercek = 100 * json.loads((D / f"{kol}-{t}/ozet.json").read_text(encoding="utf-8"))["prr300"]
    o["sapma"] = 100 - o["kayip"] - gercek
    n = yeter = tut = tut_yeter = 0
    with gzip.open(D / f"{kol}-{t}/load.tsv.gz", "rt", encoding="utf-8") as g:
        for s in g:
            if s.startswith("KALEV\t"):
                v = s.rstrip("\n").split("\t")
                if 6 <= float(v[1]) < 21:
                    n += 1; yeter += int(v[-2]); tut += int(v[-1]); tut_yeter += int(v[-1]) * int(v[-2])
    o.update(karar=n, yeter=yeter, tut=tut, tut_yeter=tut_yeter)
    return kol, t, o


if __name__ == "__main__":
    with ProcessPoolExecutor(6) as ex:
        H = {(k, t): o for k, t, o in ex.map(olc, [(k, t) for k in KOL for t in TOHUM])}
    cik = dict(kol={}, fark={})
    for k in KOL:
        cik["kol"][k] = {a: float(np.mean([H[k, t][a] for t in TOHUM])) for a in ALAN}
        cik["kol"][k]["en_buyuk_sapma"] = max(abs(H[k, t]["sapma"]) for t in TOHUM)
        cik["kol"][k]["ort_sapma"] = float(np.mean([H[k, t]["sapma"] for t in TOHUM]))
        cik["kol"][k].update({a: sum(H[k, t][a] for t in TOHUM) for a in ("karar", "yeter", "tut", "tut_yeter")})
    for a, b in (("WSLA99", "LA99"), ("KAL", "WSLA99"), ("KALA4", "KAL"), ("KALA4", "WSLA99"), ("A4", "WSLA99")):
        r = cik["fark"][f"{a}-{b}"] = {}
        for n in ALAN:
            d = np.array([H[a, t][n] - H[b, t][n] for t in TOHUM])
            h = 2.776445 * d.std(ddof=1) / 5 ** .5
            r[n] = dict(ort=float(d.mean()), alt95=float(d.mean() - h), ust95=float(d.mean() + h))
    (D / "yakin-uzak.json").write_text(json.dumps(cik, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, v in cik["kol"].items():
        print(k, {a: round(x, 3) for a, x in v.items()})
    for k, v in cik["fark"].items():
        print(k, {a: f"{x['ort']:+.2f} [{x['alt95']:+.2f},{x['ust95']:+.2f}]" for a, x in v.items()})

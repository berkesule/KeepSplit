"""Ham kaydı denetler, PRR okumaz. python3 denetle.py kapi|seri"""
import gzip
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "sonuclar/hibrit/trafik-cesit"


def modul(ad, yol):
    s = importlib.util.spec_from_file_location(ad, ROOT / yol)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


KK, IZ = modul("kk_denetle", "simulasyon/kal-kontrol/denetle.py"), modul("kal_iz", "simulasyon/kal/iz.py")


def konum(yol):
    """(araç, an) -> x. CBR satırları araçların gerçek konumunu taşır."""
    k = {}
    with gzip.open(yol, "rt") as f:
        for s in f:
            if s.startswith("CBR\t"):
                v = s.split("\t")
                k[v[2], v[1]] = float(v[3])
    return k


def tohum(ust, t, son, bas):
    a, b = (D / ust / f"{k}-{t}/load.tsv.gz" for k in ("WSLA99", "KAL"))
    IZ.KISA, IZ.TOHUM, IZ.SON = D / ust, t, son
    IZ.satirlar.__defaults__ = (son,)
    w, k = KK.kararlar(a, bas, son), KK.kararlar(b, bas, son)
    ik, iw = IZ.incele("KAL")[0], IZ.incele("WSLA99")[0]
    x, y = konum(a), konum(b)
    ortak = x.keys() & y.keys()
    r = dict(uretim_ayni=KK.uretim(a) == KK.uretim(b), ortak_konum=len(ortak), konum_farki_m=max(abs(x[i] - y[i]) for i in ortak),
             rota_ayni=(D / ust / f"WSLA99-{t}/highway.rou.xml").read_bytes() == (D / ust / f"KAL-{t}/highway.rou.xml").read_bytes(),
             wsla99=w, kal=k, kal_denetim=ik, wsla99_hata=iw["hata_sayisi"])
    s = ik["sayac"]
    r["gecti"] = (r["uretim_ayni"] and r["rota_ayni"] and len(ortak) > 1000 and r["konum_farki_m"] < .01 and KK.aralikta(w["kalma_plani"], w["karar"], .4)
                  and w["kal_kurali"] == 0 and s.get("kal_karar", 0) > 0 and ik["hata_sayisi"] == iw["hata_sayisi"] == 0 and s.get("kal_baska_yuva", 0) == s.get("gec_yuva", 0) == 0
                  and w["baska_yuva"] == w["gec_yuva"] == k["baska_yuva"] == k["gec_yuva"] == 0)
    return r


if __name__ == "__main__":
    ust, dosya, tohumlar, son, bas = dict(kapi=("kisa", "kapi.json", (861, 871), 3990, 0), seri=("seri", "denetim.json", (*range(861, 866), *range(871, 876)), 20999, 6000))[sys.argv[1]]
    r = {t: tohum(ust, t, son, bas) for t in tohumlar}
    r["gecti"] = all(v["gecti"] for v in r.values())
    (D / ust / dosya).write_text(json.dumps(r, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(r, indent=1, ensure_ascii=False))
    sys.exit(not r["gecti"])

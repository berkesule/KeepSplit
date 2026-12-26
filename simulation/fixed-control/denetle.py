"""Ham kaydı denetler. PRR okumaz. Teknik kapı: python3 denetle.py kapi · ana koşular: python3 denetle.py seri"""
import gzip
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D, ANA = ROOT / "sonuclar/hibrit/kal-kontrol", ROOT / "sonuclar/hibrit/kal"
P = .913


def ms(x):
    return round(float(x) * 1000)


def satirlar(yol, son):
    with gzip.open(yol, "rt") as f:
        for s in f:
            if ms(s.split("\t", 2)[1]) > son:
                return
            yield s


def uretim(yol):
    """Araç kimliği, faz, üretilen CAM sayısı ve üretim anlarının özeti."""
    d = sorted((s.split("\t", 1)[0], s.split("\t", 2)[2]) for s in satirlar(yol, 10**9) if s.startswith(("PLAN\t", "CLOCK\t")))
    assert len(d) > 300
    return d


def kararlar(yol, bas, son):
    """[bas, son] içindeki olağan rezervasyon sonu planları: sayım, kalma, son denetimde kabul, aynı kaynakta yayın.

    Planların sonucu koşunun sonuna kadar izlenir. Sonda gözlenemeyen yayın hata sayılmaz.
    """
    n = tut = kabul = yayin = baska = gec = kal = 0
    plan, bekle = {}, {}
    for s in satirlar(yol, 10**9):
        v = s.rstrip("\n").split("\t")
        e, t, u = v[0], ms(v[1]), int(v[2])
        if e == "KALEV":
            kal += 1
        elif e == "LAEV" and v[3] == "plan":
            gecerli, kalma, erken, hedef, kanal, sonyayin = map(int, v[4:10])
            if not erken and bas <= t <= son:
                n += 1
                if kalma:
                    assert gecerli and hedef == sonyayin + 100
                    tut += 1
                    plan[u] = (hedef, kanal)
                elif gecerli and hedef - t - 100 > 98:
                    gec += 1
        elif e == "RESEL":
            p = plan.pop(u, None)
            if p and v[3].endswith("la_tut"):
                kabul += 1
                assert (int(v[4]), int(v[5])) == p
                bekle[u] = p
        elif e == "HTX" and u in bekle and t >= bekle[u][0]:
            if bekle.pop(u) == (t, int(v[3])):
                yayin += 1
            else:
                baska += 1
    return dict(karar=n, kalma_plani=tut, kalma_orani=tut / n, kabul=kabul, yayin=yayin, baska_yuva=baska, gec_yuva=gec, kal_kurali=kal)


def aralikta(k, n, p=P):
    """Binom için geniş (4,5 ss) sınır: ayarın gerçekten uygulandığını gösterir."""
    return abs(k - n * p) <= 4.5 * math.sqrt(n * p * (1 - p))


def kapi():
    eski, esit, kor = (k / "load.tsv.gz" for k in (ANA / "kisa/WSLA99-801", D / "kisa/ESIT-801", D / "kisa/KOR91-801"))
    say = 0
    a, b = satirlar(eski, 3990), satirlar(esit, 3990)
    ilk = None
    while True:
        x, y = next(a, None), next(b, None)
        if x != y:
            ilk = (say, x, y)
            break
        if x is None:
            break
        say += 1
    k, e = kararlar(kor, 0, 3990), kararlar(esit, 0, 3990)
    r = dict(esit_satir=say, ilk_fark=ilk, uretim_ayni=uretim(eski) == uretim(esit) == uretim(kor), esit=e, kor91=k)
    r["gecti"] = (ilk is None and say > 10000 and r["uretim_ayni"] and aralikta(k["kalma_plani"], k["karar"]) and aralikta(e["kalma_plani"], e["karar"], .4)
                  and k["baska_yuva"] == k["gec_yuva"] == k["kal_kurali"] == 0 and k["yayin"] > 0)
    (D / "kisa/kapi.json").write_text(json.dumps(r, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return r


def seri():
    r = {}
    for t in range(841, 846):
        y = D / f"seri/KOR91-{t}/load.tsv.gz"
        k = kararlar(y, 6000, 20999)
        k["uretim_ayni"] = uretim(y) == uretim(ANA / f"seri/WSLA99-{t}/load.tsv.gz")
        k["gecti"] = k["uretim_ayni"] and aralikta(k["kalma_plani"], k["karar"]) and k["baska_yuva"] == k["gec_yuva"] == k["kal_kurali"] == 0
        r[t] = k
    r["gecti"] = all(r[t]["gecti"] for t in range(841, 846))
    (D / "seri/denetim.json").write_text(json.dumps(r, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return r


if __name__ == "__main__":
    s = dict(kapi=kapi, seri=seri)[sys.argv[1]]()
    print(json.dumps(s, indent=1, ensure_ascii=False))
    sys.exit(not s["gecti"])

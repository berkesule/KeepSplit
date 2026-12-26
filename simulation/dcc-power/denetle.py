"""Ham kaydı denetler, PRR okumaz. python3 denetle.py kapi | seri <tohum> ..."""
import gzip
import json
import math
import sys
from collections import Counter, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D, EK, KAL = ROOT / "sonuclar/hibrit/dcc-guc", ROOT / "sonuclar/hibrit/makale1-ek/dcc", ROOT / "sonuclar/hibrit/kal/seri"
YENI = ("APP", "TXCAM", "DCCDROP", "GUC")


def ms(x):
    return round(float(x) * 1000)


def satir(yol, son=10**9):
    with gzip.open(yol, "rt") as f:
        for s in f:
            if ms(s.split("\t", 2)[1]) > son:
                return
            yield s.rstrip("\n").split("\t")


def uretim(yol):
    d = sorted((v[0], *v[2:]) for v in satir(yol) if v[0] in ("PLAN", "CLOCK"))
    assert len(d) > 300
    return d


def esit(a, b, sade=lambda v: v, son=3990):
    a, b, n = (sade(v) for v in satir(a, son)), (sade(v) for v in satir(b, son)), 0
    a, b = (v for v in a if v), (v for v in b if v)
    while True:
        x, y = next(a, None), next(b, None)
        if x != y:
            return dict(ayni=False, satir=n, ilk_fark=[x, y])
        if x is None:
            return dict(ayni=n > 10000, satir=n)
        n += 1


def hedef(u):
    return 23 if u <= .6 else 14 if u >= .8 else 23 - 9 * (u - .6) / .2


def guc(yol, acik):
    """Her güç adımı önceki kayıttan yeniden hesaplanır. Komşudan gelen doluluk, son 1 s'de gerçekten yayınlanmış bir değer olmalı.
    Yayın gücü, o andaki hesaplanan gücün tam sayıya yuvarlanmış hâli olmalı."""
    P, duz, pencere, sayac, yayin = {}, {}, deque(), Counter(), {}
    n = ust = tx = txhata = 0
    hata, enaz = [], 99
    for v in satir(yol):
        e, t, u = v[0], ms(v[1]), int(v[2])
        if e == "GUC":
            n += 1
            d, o, p = map(float, v[4:7])
            b = P.get(u, 23.0) + .5 * (hedef(o) - P.get(u, 23.0))
            if abs(b - p) > 1e-6 or o < d - 1e-9:
                hata.append(v)
            while pencere and t - pencere[0][0] > 1105:
                sayac[pencere.popleft()[1]] -= 1
            if o > d + 1e-9:
                ust += 1
                if sayac[round(o, 9)] <= 0:
                    hata.append(["bildirilmemiş doluluk", *v])
            P[u], duz[u] = p, d
            enaz = min(enaz, p)
        elif e == "HTX":
            q = round(max(0.0, duz.get(u, 0.0)), 9)
            pencere.append((t, q))
            sayac[q] += 1
            yayin[u, t] = math.floor(P.get(u, 23.0) + .5)
        elif e == "RESULT" and int(v[5]) != -1:
            tx += 1
            txhata += int(v[5]) != (yayin.get((u, int(v[4]))) if acik else 23)
    return dict(adim=n, komsudan_gelen=ust, en_dusuk_dBm=enaz if n else None, hata=len(hata), ornek=[str(h)[:200] for h in hata[:3]], olculen_yayin=tx, yayin_gucu_hatasi=txhata,
                gecti=not hata and not txhata and ((n > 1000 and ust > 100) if acik else n == 0))


def kal(yol):
    """Keep kuralı: yeterli raporda kal <=> olumlu pay >= %95."""
    n = h = 0
    for v in satir(yol):
        if v[0] == "KALEV":
            r1, a1, r2, a2, yeter, tut = map(int, v[6:12])
            n += 1
            h += yeter != (r1 + r2 >= 5) or (yeter and tut != (a1 + a2 >= .95 * (r1 + r2)))
    return dict(karar=n, hata=h, gecti=n > 0 and h == 0)


def kapi():
    z = lambda k, t: D / f"kisa/{k}-{t}/load.tsv.gz"
    sade = lambda v: None if v[0] in YENI else v[:5] if v[0] == "CBR" else v
    r = dict(s_arsiv=esit(EK / "S-801/load.tsv.gz", z("S", 801)), kal_arsiv=esit(KAL / "KAL-841/load.tsv.gz", z("KALREF", 841), sade),
             guc={k: guc(z(k, 801), True) for k in ("KAL-GUC", "S-GUC")}, guc_kapali=guc(z("S", 801), False), kal=kal(z("KAL-GUC", 801)),
             uretim_ayni=uretim(z("S", 801)) == uretim(z("KAL-GUC", 801)) == uretim(z("S-GUC", 801)))
    r["gecti"] = r["s_arsiv"]["ayni"] and r["kal_arsiv"]["ayni"] and r["uretim_ayni"] and r["guc_kapali"]["gecti"] and r["kal"]["gecti"] and all(g["gecti"] for g in r["guc"].values())
    (D / "kisa/kapi.json").write_text(json.dumps(r, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return r


def seri(tohumlar):
    r = {}
    for t in tohumlar:
        y = {k: D / f"seri/{k}-{t}/load.tsv.gz" for k in ("KAL", "KAL-GUC", "S-GUC")}
        u = uretim(EK / f"S-{t}/load.tsv.gz")
        r[t] = {k: dict(uretim_ayni=uretim(p) == u, guc=guc(p, k.endswith("GUC")), **({"kal": kal(p)} if k.startswith("KAL") else {})) for k, p in y.items()}
        r[t]["gecti"] = all(v["uretim_ayni"] and v["guc"]["gecti"] and v.get("kal", {"gecti": True})["gecti"] for v in r[t].values())
    r["gecti"] = all(r[t]["gecti"] for t in tohumlar)
    (D / "seri/denetim.json").write_text(json.dumps(r, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return r


if __name__ == "__main__":
    s = kapi() if sys.argv[1] == "kapi" else seri([int(t) for t in sys.argv[2:]])
    print(json.dumps(s, indent=1, ensure_ascii=False))
    sys.exit(not s["gecti"])

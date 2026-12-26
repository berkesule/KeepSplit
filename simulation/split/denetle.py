"""Ham kaydı denetler, PRR okumaz. python3 denetle.py kapi|seri"""
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_s = importlib.util.spec_from_file_location("dg_denetle", ROOT / "simulasyon/dcc-guc/denetle.py")
DG = importlib.util.module_from_spec(_s)
_s.loader.exec_module(DG)
D, TC, DS = ROOT / "sonuclar/hibrit/cift", ROOT / "sonuclar/hibrit/trafik-cesit/seri", ROOT / "sonuclar/hibrit/dcc-guc/seri"
YENI = (*DG.YENI, "CIFT")


def cift(yol, son=10**9):
    """Kuralı ham kayıttan yeniden uygular ve sonucu gerçek yayınlarla karşılaştırır."""
    satir = [v for v in DG.satir(yol, son) if v[0] in ("KALEV", "CIFT", "HTX", "RESEL", "LAEV", "DCCDROP")]
    hava = defaultdict(list)
    for v in satir:
        if v[0] == "HTX":
            hava[DG.ms(v[1]), int(v[3])].append(int(v[2]))
    c, hata, kalev = Counter(), [], {}
    for v in satir:
        t, n = DG.ms(v[1]), int(v[2])
        if v[0] == "KALEV":
            kalev[n] = (t, list(map(int, v[3:12])))
        elif v[0] == "CIFT":
            sonyuva, kanal, er, ea, es, temiz, hepsi, kalsin = map(int, v[3:11])
            c["secim"] += 1
            k = kalev.get(n)
            kal_dedi = bool(k and k[0] == t and k[1][0] == sonyuva and k[1][7] and k[1][8])
            beklenen = 0 if not kal_dedi or er < 5 else 1 if ea >= .95 * er else 2 if ea >= .7 * er else 0
            if es != beklenen or kalsin != (es > 0 and temiz < (2 if es == 1 else 15)) or not 0 <= temiz <= hepsi <= 40:
                hata.append(("kural", v))
            c["kal_ama_es_var"] += es > 0
            c["tasinan"] += es > 0 and not kalsin
            c["yer_yok_kalan"] += kalsin
            if es and not any(q != n for m in (100, 200) for q in hava.get((sonyuva - m, (kanal + 2) % 4), [])):
                hata.append(("eş dendi ama öbür alt kanalda yayın yok", v))
    r = dict(sayac=dict(c), hata=len(hata), ornek=[str(h)[:250] for h in hata[:5]])
    r["gecti"] = not hata and c["secim"] > 0 and c["tasinan"] > 0
    return r


def kapi():
    z = lambda k, t: D / f"kisa/{k}-{t}/load.tsv.gz"
    sade = lambda v: None if v[0] in YENI else v[:5] if v[0] == "CBR" else v
    r = dict(kal_arsiv=DG.esit(TC / "KAL-871/load.tsv.gz", z("KAL", 871), sade), guc_arsiv=DG.esit(DS / "KAL-GUC-801/load.tsv.gz", z("KAL-GUC", 801)),
             cift={f"{k}-{t}": cift(z(k, t), 3990) for k, t in (("KALC", 871), ("KALC", 861), ("KAL-GUC-C", 801))}, guc=DG.guc(z("KAL-GUC-C", 801), True),
             kal={f"{k}-{t}": DG.kal(z(k, t)) for k, t in (("KALC", 871), ("KALC", 861), ("KAL-GUC-C", 801))},
             uretim_ayni=uretim(z("KAL", 871)) == uretim(z("KALC", 871)) and uretim(z("KAL-GUC", 801)) == uretim(z("KAL-GUC-C", 801)))
    r["gecti"] = r["kal_arsiv"]["ayni"] and r["guc_arsiv"]["ayni"] and r["uretim_ayni"] and r["guc"]["gecti"] and all(v["gecti"] for a in ("cift", "kal") for v in r[a].values())
    return r, D / "kisa/kapi.json"


def uretim(yol):
    d = sorted((v[0], *v[2:]) for v in DG.satir(yol) if v[0] in ("PLAN", "CLOCK"))
    assert len(d) > 100
    return d


def seri():
    r = {}
    for k, t, a in [("KALC", t, TC / f"KAL-{t}") for t in (*range(861, 866), *range(871, 876))] + [("KAL-GUC-C", t, DS / f"KAL-GUC-{t}") for t in range(801, 806)]:
        y = D / f"seri/{k}-{t}/load.tsv.gz"
        g = DG.guc(y, k == "KAL-GUC-C")
        r[f"{k}-{t}"] = x = dict(uretim_ayni=uretim(y) == uretim(a / "load.tsv.gz"), rota_ayni=(y.parent / "highway.rou.xml").read_bytes() == (a / "highway.rou.xml").read_bytes(), cift=cift(y), kal=DG.kal(y), guc=g)
        x["gecti"] = x["uretim_ayni"] and x["rota_ayni"] and x["cift"]["gecti"] and x["kal"]["gecti"] and g["gecti"]
    r["gecti"] = all(v["gecti"] for v in r.values())
    return r, D / "seri/denetim.json"


if __name__ == "__main__":
    s, f = dict(kapi=kapi, seri=seri)[sys.argv[1]]()
    f.write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(s, indent=1, ensure_ascii=False))
    sys.exit(not s["gecti"])

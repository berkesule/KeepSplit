"""Trafik çeşitliliği deneyi: belgeler/TRAFIK-CESIT-ON-PLAN.md kuralları. Koşular başlamadan yazıldı.

    python -X utf8 analiz/trafik_cesit.py            yirmi koşu ve denetim tamamsa raporu yazar
    python -X utf8 analiz/trafik_cesit.py --deneme   arşivdeki 841-845 ile kodu sınar, yalnız ekrana yazar
"""
import gzip
import importlib.util
import json
import sys
from pathlib import Path
from statistics import mean, stdev

K = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("kal_kontrol", K / "analiz/kal_kontrol.py")
KK = importlib.util.module_from_spec(_s)
_s.loader.exec_module(KK)
D, ANA = K / "sonuclar/hibrit/trafik-cesit/seri", K / "sonuclar/hibrit/kal/seri"
GRUP = {"yogun": ("Yoğun", range(861, 866), 2.0), "seyrek": ("Seyrek", range(871, 876), .5)}
T975, T95 = 3.495406, 2.776445
OLCU = (*KK.OLCU, ("eksik", "Haber alınamayan komşu (ortalama)", 2))


def oku(yol):
    r, n, hizlar, son = KK.oku(yol), [], {}, {}
    with gzip.open(yol / "load.tsv.gz", "rt", encoding="utf-8") as f:
        eksik = []
        an = {}
        for s in f:
            v = s.rstrip("\n").split("\t")
            if v[0] == "AWARE":
                eksik.append(int(v[3]) - int(v[4]))
            elif v[0] == "CBR" and 6 <= float(v[1]) < 21:
                t, x = float(v[1]), float(v[3])
                if 625 <= x < 1125:
                    an[int(t * 10)] = an.get(int(t * 10), 0) + 1           # her araç 100 ms'de bir CBR yazar
                if v[2] in son:
                    t0, x0 = son[v[2]]
                    if t - t0 >= 5:
                        hizlar[v[2]] = abs(x - x0) / (t - t0)
                else:
                    son[v[2]] = (t, x)
    r.update(eksik=mean(eksik), yogunluk=mean(an.values()) / .5, hiz=mean(hizlar.values()), hiz_ss=stdev(hizlar.values()))
    return r


def aralik(f, t):
    h = t * stdev(f) / len(f) ** .5
    return mean(f), mean(f) - h, mean(f) + h


def karar(m, l, h, esik):
    return "sürüyor" if l > 0 and m >= esik else "Keep zarar veriyor" if h < 0 else "gösterilemedi"


def main():
    deneme = "--deneme" in sys.argv
    if not deneme:
        assert json.loads((D / "denetim.json").read_text(encoding="utf-8"))["gecti"], "denetim geçmedi"
    o, c = {}, ["# Trafik çeşitliliği · Keep başka trafikte de kazandırıyor mu?", "", "Ön plan: [TRAFIK-CESIT-ON-PLAN.md](../../../../belgeler/TRAFIK-CESIT-ON-PLAN.md). Her tohum ayrı araç dizilişi ve hız dağılımı. DCC kapalı.", "",
               "## Birincil: KAL − WSLA99, 0–300 m PRR (%97,5 aralık)", "", "| Yoğunluk | Fark | Aralık | Eşik | Sonuç | Tohum farkları |", "|---|---:|---|---:|---|---|"]
    for g, (ad, tohum, esik) in GRUP.items():
        kaynak, tohum = (ANA, range(841, 846)) if deneme else (D, tohum)
        V = {k: [oku(kaynak / f"{k}-{t}") for t in tohum] for k in ("WSLA99", "KAL")}
        assert all(a["uretim"] == b["uretim"] for a, b in zip(V["WSLA99"], V["KAL"]))
        F = {x: [b[x] - a[x] for a, b in zip(V["WSLA99"], V["KAL"])] for x, *_ in OLCU}
        m, l, h = aralik(F["prr"], T975)
        o[g] = dict(tohum=list(tohum), karar=karar(m, l, h, esik), birincil=dict(fark=m, alt=l, ust=h, tohum=F["prr"]), kollar=V, ikincil={x: dict(zip(("fark", "alt", "ust"), aralik(f, T95))) for x, f in F.items()})
        c.append(f"| {ad} | {m:+.2f} | [{l:+.2f}, {h:+.2f}] | +{esik} | **{o[g]['karar']}** | " + " · ".join(f"{x:+.2f}" for x in F["prr"]) + " |")
    c += ["", "Ana seri (tek trafik düzeni, 193 araç/km): +4,67 [+4,36, +4,99].", "", "## Trafik (ham kayıttan)", "", "| Tohum | Merkezde araç/km | Ortalama hız (m/s) | Hız sapması |", "|---|---:|---:|---:|"]
    c += [f"| {t} | {v['yogunluk']:.0f} | {v['hiz']:.1f} | {v['hiz_ss']:.1f} |" for g in o for t, v in zip(o[g]["tohum"], o[g]["kollar"]["WSLA99"])]
    for g, (ad, _, _) in GRUP.items():
        V, S = o[g]["kollar"], o[g]["ikincil"]
        c += ["", f"## {ad}: kol ortalamaları ve farklar (%95, düzeltilmemiş)", "", "| Ölçü | WSLA99 | KAL | KAL − WSLA99 |", "|---|---:|---:|---|"]
        c += [f"| {a} | {mean(v[x] for v in V['WSLA99']):.{d}f} | {mean(v[x] for v in V['KAL']):.{d}f} | {S[x]['fark']:+.{d}f} [{S[x]['alt']:+.{d}f}, {S[x]['ust']:+.{d}f}] |" for x, a, d in OLCU]
    print("\n".join((["DENEME: arşivdeki 841-845, gerçek sonuç değildir.", ""] if deneme else []) + c))
    if not deneme:
        (D / "rapor.md").write_text("\n".join(c) + "\n", encoding="utf-8")
        (D / "ozet.json").write_text(json.dumps(o, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

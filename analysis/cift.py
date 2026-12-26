"""Çift ayırma: belgeler/CIFT-ON-PLAN.md kuralları. Koşular başlamadan yazıldı.

    python -X utf8 analiz/cift.py            on beş koşu ve denetim tamamsa raporu yazar
    python -X utf8 analiz/cift.py --deneme   KALC yerine arşivdeki KAL ile kodu sınar, yalnız ekrana yazar
"""
import importlib.util
import json
import sys
from pathlib import Path
from statistics import mean, stdev

K = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("kal_kontrol", K / "analiz/kal_kontrol.py")
KK = importlib.util.module_from_spec(_s)
_s.loader.exec_module(KK)
D, TC, DS = (K / f"sonuclar/hibrit/{a}/seri" for a in ("cift", "trafik-cesit", "dcc-guc"))
T9875, T95 = 4.314656, 2.776445


def ga(f, t):
    h = t * stdev(f) / len(f) ** .5
    return mean(f), mean(f) - h, mean(f) + h


def main():
    deneme = "--deneme" in sys.argv
    if not deneme:
        assert json.loads((D / "denetim.json").read_text(encoding="utf-8"))["gecti"], "denetim geçmedi"
    yeni = lambda k, e, kok, t: KK.oku(kok / f"{e}-{t}" if deneme else D / f"{k}-{t}")
    G = {"seyrek": ("Seyrek, DCC kapalı", range(871, 876), {"WSLA99": TC, "KAL": TC}, "KALC"), "yogun": ("Yoğun, DCC kapalı", range(861, 866), {"WSLA99": TC, "KAL": TC}, "KALC"),
         "dcc": ("Yoğun, DCC açık ve güç kısma", range(801, 806), {"S-GUC": DS, "KAL-GUC": DS}, "KAL-GUC-C")}
    V = {g: {**{k: [KK.oku(p / f"{k}-{t}") for t in toh] for k, p in esk.items()}, y: [yeni(y, list(esk)[1], list(esk.values())[1], t) for t in toh]} for g, (_, toh, esk, y) in G.items()}
    for v in V.values():
        assert all(len({a["uretim"] for a in z}) == 1 for z in zip(*v.values())), "üretim izi farklı"
    c, ok = ["# Çift ayırma · tam simülatör", "", "Ön plan: [CIFT-ON-PLAN.md](../../../../belgeler/CIFT-ON-PLAN.md). KALC = Keep + çift ayırma. Öbür kollar arşivden.", "", "## Birincil (%98,75 aralık)", "",
             "| Yol | Ölçü | Fark | Aralık | Ölçüt | Sonuç | Tohum farkları |", "|---|---|---:|---|---|---|---|"], {}
    for g in ("seyrek", "yogun"):
        for o, ad, e, sinir in (("tam", "Tam farkındalık, KALC − WSLA99", "WSLA99", 0), ("prr", "PRR 0–300 m, KALC − KAL", "KAL", -.5)):
            f = [a[o] - b[o] for a, b in zip(V[g]["KALC"], V[g][e])]
            m, l, h = ga(f, T9875)
            ok[f"{g}-{o}"] = l > sinir
            c.append(f"| {G[g][0]} | {ad} | {m:+.2f} | [{l:+.2f}, {h:+.2f}] | alt sınır > {sinir} | **{'sağlandı' if l > sinir else 'sağlanmadı'}** | " + " · ".join(f"{x:+.2f}" for x in f) + " |")
    c += ["", "**" + ("Kusur iki yoğunlukta da giderildi." if all(ok.values()) else "Kusur yalnız seyrek yolda giderildi." if ok["seyrek-tam"] and ok["seyrek-prr"] else "Kusurun giderildiği gösterilemedi.") + "**"]
    for g, (ad, _, esk, y) in G.items():
        a, b = esk
        c += ["", f"## {ad}: ortalamalar ve farklar (%95, düzeltilmemiş)", "", f"| Ölçü | {a} | {b} | {y} | {y} − {a} | {y} − {b} |", "|---|---:|---:|---:|---|---|"]
        for o, n, d in KK.OLCU:
            fark = ["{0:+.{d}f} [{1:+.{d}f}, {2:+.{d}f}]".format(*ga([p[o] - q[o] for p, q in zip(V[g][y], V[g][e])], T95), d=d) for e in (a, b)]
            c.append(f"| {n} | " + " | ".join(f"{mean(v[o] for v in V[g][k]):.{d}f}" for k in (a, b, y)) + " | " + " | ".join(fark) + " |")
    print("\n".join((["DENEME: yeni kol yerine arşivdeki KAL / KAL-GUC. Gerçek sonuç değildir.", ""] if deneme else []) + c))
    if not deneme:
        (D / "rapor.md").write_text("\n".join(c) + "\n", encoding="utf-8")
        (D / "ozet.json").write_text(json.dumps(dict(olcut=ok, kollar=V), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

"""EB-PRS karşılaştırması: belgeler/RAKIP-ON-PLAN.md kuralları. Koşulardan önce yazıldı.

    python -X utf8 analiz/rakip/seri.py             45 koşu ve denetim tamamsa raporu yazar
    python -X utf8 analiz/rakip/seri.py --deneme    arşivdeki kollarla kodu sınar, yalnız ekrana yazar
"""
import gzip
import json
import re
import sys
from pathlib import Path
from statistics import mean, stdev

K = Path(__file__).resolve().parents[2]
H = K / "sonuclar/hibrit"
D = H / "rakip/seri"
T983, T95 = 3.960811, 2.776445
OLCU = (("prr", "PRR 0–300 m (%)", 2), ("b1", "0–100 m", 2), ("b2", "100–200 m", 2), ("b3", "200–300 m", 2), ("b5", "300–500 m", 2), ("tam", "Tam farkındalık (%)", 2), ("tam2", "Tam farkındalık, sabit saat (%)", 2), ("cbr", "Merkez CBR (%)", 2),
        ("d10", "10 kayba ulaşan dizi / milyon", 0), ("d19", "19 kayba ulaşan dizi / milyon", 0), ("gec", "20. ve sonraki kayıplar (% fırsat)", 3), ("dusen", "Atılan mesaj (%)", 2), ("guc", "Ortalama yayın gücü (dBm)", 2))
ORTAM = {"seyrek": ("Seyrek, DCC kapalı", range(971, 976), ""), "yogun": ("Yoğun, DCC kapalı", range(961, 966), ""), "dcc": ("Yoğun, DCC açık, ortak güç kuralı", range(981, 986), "-P")}
ANA = (("seyrek", "tam", "SPLIT", 5.0), ("yogun", "prr", "KEEP", 1.0), ("dcc", "prr", "SPLIT", 1.0))
AD = {"EB": "EB-PRS", "KEEP": "Keep", "SPLIT": "Split"}


def oku(yol):
    o = json.loads((yol / "ozet.json").read_text(encoding="utf-8"))
    b, s = o["bantlar"], o["kosular"]["kayip_sirasi"]
    n, f2, tx, dus, guc = o["kosular"]["basari"] + o["kosular"]["kayip"], [], 0, 0, 0
    with gzip.open(yol / "load.tsv.gz", "rt", encoding="utf-8") as f:
        for x in f:
            if x.startswith("AWAR2\t"):
                f2.append(x.rstrip("\n").count("\t") == 3)
            elif x.startswith("RESULT\t"):
                p = int(x.split("\t", 6)[5])
                tx += 1
                dus += p == -1
                guc += p if p != -1 else 0
    return dict(prr=100 * o["prr300"], **{f"b{k}": 100 * b[i][1] / b[i][0] for i, k in enumerate((1, 2, 3, 5))}, tam=100 * o["farkindalik"]["ideal_pay"], tam2=100 * mean(f2) if f2 else float("nan"), cbr=100 * o["merkez_cbr"],
                d10=1e6 * s[9] / n, d19=1e6 * s[18] / n, gec=100 * s[19] / n, dusen=100 * dus / tx, guc=guc / (tx - dus), uretim=o["uretim_SHA256"])


def ga(f, t):
    if any(x != x for x in f):
        return (float("nan"),) * 3
    h = t * stdev(f) / len(f) ** .5
    return mean(f), mean(f) - h, mean(f) + h


def karar(m, a, u, esik):
    return "EB-PRS üstün" if u < 0 else "fark gösterilemedi" if a <= 0 else "üstün" + ("" if m >= esik else ", ama anlamlılık eşiğinin altında")


def main():
    deneme = "--deneme" in sys.argv
    if deneme:                                          # yalnız kod sınaması: EB yerine WSLA99 / S-GUC
        TC, DG, CI = (H / f"{a}/seri" for a in ("trafik-cesit", "dcc-guc", "cift"))
        yer = {"seyrek": (range(871, 876), {"EB": TC / "WSLA99", "KEEP": TC / "KAL", "SPLIT": CI / "KALC"}), "yogun": (range(861, 866), {"EB": TC / "WSLA99", "KEEP": TC / "KAL", "SPLIT": CI / "KALC"}),
               "dcc": (range(801, 806), {"EB": DG / "S-GUC", "KEEP": DG / "KAL-GUC", "SPLIT": CI / "KAL-GUC-C"})}
        V = {o: {k: [oku(Path(f"{p}-{t}")) for t in r] for k, p in q.items()} for o, (r, q) in yer.items()}
    else:
        assert json.loads((D / "denetim.json").read_text(encoding="utf-8"))["gecti"], "denetim geçmedi"
        V = {o: {k: [oku(D / f"{k}{ek}-{t}") for t in r] for k in AD} for o, (_, r, ek) in ORTAM.items()}
    for v in V.values():
        assert all(len({a["uretim"] for a in z}) == 1 for z in zip(*v.values())), "üretim izi farklı"
    fark = lambda o, a, b, x: [p[x] - q[x] for p, q in zip(V[o][a], V[o][b])]
    c, ok = ["# EB-PRS karşılaştırması · tam simülatör, gerçek paket profili", "", "Ön plan: [RAKIP-ON-PLAN.md](../../../../belgeler/RAKIP-ON-PLAN.md). EB-PRS yayımlanan algoritmadan kodlandı, yazarların kodu değildir.", "", "## Birincil (%98,33 aralık)", "",
             "| Ortam | Ölçü | Fark | Aralık | Karar | Tohum farkları |", "|---|---|---:|---|---|---|"], {}
    for o, x, k, esik in ANA:
        f = fark(o, k, "EB", x)
        m, a, u = ga(f, T983)
        ok[f"{o}-{x}"] = karar(m, a, u, esik)
        c.append(f"| {ORTAM[o][0]} | {dict((i, j) for i, j, _ in OLCU)[x]}, {AD[k]} − EB-PRS | {m:+.2f} | [{a:+.2f}, {u:+.2f}] | **{ok[f'{o}-{x}']}** | " + " · ".join(f"{y:+.2f}" for y in f) + " |")
    m, a, u = ga(fark("seyrek", "SPLIT", "EB", "prr"), T983)
    ok["koruma"] = a > -.5
    c += ["", f"Koruma ölçüsü, seyrekte PRR 0–300 m, Split − EB-PRS: {m:+.2f} [{a:+.2f}, {u:+.2f}], {'sağlandı' if a > -.5 else '**sağlanmadı**'} (alt sınır > −0,5)."]
    for o, (ad, _, ek) in ORTAM.items():
        c += ["", f"## {ad}: ortalamalar ve farklar (%95, düzeltilmemiş)", "", "| Ölçü | EB-PRS | Keep | Split | Keep − EB-PRS | Split − EB-PRS | Split − Keep |", "|---|---:|---:|---:|---|---|---|"]
        for x, n, d in OLCU:
            c.append(f"| {n} | " + " | ".join(f"{mean(v[x] for v in V[o][k]):.{d}f}" for k in AD) + " | " + " | ".join("{0:+.{d}f} [{1:+.{d}f}, {2:+.{d}f}]".format(*ga(fark(o, p, q, x), T95), d=d) for p, q in (("KEEP", "EB"), ("SPLIT", "EB"), ("SPLIT", "KEEP"))) + " |")
    metin = re.sub(r"\bnan\b", "yok", "\n".join(c).replace("+nan [+nan, +nan]", "yok"))
    print(("DENEME: EB-PRS sütunu arşivdeki WSLA99 / S-GUC koludur. Gerçek sonuç değildir.\n\n" if deneme else "") + metin)
    if not deneme:
        (D / "rapor.md").write_text(metin + "\n", encoding="utf-8")
        (D / "ozet.json").write_text(json.dumps(dict(karar=ok, kollar=V), indent=1, ensure_ascii=False).replace("NaN", "null") + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

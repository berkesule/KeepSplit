"""Kör kalma kontrolü (KOR91): belgeler/KAL-KONTROL-ON-PROTOKOL.md kuralları. Koşular başlamadan yazıldı.

    python -X utf8 analiz/kal_kontrol.py              beş koşu ve denetim tamamsa raporu yazar
    python -X utf8 analiz/kal_kontrol.py --deneme A4  arşivdeki bir kolu KOR91 yerine koyar, yalnız ekrana yazar
"""
import json
import sys
from pathlib import Path
from statistics import mean, stdev

K = Path(__file__).resolve().parents[1]
ANA, D = K / "sonuclar/hibrit/kal/seri", K / "sonuclar/hibrit/kal-kontrol/seri"
TOHUM, T95, ESIK = (841, 842, 843, 844, 845), 2.776445, 2.0
OLCU = (("prr", "PRR 0–300 m (%)", 2), ("b1", "0–100 m", 2), ("b2", "100–200 m", 2), ("b3", "200–300 m", 2), ("b5", "300–500 m", 2), ("cbr", "Merkez CBR (%)", 2),
        ("d10", "10 kayba ulaşan dizi / milyon", 0), ("d19", "19 kayba ulaşan dizi / milyon", 0), ("uzun", "10+ dizilerin ortalama uzunluğu (mesaj)", 2),
        ("gec", "20. ve sonraki kayıplar (% fırsat)", 3), ("tam", "Tam farkındalık (%)", 2))


def oku(yol):
    o = json.loads((yol / "ozet.json").read_text(encoding="utf-8"))
    b, s = o["bantlar"], o["kosular"]["kayip_sirasi"]
    n = o["kosular"]["basari"] + o["kosular"]["kayip"]
    return dict(prr=100 * o["prr300"], **{f"b{k}": 100 * b[i][1] / b[i][0] for i, k in enumerate((1, 2, 3, 5))}, cbr=100 * o["merkez_cbr"], d10=1e6 * s[9] / n, d19=1e6 * s[18] / n,
                uzun=(9 * s[9] + sum(s[9:])) / s[9], gec=100 * s[19] / n, tam=100 * o["farkindalik"]["ideal_pay"], uretim=o["uretim_SHA256"])


def aralik(f):
    h = T95 * stdev(f) / len(f) ** .5
    return mean(f), mean(f) - h, mean(f) + h


def karar(m, l, h):
    if l > 0 and m >= ESIK:
        return "A", "Raporun katkısı gösterildi: aynı planlanan kalma sıklığında rapora bakmak teslimi artırdı."
    if h < ESIK:
        return "B", "Kazanç çoğunlukla sık kalmaktan geliyor. Makalenin ana iddiası değişmeli."
    return "C", "Belirsiz. Fark ve aralık verilir, kesin cümle kurulmaz."


def main():
    yerine = sys.argv[2] if sys.argv[1:2] == ["--deneme"] else None
    if not yerine:
        den = json.loads((D / "denetim.json").read_text(encoding="utf-8"))
        assert den["gecti"], "denetim geçmedi"
    V = {k: [oku(ANA / f"{k}-{t}") for t in TOHUM] for k in ("WSLA99", "KAL", "KALA4")}
    V["KOR91"] = [oku(ANA / f"{yerine}-{t}" if yerine else D / f"KOR91-{t}") for t in TOHUM]
    for i, t in enumerate(TOHUM):
        assert len({V[k][i]["uretim"] for k in V}) == 1, f"üretim izi farklı: {t}"
    F = {(a, b, o): [x[o] - y[o] for x, y in zip(V[a], V[b])] for a, b in (("KAL", "KOR91"), ("KOR91", "WSLA99"), ("KAL", "WSLA99")) for o, *_ in OLCU}
    f = F["KAL", "KOR91", "prr"]
    m, l, h = aralik(f)
    harf, cumle = karar(m, l, h)
    c = ["# Kör kalma kontrolü · KOR91", "", "Ön plan: [KAL-KONTROL-ON-PROTOKOL.md](../../../../belgeler/KAL-KONTROL-ON-PROTOKOL.md). Beş tohum, DCC kapalı, 193 araç/km. KAL ve WSLA99 arşivden.", "",
         f"**Sonuç {harf}.** {cumle}", "", "## Birincil (%95 aralık)", "", "| Karşılaştırma | Fark | Aralık | Tohum farkları 841–845 |", "|---|---:|---|---|",
         f"| KAL − KOR91 (eşik +{ESIK}) | {m:+.2f} | [{l:+.2f}, {h:+.2f}] | " + " · ".join(f"{x:+.2f}" for x in f) + " |", ""]
    if not yerine:
        n, s, k = (sum(den[str(t)][a] for t in TOHUM) for a in ("karar", "kalma_plani", "kabul"))
        c += [f"KOR91: {n} olağan kararın {s} tanesi kalma planı (%{100 * s / n:.2f}); {k} plan son denetimden geçti (%{100 * k / s:.2f}). KAL: 19.579 karar, 17.868 plan (%91,26).", ""]
    c += ["## Kol ortalamaları", "", "| Ölçü | WSLA99 | KOR91 | KAL | KAL+A4 |", "|---|---:|---:|---:|---:|"]
    c += ["| " + " | ".join([ad] + [f"{mean(v[o] for v in V[k]):.{d}f}" for k in ("WSLA99", "KOR91", "KAL", "KALA4")]) + " |" for o, ad, d in OLCU]
    c += ["", "## İkincil farklar (%95, düzeltilmemiş)", "", "| Ölçü | KOR91 − WSLA99 | KAL − KOR91 |", "|---|---|---|"]
    yaz = lambda x, d: f"{x[0]:+.{d}f} [{x[1]:+.{d}f}, {x[2]:+.{d}f}]"
    c += [f"| {ad} | {yaz(aralik(F['KOR91', 'WSLA99', o]), d)} | {yaz(aralik(F['KAL', 'KOR91', o]), d)} |" for o, ad, d in OLCU]
    if yerine:
        print(f"DENEME: KOR91 yerine {yerine} kullanıldı, gerçek sonuç değildir.\n")
    print("\n".join(c))
    if not yerine:
        (D / "rapor.md").write_text("\n".join(c) + "\n", encoding="utf-8")
        (D / "ozet.json").write_text(json.dumps(dict(karar=harf, birincil=dict(fark=m, alt=l, ust=h, tohum=f), kollar=V,
                                     farklar={f"{a}-{b}-{o}": dict(zip(("fark", "alt", "ust"), aralik(x)), tohum=x) for (a, b, o), x in F.items()}), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

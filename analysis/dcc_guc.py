"""DCC + güç kısma: belgeler/DCC-GUC-ON-PLAN.md kuralları. Koşular başlamadan yazıldı.

    python -X utf8 analiz/dcc_guc.py            denetim tamamsa raporu yazar
    python -X utf8 analiz/dcc_guc.py --deneme   arşivdeki WS ve WSLA kollarıyla kodu sınar, yalnız ekrana yazar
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
D, EK, TOHUM = K / "sonuclar/hibrit/dcc-guc/seri", K / "sonuclar/hibrit/makale1-ek/dcc", range(801, 806)
T975, T95 = 3.495406, 2.776445
OLCU = (*KK.OLCU, ("dusen", "Atılan mesaj (%)", 2), ("hava", "Havaya çıkan mesajın teslimi (%)", 2), ("guc", "Ortalama yayın gücü (dBm)", 2))
FARK = (("KAL-GUC", "S"), ("KAL-GUC", "S-GUC"), ("KAL", "S"), ("S-GUC", "S"), ("KAL-GUC", "KAL"))


def oku(yol):
    r, top, dus, guc, h = KK.oku(yol), 0, 0, [], [0, 0]
    with gzip.open(yol / "load.tsv.gz", "rt", encoding="utf-8") as f:
        for s in f:
            if s.startswith("RESULT\t"):
                v = list(map(int, s.split("\t")[5:15]))            # güç (-1: atıldı), sonra bant başına fırsat, alınan, kaybolan
                top += 1
                if v[0] == -1:
                    dus += 1
                else:
                    guc.append(v[0]); h[0] += v[1] + v[4] + v[7]; h[1] += v[2] + v[5] + v[8]
    r.update(dusen=100 * dus / top, hava=100 * h[1] / h[0], guc=mean(guc))
    return r


def ga(f, t):
    h = t * stdev(f) / len(f) ** .5
    return mean(f), mean(f) - h, mean(f) + h


def main():
    deneme = "--deneme" in sys.argv
    if deneme:
        V = {k: [oku(EK / f"{q}-{t}") for t in TOHUM] for k, q in (("S", "S"), ("KAL", "WSLA"), ("KAL-GUC", "WS"), ("S-GUC", "S"))}
    else:
        assert json.loads((D / "denetim.json").read_text(encoding="utf-8"))["gecti"], "denetim geçmedi"
        V = {"S": [oku(EK / f"S-{t}") for t in TOHUM], **{k: [oku(D / f"{k}-{t}") for t in TOHUM] for k in ("S-GUC", "KAL", "KAL-GUC")}}
    for i, t in enumerate(TOHUM):
        assert len({V[k][i]["uretim"] for k in V}) == 1, f"üretim izi farklı: {t}"
    F = {(a, b, o): [x[o] - y[o] for x, y in zip(V[a], V[b])] for a, b in FARK for o, *_ in OLCU}
    c = ["# DCC açıkken Keep + güç kısma · tam simülatör", "", "Ön plan: [DCC-GUC-ON-PLAN.md](../../../../belgeler/DCC-GUC-ON-PLAN.md). Tohum 801–805, 193 araç/km, ETSI DCC bütün kollarda açık. S arşivden.", "",
         "## Birincil, 0–300 m, üretilen her mesaj için teslim (%97,5 aralık, eşik +2,0)", "", "| Karşılaştırma | Fark | Aralık | Sonuç | Tohum farkları |", "|---|---:|---|---|---|"]
    ok = []
    for a, b in FARK[:2]:
        m, l, h = ga(F[a, b, "prr"], T975)
        ok.append(l > 0 and m >= 2)
        c.append(f"| {a} − {b} | {m:+.2f} | [{l:+.2f}, {h:+.2f}] | **{'sağlandı' if ok[-1] else 'sağlanmadı'}** | " + " · ".join(f"{x:+.2f}" for x in F[a, b, "prr"]) + " |")
    c += ["", "**" + ("DCC sorunu bu yoğunlukta güç kısmayla çözüldü: Keep, aynı desteği alan standardı da geçti." if all(ok) else "Keep + güç standardı geçti, ama aynı desteği alan standarda üstünlüğü gösterilemedi." if ok[0] else
          "Çözüm tam simülatörde doğrulanmadı.") + "**", "", "## Kol ortalamaları", "", "| Ölçü | S | S-GUC | KAL | KAL-GUC |", "|---|---:|---:|---:|---:|"]
    c += ["| " + " | ".join([ad] + [f"{mean(v[o] for v in V[k]):.{d}f}" for k in ("S", "S-GUC", "KAL", "KAL-GUC")]) + " |" for o, ad, d in OLCU]
    c += ["", "## İkincil farklar (%95, düzeltilmemiş)", "", "| Ölçü | " + " | ".join(f"{a} − {b}" for a, b in FARK) + " |", "|---|" + "---|" * len(FARK)]
    c += [f"| {ad} | " + " | ".join("{0:+.{d}f} [{1:+.{d}f}, {2:+.{d}f}]".format(*ga(F[a, b, o], T95), d=d) for a, b in FARK) + " |" for o, ad, d in OLCU]
    print("\n".join((["DENEME: KAL = arşiv WSLA, KAL-GUC = arşiv WS, S-GUC = S. Gerçek sonuç değildir.", ""] if deneme else []) + c))
    if not deneme:
        (D / "rapor.md").write_text("\n".join(c) + "\n", encoding="utf-8")
        (D / "ozet.json").write_text(json.dumps(dict(sonuc=ok, kollar=V, farklar={f"{a}|{b}|{o}": dict(zip(("fark", "alt", "ust"), ga(x, T95)), tohum=x) for (a, b, o), x in F.items()}), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

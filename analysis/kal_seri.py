"""WSLA-Kal beş tohumlu serisi: belgeler/KAL-ON-PROTOKOL.md kuralları. Koşular başlamadan yazıldı."""
import json
from pathlib import Path
from statistics import mean, stdev

K = Path(__file__).resolve().parents[1]
D = K / "sonuclar/hibrit/kal/seri"
TOHUM = (841, 842, 843, 844, 845)
KOL = ("LA99", "WSLA99", "A4", "KAL", "KALA4")
T95, T975 = 2.776445, 3.495406


def oku(k, t):
    o = json.loads((D / f"{k}-{t}/ozet.json").read_text(encoding="utf-8"))
    b, r = o["bantlar"], o["kosular"]
    n = r["basari"] + r["kayip"]
    return dict(prr=100 * o["prr300"], b1=100 * b[0][1] / b[0][0], b2=100 * b[1][1] / b[1][0], b3=100 * b[2][1] / b[2][0],
                b5=100 * b[3][1] / b[3][0], cbr=100 * o["merkez_cbr"], d10=1e6 * r["kayip_sirasi"][9] / n,
                d19=1e6 * r["kayip_sirasi"][18] / n, tam=100 * o["farkindalik"]["ideal_pay"], uretim=o["uretim_SHA256"])


V = {k: [oku(k, t) for t in TOHUM] for k in KOL}
for i, t in enumerate(TOHUM):
    assert len({V[k][i]["uretim"] for k in KOL}) == 1, f"üretim izi farklı: {t}"


def aralik(f, q):
    h = q * stdev(f) / len(f) ** .5
    return mean(f), mean(f) - h, mean(f) + h


def fark(a, b, o="prr"):
    return [x[o] - y[o] for x, y in zip(V[a], V[b])]


cikti = ["# WSLA-Kal serisi · 841–845", "", "Ön protokol: [KAL-ON-PROTOKOL.md](../../../../belgeler/KAL-ON-PROTOKOL.md). DCC kapalı, 193 araç/km.", "",
         "| Kol | PRR 0–300 m | 0–100 | 100–200 | 200–300 | 300–500 | CBR | 10 kayıp / milyon | 19 kayıp / milyon | Tam farkındalık |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
for k in KOL:
    m = {o: mean(v[o] for v in V[k]) for o in ("prr", "b1", "b2", "b3", "b5", "cbr", "d10", "d19", "tam")}
    cikti.append(f"| {k} | {m['prr']:.2f} | {m['b1']:.1f} | {m['b2']:.1f} | {m['b3']:.1f} | {m['b5']:.1f} | {m['cbr']:.1f} | {m['d10']:.0f} | {m['d19']:.0f} | {m['tam']:.1f} |")
cikti += ["", "## Birincil (%97,5 aralık)", "", "| Karşılaştırma | Fark | Aralık | Tohum farkları | Karar |", "|---|---:|---|---|---|"]
kayit = {}
for a, b, esik in (("KAL", "WSLA99", 2.0), ("KALA4", "KAL", 0.5)):
    f = fark(a, b)
    m, l, h = aralik(f, T975)
    karar = "doğrulandı" if l > 0 and m >= esik else "doğrulanmadı"
    kayit[f"{a}-{b}"] = dict(fark=m, alt=l, ust=h, tohum=f, karar=karar)
    cikti.append(f"| {a} − {b} (eşik +{esik}) | {m:+.2f} | [{l:+.2f}, {h:+.2f}] | " + " · ".join(f"{x:+.2f}" for x in f) + f" | **{karar}** |")
cikti += ["", "## İkincil (%95 aralık, keşif)", "", "| Karşılaştırma | Ölçü | Fark | Aralık |", "|---|---|---:|---|"]
for a, b, o in (("KAL", "LA99", "prr"), ("A4", "WSLA99", "prr"), ("KALA4", "WSLA99", "prr"), ("KALA4", "A4", "prr"), ("WSLA99", "LA99", "prr"),
                ("KAL", "WSLA99", "b3"), ("KAL", "WSLA99", "cbr"), ("KALA4", "WSLA99", "cbr"), ("KAL", "WSLA99", "d10"), ("KAL", "WSLA99", "d19"),
                ("KALA4", "KAL", "d10"), ("KAL", "WSLA99", "tam")):
    m, l, h = aralik(fark(a, b, o), T95)
    kayit[f"{a}-{b}-{o}"] = dict(fark=m, alt=l, ust=h)
    cikti.append(f"| {a} − {b} | {o} | {m:+.2f} | [{l:+.2f}, {h:+.2f}] |")
m, l, h = aralik([x - y for x, y in zip(fark("KALA4", "KAL"), fark("A4", "WSLA99"))], T95)
kayit["etkilesim"] = dict(fark=m, alt=l, ust=h)
cikti += [f"| (KALA4 − KAL) − (A4 − WSLA99) | prr | {m:+.2f} | [{l:+.2f}, {h:+.2f}] |", ""]
(D / "rapor.md").write_text("\n".join(cikti), encoding="utf-8")
(D / "ozet.json").write_text(json.dumps(dict(kollar=V, farklar=kayit), indent=1, ensure_ascii=False), encoding="utf-8")
print("\n".join(cikti))

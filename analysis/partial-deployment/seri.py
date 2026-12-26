"""Kısmi yaygınlık serisinin analizi. Koşudan önce yazıldı ve sabitlendi (belgeler/KISMI-YAYGINLIK-ON-PLAN.md). Simülasyon başlatmaz.

    python -B -X utf8 analiz/kismi/seri.py      -> sonuclar/hibrit/kismi/seri/ozet.json ve rapor.md

Göndericiler, SUMO adından türetilen donanım etiketine göre ayrılır (simulasyon/kismi/etiket.py). Etiket üç kolda aynı araçlara gelir,
böylece MIX50'deki donanımsız araçlar ALL-S'teki aynı araçlarla karşılaştırılır. PRR 0-300 m, tohum başına eşlenmiş fark, 4 sd.
"""
import gzip
import hashlib
import importlib.util
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "sonuclar/hibrit/kismi/seri"


def modul(ad, yol):
    s = importlib.util.spec_from_file_location(ad, ROOT / yol)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


E = modul("kismi_etiket", "simulasyon/kismi/etiket.py")
H = modul("rakip_ham", "analiz/rakip/ham_tekrar.py")
ORTAM = {"yogun": range(991, 996), "seyrek": range(1001, 1006)}
KOL = ("ALL-S", "MIX50", "ALL-SPLIT")
ISLER = [(o, k, s) for o, r in ORTAM.items() for k in KOL for s in r]
T_BIRINCIL = H.t_nicel(1 - .05 / 4 / 2, 4)          # dört birincil karşılaştırma, %98,75
T_95 = H.t_nicel(.975, 4)
ESIK = {"P1": ("yogun", "donanimsiz", -.5, None), "P2": ("seyrek", "donanimsiz", -.5, None),
        "P3": ("yogun", "donanimli", 0, 1.0), "P4": ("seyrek", "donanimli", 0, .5)}


def kosu(is_):
    ortam, kol, seed = is_
    d = D / f"{kol}-{seed}"
    for n, h in json.loads((d / "completed.json").read_bytes()).items():
        assert hashlib.sha256((d / n).read_bytes()).hexdigest() == h, (d, n)
    ad, f, a, tam, cbr, kayit = {}, {0: 0, 1: 0}, {0: 0, 1: 0}, {0: [], 1: []}, [], None
    satirlar = []
    with gzip.open(d / "load.tsv.gz", "rt", encoding="utf-8") as g:
        for s in g:
            k, _, kalan = s.rstrip("\n").partition("\t")
            v = kalan.split("\t")
            if k == "PLAN":
                ad[int(v[1])] = v[2]
            elif k in ("RESULT", "AWARE", "CBR", "RUNS"):
                satirlar.append((k, v))
    lab = {n: int(E.donanimli(x, seed)) for n, x in ad.items()}
    for k, v in satirlar:
        if k == "RESULT":
            e = lab[int(v[1])]
            f[e] += sum(int(v[5 + 3 * b]) for b in range(3))
            a[e] += sum(int(v[6 + 3 * b]) for b in range(3))
        elif k == "AWARE":
            tam[lab[int(v[1])]].append(v[2] == v[3])
        elif k == "CBR" and 6 <= float(v[0]) < 21 and 625 <= float(v[2]) < 1125:
            cbr.append(float(v[3]))
        elif k == "RUNS":
            kayit = list(map(int, v[1:]))
    n = f[0] + f[1]
    return dict(ortam=ortam, kol=kol, tohum=seed, prr_donanimsiz=100 * a[0] / f[0], prr_donanimli=100 * a[1] / f[1], prr=100 * (a[0] + a[1]) / n,
                tam=100 * mean(tam[0] + tam[1]), tam_donanimsiz=100 * mean(tam[0]), tam_donanimli=100 * mean(tam[1]), cbr=100 * mean(cbr),
                d10=1e6 * kayit[11] / n, donanimli_pay=sum(lab.values()) / len(lab), firsat_donanimsiz=f[0], firsat_donanimli=f[1])


def fark(V, ortam, a, b, olcu, t):
    x = [V[ortam, a, s][olcu] - V[ortam, b, s][olcu] for s in ORTAM[ortam]]
    m, lo, hi = H.aralik(x, t)
    return dict(fark=m, alt=lo, ust=hi, tohum=x)


def main():
    assert json.loads((D / "denetim.json").read_text(encoding="utf-8"))["gecti"]
    with ProcessPoolExecutor(6) as ex:
        R = list(ex.map(kosu, ISLER))
    V = {(r["ortam"], r["kol"], r["tohum"]): r for r in R}
    birincil = {}
    for p, (o, grup, alt, ort) in ESIK.items():
        c = fark(V, o, "MIX50", "ALL-S", "prr_" + grup, T_BIRINCIL)
        c["gecti"] = c["alt"] > alt and (ort is None or c["fark"] >= ort)
        c["olcut"] = f"alt sınır > {alt}" + (f" ve ortalama >= {ort}" if ort is not None else "")
        birincil[p] = dict(ortam=o, grup=grup, **c)
    ikincil = {}
    for o in ORTAM:
        for ad, a, b, olcu in (("tam farkındalık, MIX50 − ALL-S", "MIX50", "ALL-S", "tam"), ("tam farkındalık, ALL-SPLIT − MIX50", "ALL-SPLIT", "MIX50", "tam"),
                               ("donanımlı PRR, ALL-SPLIT − MIX50", "ALL-SPLIT", "MIX50", "prr_donanimli"),
                               ("donanımsız alıcının tam farkındalığı, MIX50 − ALL-S", "MIX50", "ALL-S", "tam_donanimsiz"),
                               ("CBR, MIX50 − ALL-S", "MIX50", "ALL-S", "cbr"), ("10 kayba ulaşan dizi, MIX50 − ALL-S", "MIX50", "ALL-S", "d10")):
            ikincil[f"{o}: {ad}"] = fark(V, o, a, b, olcu, T_95)
    ort = {f"{o}/{k}": {m: mean(V[o, k, s][m] for s in ORTAM[o]) for m in ("prr", "prr_donanimsiz", "prr_donanimli", "tam", "tam_donanimsiz", "tam_donanimli", "cbr", "d10", "donanimli_pay")}
           for o in ORTAM for k in KOL}
    sonuc = dict(t_birincil=T_BIRINCIL, t_95=T_95, birincil=birincil, ikincil=ikincil, ortalama=ort, kosular=R)
    (D / "ozet.json").write_text(json.dumps(sonuc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    sat = ["# Kısmi yaygınlık serisi · sonuç", "", "Otomatik üretildi (`analiz/kismi/seri.py`). Ön plan: `belgeler/KISMI-YAYGINLIK-ON-PLAN.md`.", "",
           "## Birincil (%98,75, 4 sd)", "", "| | Ortam | Göndericiler | MIX50 − ALL-S (puan) | Aralık | Ölçüt | Sonuç |", "|---|---|---|---:|---|---|---|"]
    for p, c in birincil.items():
        sat.append(f"| {p} | {c['ortam']} | {c['grup']} | {c['fark']:+.2f} | [{c['alt']:+.2f}, {c['ust']:+.2f}] | {c['olcut']} | {'geçti' if c['gecti'] else 'geçmedi'} |")
    sat += ["", "Alt sınır −0,5'in üstündeyse \"0,5 puandan büyük zarar dışlandı\" denir, \"zarar yok\" denmez.", "", "## İkincil (%95, düzeltmesiz)", "",
            "| Karşılaştırma | Fark | Aralık |", "|---|---:|---|"]
    sat += [f"| {k} | {c['fark']:+.2f} | [{c['alt']:+.2f}, {c['ust']:+.2f}] |" for k, c in ikincil.items()]
    sat += ["", "## Ortalamalar", "", "| Ortam / kol | PRR | donanımsız | donanımlı | tam farkındalık | CBR | 10+ dizi/10⁶ | donanımlı payı |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    sat += [f"| {k} | {v['prr']:.2f} | {v['prr_donanimsiz']:.2f} | {v['prr_donanimli']:.2f} | {v['tam']:.2f} | {v['cbr']:.2f} | {v['d10']:.0f} | {v['donanimli_pay']:.3f} |" for k, v in ort.items()]
    (D / "rapor.md").write_text("\n".join(sat) + "\n", encoding="utf-8")
    print("\n".join(sat))


if __name__ == "__main__":
    main()

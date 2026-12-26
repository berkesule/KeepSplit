"""Üç kısa kuram sonucu ve arşivle karşılaştırması. Simülasyon açmaz, hiçbir parametre veriye uydurulmaz.

1. Aynı anda gönderen yakın çift bırakmayan bir düzen hangi yoğunluğa kadar VAR? (aralık çizgesi boyaması)
2. Çakışmasız bir düzen ETSI'nin %80 doluluk sınırına hangi yoğunlukta varır? Güç bunu nasıl taşır?
3. Yer değiştirme hızı, "bütün pencere boyunca aynı dilimde" kalma olasılığını ne kadar açıklıyor?

    python -B -X utf8 analiz/rakip/kuram.py
"""
import gzip
import json
import re
from collections import defaultdict
from math import log10
from pathlib import Path
from statistics import mean

K = Path(__file__).resolve().parents[2]
H, OUT = K / "sonuclar/hibrit", K / "sonuclar/hibrit/rakip/hazirlik"
DILIM, YER, MENZIL = 100, 200, 0.300            # RRI başına dilim, dilim x yarı, km


def kayip(d):                                    # WINNER+ B1 LOS, simülatördeki dallar (m -> dB)
    fc, dbp = 5.91, 177.3
    a = 22.7 * log10(d) + 27 + 20 * log10(fc) if d < dbp else 40 * log10(d) + 7.56 - 34.6 * log10(1.5) + 2.7 * log10(fc)
    return max(a, 20 * log10(d) + 46.4 + 20 * log10(fc / 5))


def uzaklik(L):                                  # ortanca kaybın L dB olduğu uzaklık, m
    a, b = 3.0, 5000.0
    for _ in range(80):
        o = (a + b) / 2
        a, b = (o, b) if kayip(o) < L else (a, o)
    return a


def algilama(P, esik=-94.0):
    """Alt kanal başına S-RSSI eşiğin üstünde kalan uzaklık (km). Güç iki alt kanala eşit bölünür."""
    return uzaklik(P - 10 * log10(2) - esik) / 1000


def kritik(P, sinir=.8):
    """Hiç üst üste binme yokken doluluğun sınıra vardığı araç/km. rho * 2R / YER = sinir."""
    return sinir * YER / (2 * algilama(P))


def degisim(yol, t0=6000, t1=21000):
    """Merkezdeki araçların saniyedeki ortalama dilim değiştirme sayısı (HTX)."""
    son, say, sure, kon = {}, 0, 0.0, {}
    with gzip.open(yol, "rt") as f:
        for s in f:
            v = s.split("\t", 4)
            if v[0] == "CBR":
                kon[v[2]] = float(v[3])
            elif v[0] == "HTX":
                t = round(float(v[1]) * 1000)
                n = v[2]
                if t0 <= t < t1 and 625 <= kon.get(n, 0) < 1125 and n in son and t - son[n] < 400:
                    say += (t - son[n]) % 100 != 0
                    sure += (t - son[n]) / 1000
                son[n] = t
    return say / sure


def main():
    o = {}
    print("== 1. Var olma sınırı")
    ust = DILIM / MENZIL
    print(f"300 m içinde ortak dilim bırakmayan atama, her 300 m'lik pencerede en çok {DILIM} araç varsa vardır (aralık çizgesi: renk sayısı = en büyük klik).")
    print(f"Eşit yoğunlukta sınır {ust:.0f} araç/km. 193 araç/km'de pencere başına {193 * MENZIL:.0f} araç düşer, yani atama VAR.")
    o["var_olma_arac_km"] = ust
    for r in (118, 193):
        m = r * 2 * MENZIL
        print(f"  {r}/km: çevrede {m:.0f} araç. Rastgele dilim seçiminde ortak dilimli komşusu olmayan araç payı {100 * (1 - 1 / DILIM) ** (m - 1):.1f}%")

    print("\n== 2. Doluluk sınırı (üst üste binme yokken, %80, -94 dBm)")
    for P in (23, 20, 17, 14):
        print(f"  {P} dBm: algılama {1000 * algilama(P):.0f} m, kritik yoğunluk {kritik(P):.0f} araç/km")
    o["kritik"] = {P: kritik(P) for P in (23, 20, 17, 14)}
    tar = (H / "dcc-analiz/tarama.txt").read_text(encoding="utf-8")
    print("  Hızlı model, DCC kapalı, %80'i aşan merkez ölçüm payı (%), 23 dBm:")
    asan = {}
    for b in re.split(r"^== ", tar, flags=re.M)[1:]:
        r = int(b.split()[0])
        asan[r] = {m[1]: float(m[2]) for m in re.finditer(r"^(Keep|Keep\+A4|EB-PRS|S|WSLA99)\s+(?:[\d.]+\s+){5}([\d.]+)", b, re.M)}
        print(f"    {r:>4}/km", {k: asan[r].get(k) for k in ("S", "WSLA99", "EB-PRS", "Keep")})
    o["hizli_model_asan"] = asan
    sin = (H / "dcc-analiz/sinama.txt").read_text(encoding="utf-8")
    dus = {int(b.split()[0]): float(re.search(r"^Keep\+GÜÇ\s+(?:[\d.]+\s+){6}([\d.]+)", b, re.M)[1]) for b in re.split(r"^== ", sin, flags=re.M)[1:]}
    print("  Hızlı model, Keep + güç (en az 14 dBm), atılan mesaj (%):", dus)
    o["hizli_model_atilan_guclu"] = dus

    print("  Tam simülatör arşivi, DCC kapalı, -92 dBm (simülatörün kendi tanımı): üst üste binme yokken beklenen doluluk ve ölçülen")
    oz = json.loads((H / "trafik-cesit/seri/ozet.json").read_text(encoding="utf-8"))
    ci = json.loads((H / "cift/seri/ozet.json").read_text(encoding="utf-8"))["kollar"]
    R92 = algilama(23, -92.0)
    o["tam_simulator_doluluk"] = {}
    for g in ("seyrek", "yogun"):
        for i in range(5):
            rho = oz[g]["kollar"]["KAL"][i]["yogunluk"]
            t = 100 * min(1, rho * 2 * R92 / YER)
            q = {k: round(ci[g][k][i]["cbr"], 1) for k in ("WSLA99", "KAL", "KALC")}
            o["tam_simulator_doluluk"][f"{g}-{i + 1}"] = dict(arac_km=rho, beklenen=t, **q)
            print(f"    {g:6s} {rho:5.1f}/km  beklenen {t:5.1f}%  ölçülen {q}")

    print("\n== 3. Yer değiştirme hızı ve pencere boyu ortak dilim (B)")
    ref = defaultdict(list)
    import csv
    for r in csv.DictReader((OUT / "zaman-cakismasi-referans.csv").open()):
        if (r["radius"], r["guard"]) == ("290", "10"):
            ref[r["panel"], r["arm"]].append(100 * int(r["blocked"]) / int(r["samples"]))
    yogunluk = {"sparse": 118, "dense": 193}
    for g, bas in (("sparse", 871), ("dense", 861)):
        for a in ("WSLA99", "KAL"):
            h = mean(degisim(H / f"trafik-cesit/seri/{a}-{t}/load.tsv.gz") for t in range(bas, bas + 5))
            kal = 2.718281828 ** (-2 * h)        # iki araç da 1 s boyunca yer değiştirmedi (Poisson)
            m = yogunluk[g] * 2 * .290 - 1
            tah = 100 * (1 - (1 - kal / DILIM) ** m)
            print(f"  {g:6s} {a:6s} değişim {h:.3f}/s, 1 s birlikte kalma {kal:.3f}, B tahmini {tah:.1f}%, arşiv {mean(ref[g, a]):.1f}%")
            o[f"B_{g}_{a}"] = dict(degisim=h, tahmin=tah, arsiv=mean(ref[g, a]))
    (OUT / "kuram.json").write_text(json.dumps(o, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

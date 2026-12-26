"""Bir koşunun sıkıştırılmış olay kaydından özet çıkar. Hem işçi hem rapor kullanır."""
import gzip
import hashlib
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

KOLLAR = ("S", "WS", "LA", "WSLA", "H", "D")


def merkez(x, uzunluk=1500):
    return 625 <= x < 125 + uzunluk - 500


def ozet(klasor, kol):
    klasor = Path(klasor)
    giris, cikis, plan, saat = {}, {}, {}, {}
    cbr = []
    bant = [[0, 0, 0] for _ in range(4)]
    mesaj = 0
    kosular = None
    farkindalik = []
    secim = Counter()
    ackev = 0
    laev = Counter()
    csrn = Counter()
    pad = None
    acik = {}
    rx = tx = 0
    tetik_kosul = Counter()
    with gzip.open(klasor / "load.tsv.gz", "rt") as f:
        for satir in f:
            v = satir.split("\t")
            etiket, t, me = v[0], round(float(v[1]) * 1000), int(v[2])
            if etiket == "IN":
                giris[me] = t
            elif etiket == "OUT":
                cikis[me] = t
            elif etiket == "PLAN":
                plan[me] = (v[3], int(v[4]), int(v[5]))
            elif etiket == "CLOCK":
                saat[me] = (int(v[3]), v[4].strip())
            elif etiket == "CBR":
                x, c = float(v[3]), float(v[4])
                if 6000 <= t < 21000 and merkez(x):
                    cbr.append(c)
            elif etiket == "RESULT":
                mesaj += 1
                for b in range(4):
                    for i in range(3):
                        bant[b][i] += int(v[6 + 3 * b + i])
            elif etiket == "RUNS":
                sayi = list(map(int, v[2:]))
                kosular = dict(basari=sayi[0], kayip=sayi[1], kayip_sirasi=sayi[2:22], kapanan_kosu=sayi[22:42])
            elif etiket == "AWARE":
                farkindalik.append((int(v[3]), int(v[4])))
            elif etiket == "RESEL":
                secim[v[3]] += 1
            elif etiket == "ACKEV":
                ackev += 1
                r, a = int(v[5]), int(v[6])
                if r >= 5:
                    tetik_kosul["degerlendirilebilir"] += 1
                    tetik_kosul["oran_alti"] += a < 0.6 * r
            elif etiket == "LAEV":
                laev["plan"] += 1
                laev["gecerli"] += int(v[4])
                laev["tut"] += int(v[5])
                laev["erken"] += int(v[6])
            elif etiket == "CSRN":
                csrn["cagri"] += 1
                csrn["sifir_demet"] += int(v[6])
                csrn["sifir_iceren_cagri"] += int(v[6]) > 0
                ls = int(v[7])
                csrn["la_silinen"] += max(0, ls)
                csrn["la_bos_kalan"] += ls < 0
            elif etiket == "PAD":
                pad = dict(tbs=int(v[3]), mac_bayt=int(v[4]), pencere=int(v[5]))
            elif etiket == "ACIK":
                acik[me] = dict(dis=v[3], sinif=int(v[4]), acik=float(v[5]), tur=int(v[6]))
            elif etiket == "RXLOG":
                rx += 1
            elif etiket == "TXLOG":
                tx += 1
    assert set(giris) == set(cikis) == set(plan) == set(saat) and giris
    uretim = hashlib.sha256(json.dumps(sorted((plan[k], saat[k]) for k in plan),
                                       separators=(",", ":")).encode()).hexdigest()
    son = dict(kol=kol, arac=len(plan), uretim_SHA256=uretim, uretilen=sum(r[0] for r in saat.values()),
               merkez_cbr=statistics.mean(cbr), cbr_ornek=len(cbr), mesaj=mesaj, bantlar=bant,
               prr300=sum(b[1] for b in bant[:3]) / sum(b[0] for b in bant[:3]) if mesaj else None,
               secim=dict(secim), csrn=dict(csrn))
    if kol in ("S", "WS", "LA", "WSLA"):
        B = sum(b for b, _ in farkindalik)
        son.update(kosular=kosular, pad=pad, ackev=ackev, tetik_kosul=dict(tetik_kosul), laev=dict(laev),
                   farkindalik=dict(ornek=len(farkindalik),
                                    ortalama=statistics.mean(a / b for b, a in farkindalik if b),
                                    ideal_pay=sum(a == b for b, a in farkindalik if b) / sum(1 for b, _ in farkindalik if b),
                                    toplam_oran=sum(a for _, a in farkindalik) / B))
    else:
        son.update(rxlog=rx, txlog=tx, acik_etiket=len([a for a in acik.values() if a["sinif"] >= 0]),
                   acik_sinif=dict(Counter(a["sinif"] for a in acik.values())))
    return son


if __name__ == "__main__":
    print(json.dumps(ozet(sys.argv[1], sys.argv[2]), indent=2, ensure_ascii=False))

"""Teknik kapı: kısa koşuların kararlarını ham kayıttan bağımsız sayar. PRR'ye bakmaz.

1. REF (anahtarlar kapalı), arşivdeki dizi-2/WSLA-801 kaydının başıyla satır satır aynı olmalı.
2. Bütün kolların CAM üretim anları aynı olmalı.
3. T2=99: hiçbir yeni seçim 98 ms'den sonraya düşmemeli.
4. Kal: karar = ACKEV satırlarındaki raporlarla uyumlu, %95 kuralı doğru, 'kal' diyen araç aynı yuvada yayınlıyor.
5. A4: seçilen aday dört çekilişin en temizi, 'boş' ve 'bırakıldı' etiketleri gerçek yayınlarla (HTX) uyumlu.
"""
import gzip
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KISA = ROOT / "sonuclar/hibrit/kal" / (sys.argv[1] if len(sys.argv) > 1 and __name__ == "__main__" else "kisa")
TOHUM = int(sys.argv[2]) if len(sys.argv) > 2 and __name__ == "__main__" else 801
ARSIV = ROOT / "sonuclar/hibrit/dizi-2/WSLA-801/load.tsv.gz"
SON = 3990 if KISA.name == "kisa" else 21990   # ms. Kapanış satırları karşılaştırılmaz.


def ms(x):
    return round(float(x) * 1000)


def satirlar(yol, son=SON):
    with gzip.open(yol, "rt") as f:
        for s in f:
            e, z = s.split("\t", 2)[:2]
            if ms(z) > son:
                break
            yield s.rstrip("\n")


def uretim(kol):
    """Araç -> (SUMO kimliği, faz, üretilen CAM sayısı, üretim anlarının özeti). Kapanış satırları dahil."""
    d = defaultdict(list)
    for s in satirlar(KISA / f"{kol}-{TOHUM}/load.tsv.gz", 10**9):
        v = s.split("\t")
        if v[0] in ("PLAN", "CLOCK"):
            d[int(v[2])].append((v[0], *v[3:]))
    return dict(d)


def incele(kol):
    c, hata = Counter(), []
    ackev, htx, yuva, kal, duyuru, basi = {}, defaultdict(list), {}, {}, {}, {}
    dort = []
    for s in satirlar(KISA / f"{kol}-{TOHUM}/load.tsv.gz"):
        v = s.split("\t")
        e, t, n = v[0], ms(v[1]), int(v[2])
        if e == "ACKEV":
            ackev[n, int(v[3])] = (int(v[7]), int(v[8]), t)
        elif e == "HTX":
            htx[t, int(v[3])].append((n, int(v[4])))
            if n in kal and t >= kal[n][0]:
                bekle, kanal = kal.pop(n)
                c["kal_yayin_dogru" if (t, int(v[3])) == (bekle, kanal) else "kal_baska_yuva"] += 1
        elif e == "RESEL":
            tur, g = v[3], int(v[4])
            c["resel_" + tur.split("+")[-1]] += 1
            if tur == "ilk" or tur.endswith("la_geri") or "+" not in tur:
                c["yeni_secim"] += 1
                if g - t > 98:
                    c["gec_yuva"] += 1
            if tur.endswith("la_geri"):
                kal.pop(n, None)
        elif e == "LAEV" and v[3] == "plan":
            if v[4] == "1" and v[5] == "0":
                c["plan"] += 1
                if int(v[7]) - t - 100 > 98:
                    c["gec_yuva"] += 1
        elif e == "KALEV":
            son, gb, kan, r1, a1, r2, a2, yeter, tut = map(int, v[3:12])
            c["kal_karar"] += 1
            c["kal_tut"] += tut
            c["kal_rapor_az"] += not yeter
            if yeter != (r1 + r2 >= 5) or (yeter and tut != (a1 + a2 >= .95 * (r1 + r2))):
                hata.append(("kural", s))
            if son - 200 >= gb:
                if (n, son - 200) not in ackev:
                    hata.append(("ackev yok", s))
                else:
                    # ACKEV, yayından tam 100-102 ms sonra yazıldıysa aynı anda yola çıkmış son raporlar henüz
                    # sayılmamıştır (yayın tx+100'de, alım 1-2 ms sonra). Kal daha geç okuduğu için yalnız artabilir.
                    r0, a0, yazildi = ackev[n, son - 200]
                    if (r0, a0) == (r2, a2):
                        c["kal_ackev_es"] += 1
                    # Üst sınır: kalan her gönderim ms'sinde (tx+100'e kadar) en çok iki çözülen CAM vardır, yazım
                    # ms'sinden bir önceki ms de henüz işlenmemiştir. 100 ms'de en çok 4, 101 ms'de en çok 2.
                    elif 0 <= a2 - a0 <= r2 - r0 <= 2 * max(0, 102 - (yazildi - (son - 200))):
                        c["kal_ackev_gec_rapor"] += 1
                    else:
                        hata.append(("ackev farklı", s, ackev[n, son - 200]))
            if tut:
                kal[n] = (son + 100, kan)
        elif e == "DORTLU":
            dort.append((t, n, v))
    for t, n, v in dort:
        x = v[4:-2]
        cek = [(int(x[i]), int(x[i + 1]), int(x[i + 2]), float(x[i + 3])) for i in range(0, len(x), 4)]
        sec = (int(v[-2]), int(v[-1]))
        c["dort_karar"] += 1
        eniyi = min(range(len(cek)), key=lambda i: (cek[i][3], i))
        if len(cek) != 4 or cek[eniyi][:2] != sec:
            hata.append(("en iyi değil", v))
        c["dort_degisti"] += sec != cek[0][:2]
        for k, kan, tur, _ in cek:
            an = t + k - 101
            orada = htx.get((an, kan), [])
            baska = [q for q in orada if q[0] != n]
            kendi = any(q[0] == n for ch in (0, 2) for q in htx.get((an, ch), []))
            c[f"tur{tur}"] += 1
            if kendi and tur != 0:
                hata.append(("kendi yuvası", t, n, k, tur))
            if tur == 1 and not any(q[1] == 0 for q in baska):
                hata.append(("bırakıldı ama kimse bırakmamış", t, n, k))
            if tur == 2 and baska:
                c["bos_ama_uzakta_yayin"] += 1
            if tur == 3 and not baska:
                hata.append(("ölçüldü ama yayın yok", t, n, k))
    return dict(sayac=dict(sorted(c.items())), hata_sayisi=len(hata), ornek=[str(h)[:300] for h in hata[:5]]), uretim(kol)


def arsivle_karsilastir():
    if TOHUM != 801:
        return None, 0, None
    a, b, say = satirlar(ARSIV), satirlar(KISA / "REF-801/load.tsv.gz"), 0
    while True:
        x, y = next(a, None), next(b, None)
        if x != y:
            return False, say, (say, x, y)
        if x is None:
            return True, say, None
        say += 1


def main():
    esit, say, ilk = arsivle_karsilastir()
    kollar = [k for k in ("REF", "WSLA99", "A4", "KAL", "KALA4", "LA99") if k != "REF" or TOHUM == 801]
    r = dict(ref_arsivle_ayni=esit, ref_satir=say, ilk_fark=ilk, kollar={})
    cam0 = None
    for kol in kollar:
        o, cam = incele(kol)
        cam0 = cam0 or cam
        o["cam_ayni"] = cam == cam0
        s = o["sayac"]
        o["gecti"] = o["hata_sayisi"] == 0 and o["cam_ayni"] and (kol == "REF" or s.get("gec_yuva", 0) == 0) \
            and s.get("kal_baska_yuva", 0) == 0 and (("KAL" in kol) == (s.get("kal_karar", 0) > 0)) \
            and (("A4" in kol) == (s.get("dort_karar", 0) > 0))
        r["kollar"][kol] = o
    r["model"] = json.loads((KISA / f"KAL-{TOHUM}/girdiler.json").read_text())["model"]
    r["gecti"] = esit is not False and all(o["gecti"] for o in r["kollar"].values())
    (KISA / ("kapi.json" if TOHUM == 801 else f"kapi-{TOHUM}.json")).write_text(json.dumps(r, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(r, indent=1, ensure_ascii=False))
    sys.exit(not r["gecti"])


if __name__ == "__main__":
    main()

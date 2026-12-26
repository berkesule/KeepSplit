"""Trafik çeşitliliği serisinde ve ana seride (841-845) uzun kayıp dizilerinin nedeni: iki araç aynı anda mı gönderiyor (yarım çift yön), yoksa girişim mi?

Ön planda yoktur, keşif amaçlıdır. Yalnız arşivi yeniden oynatır (analiz/makale1_ikiz), simülasyon başlatmaz.
Yazar: sonuclar/hibrit/trafik-cesit/uzun-kayip.json
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean

import numpy as np

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "analiz/makale1_ikiz"))
from oynat import K, Iz, oynat  # noqa: E402

T = {"ana": (range(841, 846), ("WSLA99", "KAL", "KALA4")), "yogun": (range(861, 866), ("WSLA99", "KAL")), "seyrek": (range(871, 876), ("WSLA99", "KAL"))}


def kos(a):
    kol, toh = a
    d = K / f"{'kal' if toh < 860 else 'trafik-cesit'}/seri/{kol}-{toh}"
    iz = Iz(d)
    dizi, firsat, kayip, son = {}, 0, 0, []          # (verici, alıcı) → [uzunluk, yarım çift yön kaybı, mesafe toplamı, son zaman]
    sayac = dict(kayip=0, hd=0)

    def kapat(key):
        L = dizi.pop(key)
        son.append((L[0], L[1], L[2] / L[0], key))

    def det(t, k, ti, tc, x, dd, lin, ok, sok, alici, b, ban, sd, td):
        nonlocal firsat
        i = ti[k]
        if not (625 <= x[i] < 1125 and t >= 6000):
            return
        m = b & (ban <= 2)
        firsat += int(m.sum())
        kb = m & ~(ok[k] & alici)
        for j in np.flatnonzero(kb):
            L = dizi.setdefault((int(i), int(j)), [0, 0, 0.0, t])
            if t - L[3] > 1000:                       # arada gözlem yoksa yeni dizi
                kapat((int(i), int(j))); L = dizi.setdefault((int(i), int(j)), [0, 0, 0.0, t])
            L[0] += 1; L[1] += int(not alici[j]); L[2] += float(dd[k][j]); L[3] = t
            sayac["kayip"] += 1; sayac["hd"] += int(not alici[j])
        for j in [j for (q, j) in dizi if q == i and not kb[j]]:
            kapat((int(i), j))

    oynat(iz, tohum=toh, t0=1000, detay=det, merkez=False)
    for key in list(dizi):
        kapat(key)
    uzun = [s for s in son if s[0] >= 20]
    n = sum(s[0] for s in uzun)
    cift = {s[3] for s in uzun}
    ger = json.loads((d / "ozet.json").read_text(encoding="utf-8"))
    return kol, toh, dict(prr_sapma=100 * (1 - sayac["kayip"] / firsat) - 100 * ger["prr300"], hd=100 * sayac["hd"] / firsat, diger=100 * (sayac["kayip"] - sayac["hd"]) / firsat,
                          uzun_dizi=len(uzun), uzun_kayip=100 * n / firsat, uzun_hd_pay=100 * sum(s[1] for s in uzun) / max(n, 1),
                          uzun_uzunluk=n / max(len(uzun), 1), uzun_karsilikli=100 * mean((b, a) in cift for a, b in cift) if cift else 0.0,
                          uzun_mesafe=sum(s[0] * s[2] for s in uzun) / max(n, 1))


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex:
        H = {f"{k}-{t}": o for k, t, o in ex.map(kos, [(k, t) for g, kol in T.values() for k in kol for t in g])}
    (K / "trafik-cesit/uzun-kayip.json").write_text(json.dumps(H, indent=1) + "\n", encoding="utf-8")
    for ad, (g, kol) in T.items():
        for k in kol:
            print(ad, k, {a: round(mean(H[f"{k}-{t}"][a] for t in g), 3) for a in H["KAL-871"]}, "en büyük sapma", round(max(abs(H[f"{k}-{t}"]["prr_sapma"]) for t in g), 3))
            print("   20+ dizilerdeki kayıpların yarım çift yön payı, tohumlar:", [round(H[f"{k}-{t}"]["uzun_hd_pay"], 1) for t in g])

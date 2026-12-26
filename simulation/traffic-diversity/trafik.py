"""Rastgele araç dizilişleri: araç araları ve hızlar her dizilişte farklı. Aynı tohum her kolda aynı dosyayı verir.

    python3 trafik.py <tohum> <yogun|seyrek>     rota dosyasını ekrana özetler, simülasyon açmaz
"""
import random
import sys
import xml.etree.ElementTree as ET
from statistics import mean, stdev

UZUNLUK = 1500
ARAC = {"yogun": (48, 49), "seyrek": (29, 30)}        # şerit başına başlangıç aracı (sırayla)
SERIT_HIZ = (15.0, 16.7, 18.4)                         # m/s, sağdan sola. Ortalama eski trafikle aynı: 16.7
HIZ_SAPMA, TAU, BOY, ARALIK = .08, .6, 4.0, 2.5
YON = (("LS", "LSRE", "RE"), ("RS", "RSLE", "LE"))


def sinif(tohum):
    return {86: "yogun", 87: "seyrek"}[tohum // 10]


def serit(rng, n, hiz, sure):
    """Öndekinden arkadakine (x, istenen hız, başlangıç hızı). x < 0: yola sonradan giren araç."""
    ort = UZUNLUK / n
    enaz = BOY + ARALIK + TAU * hiz + 1.0
    assert ort > enaz
    araclar, x, on = [], UZUNLUK - rng.random() * ort, None
    while x > -(hiz * 1.3 * sure + 100):
        istek = hiz * min(1.25, max(.75, rng.gauss(1, HIZ_SAPMA)))
        v = istek if on is None else min(istek, on[2] + max(0.0, on[0] - x - enaz) / 8)      # öndekine çarpmayacak başlangıç hızı
        on = (x, istek, v)
        araclar.append(on)
        x -= enaz + rng.expovariate(1 / (ort - enaz))
    return araclar


def yaz(road, tohum, sure):
    rng, kok, arac = random.Random(f"trafik-{tohum}"), ET.Element("routes"), []
    n = ARAC[sinif(tohum)]
    for yon, kenar in enumerate(YON):
        for j in range(3):
            ET.SubElement(kok, "route", id=f"r{yon}_{j}", edges=" ".join(kenar[j:]))
        for s in range(3):
            for i, (x, istek, v) in enumerate(serit(rng, n[(3 * yon + s) % 2], SERIT_HIZ[s], sure)):
                if x >= BOY:
                    j = min(2, int(x // 500))
                    arac.append((0.0, f"start_{yon}_{s}_{i}", istek, v, f"r{yon}_{j}", s, f"{min(x - 500 * j, 499.9):.3f}"))
                else:
                    t = (BOY - x) / v
                    if t < sure:
                        arac.append((t, f"in_{yon}_{s}_{i}", istek, v, f"r{yon}_0", s, "base"))
    for t, ad, istek, *_ in arac:
        ET.SubElement(kok, "vType", id=f"t_{ad}", vClass="passenger", length=str(BOY), accel="2.6", decel="4.5", minGap=str(ARALIK), tau=str(TAU),
                      maxSpeed=f"{istek:.3f}", speedFactor="1", speedDev="0")
    for t, ad, istek, v, rota, s, yer in sorted(arac, key=lambda a: a[0]):
        ET.SubElement(kok, "vehicle", id=ad, type=f"t_{ad}", depart=f"{t:.3f}", departSpeed=f"{v:.3f}", route=rota, departLane=str(s), departPos=yer)
    ET.ElementTree(kok).write(road / "highway.rou.xml", encoding="utf-8", xml_declaration=True)
    ET.ElementTree(ET.Element("additional")).write(road / "rerouters.add.xml")
    return arac


if __name__ == "__main__":
    from pathlib import Path
    a = yaz(Path(sys.argv[2]), int(sys.argv[1]), 22)
    b = [x for x in a if x[0] == 0]
    print(sys.argv[1], sinif(int(sys.argv[1])), "başlangıç", len(b), "sonradan", len(a) - len(b), "hız", round(mean(x[2] for x in a), 2), "±", round(stdev(x[2] for x in a), 2))

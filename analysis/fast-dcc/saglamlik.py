"""Sağlamlık: tek sıçrama, uzun yol (3,5 km), düzensiz sinyal (sigma 6 dB), SAE hız kuralı. Keşif izleri 1-4."""
import lab
from lab import *
D = " dcc 1 guckon 1"
YAYIN, AYARLI = D + " pay 1", D + " pay 1 umin .6 umax .8 pmin 14"
Y = ("prr", "b3", "hava", "dusen", "atlanan", "cbr", "asan", "guc", "yas", "y300", "y1000")


def uzun_iz(d, i):
    """Ölçülen 500 m aynı, yolun iki yanına 1'er km eklenir. Başka bir tohum kümesi."""
    p = C / f"girdi/u{d}-{i}.txt"
    if not p.exists():
        ran, dx, v_ = random.Random(97000000 + 1000 * d + i), 6000 / d, []
        for y, v in ((-10, 16.7), (-6, 16.7), (-2, 16.7), (10, -16.7), (6, -16.7), (2, -16.7)):
            x = -1600 + ran.uniform(0, dx)
            while x < 3400:
                a, b = sorted(((-875 - x) * 1000 / v, (2625 - x) * 1000 / v))
                a, b = int(max(100, a)), int(b)
                if a < 22000 and b > 200:
                    v_.append(f"{len(v_) + 1} {x:.4f} {v / 1000:.7f} {y} {a} {b} {a + ran.randrange(100)}")
                x += dx
        p.write_text("\n".join(v_) + "\n", newline="\n")
    return p


if __name__ == "__main__":
    for d in (160, 193, 220):
        tablo(d, {"Keep: ayarlı, 1 sıçrama": KEEP + AYARLI, "Keep: ayarlı, 2 sıçrama": KEEP + D + " pay 2 umin .6 umax .8 pmin 14", "S: ayarlı, 1 sıçrama": S + AYARLI}, range(1, 5), yaz=Y)
    print("\n### ABD tipi hız kuralı (SAE), ETSI sınırı yok")
    for d in (145, 193, 220):
        tablo(d, {f"{k}: SAE": a + " hiz 1" for k, a in (("S", S), ("WSLA99", W), ("EB-PRS", EB), ("Keep", KEEP))}, range(1, 5), yaz=Y)
    print("\n### Düzensiz sinyal: sigma 6 dB (normalde 3)")
    tablo(193, {f"{k}{n}": a + x + " sigma 6" for k, a in (("S", S), ("Keep", KEEP)) for n, x in ((" DCC", " dcc 1"), (" yayın kuralı", YAYIN), (" ayarlı", AYARLI))}, range(1, 5), yaz=Y)
    print("\n### Uzun yol, 3,5 km")
    lab.iz = uzun_iz
    tablo(193, {f"{k}{n}": a + x + " yol 3500" for k, a in (("S", S), ("Keep", KEEP)) for n, x in (("", ""), (" DCC", " dcc 1"), (" güç, paylaşımsız", D), (" yayın kuralı", YAYIN), (" ayarlı", AYARLI))}, range(1, 3), yaz=Y)

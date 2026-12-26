"""Paket ve EB-PRS çekirdeğinin simülatörsüz birim testleri. C++ programı derler, Python'daki ayrı yazılmış karşılığıyla karşılaştırır.

    python -B -X utf8 simulasyon/rakip/sinama/sina.py [g++ yolu]
"""
import random
import subprocess
import sys
import tempfile
from pathlib import Path

import wire32 as W

B = Path(__file__).resolve().parent
HAL = {s: str(i) for i, s in enumerate(W.STATES)}


def cpp(exe, satirlar):
    r = subprocess.run([str(exe)], input="\n".join(satirlar) + "\n", capture_output=True, text=True, check=True).stdout.splitlines()
    assert len(r) == len(satirlar), (len(r), len(satirlar))
    return r


def q(N, a, beta=.5):                                  # Hyeon vd. Denklem 1, 3, 4 (ayrı yazım)
    if N == 0:
        return 0.0
    p, f = a / N, beta + (1 - beta) * (200 - N) / 200
    return min(1.0, max(0.0, f - p))


def ana(gxx):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        exe = Path(t) / "cekirdek.exe"
        subprocess.run([gxx, "-std=c++14", "-O2", "-Wall", "-Wextra", "-static", str(B / "cekirdek.cpp"), "-o", str(exe)], check=True)
        rng, ornek = random.Random(20261214), []
        for s in W.STATES:
            ornek.append(([s] * 100, None, 0))
        for i in range(100):
            for s in W.STATES:
                h = [None] * 100
                h[i] = s
                ornek.append((h, (255, 2), 255))
        for v in range(511):
            ornek.append((list(W.STATES) * 20, None if not v else (1 + (v - 1) // 2, 2 * ((v - 1) % 2)), v % 256))
        ornek += [(rng.choices(W.STATES, k=100), rng.choice((None, (rng.randint(1, 255), rng.choice((0, 2))))), rng.randrange(256)) for _ in range(10000)]
        metin = [(("".join(HAL[x] for x in h)), p or (0, 0), c) for h, p, c in ornek]
        py = [W.pack(h, p, c).hex() for h, p, c in ornek]
        # 1. C++ aynı baytları üretiyor  2. C++ Python'un baytlarını açıyor  3. Python C++'ın baytlarını açıyor
        cc = cpp(exe, [f"P {h} {p[0]} {p[1]} {c}" for h, p, c in metin])
        assert cc == py
        assert cpp(exe, [f"A {x}" for x in py]) == [f"{h} {p[0]} {p[1]} {c}" for h, p, c in metin]
        assert all(W.unpack(bytes.fromhex(x)) == (list(h), p, c) for x, (h, p, c) in zip(cc, ornek))
        print(len(ornek), "rapor iki yönde aynı")
        # 4. bozuk alanlar iki tarafta da reddediliyor
        iyi = int(py[3], 16)
        bozuk = [0, iyi | 1, iyi ^ (1 << 255), iyi ^ (1 << 254), (1 << 254) | (511 << 4), (1 << 254) | (5**100 << 13), (1 << 254) | ((1 << 233) - 1 << 13)]
        assert cpp(exe, [f"A {x:064x}" for x in bozuk]) == ["HATA"] * len(bozuk)
        for x in bozuk:
            try:
                W.unpack(x.to_bytes(32, "big"))
            except ValueError:
                continue
            raise AssertionError("Python bozuk alanı kabul etti")
        assert cpp(exe, ["P " + "0" * 100 + " 256 0 0", "P " + "0" * 100 + " 5 1 0", "P " + "0" * 100 + " 5 0 256", "P " + "5" * 100 + " 0 0 0", f"V {py[0]} 5"]) == ["HATA"] * 5
        print(len(bozuk) + 5, "bozuk alan reddedildi")
        # 5. Bloom filtresi: makaledeki özet, boyut, yanlış olumlu oranı
        A = [rng.getrandbits(48) for _ in range(5000)]
        assert cpp(exe, [f"H {a}" for a in A]) == [f"{a // 2 % 240} {a // 3 % 240}" for a in A]
        for K, hedef in enumerate((.2022, .1747, .1793, .1963, .2255), 1):      # V-E, Şekil 16, 30 bayt: henüz eklenmemiş adreslerin isabet payı
            yo = []
            for _ in range(100):
                bit, ad = set(), [{a // p % 240 for p in (2, 3, 5, 7, 11)[:K]} for a in (rng.getrandbits(48) for _ in range(115))]
                for i in range(114):
                    bit |= ad[i]
                    yo.append(sum(x <= bit for x in ad[i + 1:]) / (114 - i))
            oran = sum(yo) / len(yo)
            print(f"filtre K={K}: yanlış olumlu {oran:.4f}, makale {hedef}")
            assert abs(oran - hedef) < .015
        for _ in range(200):
            k = rng.sample(A, rng.randint(0, 115))
            alan = cpp(exe, [f"F 9 {' '.join(map(str, k))}"])[0]
            bit = {b for a in k for b in (a // 2 % 240, a // 3 % 240)}
            bek = bytearray(30)
            for b in bit:
                bek[b // 8] |= 1 << b % 8
            assert bytes.fromhex(alan) == W.pack_filter(bytes(bek), 9)
            x = rng.choice(A)
            assert cpp(exe, [f"V {alan} {x}"]) == [f"{int({x // 2 % 240, x // 3 % 240} <= bit)} 9"]
        # 6. yenileme olasılığı: makaledeki örnekler ve elle çözülenler
        ik = [(N, a, b) for b in (.5, .7) for N in range(0, 200, 7) for a in range(0, N + 1, 3)]
        assert all(abs(float(y) - q(*x)) < 1e-12 for x, y in zip(ik, cpp(exe, [f"Q {N} {a} {b}" for N, a, b in ik])))
        el = {(0, 0): 0.0, (100, 100): 0.0, (100, 0): 0.75, (100, 75): 0.0, (100, 70): 0.05, (6, 5): 0.985 - 5 / 6, (6, 2): 0.985 - 2 / 6}
        assert all(abs(float(y) - v) < 1e-12 for (k, v), y in zip(el.items(), cpp(exe, [f"Q {N} {a} 0.5" for N, a in el])))
        print(len(ik) + len(el), "yenileme olasılığı doğru")
        # 7. durum makinesi: yayın sayaçları ve filtreyi sıfırlar; kendi yayınımdan önce havaya çıkmış mesaj sayılmaz
        s = cpp(exe, ["D G 100 ? C 11 R 101 1 R 150 0 ? R 100 1 R 99 1 ? C 12 G 200 ? R 150 1 ? R 201 1 ? G 300"])[0].split()
        bos, dolu = W.pack_filter(bytes(30), 7).hex(), cpp(exe, ["F 7 11 12"])[0]
        assert s == [bos, "0/0", "2/1", "2/1", dolu, "0/0", "0/0", "1/1", bos], s
        # 8. adres 48 bit ve araçlar arasında çakışmasız
        ad = cpp(exe, [f"N start_{i}_{j}_{k}" for i in range(2) for j in range(3) for k in range(60)] + [f"N in_{i}_{j}_{k}" for i in range(2) for j in range(3) for k in range(60)])
        assert len(set(ad)) == 720 and max(map(int, ad)) < 2**48
        print("durum makinesi ve adresler doğru")
    print("ÇEKİRDEK GEÇTİ")


if __name__ == "__main__":
    ana(sys.argv[1] if len(sys.argv) > 1 else "g++")

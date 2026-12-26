"""Donanım atamasının simülatörsüz testi: C++ KarmaCekirdek.h ile Python etiket.py aynı sonucu veriyor mu, tohumlar bağımsız mı?

    python -B -X utf8 simulasyon/kismi/sinama/sina.py <g++ yolu>      (WSL'de nix gcc'si)
"""
import random
import subprocess
import sys
import tempfile
from pathlib import Path

B = Path(__file__).resolve().parent
sys.path.insert(0, str(B.parent))
import etiket as E  # noqa: E402


def main(gxx):
    rng = random.Random(20261218)
    adlar = [f"{rng.choice(['start', 'in'])}_{rng.randint(0, 1)}_{rng.randint(0, 2)}_{rng.randint(0, 80)}" for _ in range(4000)]
    tohum = [rng.choice([*range(991, 996), *range(1001, 1006), rng.randint(0, 10**6)]) for _ in adlar]
    with tempfile.TemporaryDirectory() as t:
        exe = Path(t) / "karma"
        subprocess.run([gxx, "-std=c++14", "-O2", "-Wall", "-Wextra", str(B / "karma.cpp"), "-o", str(exe)], check=True)
        out = subprocess.run([str(exe)], input="".join(f"{a} {s} 0.5\n" for a, s in zip(adlar, tohum)), capture_output=True, text=True, check=True).stdout.split("\n")
    hata = 0
    for (a, s), o in zip(zip(adlar, tohum), out):
        u, d = o.split()
        hata += abs(float(u) - E.sayi(a, s)) > 1e-15 or int(d) != E.donanimli(a, s)
    print("C++ ile Python farkı:", hata, "/", len(adlar))
    # Tohumlar bağımsız olmalı: aynı araçların 991 ve 992'deki etiketleri yaklaşık yarı yarıya örtüşmeli
    ad = sorted(set(adlar))
    ortak = sum(E.donanimli(a, 991) == E.donanimli(a, 992) for a in ad) / len(ad)
    pay = [sum(E.donanimli(a, s) for a in ad) / len(ad) for s in (*range(991, 996), *range(1001, 1006))]
    print("991-992 etiket uyumu", round(ortak, 3), "· donanımlı payı", [round(p, 3) for p in pay])
    ok = hata == 0 and .40 < ortak < .60 and all(.44 < p < .56 for p in pay)
    print("geçti" if ok else "KALDI")
    sys.exit(not ok)


if __name__ == "__main__":
    main(sys.argv[1])

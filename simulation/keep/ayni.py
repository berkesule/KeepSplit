"""İki ham kaydı ortak süre boyunca satır satır karşılaştırır: ayni.py <a.tsv.gz> <b.tsv.gz> [son_ms]"""
import sys
from iz import satirlar
son = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
a, b, n = satirlar(sys.argv[1], son), satirlar(sys.argv[2], son), 0
while True:
    x, y = next(a, None), next(b, None)
    if x != y:
        sys.exit(f"FARK {n}. satır\n  {x}\n  {y}")
    if x is None:
        print(f"aynı: {n} satır, {son} ms'ye kadar")
        break
    n += 1

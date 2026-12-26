"""denetle.py sahte kayıtta: temiz kayıt geçmeli, tek bir bozulma yakalanmalı. Kullanım: denetim_sina.py <kayit programı>"""
import gzip
import importlib.util
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

R = Path(__file__).resolve().parents[1]
s = importlib.util.spec_from_file_location("rakip_denetle", R / "denetle.py")
D = importlib.util.module_from_spec(s)
s.loader.exec_module(D)


def dene(satirlar, eb, guc):
    with tempfile.TemporaryDirectory() as t:
        y = Path(t) / "load.tsv.gz"
        with gzip.open(y, "wt", compresslevel=1) as f:
            f.write("\n".join(satirlar) + "\n")
        c, h = D.izle(y, eb, guc, True)
        i = D.icerik(y, eb)
        g = D.guc(y)["hata"] if guc else 0
        return c, len(h) + i["hata"] + D.dilim_disi(y)["hata"] + g, h[:2]


def boz(L, tur, rng):
    L = list(L)
    def sec(e, f=lambda v: True):
        return rng.choice([i for i, x in enumerate(L) if x.startswith(e + "\t") and 1.5 < float(x.split("\t", 2)[1]) < 3.5 and f(x.split("\t"))])
    if tur == "alan":                                    # rapor ya da filtrede tek bit
        i = sec("TEL"); v = L[i].split("\t"); b = bytearray.fromhex(v[4])
        k = rng.randrange(16, 240); b[k // 8] ^= 1 << k % 8; v[4] = b.hex(); L[i] = "\t".join(v)
    elif tur == "alim":                                  # 15 alım kaydı silinir: bilgi yoktan gelmiş olur (filtrede tek alımın bitleri başkalarınca dolu olabilir)
        for _ in range(15):
            del L[sec("TELRX")]
    elif tur == "eb_sayim":
        i = sec("EBEV"); v = L[i].split("\t"); v[5] = str(int(v[5]) + 1); L[i] = "\t".join(v)
    elif tur == "rapor":
        i = sec("KALEV"); v = L[i].split("\t"); v[8] = str(int(v[8]) + 1); L[i] = "\t".join(v)
    elif tur == "duyuru":
        i = sec("HUYG"); v = L[i].split("\t"); v[6] = str(1 - int(v[6])); L[i] = "\t".join(v)
    elif tur == "guc":
        i = sec("GUC"); v = L[i].split("\t"); v[5] = str(min(.99, float(v[5]) + .0011)); L[i] = "\t".join(v)
    return L


rng = random.Random(5)
for kol, guc in (("WSLA", False), ("EB", False), ("WSLA", True), ("EB", True)):
    L = subprocess.run([sys.argv[1]], env={**os.environ, "CV2X_HIBRIT_KOL": kol, "CV2X_TEL": "1", **({"CV2X_GUC": "1"} if guc else {})}, capture_output=True, text=True, check=True).stdout.splitlines()
    c, n, o = dene(L, kol == "EB", guc)
    assert n == 0, (kol, guc, n, o)
    assert c["gonderim"] > 1500 and c["sci"] > c["alim"] > 50000
    yakalanan = []
    for tur in ["alan", "alim"] + (["eb_sayim"] if kol == "EB" else ["rapor", "duyuru"]) + (["guc"] if guc else []):
        for _ in range(3):
            _, m, _ = dene(boz(L, tur, rng), kol == "EB", guc)
            assert m > 0, (kol, guc, tur)
        yakalanan.append(tur)
    print(kol + (" + güç" if guc else ""), "temiz kayıt 0 hata,", c["gonderim"], "alan,", c["alim"], "alım; yakalanan bozulmalar:", ", ".join(yakalanan))
print("DENETİM GEÇTİ")

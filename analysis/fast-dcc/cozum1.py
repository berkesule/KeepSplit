"""Çözüm adayları, ilk tarama (keşif izleri 1-4). ETSI sınırı hep açık; adaylar onun önünde çalışır."""
from lab import *
D, R = " dcc 1", " dcc 1 reselect 0"
ADAY = {"DCC, bugünkü": D, "silme yok": R, "geri dön .75": D + " geri .75", "geri dön .75 + silme yok": R + " geri .75",
        **{f"yumuşak hız, hedef {h}": R + f" hiz 2 hedef {h} hmin .5 hkaz .05" for h in (.74, .76, .78)},
        **{f"güç tabanı {p}, hedef .76": R + f" guckon 2 hedef .76 adim 5 pmin {p}" for p in (20, 18, 16)},
        "güç 20 + yumuşak .76": R + " guckon 2 hedef .74 adim 5 pmin 20 hiz 2 hkaz .05",
        "SAE hızı": R + " hiz 1"}
ADAY["güç 20 + yumuşak .76"] = R + " guckon 2 hedef .76 adim 5 pmin 20 hiz 2 hkaz .05"
if __name__ == "__main__":
    for d in (160, 193, 220):
        for ad, a in (("S", S), ("Keep", KEEP)):
            tablo(d, {f"{ad}: {k}": a + x for k, x in ADAY.items()}, range(1, 5), yaz=("prr", "b3", "hava", "dusen", "atlanan", "cbr", "asan", "guc", "yas", "y300", "y1000"))

"""Neden kötüleşiyor? Her satır DCC zincirinin tek bir halkasını değiştirir."""
from lab import *
if __name__ == "__main__":
    for d in (160, 193):
        for ad, a in (("S", S), ("Keep", KEEP)):
            tablo(d, {f"{ad}: DCC kapalı": a, f"{ad}: DCC": a + " dcc 1", f"{ad}: atınca yeri silme": a + " dcc 1 reselect 0", f"{ad}: ölçer çakışmayı da sayar": a + " dcc 1 yuk 1",
                      f"{ad}: çakışmayı sayar + silme yok": a + " dcc 1 yuk 1 reselect 0"}, range(1, 7), yaz=("prr", "hava", "susan", "cbr", "asan", "duyurulu", "h_duyurulu", "h_duyurusuz", "yas", "y300"))

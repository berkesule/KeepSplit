"""Nerede kötüleşiyor? Yoğunluk taraması, DCC kapalı ve açık."""
import json
from lab import *
Y = (60, 80, 100, 120, 130, 145, 160, 175, 193, 220, 250)
if __name__ == "__main__":
    o = {}
    for d in Y:
        kol = {f"{k}{e}": a + x for k, a in KOL.items() for e, x in (("", ""), (" DCC", " dcc 1"))}
        o[d] = {k: {m: mean(x[m] for x in v) for m in v[0]} for k, v in tablo(d, kol, range(1, 5)).items()}
    (C / "tarama.json").write_text(json.dumps(o, indent=1))

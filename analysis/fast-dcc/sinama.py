"""Sabit ayarın yeni izlerde (101-110) sınanması. Plan: sonuclar/hibrit/dcc-analiz/SINAMA-PLANI.md"""
from lab import *
G = " dcc 1 guckon 1 pay 1 umin .6 umax .8 pmin 14"
A = {"S": S + " dcc 1", "S+GÜÇ": S + G, "Keep": KEEP + " dcc 1", "Keep, standarda dön": KEEP + " dcc 1 geri .75", "Keep+GÜÇ": KEEP + G, "WSLA99+GÜÇ": W + G, "EB-PRS+GÜÇ": EB + G, "Keep, DCC kapalı": KEEP}
FARK = (("Keep+GÜÇ", "S"), ("Keep+GÜÇ", "S+GÜÇ"), ("Keep", "S"), ("Keep, standarda dön", "S"), ("Keep+GÜÇ", "EB-PRS+GÜÇ"))


def ga(f, t):
    h = t * stdev(f) / len(f) ** .5
    return [mean(f), mean(f) - h, mean(f) + h]


if __name__ == "__main__":
    o = {}
    for d in (120, 160, 193, 220, 250):
        v = tablo(d, A, range(101, 111), yaz=("prr", "b1", "b2", "b3", "b4", "hava", "dusen", "cbr", "asan", "guc", "yas", "y300", "y1000", "d10"))
        o[d] = dict(ort={k: {m: mean(x[m] for x in q) for m in q[0]} for k, q in v.items()}, fark={f"{a} − {b}": dict(ga95=ga([x["prr"] - y["prr"] for x, y in zip(v[a], v[b])], 2.262157), ga9833=ga([x["prr"] - y["prr"] for x, y in zip(v[a], v[b])], 2.933324),
                    izler=[x["prr"] - y["prr"] for x, y in zip(v[a], v[b])]) for a, b in FARK})
        for k, f in o[d]["fark"].items():
            print(f"   {k:32s} %95 {f['ga95'][0]:+.2f} [{f['ga95'][1]:+.2f}, {f['ga95'][2]:+.2f}]   %98,33 [{f['ga9833'][1]:+.2f}, {f['ga9833'][2]:+.2f}]  en az {min(f['izler']):+.2f}", flush=True)
    (C / "sinama.json").write_text(json.dumps(o, indent=1, ensure_ascii=False), encoding="utf-8")

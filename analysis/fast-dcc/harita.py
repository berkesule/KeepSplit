"""DCC kapalı; sabit hız oranı ve güç için doluluk (ETSI CBR) ve 10 Hz'e göre teslim. Sınırın altında en iyi nokta hangisi?"""
from lab import *
if __name__ == "__main__":
    for d in (160, 193, 220):
        for ad, a in (("S", S), ("Keep", KEEP)):
            G, H = (23, 20, 17, 14), (1, .9, .8, .7, .6)
            R = coklu([(d, i, f"{a} guc {g} hiz 2 hedef -9 hkaz 9 hmin {h}") for g in G for h in H for i in (1, 2, 3)])
            print(f"== {d} araç/km {ad}: PRR10 / havada teslim / CBR / sınırı aşan %   (sütun: hız oranı)\n  dBm " + "".join(f"{h:^29}" for h in H))
            for q, g in enumerate(G):
                s = f"{g:5d} "
                for p in range(len(H)):
                    v = R[(q * len(H) + p) * 3:(q * len(H) + p) * 3 + 3]; m = lambda k: mean(x[k] for x in v)
                    s += f"{m('prr'):6.1f} {m('hava'):6.1f} {m('cbr'):6.1f} {m('asan'):5.0f} |"
                print(s, flush=True)

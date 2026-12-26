"""EB-PRS serisinin (45 koşu) ana sayılarını ham kayıttan, analiz/rakip/seri.py'den bağımsız olarak yeniden hesaplar.
Simülasyon başlatmaz, ham dosyaları değiştirmez.

    python -B -X utf8 analiz/rakip/ham_tekrar.py      -> sonuclar/hibrit/rakip/seri/ham-tekrar.json
"""
import gzip
import hashlib
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, stdev

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "sonuclar/hibrit/rakip/seri"
ORTAM = {"seyrek": ("", range(971, 976)), "yogun": ("", range(961, 966)), "dcc": ("-P", range(981, 986))}
KOL = ("EB", "KEEP", "SPLIT")
ISLER = [(o, k, s, D / f"{k}{e}-{s}") for o, (e, r) in ORTAM.items() for k in KOL for s in r]


def kosu(is_):
    ortam, kol, seed, d = is_
    for n, h in json.loads((d / "completed.json").read_bytes()).items():
        assert hashlib.sha256((d / n).read_bytes()).hexdigest() == h, (d, n)
    firsat, alinan, cbr, tam, guc, plan, dusen, kayit = [0] * 4, [0] * 4, [], [], [], [], 0, None
    with gzip.open(d / "load.tsv.gz", "rt", encoding="utf-8") as f:
        for satir in f:
            k, _, kalan = satir.rstrip("\n").partition("\t")
            v = kalan.split("\t")
            if k == "RESULT":
                for b in range(4):
                    firsat[b] += int(v[5 + 3 * b])
                    alinan[b] += int(v[6 + 3 * b])
                    assert int(v[6 + 3 * b]) <= int(v[5 + 3 * b])
                if v[4] == "-1":
                    dusen += 1
                else:
                    guc.append(float(v[4]))
            elif k == "CBR" and 6 <= float(v[0]) < 21 and 625 <= float(v[2]) < 1125:
                cbr.append(float(v[3]))
            elif k == "AWARE":
                tam.append(v[2] == v[3])
            elif k == "RUNS":
                kayit = list(map(int, v[1:]))
            elif k in ("PLAN", "CLOCK"):
                plan.append((k, *v[1:]))
    n = sum(firsat[:3])
    assert kayit[0] == sum(alinan[:3]) and kayit[0] + kayit[1] == n and sum(kayit[2:22]) == kayit[1]
    return dict(ortam=ortam, kol=kol, tohum=seed, prr=100 * sum(alinan[:3]) / n, b1=100 * alinan[0] / firsat[0], b2=100 * alinan[1] / firsat[1],
                b3=100 * alinan[2] / firsat[2], b5=100 * alinan[3] / firsat[3], tam=100 * mean(tam), cbr=100 * mean(cbr), d10=1e6 * kayit[11] / n,
                d19=1e6 * kayit[20] / n, gec=100 * kayit[21] / n, dusen=100 * dusen / (dusen + len(guc)), guc=mean(guc),
                uretim=hashlib.sha256(repr(sorted(plan)).encode()).hexdigest(), firsat=n)


def t_nicel(p, df):
    """Student t dağılımının p nicelini sayısal integral ve ikiye bölmeyle bulur (scipy gerekmez)."""
    c = math.gamma((df + 1) / 2) / (math.sqrt(df * math.pi) * math.gamma(df / 2))
    yog = lambda x: c * (1 + x * x / df) ** (-(df + 1) / 2)
    def cdf(x, m=20000):
        h = x / m
        return 0.5 + h / 3 * sum((1 if i in (0, m) else 4 if i % 2 else 2) * yog(i * h) for i in range(m + 1))
    a, b = 0.0, 20.0
    for _ in range(60):
        o = (a + b) / 2
        a, b = (o, b) if cdf(o) < p else (a, o)
    return (a + b) / 2


def aralik(fark, t):
    m, s = mean(fark), stdev(fark)
    return m, m - t * s / math.sqrt(len(fark)), m + t * s / math.sqrt(len(fark))


if __name__ == "__main__":
    assert json.loads((D / "denetim.json").read_text(encoding="utf-8"))["gecti"]
    with ProcessPoolExecutor(6) as ex:
        R = list(ex.map(kosu, ISLER))
    V = {(r["ortam"], r["kol"], r["tohum"]): r for r in R}
    for o, (_, r) in ORTAM.items():
        for s in r:
            assert len({V[o, k, s]["uretim"] for k in KOL}) == 1, (o, s)
    ozet = json.loads((D / "ozet.json").read_text(encoding="utf-8"))
    en_buyuk = 0.0
    for r in R:
        o = ozet["kollar"][r["ortam"]][r["kol"]][list(ORTAM[r["ortam"]][1]).index(r["tohum"])]
        # özetteki "uretim" simülatörün kendi SHA-256 değeri; burada kollar arası eşitlik kendi plan özetimizle denetlendi
        for k in ("prr", "b1", "b2", "b3", "b5", "tam", "cbr", "d10", "d19", "gec", "dusen", "guc"):
            en_buyuk = max(en_buyuk, abs(o[k] - r[k]))
    t9833, t95 = t_nicel(1 - 0.05 / 3 / 2, 4), t_nicel(0.975, 4)
    fark = lambda o, a, b, k: [V[o, a, s][k] - V[o, b, s][k] for s in ORTAM[o][1]]
    birincil = {
        "seyrek tam farkındalık, Split − EB-PRS": aralik(fark("seyrek", "SPLIT", "EB", "tam"), t9833),
        "yoğun PRR 0–300 m, Keep − EB-PRS": aralik(fark("yogun", "KEEP", "EB", "prr"), t9833),
        "DCC PRR 0–300 m, Split+P − EB-PRS+P": aralik(fark("dcc", "SPLIT", "EB", "prr"), t9833),
    }
    koruma = aralik(fark("seyrek", "SPLIT", "EB", "prr"), t9833)
    cikti = dict(kosu=len(R), ozetle_en_buyuk_fark=en_buyuk, t_9833=t9833, t_95=t95, birincil=birincil, koruma_seyrek_prr=koruma, kosular=R)
    (D / "ham-tekrar.json").write_text(json.dumps(cikti, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(R)} koşu ham kayıttan hesaplandı; seri.py özetiyle en büyük fark {en_buyuk:.2e}; t(98,33 %, 4) = {t9833:.4f}")
    for ad, (m, a, b) in birincil.items():
        print(f"  {ad}: {m:+.2f} [{a:+.2f}, {b:+.2f}]")
    print(f"  koruma, seyrek PRR Split − EB-PRS: {koruma[0]:+.2f} [{koruma[1]:+.2f}, {koruma[2]:+.2f}]")

"""DCC incelemesi için deney düzeni. Sonuçlar önbellekte (sonuclar/hibrit/dcc-analiz/onbellek.json), aynı koşu iki kez yapılmaz.

İzler: girdi/y{yoğunluk}-{no}.txt. 1-10 keşif (ayar seçimi), 101-110 sınama (ayar seçildikten sonra ilk kez kullanılır).
"""
import hashlib
import json
import random
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean, stdev

B = Path(__file__).resolve().parent
K = B.parents[1]
C = K / "sonuclar/hibrit/dcc-analiz"
EXE = B / "dcc.exe"
S, LA, W, KEEP = "kol S esik -110", "kol LA T2 99 esik -120", "kol WSLA T2 99 esik -110", "kol WSLA T2 99 esik -110 kal .95"
EB, KEEPA4 = "kol EB keep .8", KEEP + " karsilastir 4"
KOL = {"S": S, "LA99": LA, "WSLA99": W, "EB-PRS": EB, "Keep": KEEP, "Keep+A4": KEEPA4}
T = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571, 10: 2.262157}
_k = threading.Lock()
_o = json.loads((C / "onbellek.json").read_text()) if (C / "onbellek.json").exists() else {}
_kod = hashlib.sha256((B / "dcc.cpp").read_bytes()).hexdigest()[:10]


def iz(d, i):
    """gpt_arasitrma/wsla-ustu/kod/dene.py içindeki üreticinin aynısı."""
    p = C / f"girdi/y{d}-{i}.txt"
    if not p.exists():
        ran, dx, v_ = random.Random(48260000 + 1000 * d + i), 6000 / d, []
        for y, v in ((-10, 16.7), (-6, 16.7), (-2, 16.7), (10, -16.7), (6, -16.7), (2, -16.7)):
            x = -600 + ran.uniform(0, dx)
            while x < 2400:
                a, b = sorted(((125 - x) * 1000 / v, (1625 - x) * 1000 / v))
                a, b = int(max(100, a)), int(b)
                if a < 22000 and b > 200:
                    v_.append(f"{len(v_) + 1} {x:.4f} {v / 1000:.7f} {y} {a} {b} {a + ran.randrange(100)}")
                x += dx
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("\n".join(v_) + "\n", newline="\n")
    return p


def kos(j):
    d, i, arg = j
    ad = f"{_kod}|{d}|{i}|{arg}"
    if ad in _o:
        return _o[ad]
    r = subprocess.run([str(EXE), *arg.split(), "yas", "1", "tohum", str(720000 + d * 100 + i), "iz", str(iz(d, i))], capture_output=True, text=True, check=True)
    c = r.stdout.strip().splitlines()[-1].split("\t")
    e = {x.split()[0]: x.split()[1:] for x in r.stderr.splitlines()}
    v = lambda a, k=1: float(c[c.index(a) + k])
    p = list(map(int, e["POS"])); g = e["GUC"]; at = list(map(int, g[g.index("ATLA") + 1:])); say = list(map(int, e["SAY"])); y = list(map(float, e["YAS"])); t = list(map(int, e["TIP"]))
    P, O, A = sum(p[:3]), sum(p[4:7]), sum(at[:3])
    havada = t[0] + t[2] + t[4]
    s = dict(prr=100 * O / (P + A),                                       # 10 Hz'lik her mesaj için: atılan ve atlanan da kayıp
             **{f"b{k + 1}": 100 * p[4 + k] / (p[k] + at[k]) for k in range(4)},
             hava=100 * (t[1] + t[3] + t[5]) / havada, susan=100 * (1 - havada / (P + A)), dusen=100 * (P - havada) / (P + A), atlanan=100 * A / (P + A),
             cbr=100 * v("cbrE"), asan=100 * v("cbr80"), cbr92=100 * v("cbr92"), guc=float(g[0]), std=100 * float(g[2]), secim=v("secim"),
             duyurulu=100 * t[2] / havada, h_duyurulu=100 * t[3] / max(1, t[2]), h_duyurusuz=100 * t[5] / max(1, t[4]),
             d10=1e6 * say[2] / (say[0] + say[1]), tam=100 * v("tam"), yas=y[0], y200=100 * y[2], y300=100 * y[3], y500=100 * y[5], y1000=100 * y[8])
    with _k:
        _o[ad] = s
    return s


def coklu(isler, n=10):
    isler = list(isler)
    with ThreadPoolExecutor(n) as e:
        R = list(e.map(kos, isler))
    C.mkdir(parents=True, exist_ok=True)
    (C / "onbellek.json").write_text(json.dumps(_o))
    return R


def tablo(d, kollar, izler=range(1, 5), ref=None, yaz=("prr", "b3", "hava", "susan", "cbr", "asan", "guc", "yas", "y300", "y1000", "d10")):
    izler = list(izler)
    R = coklu([(d, i, a) for a in kollar.values() for i in izler])
    o = {k: R[q * len(izler):(q + 1) * len(izler)] for q, k in enumerate(kollar)}
    print(f"== {d} araç/km, {len(izler)} iz\n{'kol':34s}" + "".join(f"{y:>8s}" for y in yaz) + ("   PRR farkı (" + ref + ")" if ref else ""))
    for k, v in o.items():
        s = f"{k:34s}" + "".join(f"{mean(x[y] for x in v):8.2f}" for y in yaz)
        if ref and k != ref:
            f = [x["prr"] - z["prr"] for x, z in zip(v, o[ref])]
            h = T[len(f)] * stdev(f) / len(f) ** .5
            s += f"   {mean(f):+.2f} [{mean(f) - h:+.2f}, {mean(f) + h:+.2f}]"
        print(s, flush=True)
    return o

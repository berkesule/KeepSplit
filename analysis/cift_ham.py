"""Çift ayırma koşularının ana sayılarını sıkıştırılmış ham kayıttan ayrı kodla hesaplar, rapor özetiyle karşılaştırır. Simülasyon başlatmaz.

    python -B -X utf8 analiz/cift_ham.py
"""
import gzip
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

K = Path(__file__).resolve().parents[1] / "sonuclar/hibrit"
D, TC, DS = K / "cift/seri", K / "trafik-cesit/seri", K / "dcc-guc/seri"
IS = [("seyrek", k, t, D if k == "KALC" else TC) for k in ("WSLA99", "KAL", "KALC") for t in range(871, 876)]
IS += [("yogun", k, t, D if k == "KALC" else TC) for k in ("WSLA99", "KAL", "KALC") for t in range(861, 866)]
IS += [("dcc", k, t, D if k == "KAL-GUC-C" else DS) for k in ("S-GUC", "KAL-GUC", "KAL-GUC-C") for t in range(801, 806)]


def hesap(i):
    g, k, t, kok = i
    d = kok / f"{k}-{t}"
    for n, h in json.loads((d / "completed.json").read_bytes()).items():
        assert hashlib.sha256((d / n).read_bytes()).hexdigest() == h, (d, n)
    firsat, alinan, tam, gorulen, cbr, kosu = [0] * 4, [0] * 4, 0, 0, [], None
    with gzip.open(d / "load.tsv.gz", "rt", encoding="utf-8") as f:
        for s in f:
            v = s.rstrip("\n").split("\t")
            if v[0] == "RESULT":
                for b in range(4):
                    firsat[b] += int(v[6 + 3 * b])
                    alinan[b] += int(v[7 + 3 * b])
            elif v[0] == "AWARE":
                gorulen += 1
                tam += v[3] == v[4]
            elif v[0] == "CBR" and 6 <= float(v[1]) < 21 and 625 <= float(v[3]) < 1125:
                cbr.append(float(v[4]))
            elif v[0] == "RUNS":
                kosu = list(map(int, v[2:]))
    n = sum(firsat[:3])
    assert kosu[0] + kosu[1] == n and kosu[0] == sum(alinan[:3])
    r = dict(prr=100 * sum(alinan[:3]) / n, **{f"b{a}": 100 * alinan[j] / firsat[j] for j, a in enumerate((1, 2, 3, 5))}, tam=100 * tam / gorulen, cbr=100 * sum(cbr) / len(cbr),
             d10=1e6 * kosu[11] / n, d19=1e6 * kosu[20] / n, gec=100 * kosu[21] / n, hepsi=100 * sum(alinan) / sum(firsat), ornek=gorulen)
    return g, k, t, r


if __name__ == "__main__":
    ozet = json.loads((D / "ozet.json").read_text(encoding="utf-8"))["kollar"]
    ilk = dict(seyrek=871, yogun=861, dcc=801)
    sonuc, en = {}, 0
    with ProcessPoolExecutor(6) as ex:
        for g, k, t, r in ex.map(hesap, IS):
            o = ozet[g][k][t - ilk[g]]
            for a in r.keys() - {"hepsi", "ornek"}:
                en = max(en, abs(r[a] - o[a]))
                assert abs(r[a] - o[a]) < 1e-6, (g, k, t, a, r[a], o[a])
            sonuc.setdefault(g, {}).setdefault(k, []).append(r)
    (D / "ham-denetim.json").write_text(json.dumps(sonuc, indent=1) + "\n", encoding="utf-8")
    print(len(IS), "koşu ham kayıttan hesaplandı, özetle en büyük fark", en)
    for g, v in sonuc.items():
        for k, rr in v.items():
            print(g, k, "0-500 m", round(sum(r["hepsi"] for r in rr) / 5, 2), "farkındalık örneği", sum(r["ornek"] for r in rr))

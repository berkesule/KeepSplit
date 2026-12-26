"""cift.py'yi değiştirmeden çalıştırır. 10 kayba ulaşan dizi hiç yoksa kal_kontrol.oku sıfıra bölüyordu;
burada yalnız o ikincil ölçü (uzun) tanımsız sayılır ve raporda "yok" yazılır. Koşular bittikten sonra yazıldı.

    python -X utf8 analiz/cift_rapor.py
"""
import json
import math
from pathlib import Path

import cift

KK = cift.KK


def oku(yol):
    o = json.loads((yol / "ozet.json").read_text(encoding="utf-8"))
    s = o["kosular"]["kayip_sirasi"]
    if s[9]:
        return ESKI(yol)
    b, n = o["bantlar"], o["kosular"]["basari"] + o["kosular"]["kayip"]
    return dict(prr=100 * o["prr300"], **{f"b{k}": 100 * b[i][1] / b[i][0] for i, k in enumerate((1, 2, 3, 5))}, cbr=100 * o["merkez_cbr"], d10=0.0,
                d19=1e6 * s[18] / n, uzun=math.nan, gec=100 * s[19] / n, tam=100 * o["farkindalik"]["ideal_pay"], uretim=o["uretim_SHA256"])


ESKI, KK.oku = KK.oku, oku
GA = cift.ga
cift.ga = lambda f, t: (math.nan,) * 3 if any(map(math.isnan, f)) else GA(f, t)
cift.main()
p = cift.D / "rapor.md"
p.write_text(p.read_text(encoding="utf-8").replace("+nan [+nan, +nan]", "yok").replace("nan", "yok"), encoding="utf-8")
p = cift.D / "ozet.json"
p.write_text(p.read_text(encoding="utf-8").replace("NaN", "null"), encoding="utf-8")

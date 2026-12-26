"""DCC açıkken (801-805) Keep ve Keep+P'de yarım çift yön kilitleri: pay ve süre. Keşif, ön planda yok, simülasyon başlatmaz.

Soru: DCC'de Keep CAM'lerin %28,5'ini düşürdüğü halde tam farkındalığı neden Keep+P'den yüksek?
Düşürülen CAM rezervasyonu bırakır; bu kilitleri de bozar mı? analiz/kilit_modeli.py'nin kos() işlevini aynen kullanır.
Yazar: sonuclar/hibrit/kilit-modeli/dcc.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import kilit_modeli as KM

H = KM.K
KM.KOSULAR.clear()
for t in range(801, 806):
    for kol, ad in (("Keep", "KAL"), ("Keep+P", "KAL-GUC")):
        KM.KOSULAR[("dcc", kol, t)] = H / f"dcc-guc/seri/{ad}-{t}"
    KM.KOSULAR[("dcc", "Split+P", t)] = H / f"cift/seri/KAL-GUC-C-{t}"


def main():
    with ProcessPoolExecutor(5) as ex:
        s = dict(ex.map(KM.kos, sorted(KM.KOSULAR)))
    out = {}
    for kol in ("Keep", "Keep+P", "Split+P"):
        ks = [k for k in s if k[1] == kol]
        L = sum((s[k]["L"] for k in ks), []); C = sum((s[k]["coz"] for k in ks), [])
        out[kol] = dict(kilitli_pay=100 * sum(s[k]["msj_kilit"] for k in ks) / sum(s[k]["msj"] for k in ks),
                        bolum=len(L), ort_L=float(np.mean(L)), cozulme=sum(C) / max(sum(L), 1),
                        kuyruk10=KM.km(L, C, 10), kuyruk20=KM.km(L, C, 20),
                        tohum_pay=[100 * s[k]["msj_kilit"] / s[k]["msj"] for k in sorted(ks)])
    (KM.CIKTI / "dcc.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    for k, v in out.items():
        print(k, {a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items() if a != "tohum_pay"}, [round(x, 1) for x in v["tohum_pay"]])


if __name__ == "__main__":
    main()

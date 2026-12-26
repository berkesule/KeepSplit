"""Tek işçi. Yol, trafik ve DCC ayarı arşivdeki makale1-ek/dcc koşularıyla aynı. Kullanım: isci.py <kol> <tohum> <port> <süre>"""
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_s = importlib.util.spec_from_file_location("ek_isci", ROOT / "simulasyon/makale1-ek/isci.py")
ek = importlib.util.module_from_spec(_s)
_s.loader.exec_module(ek)                      # dcc_ayarla, yol, ozet, pilot, kos
kos, pilot, ozet = ek.kos, ek.pilot, ek.ozet
SURE = 22
ANAHTAR = ("CV2X_HIBRIT_KOL", "CV2X_RSRP_ESIK_DBM", "CV2X_T2", "CV2X_KAL", "CV2X_CEKILIS", "CV2X_CBR_ETSI", "CV2X_GUC")
PLAN = "belgeler/DCC-GUC-ON-PLAN.md"


def calistir(kol, seed, port, sure):
    hedef = kos.DEST
    hedef.mkdir(parents=True, exist_ok=True)
    if (hedef / "completed.json").exists():
        for f, h in json.loads((hedef / "completed.json").read_text()).items():
            if kos.sha(hedef / f) != h:
                raise RuntimeError(f"Tamamlanmış koşuda SHA-256 uyuşmuyor: {hedef / f}")
        return
    dcc = os.environ.get("CV2X_CBR_ETSI") == "1"
    bagimli = [*HERE.glob("*.py"), HERE / "Guc.h", HERE / "calistir.sh", *(ROOT / "simulasyon/makale1-ek").glob("*.py"), *(ROOT / "simulasyon/kal").glob("*.py"), ROOT / "simulasyon/kal/Kal.h",
               ROOT / "simulasyon/kal/BantHarita.h", *(ROOT / "simulasyon/hibrit" / a for a in ("model.py", "Hibrit.h", "ozet.py")), *(ROOT / "simulasyon/guc-kontrolu" / a for a in
               ("pilot.py", "pilot_model.py", "kisa/kosu.py", "kisa/model.py", "kisa/short_radio.h", "kisa/power_link.h")), kos.HERE / "kos.py", kos.HERE / "model.py",
               ROOT / "simulasyon/eslenmis-uretim/model.py", ROOT / PLAN]
    kos.save(hedef / "girdiler.json", dict(
        kol=kol, tohum=seed, port=port, uzunluk_m=ek.UZUNLUK, sure_s=sure, dcc_cr_sinirlari=ek.ETSI_DUZEY if dcc else None,
        anahtarlar={a: os.environ.get(a) for a in ANAHTAR}, model=kos.MODEL.parent.name, kutuphane_SHA256=kos.sha(kos.MODEL / "src/liblte.so"),
        kaynaklar={str(p.relative_to(ROOT)): kos.sha(p) for p in sorted(bagimli)}))

    def bitir():
        if sure == SURE:
            o = ozet.ozet(hedef, os.environ["CV2X_HIBRIT_KOL"])
            o["kol"] = kol
            kos.save(hedef / "ozet.json", o)
        dosyalar = [p for p in hedef.iterdir() if p.is_file() and p.name not in ("completed.json", "worker.log")]
        kos.save(hedef / "completed.json", {p.name: kos.sha(p) for p in sorted(dosyalar)})

    pilot.run(seed=seed, case="esit-standart", limit=sure, port=port, prepare_road=lambda road: ek.yol(road, "dcc" if dcc else "", seed), finalize=bitir)


if __name__ == "__main__":
    calistir(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))

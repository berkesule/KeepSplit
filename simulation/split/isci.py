"""Tek işçi. Tohum 80x: DCC deneyinin yolu. Tohum 86x/87x: trafik çeşitliliği deneyinin yolu. Kullanım: isci.py <kol> <tohum> <port> <süre>"""
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def modul(ad, yol):
    s = importlib.util.spec_from_file_location(ad, ROOT / yol)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


ek = modul("ek_isci", "simulasyon/makale1-ek/isci.py")
trafik = modul("trafik", "simulasyon/trafik-cesit/trafik.py")
kos, pilot, ozet, UZUNLUK, SURE = ek.kos, ek.pilot, ek.ozet, ek.UZUNLUK, 22
ANAHTAR = ("CV2X_HIBRIT_KOL", "CV2X_RSRP_ESIK_DBM", "CV2X_T2", "CV2X_KAL", "CV2X_CEKILIS", "CV2X_CBR_ETSI", "CV2X_GUC", "CV2X_CIFT")
PLAN = "belgeler/CIFT-ON-PLAN.md"


def yol(road, seed):
    if seed // 10 in (86, 87):
        ek.road_geometry(road, UZUNLUK)
        trafik.yaz(road, seed, SURE)
    else:
        ek.yol(road, "dcc" if os.environ.get("CV2X_CBR_ETSI") == "1" else "", seed)


def calistir(kol, seed, port, sure):
    hedef = kos.DEST
    hedef.mkdir(parents=True, exist_ok=True)
    if (hedef / "completed.json").exists():
        for f, h in json.loads((hedef / "completed.json").read_text()).items():
            if kos.sha(hedef / f) != h:
                raise RuntimeError(f"Tamamlanmış koşuda SHA-256 uyuşmuyor: {hedef / f}")
        return
    z = ROOT / "simulasyon"
    bagimli = [*HERE.glob("*.py"), HERE / "Cift.h", HERE / "calistir.sh", *(z / "dcc-guc").glob("*.py"), z / "dcc-guc/Guc.h", z / "trafik-cesit/trafik.py", *(z / "makale1-ek").glob("*.py"), *(z / "kal").glob("*.py"),
               z / "kal/Kal.h", z / "kal/BantHarita.h", *(z / "hibrit" / a for a in ("model.py", "Hibrit.h", "ozet.py")), *(z / "guc-kontrolu" / a for a in
               ("pilot.py", "pilot_model.py", "kisa/kosu.py", "kisa/model.py", "kisa/short_radio.h", "kisa/power_link.h")), kos.HERE / "kos.py", kos.HERE / "model.py", z / "eslenmis-uretim/model.py", ROOT / PLAN]
    kos.save(hedef / "girdiler.json", dict(
        kol=kol, tohum=seed, port=port, uzunluk_m=UZUNLUK, sure_s=sure, anahtarlar={a: os.environ.get(a) for a in ANAHTAR}, model=kos.MODEL.parent.name,
        kutuphane_SHA256=kos.sha(kos.MODEL / "src/liblte.so"), kaynaklar={str(p.relative_to(ROOT)): kos.sha(p) for p in sorted(bagimli)}))

    def bitir():
        if sure == SURE:
            o = ozet.ozet(hedef, os.environ["CV2X_HIBRIT_KOL"])
            o["kol"] = kol
            kos.save(hedef / "ozet.json", o)
        dosyalar = [p for p in hedef.iterdir() if p.is_file() and p.name not in ("completed.json", "worker.log")]
        kos.save(hedef / "completed.json", {p.name: kos.sha(p) for p in sorted(dosyalar)})

    pilot.run(seed=seed, case="esit-standart", limit=sure, port=port, prepare_road=lambda road: yol(road, seed), finalize=bitir)


if __name__ == "__main__":
    calistir(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))

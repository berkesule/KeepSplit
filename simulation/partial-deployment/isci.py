"""Tek işçi. 991-995: yoğun, 1001-1005: seyrek (DCC kapalı). Kullanım: isci.py <kol> <tohum> <port> <süre>
Teknik kontroldeki eski karşılaştırma koşusu (SPLIT-971) rakip serisinin düzenini kullanır."""
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def modul(ad, yol):
    s = importlib.util.spec_from_file_location(ad, ROOT / yol)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


R = modul("rakip_isci", "simulasyon/rakip/isci.py")
ek, trafik, kos, pilot, ozet, cift, UZUNLUK, SURE = R.ek, R.trafik, R.kos, R.pilot, R.ozet, R.cift, R.UZUNLUK, R.SURE
ANAHTAR = (*R.ANAHTAR, "CV2X_KARMA")
PLAN = "belgeler/KISMI-YAYGINLIK-ON-PLAN.md"
SINIF = {99: "yogun", 100: "seyrek"}


def yol(road, seed):
    if seed // 10 not in SINIF:
        return R.yol(road, seed)
    ek.road_geometry(road, UZUNLUK)
    eski, trafik.sinif = trafik.sinif, lambda t: SINIF[t // 10]        # üretici aynı, yalnız yeni tohumların yoğunluk sınıfı verilir
    try:
        trafik.yaz(road, seed, SURE)
    finally:
        trafik.sinif = eski


def calistir(kol, seed, port, sure):
    hedef = kos.DEST
    hedef.mkdir(parents=True, exist_ok=True)
    if (hedef / "completed.json").exists():
        for f, h in json.loads((hedef / "completed.json").read_text()).items():
            if kos.sha(hedef / f) != h:
                raise RuntimeError(f"Tamamlanmış koşuda SHA-256 uyuşmuyor: {hedef / f}")
        return
    z = ROOT / "simulasyon"
    bagimli = [*HERE.glob("*.py"), HERE / "Karma.h", HERE / "KarmaCekirdek.h", HERE / "calistir.sh", *(z / "rakip").glob("*.py"), z / "rakip/Tel.h", z / "rakip/TelCekirdek.h",
               *(z / "cift").glob("*.py"), z / "cift/Cift.h", *(z / "dcc-guc").glob("*.py"), z / "dcc-guc/Guc.h", z / "trafik-cesit/trafik.py",
               *(z / "makale1-ek").glob("*.py"), *(z / "kal").glob("*.py"), z / "kal/Kal.h", z / "kal/BantHarita.h", *(z / "hibrit" / a for a in ("model.py", "Hibrit.h", "ozet.py")),
               *(z / "guc-kontrolu" / a for a in ("pilot.py", "pilot_model.py", "kisa/kosu.py", "kisa/model.py", "kisa/short_radio.h", "kisa/power_link.h")),
               kos.HERE / "kos.py", kos.HERE / "model.py", z / "eslenmis-uretim/model.py", ROOT / PLAN]
    kos.save(hedef / "girdiler.json", dict(
        kol=kol, tohum=seed, port=port, uzunluk_m=UZUNLUK, sure_s=sure, anahtarlar={a: os.environ.get(a) for a in ANAHTAR}, model=kos.MODEL.parent.name,
        kutuphane_SHA256=kos.sha(kos.MODEL / "src/liblte.so"), kaynaklar={str(p.relative_to(ROOT)): kos.sha(p) for p in sorted(bagimli)}))

    def bitir():
        if sure == SURE:
            o = ozet.ozet(hedef, "WSLA")
            o["kol"] = kol
            kos.save(hedef / "ozet.json", o)
        dosyalar = [p for p in hedef.iterdir() if p.is_file() and p.name not in ("completed.json", "worker.log")]
        kos.save(hedef / "completed.json", {p.name: kos.sha(p) for p in sorted(dosyalar)})

    pilot.run(seed=seed, case="esit-standart", limit=sure, port=port, prepare_road=lambda road: yol(road, seed), finalize=bitir)


def yinele(kol, seed, port, sure, en_cok=3):
    """SUMO'nun kapanışı doğrulanamazsa koşu geçersizdir; kayıtları saklanır, aynı girdiyle baştan koşulur (rakip serisindeki kural)."""
    for deneme in range(1, en_cok + 1):
        try:
            return calistir(kol, seed, port, sure)
        except RuntimeError as e:
            if str(e) != "SUMO exit not confirmed" or deneme == en_cok:
                raise
            eski = kos.DEST / "kesintiler" / str(time.time_ns())
            eski.mkdir(parents=True)
            for f in list(kos.DEST.iterdir()):
                if f.is_file() and f.name != "worker.log":
                    f.rename(eski / f.name)
            print(f"SUMO kapanışı doğrulanamadı, {deneme}. deneme geçersiz, aynı tohumla yineleniyor", flush=True)
            time.sleep(5)


if __name__ == "__main__":
    yinele(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))

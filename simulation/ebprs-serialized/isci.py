"""Tek işçi. 96x: yoğun, 97x: seyrek (DCC kapalı). 98x: yoğun, DCC açık. Kullanım: isci.py <kol> <tohum> <port> <süre>
Teknik kapının eski koşuları (KALC-871, KAL-GUC-C-801) simulasyon/cift/isci.py yolunu kullanır."""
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


cift = modul("cift_isci", "simulasyon/cift/isci.py")
ek, trafik, kos, pilot, ozet, UZUNLUK, SURE = cift.ek, cift.trafik, cift.kos, cift.pilot, cift.ozet, cift.UZUNLUK, 22
ANAHTAR = (*cift.ANAHTAR, "CV2X_TEL", "CV2X_TEL_IZ")
PLAN = "belgeler/RAKIP-ON-PLAN.md"
SINIF = {96: "yogun", 97: "seyrek", 98: "yogun"}


def yol(road, seed):
    if seed // 10 not in SINIF:
        return cift.yol(road, seed)
    ek.road_geometry(road, UZUNLUK)
    eski, trafik.sinif = trafik.sinif, lambda t: SINIF[t // 10]        # üretici aynı, yalnız yeni tohumların yoğunluk sınıfı verilir
    try:
        trafik.yaz(road, seed, SURE)
    finally:
        trafik.sinif = eski
    if os.environ.get("CV2X_CBR_ETSI") == "1":
        ek.dcc_ayarla(road.parent.parent)


def calistir(kol, seed, port, sure):
    hedef = kos.DEST
    hedef.mkdir(parents=True, exist_ok=True)
    if (hedef / "completed.json").exists():
        for f, h in json.loads((hedef / "completed.json").read_text()).items():
            if kos.sha(hedef / f) != h:
                raise RuntimeError(f"Tamamlanmış koşuda SHA-256 uyuşmuyor: {hedef / f}")
        return
    z = ROOT / "simulasyon"
    bagimli = [*HERE.glob("*.py"), HERE / "Tel.h", HERE / "TelCekirdek.h", HERE / "calistir.sh", *(z / "cift").glob("*.py"), z / "cift/Cift.h", *(z / "dcc-guc").glob("*.py"), z / "dcc-guc/Guc.h", z / "trafik-cesit/trafik.py",
               *(z / "makale1-ek").glob("*.py"), *(z / "kal").glob("*.py"), z / "kal/Kal.h", z / "kal/BantHarita.h", *(z / "hibrit" / a for a in ("model.py", "Hibrit.h", "ozet.py")), *(z / "guc-kontrolu" / a for a in
               ("pilot.py", "pilot_model.py", "kisa/kosu.py", "kisa/model.py", "kisa/short_radio.h", "kisa/power_link.h")), kos.HERE / "kos.py", kos.HERE / "model.py", z / "eslenmis-uretim/model.py", ROOT / PLAN]
    kos.save(hedef / "girdiler.json", dict(
        kol=kol, tohum=seed, port=port, uzunluk_m=UZUNLUK, sure_s=sure, anahtarlar={a: os.environ.get(a) for a in ANAHTAR}, model=kos.MODEL.parent.name,
        kutuphane_SHA256=kos.sha(kos.MODEL / "src/liblte.so"), kaynaklar={str(p.relative_to(ROOT)): kos.sha(p) for p in sorted(bagimli)}))

    def bitir():
        if sure == SURE:
            o = ozet.ozet(hedef, "WSLA")          # özet biçimi bütün kollarda aynı (farkındalık ve kayıp dizileri dahil)
            o["kol"] = kol
            kos.save(hedef / "ozet.json", o)
        dosyalar = [p for p in hedef.iterdir() if p.is_file() and p.name not in ("completed.json", "worker.log")]
        kos.save(hedef / "completed.json", {p.name: kos.sha(p) for p in sorted(dosyalar)})

    pilot.run(seed=seed, case="esit-standart", limit=sure, port=port, prepare_road=lambda road: yol(road, seed), finalize=bitir)


def yinele(kol, seed, port, sure, en_cok=3):
    """SUMO'nun kapanışı doğrulanamazsa (yük altında gecikip zorla kapatılması) koşu geçersizdir; kayıtları saklanır, aynı girdiyle baştan koşulur.
    Seri sırasında eklendi (14 Aralık, KEEP-974). Başka hiçbir hata yinelenmez."""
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

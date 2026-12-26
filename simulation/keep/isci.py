"""Tek işçi: bir kol, bir tohum. Yol, trafik ve radyo dizi-2 ile aynıdır. Süre yalnız kısa kontrolde kısalır."""
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HIBRIT = ROOT / "simulasyon/hibrit"
KONTROL = ROOT / "simulasyon/guc-kontrolu"
for p in (KONTROL, KONTROL / "kisa", HIBRIT):
    sys.path.insert(0, str(p))
import pilot  # noqa: E402
from pilot import kos  # noqa: E402
import ozet  # noqa: E402

_spec = importlib.util.spec_from_file_location("kisa_kosu", KONTROL / "kisa/kosu.py")
_kisa = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_kisa)
UZUNLUK, SURE = 1500, 22
ANAHTAR = ("CV2X_HIBRIT_KOL", "CV2X_RSRP_ESIK_DBM", "CV2X_T2", "CV2X_CEKILIS", "CV2X_KAL")


def yol(road, seed):
    _kisa.road_geometry(road, UZUNLUK)
    pilot.route(road, UZUNLUK, SURE, seed)


def calistir(kol, seed, port, sure):
    hedef = kos.DEST
    hedef.mkdir(parents=True, exist_ok=True)
    if (hedef / "completed.json").exists():
        for f, h in json.loads((hedef / "completed.json").read_text()).items():
            if kos.sha(hedef / f) != h:
                raise RuntimeError(f"Tamamlanmış koşuda SHA-256 uyuşmuyor: {hedef / f}")
        return
    bagimli = [*HERE.glob("*.py"), HERE / "Kal.h", HERE / "BantHarita.h", HERE / "calistir.sh", HIBRIT / "model.py", HIBRIT / "Hibrit.h",
               HIBRIT / "ozet.py", KONTROL / "pilot.py", KONTROL / "pilot_model.py", KONTROL / "kisa/kosu.py",
               KONTROL / "kisa/model.py", KONTROL / "kisa/short_radio.h", KONTROL / "kisa/power_link.h",
               kos.HERE / "kos.py", kos.HERE / "model.py", ROOT / "simulasyon/eslenmis-uretim/model.py"]
    kos.save(hedef / "girdiler.json", dict(
        kol=kol, tohum=seed, port=port, uzunluk_m=UZUNLUK, sure_s=sure,
        anahtarlar={a: os.environ.get(a) for a in ANAHTAR}, model=kos.MODEL.parent.name,
        kutuphane_SHA256=kos.sha(kos.MODEL / "src/liblte.so"),
        kaynaklar={str(p.relative_to(ROOT)): kos.sha(p) for p in sorted(bagimli)}))

    def bitir():
        if sure == SURE:
            o = ozet.ozet(hedef, os.environ["CV2X_HIBRIT_KOL"])
            o["kol"] = kol
            kos.save(hedef / "ozet.json", o)
        dosyalar = [p for p in hedef.iterdir() if p.is_file() and p.name not in ("completed.json", "worker.log")]
        kos.save(hedef / "completed.json", {p.name: kos.sha(p) for p in sorted(dosyalar)})

    pilot.run(seed=seed, case="esit-standart", limit=sure, port=port,
              prepare_road=lambda road: yol(road, seed), finalize=bitir)


if __name__ == "__main__":
    calistir(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))

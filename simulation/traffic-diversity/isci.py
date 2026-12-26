"""Tek işçi: ana serinin (simulasyon/kal) kolu, yalnız trafik dosyası değişir. Derleme yapmaz. Kullanım: isci.py <kol> <tohum> <port> <süre>"""
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HIBRIT, KONTROL = ROOT / "simulasyon/hibrit", ROOT / "simulasyon/guc-kontrolu"
for p in (KONTROL, KONTROL / "kisa", HIBRIT, HERE):
    sys.path.insert(0, str(p))
import pilot  # noqa: E402
from pilot import kos  # noqa: E402
import ozet  # noqa: E402
import trafik  # noqa: E402

_s = importlib.util.spec_from_file_location("kisa_kosu", KONTROL / "kisa/kosu.py")
_kisa = importlib.util.module_from_spec(_s)
_s.loader.exec_module(_kisa)
UZUNLUK, SURE = 1500, 22
ANAHTAR = ("CV2X_HIBRIT_KOL", "CV2X_RSRP_ESIK_DBM", "CV2X_T2", "CV2X_CEKILIS", "CV2X_KAL")
KUTUPHANE = "22d0c466610f4257efc38227ccfc5d9c27bc133e3e3ee8e1b83f35c86ef244d1"   # ana serinin 25 koşusu
PLAN = "belgeler/TRAFIK-CESIT-ON-PLAN.md"


def yol(road, seed):
    _kisa.road_geometry(road, UZUNLUK)
    trafik.yaz(road, seed, SURE)


def calistir(kol, seed, port, sure):
    hedef = kos.DEST
    hedef.mkdir(parents=True, exist_ok=True)
    if (hedef / "completed.json").exists():
        for f, h in json.loads((hedef / "completed.json").read_text()).items():
            if kos.sha(hedef / f) != h:
                raise RuntimeError(f"Tamamlanmış koşuda SHA-256 uyuşmuyor: {hedef / f}")
        return
    if kos.sha(kos.MODEL / "src/liblte.so") != KUTUPHANE:
        raise RuntimeError("Kütüphane ana seriyle aynı değil")
    ana = json.loads((ROOT / "sonuclar/hibrit/kal/seri/WSLA99-841/girdiler.json").read_text())["kaynaklar"]
    simdi = {a: kos.sha(ROOT / a) for a in ana}
    if simdi != ana:
        raise RuntimeError(f"Ana serinin kaynakları değişmiş: {[a for a in ana if ana[a] != simdi[a]]}")
    kos.save(hedef / "girdiler.json", dict(
        kol=kol, tohum=seed, port=port, uzunluk_m=UZUNLUK, sure_s=sure, yogunluk=trafik.sinif(seed),
        anahtarlar={a: os.environ.get(a) for a in ANAHTAR}, model=kos.MODEL.parent.name, kutuphane_SHA256=KUTUPHANE,
        kaynaklar={**simdi, **{str(p.relative_to(ROOT)): kos.sha(p) for p in sorted(HERE.glob("*.py"))}, PLAN: kos.sha(ROOT / PLAN)}))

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

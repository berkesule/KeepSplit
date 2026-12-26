"""Tek işçi: ana serinin (simulasyon/kal) WSLA99 düzeni, yalnız probResourceKeep değişir. Derleme yapmaz.

Ortam: V2X_DEST, V2X_MODEL, CV2X_* anahtarları ve KK_OLASILIK. Kullanım: isci.py <kol> <tohum> <port> <süre>
"""
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HIBRIT, KONTROL = ROOT / "simulasyon/hibrit", ROOT / "simulasyon/guc-kontrolu"
for p in (KONTROL, KONTROL / "kisa", HIBRIT):
    sys.path.insert(0, str(p))
import pilot  # noqa: E402
from pilot import kos  # noqa: E402
import ozet  # noqa: E402

_s = importlib.util.spec_from_file_location("kisa_kosu", KONTROL / "kisa/kosu.py")
_kisa = importlib.util.module_from_spec(_s)
_s.loader.exec_module(_kisa)
UZUNLUK, SURE = 1500, 22
ANAHTAR = ("CV2X_HIBRIT_KOL", "CV2X_RSRP_ESIK_DBM", "CV2X_T2", "CV2X_CEKILIS", "CV2X_KAL")
SATIR = "*.traffic.car[*].lteNic.mac.probResourceKeep = "
KUTUPHANE = "22d0c466610f4257efc38227ccfc5d9c27bc133e3e3ee8e1b83f35c86ef244d1"   # ana serinin 25 koşusu


def olasilik():
    p = os.environ["KK_OLASILIK"]
    assert 0 <= float(p) <= 1
    return p


_configure = kos.configure


def configure(wd, case, seed):
    """Ana serinin girdileri; omnetpp.ini içinde tek satır değişir."""
    road = _configure(wd, case, seed)
    f = wd / "omnetpp.ini"
    s = f.read_text()
    if s.count(SATIR) != 1 or s.count(SATIR + "0.4\n") != 1:
        raise ValueError("probResourceKeep satırı beklenen biçimde değil")
    f.write_text(s.replace(SATIR + "0.4\n", SATIR + olasilik() + "\n"))
    return road


kos.configure = configure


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
    lib = kos.sha(kos.MODEL / "src/liblte.so")
    if lib != KUTUPHANE:
        raise RuntimeError("Kütüphane ana seriyle aynı değil")
    ana = json.loads((ROOT / "sonuclar/hibrit/kal/seri/WSLA99-841/girdiler.json").read_text())["kaynaklar"]
    simdi = {a: kos.sha(ROOT / a) for a in ana}
    if simdi != ana:
        raise RuntimeError(f"Ana serinin kaynakları değişmiş: {[a for a in ana if ana[a] != simdi[a]]}")
    kos.save(hedef / "girdiler.json", dict(
        kol=kol, tohum=seed, port=port, uzunluk_m=UZUNLUK, sure_s=sure, probResourceKeep=olasilik(),
        anahtarlar={a: os.environ.get(a) for a in ANAHTAR}, model=kos.MODEL.parent.name, kutuphane_SHA256=lib,
        kaynaklar={**simdi, **{str(p.relative_to(ROOT)): kos.sha(p) for p in sorted(HERE.glob("*.py"))},
                   "belgeler/KAL-KONTROL-ON-PROTOKOL.md": kos.sha(ROOT / "belgeler/KAL-KONTROL-ON-PROTOKOL.md")}))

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

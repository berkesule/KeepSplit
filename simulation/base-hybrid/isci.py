"""Tek işçi: bir kol ve bir tohum. Girdi özetini, sıkıştırılmış izi ve SHA-256 listesini saklar."""
import argparse
import json
import os
import random
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "guc-kontrolu"))
sys.path.insert(0, str(HERE.parent / "guc-kontrolu" / "kisa"))
sys.path.insert(0, str(HERE))
import pilot  # noqa: E402
from pilot import kos  # noqa: E402
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("kisa_kosu", HERE.parent / "guc-kontrolu" / "kisa" / "kosu.py")
_kisa = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_kisa)
road_geometry = _kisa.road_geometry  # kısa koşunun 1.500 m yol geometrisi
import ozet  # noqa: E402

UZUNLUK = 1500
SURE = 22


def seyrek_rota(road, seed, oran=3):
    """Aynı yolun üçte bir yoğunluklu sürümü: başlangıç araçları ve giriş aralığı 1/3."""
    root = ET.Element("routes")
    ET.SubElement(root, "vType", id="car", vClass="passenger", length="4", accel="2.6", decel="4.5",
                  minGap="2.5", tau="1.4", maxSpeed="16.7", speedFactor="1", speedDev="0")
    araclar = []
    rng = random.Random(seed)
    for side, edges in enumerate((("LS", "LSRE", "RE"), ("RS", "RSLE", "LE"))):
        for j in range(3):
            ET.SubElement(root, "route", id=f"r{side}_{j}", edges=" ".join(edges[j:]))
        for lane in range(3):
            count = (50 + int((3 * side + lane) % 2 == 0)) // oran
            for i in reversed(range(count)):
                position = UZUNLUK * (i + 0.3 + lane * 0.18) / count
                j = 0 if position < 500 else 1 if position < UZUNLUK - 500 else 2
                along = position - (0, 500, UZUNLUK - 500)[j]
                araclar.append((0.0, dict(id=f"start_{side}_{lane}_{i}", route=f"r{side}_{j}",
                                          departLane=str(lane), departPos=f"{along:.3f}")))
            first = 1.78 * oran * rng.random() + 0.05
            for i in range(40):
                t = first + 1.78 * oran * i
                if t < SURE:
                    araclar.append((t, dict(id=f"in_{side}_{lane}_{i}", route=f"r{side}_0",
                                            departLane=str(lane), departPos="base")))
    for t, attrs in sorted(araclar, key=lambda v: v[0]):
        ET.SubElement(root, "vehicle", type="car", depart=f"{t:.3f}", departSpeed="16.7", **attrs)
    ET.ElementTree(root).write(road / "highway.rou.xml", encoding="utf-8", xml_declaration=True)
    ET.ElementTree(ET.Element("additional")).write(road / "rerouters.add.xml")


def yol(road, kol, seed):
    road_geometry(road, UZUNLUK)
    if kol in ("H", "D"):
        seyrek_rota(road, seed)
    else:
        pilot.route(road, UZUNLUK, SURE, seed)


def calistir(kol, seed, port):
    assert kol in ozet.KOLLAR and os.environ["CV2X_HIBRIT_KOL"] == kol
    hedef = kos.DEST
    hedef.mkdir(parents=True, exist_ok=True)
    bagimli = [*HERE.glob("*.py"), *HERE.glob("*.h"), HERE / "calistir.sh",
               HERE.parent / "guc-kontrolu/pilot.py", HERE.parent / "guc-kontrolu/pilot_model.py",
               HERE.parent / "guc-kontrolu/kisa/kosu.py", HERE.parent / "guc-kontrolu/kisa/model.py",
               HERE.parent / "guc-kontrolu/kisa/short_radio.h", HERE.parent / "guc-kontrolu/kisa/power_link.h",
               kos.HERE / "kos.py", kos.HERE / "model.py", kos.ROOT / "simulasyon/eslenmis-uretim/model.py",
               kos.ROOT / "belgeler/HIBRIT-ON-PROTOKOL.md", kos.ROOT / "simulasyon/hazirla.sh",
               *(kos.FIXTURE / "esit-standart" / n for n in ("mode4.ini", "config_channel.xml", "sidelink_configuration.xml"))]
    manifest = dict(kol=kol, tohum=seed, port=port, uzunluk_m=UZUNLUK, sure_s=SURE,
                    model=kos.MODEL.parent.name, kutuphane_SHA256=kos.sha(kos.MODEL / "src/liblte.so"),
                    kaynaklar={str(p.relative_to(kos.ROOT)): kos.sha(p) for p in sorted(bagimli)})
    if (hedef / "completed.json").exists():
        # Tamamlanmış koşu yeniden koşulmaz. Dosyaları completed.json'daki SHA-256 ile doğrulanır. Girdi özeti
        # koşunun kendi girdiler.json dosyasında kalır; sonradan değişen kodla karşılaştırılmaz (Ek 7 madde 8).
        for f, h in json.loads((hedef / "completed.json").read_text()).items():
            if kos.sha(hedef / f) != h:
                raise RuntimeError(f"Tamamlanmış koşuda SHA-256 uyuşmuyor: {hedef / f}")
        return
    kapi = hedef / "girdiler.json"
    if kapi.exists():
        eski = json.loads(kapi.read_text())
        eski.pop("port", None); yeni = dict(manifest); yeni.pop("port")
        if eski != yeni:
            raise RuntimeError("Girdi özeti değişti: " + str(hedef))
    else:
        kos.save(kapi, manifest)

    def bitir():
        kos.save(hedef / "ozet.json", ozet.ozet(hedef, kol))
        dosyalar = [p for p in hedef.iterdir() if p.is_file() and p.name not in ("completed.json", "worker.log")]
        kos.save(hedef / "completed.json", {p.name: kos.sha(p) for p in sorted(dosyalar)})

    pilot.run(seed=seed, case="esit-standart", limit=SURE, port=port,
              prepare_road=lambda road: yol(road, kol, seed), finalize=bitir)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("kol", choices=ozet.KOLLAR)
    p.add_argument("tohum", type=int)
    p.add_argument("port", type=int)
    a = p.parse_args()
    calistir(a.kol, a.tohum, a.port)

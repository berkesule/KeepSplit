"""Yönetici. kuru: simülasyonsuz girdi denetimi. kapi: 4 s'lik teknik kontrol, sonunda durur. seri: önceden yazılan seri, yalnız kapı bu derleme için geçtiyse.
Kapı seriyi başlatmaz. Her biri Berke'nin ayrı onayını ister."""
import hashlib
import importlib.util
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_s = importlib.util.spec_from_file_location("kal_yonet", ROOT / "simulasyon/kal/yonet.py")
Y = importlib.util.module_from_spec(_s)
_s.loader.exec_module(Y)
Y.HERE = HERE
TEL, T2 = {"CV2X_TEL": "1"}, {"CV2X_T2": "99"}
KEEP, DCC, CIFT, IZ = {**T2, "CV2X_KAL": "0.95"}, {"CV2X_CBR_ETSI": "1", "CV2X_GUC": "1"}, {"CV2X_CIFT": "1"}, {"CV2X_TEL_IZ": "1"}
KOLLAR = {"EB": ("EB", "-110", {**T2, **TEL}), "KEEP": ("WSLA", "-110", {**KEEP, **TEL}), "SPLIT": ("WSLA", "-110", {**KEEP, **CIFT, **TEL})}
KOLLAR |= {k + "-P": (a, b, {**c, **DCC}) for k, (a, b, c) in KOLLAR.items()}
KOLLAR |= {"KALC": ("WSLA", "-110", {**KEEP, **CIFT}), "KAL-GUC-C": ("WSLA", "-110", {**KEEP, **DCC, **CIFT})}      # yalnız kapıda, paket profili kapalı
D, SEYREK, YOGUN, DCCT = Y.DIZI, range(971, 976), range(961, 966), range(981, 986)
SERI = [(k, t) for r in (SEYREK, YOGUN) for t in r for k in ("EB", "KEEP", "SPLIT")] + [(k + "-P", t) for t in DCCT for k in ("EB", "KEEP", "SPLIT")]
KAPI_ESKI, KAPI = [("KALC", 871), ("KAL-GUC-C", 801)], [("EB", 961), ("KEEP", 961), ("SPLIT", 971), ("EB-P", 981), ("SPLIT-P", 981)]
DOSYA = ("mode4.ini", "omnetpp.ini", "config_channel.xml", "sidelink_configuration.xml", "highway.rou.xml", "highway.net.xml", "highway.sumo.cfg", "highway.launchd.xml", "rerouters.add.xml")


def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def girdi(kol, t, g):
    env = {**{a: b for a, b in os.environ.items() if not a.startswith("CV2X_")}, "V2X_DEST": g, "CV2X_SHORT_ARM": "S", "CV2X_SHORT_LENGTH": "1500", "CV2X_HIBRIT_KOL": KOLLAR[kol][0], "CV2X_RSRP_ESIK_DBM": "-110", **KOLLAR[kol][2]}
    kod = (f"import sys; sys.path.insert(0, {str(HERE)!r}); import isci; from pathlib import Path; w = Path({g!r}) / 'is'; w.mkdir();"
           f"r = isci.kos.configure(w, 'esit-standart', {t}); isci.yol(r, {t}); print(r)")
    yol = Path(subprocess.run([sys.executable, "-B", "-c", kod], env=env, check=True, capture_output=True, text=True).stdout.strip().splitlines()[-1])
    return {ad: re.sub(r'<basedir path="[^"]*"', "<basedir", ((yol if ad.startswith(("highway", "rerouters")) else Path(g) / "is") / ad).read_text()) for ad in DOSYA}


def kuru():
    """Aynı tohumun üç kolunda girdiler bayt bayt aynı mı? Yeni dizilişler birbirinden ve eskilerden farklı mı? Yoğunluk beklenen aralıkta mı?"""
    rota, ozet = {}, {}
    eski = {hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT / "sonuclar/hibrit/trafik-cesit/seri").glob("KAL-*/highway.rou.xml")}
    assert len(eski) == 10
    for t in (*SEYREK, *YOGUN, *DCCT):
        h = []
        for k in [x for x, y in SERI if y == t]:
            with tempfile.TemporaryDirectory() as g:
                h.append(girdi(k, t, g))
        assert len(h) == 3 and h[0] == h[1] == h[2], t
        assert ("packetDropping = true" in h[0]["mode4.ini"]) == (t in DCCT) and f"studyPairSeed = {t}" in h[0]["mode4.ini"]
        r = h[0]["highway.rou.xml"]
        ilk = [v for v in ET.fromstring(r).iter("vehicle") if float(v.get("depart")) == 0]
        rota[t] = hashlib.sha256(r.encode()).hexdigest()
        ozet[t] = dict(baslangic_arac=len(ilk), arac_km=round(len(ilk) / 1.5, 1), rota_SHA256=rota[t])
        assert (170 if t not in SEYREK else 100) < len(ilk) / 1.5 < (215 if t not in SEYREK else 135), ozet[t]
        print(t, ozet[t], flush=True)
    assert len(set(rota.values())) == 15 and not eski & set(rota.values())
    (D / "hazirlik").mkdir(parents=True, exist_ok=True)
    (D / "hazirlik/girdiler.json").write_text(json.dumps(ozet, indent=1) + "\n")
    print("Kuru deneme geçti: 45 koşunun girdisi hazırlanabiliyor, kollar arasında aynı.")


def denetle(ne):
    return subprocess.run([sys.executable, str(HERE / "denetle.py"), ne], stdout=subprocess.DEVNULL).returncode == 0


def ozetler():
    Y.not_dus(" · ".join(f"{a} SHA-256 {sha(a)}" for a in ("belgeler/RAKIP-ON-PLAN.md", "simulasyon/rakip/model.py", "simulasyon/rakip/Tel.h", "simulasyon/rakip/TelCekirdek.h", "simulasyon/rakip/denetle.py", "analiz/rakip/seri.py")))


def kapi():
    ozetler()
    Y.KOLLAR = KOLLAR
    Y.kos(KAPI_ESKI, 4, D / "kisa")
    Y.KOLLAR = {k: (a, b, {**c, **IZ}) for k, (a, b, c) in KOLLAR.items()}
    Y.kos(KAPI, 4, D / "kisa")
    if not denetle("kapi"):
        raise RuntimeError("Teknik kontrol geçmedi. kisa/kapi.json dosyasına bak")
    Y.not_dus("Teknik kontrol geçti. Seri başlatılmadı; ayrı onay gerekir.")


def seri():
    k = json.loads((D / "kisa/kapi.json").read_text())
    if not k["gecti"] or k["model"] != Path(os.environ["V2X_MODEL"]).parent.name:
        raise RuntimeError("Teknik kontrol bu derleme için geçmedi")
    ozetler()
    Y.KOLLAR = KOLLAR
    Y.kos(SERI, 22, D / "seri")
    if not denetle("seri"):
        raise RuntimeError("Serinin denetimi geçmedi, fark hesaplanmadı. seri/denetim.json dosyasına bak")
    Y.not_dus("Kırk beş koşunun denetimi geçti.")
    subprocess.run([sys.executable, str(ROOT / "analiz/rakip/seri.py")], check=True)
    Y.not_dus("Analiz yazıldı: sonuclar/hibrit/rakip/seri/rapor.md")


if __name__ == "__main__":
    eylem = sys.argv[1]
    if eylem == "kuru":
        kuru()
    else:
        signal.signal(signal.SIGTERM, lambda *_: sys.exit("durdurma isteği"))
        try:
            dict(kapi=kapi, seri=seri)[eylem]()
            Y.not_dus("Seri tamamlandı." if eylem == "seri" else "Teknik kontrol bitti.")
        except BaseException as e:
            Y.not_dus(f"DURDU: {e!r}")
            raise

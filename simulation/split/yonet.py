"""Yönetici. kuru: simülasyonsuz girdi karşılaştırması. kapi: yalnız 4 s'lik kapı. hepsi: kapı, 15 ana koşu, denetim, analiz."""
import hashlib
import importlib.util
import os
import re
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_s = importlib.util.spec_from_file_location("kal_yonet", ROOT / "simulasyon/kal/yonet.py")
Y = importlib.util.module_from_spec(_s)
_s.loader.exec_module(Y)
Y.HERE = HERE
KEEP, DCC, CIFT = {"CV2X_T2": "99", "CV2X_KAL": "0.95"}, {"CV2X_CBR_ETSI": "1", "CV2X_GUC": "1"}, {"CV2X_CIFT": "1"}
Y.KOLLAR = {"KALC": ("WSLA", "-110", {**KEEP, **CIFT}), "KAL-GUC-C": ("WSLA", "-110", {**KEEP, **DCC, **CIFT}), "KAL": ("WSLA", "-110", KEEP), "KAL-GUC": ("WSLA", "-110", {**KEEP, **DCC})}
D, TRAFIK, DT = Y.DIZI, (*range(871, 876), *range(861, 866)), range(801, 806)
ARSIV = {"KAL": ROOT / "sonuclar/hibrit/trafik-cesit/seri", "KAL-GUC": ROOT / "sonuclar/hibrit/dcc-guc/seri"}


def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def kuru():
    """Girdi dosyaları arşivdeki eşleriyle aynı mı?"""
    for kol, t in [("KAL", t) for t in TRAFIK] + [("KAL-GUC", t) for t in DT]:
        with tempfile.TemporaryDirectory() as g:
            env = {**os.environ, "V2X_DEST": g, "CV2X_SHORT_ARM": "S", "CV2X_SHORT_LENGTH": "1500", "CV2X_HIBRIT_KOL": "WSLA", "CV2X_RSRP_ESIK_DBM": "-110", **Y.KOLLAR[kol][2]}
            kod = (f"import sys; sys.path.insert(0, {str(HERE)!r}); import isci; from pathlib import Path; w = Path({g!r}) / 'is'; w.mkdir();"
                   f"r = isci.kos.configure(w, 'esit-standart', {t}); isci.yol(r, {t}); print(r)")
            yol = Path(subprocess.run([sys.executable, "-B", "-c", kod], env=env, check=True, capture_output=True, text=True).stdout.strip().splitlines()[-1])
            fark = []
            for ad in ("mode4.ini", "omnetpp.ini", "config_channel.xml", "sidelink_configuration.xml", "highway.rou.xml", "highway.net.xml", "highway.sumo.cfg", "highway.launchd.xml", "rerouters.add.xml"):
                f = (yol if ad.startswith(("highway", "rerouters")) else Path(g) / "is") / ad
                a, b = (re.sub(r'<basedir path="[^"]*"', "<basedir", q.read_text()) for q in (f, ARSIV[kol] / f"{kol}-{t}" / ad))
                if a != b:
                    fark.append(ad)
            print(kol, t, "arşivden farklı girdi:", fark or "yok", flush=True)
            assert not fark
    print("Kuru deneme geçti.")


def denetle(ne):
    return subprocess.run([sys.executable, str(HERE / "denetle.py"), ne], stdout=subprocess.DEVNULL).returncode == 0


def kapi():
    Y.kos([("KAL", 871), ("KAL-GUC", 801), ("KALC", 871), ("KALC", 861), ("KAL-GUC-C", 801)], 4, D / "kisa")
    if not denetle("kapi"):
        raise RuntimeError("Teknik kapı geçmedi, ana koşular başlatılmadı. kisa/kapi.json dosyasına bak")
    Y.not_dus("Teknik kapı geçti.")


def hepsi():
    Y.not_dus(" · ".join(f"{a} SHA-256 {sha(a)}" for a in ("belgeler/CIFT-ON-PLAN.md", "simulasyon/cift/Cift.h", "simulasyon/cift/model.py", "simulasyon/cift/denetle.py", "analiz/cift.py")))
    kapi()
    Y.kos([("KALC", t) for t in TRAFIK] + [("KAL-GUC-C", t) for t in DT], 22, D / "seri")
    if not denetle("seri"):
        raise RuntimeError("Ana koşuların denetimi geçmedi, fark hesaplanmadı. seri/denetim.json dosyasına bak")
    Y.not_dus("On beş koşunun denetimi geçti.")
    subprocess.run([sys.executable, str(ROOT / "analiz/cift.py")], check=True)
    Y.not_dus("Analiz yazıldı: sonuclar/hibrit/cift/seri/rapor.md")


if __name__ == "__main__":
    eylem = sys.argv[1]
    if eylem == "kuru":
        kuru()
    else:
        signal.signal(signal.SIGTERM, lambda *_: sys.exit("durdurma isteği"))
        try:
            dict(kapi=kapi, hepsi=hepsi)[eylem]()
            Y.not_dus("Tamamlandı." if eylem == "hepsi" else "Kapı denemesi bitti.")
        except BaseException as e:
            Y.not_dus(f"DURDU: {e!r}")
            raise

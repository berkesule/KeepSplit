"""Yönetici. kuru: simülasyonsuz girdi karşılaştırması. kapi: yalnız 4 s'lik kapı. hepsi: kapı, 15 ana koşu, denetim, analiz."""
import hashlib
import importlib.util
import json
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
KEEP, ETSI, GUC = {"CV2X_T2": "99", "CV2X_KAL": "0.95"}, {"CV2X_CBR_ETSI": "1"}, {"CV2X_GUC": "1"}
Y.KOLLAR = {"KAL": ("WSLA", "-110", {**KEEP, **ETSI}), "KAL-GUC": ("WSLA", "-110", {**KEEP, **ETSI, **GUC}), "S-GUC": ("S", "-110", {**ETSI, **GUC}),
            "S": ("S", "-110", ETSI), "KALREF": ("WSLA", "-110", KEEP)}
ANA, D, EK = ("KAL-GUC", "KAL", "S-GUC"), Y.DIZI, ROOT / "sonuclar/hibrit/makale1-ek/dcc"


def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def kuru():
    """Girdi dosyaları arşivdeki S+DCC ile aynı mı?"""
    for t in range(801, 806):
        with tempfile.TemporaryDirectory() as g:
            env = {**os.environ, "V2X_DEST": g, "CV2X_SHORT_ARM": "S", "CV2X_SHORT_LENGTH": "1500", "CV2X_HIBRIT_KOL": "S", "CV2X_RSRP_ESIK_DBM": "-110", **ETSI}
            kod = (f"import sys; sys.path.insert(0, {str(HERE)!r}); import isci; from pathlib import Path; w = Path({g!r}) / 'is'; w.mkdir();"
                   f"r = isci.kos.configure(w, 'esit-standart', {t}); isci.ek.yol(r, 'dcc', {t}); print(r)")
            yol = Path(subprocess.run([sys.executable, "-B", "-c", kod], env=env, check=True, capture_output=True, text=True).stdout.strip().splitlines()[-1])
            fark = []
            for ad in ("mode4.ini", "omnetpp.ini", "config_channel.xml", "sidelink_configuration.xml", "highway.rou.xml", "highway.net.xml", "highway.sumo.cfg", "highway.launchd.xml", "rerouters.add.xml"):
                f = (yol if ad.startswith(("highway", "rerouters")) else Path(g) / "is") / ad
                a, b = (re.sub(r'<basedir path="[^"]*"', "<basedir", q.read_text()) for q in (f, EK / f"S-{t}" / ad))
                if a != b:
                    fark.append(ad)
            print(t, "arşivden farklı girdi:", fark or "yok", flush=True)
            assert not fark
    print("Kuru deneme geçti.")


def denetle(*a):
    return subprocess.run([sys.executable, str(HERE / "denetle.py"), *map(str, a)], stdout=subprocess.DEVNULL).returncode == 0


def kapi():
    Y.kos([("S", 801), ("KALREF", 841), ("KAL-GUC", 801), ("S-GUC", 801)], 4, D / "kisa")
    if not denetle("kapi"):
        raise RuntimeError("Teknik kapı geçmedi, ana koşular başlatılmadı. kisa/kapi.json dosyasına bak")
    Y.not_dus("Teknik kapı geçti.")


def hepsi():
    Y.not_dus(" · ".join(f"{a} SHA-256 {sha(a)}" for a in ("belgeler/DCC-GUC-ON-PLAN.md", "simulasyon/dcc-guc/Guc.h", "simulasyon/dcc-guc/denetle.py", "analiz/dcc_guc.py")))
    kapi()
    Y.kos([(k, t) for t in (801, 802) for k in ANA], 22, D / "seri")
    if not denetle("seri", 801, 802):
        raise RuntimeError("801–802 denetimi geçmedi. seri/denetim.json dosyasına bak")
    p = lambda y: json.loads((y / "ozet.json").read_text())["prr300"]
    if all(p(D / f"seri/KAL-GUC-{t}") <= p(EK / f"S-{t}") for t in (801, 802)):      # plandaki boşuna koşma kuralı
        Y.not_dus("KAL-GUC iki tohumda da standardı geçemedi. Plandaki kurala göre kalan dokuz koşu yapılmadı.")
        return
    Y.kos([(k, t) for t in (803, 804, 805) for k in ANA], 22, D / "seri")
    if not denetle("seri", *range(801, 806)):
        raise RuntimeError("Ana koşuların denetimi geçmedi, fark hesaplanmadı. seri/denetim.json dosyasına bak")
    Y.not_dus("On beş koşunun denetimi geçti.")
    subprocess.run([sys.executable, str(ROOT / "analiz/dcc_guc.py")], check=True)
    Y.not_dus("Analiz yazıldı: sonuclar/hibrit/dcc-guc/seri/rapor.md")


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

"""Yönetici. kuru: simülasyonsuz girdi karşılaştırması. kapi: yalnız 4 s'lik kapı. hepsi: kapı, 20 ana koşu, denetim, analiz."""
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
Y.HERE = HERE                                            # isci.py bu klasörden çalışır
Y.KOLLAR = {k: Y.KOLLAR[k] for k in ("WSLA99", "KAL")}
D, TOHUM = Y.DIZI, (*range(861, 866), *range(871, 876))


def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def kuru():
    """Radyo ayarları ana seriyle aynı mı? Yalnız trafik ve tohum satırları farklı olmalı."""
    for t in TOHUM:
        with tempfile.TemporaryDirectory() as g:
            env = {**os.environ, "V2X_DEST": g, "CV2X_SHORT_ARM": "S", "CV2X_SHORT_LENGTH": "1500", "CV2X_HIBRIT_KOL": "WSLA", "CV2X_RSRP_ESIK_DBM": "-110", "CV2X_T2": "99"}
            kod = (f"import sys; sys.path.insert(0, {str(HERE)!r}); import isci; from pathlib import Path; w = Path({g!r}) / 'is'; w.mkdir();"
                   f"r = isci.kos.configure(w, 'esit-standart', {t}); isci.yol(r, {t}); print(r)")
            yol = Path(subprocess.run([sys.executable, "-B", "-c", kod], env=env, check=True, capture_output=True, text=True).stdout.strip().splitlines()[-1])
            ana, fark = ROOT / "sonuclar/hibrit/kal/seri/WSLA99-841", {}
            for ad in ("mode4.ini", "omnetpp.ini", "config_channel.xml", "sidelink_configuration.xml", "highway.net.xml", "highway.sumo.cfg", "highway.launchd.xml", "rerouters.add.xml"):
                f = (yol if ad.startswith(("highway", "rerouters")) else Path(g) / "is") / ad
                a, b = ([re.sub(r'<basedir path="[^"]*"', "<basedir", z).replace(f"studyPairSeed = {s}", "studyPairSeed = #") for z in q.read_text().splitlines()] for q, s in ((f, t), (ana / ad, 841)))
                if a != b:
                    fark[ad] = [(x, y) for x, y in zip(a, b) if x != y][:5]
            print(t, "trafik dışında fark:", fark or "yok", flush=True)
            assert not fark
    print("Kuru deneme geçti.")


def denetle(ne):
    return subprocess.run([sys.executable, str(HERE / "denetle.py"), ne], stdout=subprocess.DEVNULL).returncode == 0


def kapi():
    Y.kos([(k, t) for t in (861, 871) for k in Y.KOLLAR], 4, D / "kisa")
    if not denetle("kapi"):
        raise RuntimeError("Teknik kapı geçmedi, ana koşular başlatılmadı. kisa/kapi.json dosyasına bak")
    Y.not_dus("Teknik kapı geçti.")


def hepsi():
    Y.not_dus(" · ".join(f"{a} SHA-256 {sha(a)}" for a in ("belgeler/TRAFIK-CESIT-ON-PLAN.md", "simulasyon/trafik-cesit/trafik.py", "simulasyon/trafik-cesit/denetle.py", "analiz/trafik_cesit.py")))
    kapi()
    Y.kos([(k, t) for t in TOHUM for k in Y.KOLLAR], 22, D / "seri")
    if not denetle("seri"):
        raise RuntimeError("Ana koşuların denetimi geçmedi, fark hesaplanmadı. seri/denetim.json dosyasına bak")
    Y.not_dus("Yirmi koşunun denetimi geçti.")
    subprocess.run([sys.executable, str(ROOT / "analiz/trafik_cesit.py")], check=True)
    Y.not_dus("Analiz yazıldı: sonuclar/hibrit/trafik-cesit/seri/rapor.md")


if __name__ == "__main__":
    eylem = sys.argv[1]
    if eylem == "kuru":
        kuru()
    else:
        signal.signal(signal.SIGTERM, lambda *_: sys.exit("durdurma isteği"))   # işçiler finally bloğunda kapanır
        try:
            dict(kapi=kapi, hepsi=hepsi)[eylem]()
            Y.not_dus("Tamamlandı." if eylem == "hepsi" else "Kapı denemesi bitti.")
        except BaseException as e:
            Y.not_dus(f"DURDU: {e!r}")
            raise

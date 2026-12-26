"""Yönetici. kuru: simülasyonsuz girdi karşılaştırması. hepsi: teknik kapı, geçerse beş ana koşu, denetim ve analiz.

İş kuyruğu, bellek sınırı ve günlük simulasyon/kal/yonet.py'den gelir; o dosya değiştirilmez.
"""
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
Y.KOLLAR = {"KOR91": ("WSLA", "-110", {"CV2X_T2": "99", "KK_OLASILIK": "0.913"}), "ESIT": ("WSLA", "-110", {"CV2X_T2": "99", "KK_OLASILIK": "0.4"})}
D, TOHUM = Y.DIZI, range(841, 846)


def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def kuru():
    """Her tohumun girdilerini üretir ve arşivdeki WSLA99 ile karşılaştırır. Simülatörü ve SUMO'yu açmaz."""
    for kol, t in (("ESIT", 801), *(("KOR91", t) for t in TOHUM)):
        with tempfile.TemporaryDirectory() as g:
            temel, esik, ek = Y.KOLLAR[kol]
            env = {**os.environ, "V2X_DEST": g, "CV2X_SHORT_ARM": "S", "CV2X_SHORT_LENGTH": "1500", "CV2X_HIBRIT_KOL": temel, "CV2X_RSRP_ESIK_DBM": esik, **ek}
            kod = (f"import sys; sys.path.insert(0, {str(HERE)!r}); import isci; from pathlib import Path; w = Path({g!r}) / 'is'; w.mkdir();"
                   f"r = isci.kos.configure(w, 'esit-standart', {t}); isci.yol(r, {t}); print(r)")
            yol = Path(subprocess.run([sys.executable, "-B", "-c", kod], env=env, check=True, capture_output=True, text=True).stdout.strip().splitlines()[-1])
            ana = ROOT / "sonuclar/hibrit/kal" / ("kisa/WSLA99-801" if t == 801 else f"seri/WSLA99-{t}")
            fark = {}
            for ad in ("mode4.ini", "omnetpp.ini", "config_channel.xml", "sidelink_configuration.xml", "highway.rou.xml", "highway.net.xml", "highway.sumo.cfg", "highway.launchd.xml", "rerouters.add.xml"):
                f = (yol if ad.startswith(("highway", "rerouters")) else Path(g) / "is") / ad
                a, b = ([re.sub(r'<basedir path="[^"]*"', "<basedir", z) for z in q.read_text().splitlines()] for q in (f, ana / ad))   # geçici klasör adı
                if a != b:
                    fark[ad] = [(x, y) for x, y in zip(a, b) if x != y] if len(a) == len(b) else "satır sayısı farklı"
            print(kol, t, "fark:", fark or "yok", flush=True)
            beklenen = {} if kol == "ESIT" else {"omnetpp.ini": [("*.traffic.car[*].lteNic.mac.probResourceKeep = 0.913", "*.traffic.car[*].lteNic.mac.probResourceKeep = 0.4")]}
            assert fark == beklenen, (kol, t)
    print("Kuru deneme geçti: tek fark kalma olasılığı.")


def hepsi():
    Y.not_dus("plan SHA-256 " + sha("belgeler/KAL-KONTROL-ON-PROTOKOL.md") + " · analiz SHA-256 " + sha("analiz/kal_kontrol.py") + " · denetim SHA-256 " + sha("simulasyon/kal-kontrol/denetle.py"))
    Y.kos([("ESIT", 801), ("KOR91", 801)], 4, D / "kisa")
    r = subprocess.run([sys.executable, str(HERE / "denetle.py"), "kapi"])
    k = json.loads((D / "kisa/kapi.json").read_text())
    Y.not_dus(f"Teknik kapı {'geçti' if k['gecti'] else 'GEÇMEDİ'}: {k['esit_satir']} satır aynı, KOR91 kalma planı %{100 * k['kor91']['kalma_orani']:.1f}.")
    if r.returncode or not k["gecti"]:
        raise RuntimeError("Teknik kapı geçmedi, ana koşular başlatılmadı. kisa/kapi.json dosyasına bak")
    Y.kos([("KOR91", t) for t in TOHUM], 22, D / "seri")
    if subprocess.run([sys.executable, str(HERE / "denetle.py"), "seri"]).returncode:
        raise RuntimeError("Ana koşuların denetimi geçmedi, fark hesaplanmadı. seri/denetim.json dosyasına bak")
    Y.not_dus("Beş koşunun denetimi geçti.")
    subprocess.run([sys.executable, str(ROOT / "analiz/kal_kontrol.py")], check=True)
    Y.not_dus("Analiz yazıldı: sonuclar/hibrit/kal-kontrol/seri/rapor.md")


if __name__ == "__main__":
    eylem = sys.argv[1]
    if eylem == "kuru":
        kuru()
    else:
        signal.signal(signal.SIGTERM, lambda *_: sys.exit("durdurma isteği"))   # işçiler finally bloğunda kapanır
        try:
            hepsi()
            Y.not_dus("Tamamlandı.")
        except BaseException as e:
            Y.not_dus(f"DURDU: {e!r}")
            raise

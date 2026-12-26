"""Yönetici. kisa: 4 s teknik kontrol (tohum 801). dalga1: tam ilk deneme, yalnız Berke'nin onayıyla ve kapı geçtiyse."""
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DIZI = Path(os.environ["V2X_DIZI"])
PARALEL = 6
# ad: (temel kol, RSRP eşiği, ek anahtarlar)
KOLLAR = {
    "REF": ("WSLA", "-110", {}),                                              # bütün anahtarlar kapalı
    "WSLA99": ("WSLA", "-110", {"CV2X_T2": "99"}),
    "A4": ("WSLA", "-110", {"CV2X_T2": "99", "CV2X_CEKILIS": "4"}),
    "KAL": ("WSLA", "-110", {"CV2X_T2": "99", "CV2X_KAL": "0.95"}),
    "KALA4": ("WSLA", "-110", {"CV2X_T2": "99", "CV2X_KAL": "0.95", "CV2X_CEKILIS": "4"}),
    "LA99": ("LA", "-120", {"CV2X_T2": "99"}),
}


def not_dus(mesaj):
    print(mesaj, flush=True)
    with (DIZI / "DURUM.md").open("a") as f:
        f.write(f"- {time.strftime('%Y-%m-%d %H:%M:%S %z')} · {mesaj}\n")


def bellek():
    d = {k.rstrip(":"): int(v) for k, v, *_ in (s.split() for s in Path("/proc/meminfo").read_text().splitlines())}
    return 1 - d["MemAvailable"] / d["MemTotal"]


def durdur(proc):
    if proc.poll() is None:
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(15)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()


def kos(isler, sure, ust):
    kuyruk, aktif, sinir = list(isler), {}, PARALEL
    try:
        while kuyruk or aktif:
            while kuyruk and len(aktif) < sinir:
                kol, tohum = kuyruk.pop(0)
                k = ust / f"{kol}-{tohum}"
                k.mkdir(parents=True, exist_ok=True)
                yeni = not (k / "completed.json").exists()
                if yeni and (k / "runtime.json").exists() and not (k / "load.tsv.gz").exists():
                    eski = k / "kesintiler" / str(time.time_ns())
                    eski.mkdir(parents=True)
                    for f in list(k.iterdir()):
                        if f.is_file():
                            f.rename(eski / f.name)
                temel, esik, ek = KOLLAR[kol]
                env = {a: b for a, b in os.environ.items() if not a.startswith("CV2X_")}
                env.update(V2X_DEST=str(k), CV2X_SHORT_ARM="S", CV2X_SHORT_LENGTH="1500", CV2X_HIBRIT_KOL=temel,
                           CV2X_RSRP_ESIK_DBM=esik, **ek)
                port = 27000 + 10 * (tohum % 100) + list(KOLLAR).index(kol)
                with (k / "worker.log").open("a") as log:
                    aktif[kol, tohum] = subprocess.Popen(
                        [sys.executable, "-u", str(HERE / "isci.py"), kol, str(tohum), str(port), str(sure)],
                        env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
                if yeni:
                    not_dus(f"{ust.name}: {kol}-{tohum} başladı ({sure} s).")
            if len(aktif) >= 3 and bellek() > 0.92:
                son = next(reversed(aktif))
                durdur(aktif.pop(son))
                kuyruk.insert(0, son)
                sinir = max(2, len(aktif))
                not_dus(f"Bellek %92'yi geçti, {son} sıraya alındı. Paralel sınır {sinir}.")
            for is_, proc in list(aktif.items()):
                r = proc.poll()
                if r is None:
                    continue
                if r:
                    raise RuntimeError(f"{is_} {r} koduyla çıktı, worker.log ve omnet.log dosyasına bak")
                del aktif[is_]
                k = ust / f"{is_[0]}-{is_[1]}"
                ek = ""
                if (k / "ozet.json").exists():
                    o = json.loads((k / "ozet.json").read_text())
                    ek = f" PRR300 {100 * o['prr300']:.3f}, CBR {100 * o['merkez_cbr']:.2f}, üretim {o['uretim_SHA256'][:12]}."
                sn = json.loads((k / "runtime.json").read_text())["seconds"]
                not_dus(f"{ust.name}: {is_[0]}-{is_[1]} bitti ({sn / 60:.0f} dk).{ek}")
            if aktif:
                time.sleep(3)
    finally:
        for proc in aktif.values():
            durdur(proc)


if __name__ == "__main__":
    eylem = sys.argv[1]
    try:
        if eylem == "kisa":
            kos([(k, 801) for k in KOLLAR], 4, DIZI / "kisa")
        elif eylem == "deneme":   # yalnız hız ve eşitlik ölçümü
            kos([("REF", 801)], 2, DIZI / "deneme")
        elif eylem in ("dalga1", "seri"):
            kapi = json.loads((DIZI / "kisa/kapi.json").read_text())
            if not kapi["gecti"] or kapi["model"] != Path(os.environ["V2X_MODEL"]).parent.name:
                raise RuntimeError("Teknik kapı bu derleme için geçmedi. Önce: calistir.sh kisa, sonra iz.py")
            if eylem == "dalga1":
                kos([(k, 801) for k in ("WSLA99", "A4", "KAL", "KALA4", "LA99", "REF")], 22, DIZI / "dalga1")
            else:   # belgeler/KAL-ON-PROTOKOL.md
                protokol = ROOT / "belgeler/KAL-ON-PROTOKOL.md"
                not_dus(f"seri: ön protokol SHA-256 {hashlib.sha256(protokol.read_bytes()).hexdigest()}")
                kos([(k, t) for t in range(841, 846) for k in ("WSLA99", "KAL", "KALA4", "A4", "LA99")], 22, DIZI / "seri")
        not_dus(f"{eylem} tamamlandı.")
    except BaseException as e:
        not_dus(f"DURDU ({eylem}): {e!r}")
        raise

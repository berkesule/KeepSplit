"""Hibrit dizisinin yöneticisi. Ön protokol: belgeler/HIBRIT-ON-PROTOKOL.md.

teknik : 732 tohumunda dört teslim kolu, 821 tohumunda iki anten kolu ve teknik kapı.
anten  : teknik kapı geçtiyse anten tohumları 821–830 (H, D) · Deney 2 ve 3.
teslim : teslim tohumları 801–810 (S, WS, LA, WSLA) · Deney 1.
tum    : anten, ardından teslim.
esik732 : Ek 7 · dizi-2, −110 dBm, 732 tohumunda S, LA, WSLA ve karar.
esik-teslim : Ek 7 kararı "koşulur" ise dizi-2'de −110 dBm ile teslim tohumları 801–810 · Deney 1.
Tamamlanmış işler SHA-256 ile doğrulanır ve atlanır. Kesilen deneme klasörü ayrı saklanır.
"""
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
TESLIM = ("S", "WS", "LA", "WSLA")
ANTEN = ("H", "D")
TEKNIK_TESLIM, TEKNIK_ANTEN = 732, 821
ANTEN_TOHUM = range(821, 831)
TESLIM_TOHUM = range(801, 811)
PARALEL = 4


def oku(p):
    return json.loads(Path(p).read_text())


def yaz(p, veri):
    tmp = Path(p).with_suffix(".tmp")
    tmp.write_text(json.dumps(veri, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(p)


def not_dus(mesaj):
    print(mesaj, flush=True)
    with (DIZI / "DURUM.md").open("a") as f:
        f.write(f"- {time.strftime('%Y-%m-%d %H:%M:%S %z')} · {mesaj}\n")


def bellek():
    d = {k.rstrip(":"): int(v) for k, v, *_ in (s.split() for s in Path("/proc/meminfo").read_text().splitlines())}
    return 1 - d["MemAvailable"] / d["MemTotal"]


def klasor(kol, tohum):
    return DIZI / f"{kol}-{tohum}"


def tamam(kol, tohum):
    return (klasor(kol, tohum) / "completed.json").exists()


def toplu(isler, ad):
    kuyruk = [i for i in isler]
    aktif = {}
    sinir = PARALEL
    tepe = 0
    basla = time.monotonic()

    def durdur(proc):
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(15)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
    try:
        while kuyruk or aktif:
            while kuyruk and len(aktif) < sinir:
                kol, tohum = is_ = kuyruk.pop(0)
                k = klasor(kol, tohum)
                k.mkdir(exist_ok=True)
                if (k / "runtime.json").exists() and not (k / "load.tsv.gz").exists():
                    deneme = k / "kesintiler" / str(time.time_ns())
                    deneme.mkdir(parents=True)
                    for f in list(k.iterdir()):
                        if f.is_file() and f.name != "girdiler.json":
                            f.rename(deneme / f.name)
                port = 25000 + 20 * TESLIM.index(kol) + tohum % 20 if kol in TESLIM else 25200 + tohum % 50 + 50 * ANTEN.index(kol)
                env = dict(os.environ, V2X_DEST=str(k), CV2X_SHORT_ARM="S", CV2X_SHORT_LENGTH="1500",
                           CV2X_HIBRIT_KOL=kol)
                with (k / "worker.log").open("a") as log:
                    proc = subprocess.Popen([sys.executable, "-u", str(HERE / "isci.py"), kol, str(tohum), str(port)],
                                            env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
                aktif[is_] = proc
                if not tamam(kol, tohum):
                    not_dus(f"{kol}, tohum {tohum} başladı.")
            tepe = max(tepe, bellek())
            if len(aktif) >= 3 and bellek() > 0.92:
                son = next(reversed(aktif))
                durdur(aktif.pop(son))
                kuyruk.insert(0, son)
                sinir = max(2, len(aktif))
                not_dus(f"WSL belleği %92'yi geçti. {son} durduruldu ve tekrar sıraya alındı. Paralel sınır {sinir}.")
            for is_, proc in list(aktif.items()):
                r = proc.poll()
                if r is None:
                    continue
                if r != 0:
                    raise RuntimeError(f"{is_} işçisi {r} koduyla çıktı. worker.log ve omnet.log dosyalarına bakın.")
                del aktif[is_]
                o = oku(klasor(*is_) / "ozet.json")
                not_dus(f"{is_[0]}, tohum {is_[1]} tamam. PRR300 {o.get('prr300')}, merkez CBR {o['merkez_cbr']:.4f}.")
            if aktif:
                time.sleep(5)
    finally:
        for proc in aktif.values():
            durdur(proc)
    sure = DIZI / f"{ad}-sure.json"
    if not sure.exists():
        yaz(sure, dict(duvar_s=time.monotonic() - basla, paralel_sinir=sinir, tepe_WSL_kullanim=tepe))
    return oku(sure)


def teknik():
    isler = [(k, TEKNIK_TESLIM) for k in TESLIM] + [(k, TEKNIK_ANTEN) for k in ANTEN]
    sure = toplu(isler, "teknik")
    o = {k: oku(klasor(k, t) / "ozet.json") for k, t in isler}
    eski = oku(ROOT / "sonuclar/guc-kontrolu/kisa-22/dizi-1/S-732-1500m/ozet.json")
    S = o["S"]
    s_ayni = S["bantlar"] == eski["bands"] and S["uretim_SHA256"] == eski["production_SHA256"]
    secim = lambda k: o[k]["secim"]
    la_commit = lambda k: sum(v for t, v in secim(k).items() if "+la_tut" in t or "+la_tasi" in t)
    kontrol = {
        "uretim_teslim_ayni": len({o[k]["uretim_SHA256"] for k in TESLIM}) == 1,
        "uretim_anten_ayni": len({o[k]["uretim_SHA256"] for k in ANTEN}) == 1,
        "S_732_onceki_kosuyla_ayni": s_ayni,
        "S_sifir_demet": S["csrn"].get("sifir_demet", 0),
        "olumlama_penceresi_altcerceve": S["pad"]["pencere"] if S.get("pad") else 0,
        "WS_erken_secim": secim("WS").get("erken", 0),
        "WS_ackev": o["WS"]["ackev"],
        "LA_plan": o["LA"]["laev"].get("plan", 0),
        "LA_uygulanan": la_commit("LA"),
        "WSLA_zorla": sum(v for t, v in secim("WSLA").items() if t.startswith("zorla")),
        "anten_rxlog": o["H"]["rxlog"],
        "anten_acik_payi": o["D"]["acik_etiket"] / o["D"]["arac"],
        "tepe_WSL_kullanim": sure["tepe_WSL_kullanim"],
    }
    gecti = (kontrol["uretim_teslim_ayni"] and kontrol["uretim_anten_ayni"]
             and (s_ayni or kontrol["S_sifir_demet"] > 0)
             and kontrol["olumlama_penceresi_altcerceve"] > 0 and kontrol["WS_erken_secim"] > 0
             and kontrol["LA_plan"] > 0 and kontrol["LA_uygulanan"] > 0 and kontrol["WSLA_zorla"] > 0
             and kontrol["anten_rxlog"] > 0 and 0.2 <= kontrol["anten_acik_payi"] <= 0.4)
    yaz(DIZI / "teknik-kapi.json", dict(gecti=gecti, kontrol=kontrol,
                                         prr300={k: o[k]["prr300"] for k, _ in isler},
                                         onceki_S_732_prr300=eski["prr300"]))
    not_dus(f"Teknik kapı {'geçti' if gecti else 'GEÇMEDİ'}: {json.dumps(kontrol, ensure_ascii=False)}")
    return gecti


def anten():
    if not teknik():
        raise SystemExit("Teknik kapı geçmedi. Araştırma tohumları başlatılmadı.")
    toplu([(k, t) for t in ANTEN_TOHUM for k in ANTEN], "anten")
    not_dus("Anten tohumları tamamlandı. Analiz: analiz/anten_sagligi.py ve analiz/tanik_duzeltme.py")


def teslim():
    if not oku(DIZI / "teknik-kapi.json")["gecti"]:
        raise SystemExit("Teknik kapı geçmedi.")
    toplu([(k, t) for t in TESLIM_TOHUM for k in TESLIM], "teslim")
    not_dus("Teslim tohumları tamamlandı. Analiz: python -X utf8 analiz/hibrit_teslim.py")


def esik_teslim():
    assert DIZI.name == "dizi-2" and os.environ.get("CV2X_RSRP_ESIK_DBM") == "-110"
    if oku(DIZI / "esik732-karar.json")["karar_Ek7"] != "arastirma_serisi_kosulur":
        raise SystemExit("Ek 7 kararı seriyi koşmayı gerektirmiyor.")
    toplu([(k, t) for t in TESLIM_TOHUM for k in TESLIM], "teslim")
    not_dus("Teslim tohumları tamamlandı. Analiz: python -X utf8 analiz/hibrit_teslim.py --bakis 10")


def tum():
    anten()
    teslim()


def esik732():
    """Ek 7: −110 dBm eşikle 732'de S, LA, WSLA. WS-732 dizi-1'den alınır (eşik kullanmaz)."""
    import gzip
    esik = int(os.environ["CV2X_RSRP_ESIK_DBM"])
    assert DIZI.name == "dizi-2" and esik == -110
    yaz(DIZI / "esik.json", dict(CV2X_RSRP_ESIK_DBM=esik, protokol="belgeler/HIBRIT-ON-PROTOKOL.md Ek 7"))
    kollar = ("S", "LA", "WSLA")
    sure = toplu([(k, TEKNIK_TESLIM) for k in kollar], "esik732")
    d1 = DIZI.parent / "dizi-1"
    o = {k: oku(klasor(k, TEKNIK_TESLIM) / "ozet.json") for k in kollar}
    eski = {k: oku(d1 / f"{k}-{TEKNIK_TESLIM}" / "ozet.json") for k in TESLIM}
    huyg = {}
    with gzip.open(klasor("LA", TEKNIK_TESLIM) / "load.tsv.gz", "rt") as f:
        for satir in f:
            if satir.startswith("HUYG	"):
                e = float(satir.split("	")[9])
                huyg[e] = huyg.get(e, 0) + 1
    kontrol = {
        "uretim_dizi1_ile_ayni": len({o[k]["uretim_SHA256"] for k in kollar} | {eski["WS"]["uretim_SHA256"]}) == 1,
        "LA_HUYG_esikleri": {str(k): v for k, v in sorted(huyg.items())},
        "LA_HUYG_eski_esik_yok": not any(e in (-72.0, -78.0) for e in huyg),
        "LA_plan": o["LA"]["laev"].get("plan", 0),
        "WSLA_zorla": sum(v for t, v in o["WSLA"]["secim"].items() if t.startswith("zorla")),
        "tepe_WSL_kullanim": sure["tepe_WSL_kullanim"],
    }
    prr = {f"{k}(-110)": o[k]["prr300"] for k in kollar}
    prr.update({f"{k}(-72)": eski[k]["prr300"] for k in TESLIM})
    delta = 100 * (eski["WS"]["prr300"] - o["S"]["prr300"])
    karar = "arastirma_serisi_kosulur" if delta >= 0.5 else "arastirma_serisi_kosulmaz"
    yaz(DIZI / "esik732-karar.json", dict(kontrol=kontrol, prr300=prr,
                                          cbr={k: o[k]["merkez_cbr"] for k in kollar},
                                          delta_WS_eksi_S110_puan=delta, karar_Ek7=karar))
    not_dus(f"Ek 7 kontrolü bitti. WS − S(−110) = {delta:+.3f} puan → {karar}. {json.dumps(kontrol, ensure_ascii=False)}")


if __name__ == "__main__":
    try:
        {"teknik": teknik, "anten": anten, "teslim": teslim, "tum": tum, "esik732": esik732, "esik-teslim": esik_teslim}[sys.argv[1]]()
    except Exception as exc:
        not_dus(f"HATA: {exc}")
        raise

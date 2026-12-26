"""Duman testi (protokol dışı): seyrek yolda 10 s, bütün kollar. Yalnız çalışma zamanı hatalarını yakalar."""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIZI = Path(os.environ["V2X_DIZI"]).parent / "duman"
if len(sys.argv) > 1 and sys.argv[1] == "isci":
    kol, port = sys.argv[2], int(sys.argv[3])
    sys.path.insert(0, str(HERE))
    import isci
    from pilot import kos
    import ozet
    isci.SURE = 10

    def yol(road, kol, seed):
        isci.road_geometry(road, isci.UZUNLUK)
        isci.seyrek_rota(road, seed)

    def bitir():
        try:
            o = ozet.ozet(kos.DEST, kol)
        except Exception as exc:  # duman testinde özet eksik olabilir
            o = dict(hata=repr(exc))
        kos.save(kos.DEST / "ozet.json", o)
    isci.pilot.run(seed=899, case="esit-standart", limit=10, port=port,
                   prepare_road=lambda road: yol(road, kol, 899), finalize=bitir)
    sys.exit(0)
procs = []
for i, kol in enumerate(("S", "WS", "LA", "WSLA", "D")):
    k = DIZI / kol
    k.mkdir(parents=True, exist_ok=True)
    for f in k.iterdir():
        if f.is_file():
            f.unlink()
    env = dict(os.environ, V2X_DEST=str(k), CV2X_SHORT_ARM="S", CV2X_SHORT_LENGTH="1500", CV2X_HIBRIT_KOL=kol)
    log = (k / "worker.log").open("w")
    procs.append((kol, subprocess.Popen([sys.executable, "-u", __file__, "isci", kol, str(25900 + i)],
                                        env=env, stdout=log, stderr=subprocess.STDOUT)))
for kol, p in procs:
    print(kol, "çıkış", p.wait(), flush=True)

import os, sys, tempfile
from pathlib import Path
g = Path(tempfile.mkdtemp()); os.environ.update(V2X_DEST=str(g), CV2X_SHORT_ARM="S", CV2X_SHORT_LENGTH="1500", CV2X_HIBRIT_KOL="WSLA"); os.environ.setdefault("V2X_MODEL", "/tmp/yok/model")
sys.path.insert(0, "simulasyon/rakip")
import isci
isci.time.sleep = lambda s: None
n = []
def sahte(hata, kac):
    def f(*a):
        n.append(1); (g / "omnet.log").write_text(str(len(n)))
        if len(n) <= kac: raise RuntimeError(hata)
    return f
isci.calistir = sahte("SUMO exit not confirmed", 1); isci.yinele("K", 1, 1, 1); assert len(n) == 2 and len(list(g.glob("kesintiler/*/omnet.log"))) == 1
n.clear(); isci.calistir = sahte("SUMO exit not confirmed", 9)
try: isci.yinele("K", 1, 1, 1); raise SystemExit("KALDI")
except RuntimeError: assert len(n) == 3
n.clear(); isci.calistir = sahte("Simulation exit 1", 9)
try: isci.yinele("K", 1, 1, 1); raise SystemExit("KALDI")
except RuntimeError: assert len(n) == 1
print("yineleme sınaması geçti")

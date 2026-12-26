"""Derlenen kaynakta bilgi yolunun durağan denetimi."""
import re
import sys
from pathlib import Path

S = Path(sys.argv[1])
oku = lambda p: (S / p).read_text()
phy, cam, mac, tel = oku("stack/phy/layer/LtePhyVUeMode4.cc"), oku("CamOlcum.inc"), oku("stack/mac/layer/LteMacVUeMode4.cc"), oku("Tel.h")
govde = phy[phy.index("void LtePhyVUeMode4::decodeAirFrame("):phy.index("LtePhyVUeMode4::decodeRivValue(")]
sci, tb = govde.split("double pkt_dist = getCoord().distance(lteInfo->getCoord());\n        emit(txRxDistanceTB")
kabul = tb[tb.index("transportBlockAccepted = true;"):tb.index("if (foundCorrespondingSci) {\n                // Need to get the map")]
d = {
    "çözülen blok kaydı yalnız kabul dalında": phy.count("tCozuldu(") == 1 and "tCozuldu(" in kabul,
    "SCI dalında plan okuması paket profilinde kapalı": sci.count(".alinan[") == 1 and re.search(r"if \(hLA\(\) && !tTel\(\)\) \{\s*const auto& kaynak", sci) is not None,
    "plan ve rapor yalnız uygulamaya ulaşan mesajdan": cam.count("tAl(") == 1 and cam.index("void Mode4App::observe") < cam.index("tAl(") < cam.index("void Mode4App::writeCam"),
    "alan yalnız gönderimde dolduruluyor": phy.count("tGonder(") == 1 and phy.count("setEk(") == 1 and not any("setEk(" in x for x in (cam, mac)),
    "komşunun doluluğu ortak bellekten okunmuyor": "} else if (gGuc()) gArac(nodeId_).duyulan[" in cam,
    "eski harita yolu kapalı": "if (tTel()) {}\n    else if (!hAnten()) hToplamaEkle(" in cam,
    "alıcı, gönderenin planını okumuyor": ".plan" not in tel[tel.index("inline void tAl("):].replace("r.plan", ""),
    "mesaj 361 bayt": "cam.setByteLength(size_ + 11 + 16*10);" in cam and "alert->getByteLength()!=361" in phy,
    "EB koruma olasılığı 0,8": "hEB() ? EB_KEEP : probResourceKeep_" in mac and "EB_KEEP = .8" in tel,
}
for a, b in d.items():
    print("geçti" if b else "KALDI", "·", a)
sys.exit(not all(d.values()))

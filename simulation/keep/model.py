"""WSLA-Kal, A4 ve T2 katmanı: simulasyon/hibrit/model.py üstüne. Anahtarlar Kal.h içinde. hibrit/ değişmez."""
from pathlib import Path
import shutil
import sys

src = Path(sys.argv[1]) / "src"
shutil.copy2(Path(__file__).with_name("Kal.h"), src / "Kal.h")
PHY = "stack/phy/layer/LtePhyVUeMode4.cc"
MAC = "stack/mac/layer/LteMacVUeMode4.cc"


def edit(rel, old, new):
    p = src / rel
    s = p.read_text()
    if s.count(old) != 1:
        raise ValueError(f"{rel}: hedef metin {s.count(old)} kez bulundu: {old[:70]!r}")
    p.write_text(s.replace(old, new, 1))


edit("ShortStudy.h", '#include "Hibrit.h"', '#include "Hibrit.h"\n#include "Kal.h"')
edit("Olcum.h", 'std::strcmp(olay,"HUYG")) return skip;',
     'std::strcmp(olay,"HUYG") && std::strcmp(olay,"KALEV") && std::strcmp(olay,"DORTLU")) return skip;')

# T2: k = 100 adayının bir önceki örneği now-1'dir ve seçim anında henüz işlenmemiştir.
p = src / PHY
s = p.read_text()
bas = s.index("LtePhyVUeMode4::candidateList(LteMode4SchedulingGrant* &grant) {")
eski = "for (int i = minSelectionIndex; i <= maxSelectionIndex; i++) {"
i = s.index(eski, bas)
assert i < s.index("// subframes disallowed", bas)
s = s[:i] + "for (int i = minSelectionIndex; i <= maxSelectionIndex - hT2Kes(); i++) {" + s[i + len(eski):]
p.write_text(s)

# A4: adayın bir önceki örneğindeki gerçek ölçüm. Aday k, yayın now+k-1; ölçüm now+k-101.
edit("stack/phy/layer/LtePhyVUeMode4.h", "    bool hUygun(long n, int c, int L, int priority);",
     "    bool hUygun(long n, int c, int L, int priority);\n    KRisk hRisk(int k, int c, int L);")
edit(PHY, "// Lookahead son denetimi: başka bir duyuru", r'''// A4 sıralaması: düşük değer temiz. Rezervasyonu bırakıldığı duyulan ve boş kaynak -130 dBm/RE.
KRisk LtePhyVUeMode4::hRisk(int k, int c, int L) {
    Enter_Method_Silent();
    KRisk r;
    if (k < 1 || k > 99) return r;
    const int tz = translateIndex(100 - k);
    const long an = NOW.inUnit(SIMTIME_MS) + k - 101;
    auto* ilk = sensingWindow_[tz][c];
    // getSensed() kullanılmaz: OpenCV2X kendi yayınını bir önceki alt çerçeveye işaretler (belgeler/KAL-HAZIRLIK.md).
    if (an < 0 || ilk->getSubframeTime().inUnit(SIMTIME_MS) != an || hArac(nodeId_).txZaman[an & 255] == an) return r;
    if (ilk->getReserved() && ilk->getResourceReservationInterval() == 0) {r.deger = -130; r.tur = 1; return r;}
    double lin = 0;
    for (int x = c; x < c + L; ++x) {
        const double v = sensingWindow_[tz][x]->getAverageRSSI();
        if (v != -std::numeric_limits<double>::infinity()) lin += std::pow(10.0, v / 10.0) / (144.0 * L);
    }
    const double sinyal = lin - std::pow(10.0, K_GURULTU_DBM / 10.0);
    if (lin <= 0 || sinyal <= 1e-13) {r.deger = -130; r.tur = 2; return r;}   // <= -130 dBm/RE
    r.deger = 10 * std::log10(sinyal); r.tur = 3;
    return r;
}

// Lookahead son denetimi: başka bir duyuru''')
edit(MAC, '#include "stack/phy/layer/LtePhyVUeMode4.h"\n', r'''#include "stack/phy/layer/LtePhyVUeMode4.h"
// A4: ilk çekiliş WSLA'nın kendi çekilişidir. Eşitlikte önce çekilen kalır.
template <class Cek>
static int hDortlu(LtePhyVUeMode4* phy, int me, const char* yer, int L,
                   const std::vector<std::tuple<double, int, int, bool>>& v, int ilk, Cek cek) {
    if (hCekilis() <= 1) return ilk;
    auto bak = [&](int i) {return phy->hRisk(std::get<1>(v[i]), std::get<2>(v[i]), L);};
    int eniyi = ilk;
    KRisk er = bak(ilk);
    auto& o = olcum("DORTLU");
    o << me << '\t' << yer << '\t' << std::get<1>(v[ilk]) << '\t' << std::get<2>(v[ilk]) << '\t' << er.tur << '\t' << er.deger;
    for (int j = 1; j < hCekilis(); ++j) {
        const int i = cek();
        const KRisk r = bak(i);
        o << '\t' << std::get<1>(v[i]) << '\t' << std::get<2>(v[i]) << '\t' << r.tur << '\t' << r.deger;
        if (r.deger < er.deger) {eniyi = i; er = r;}
    }
    o << '\t' << std::get<1>(v[eniyi]) << '\t' << std::get<2>(v[eniyi]) << '\n';
    return eniyi;
}
''')
edit(MAC, "                                const int i = intuniform(0, v.size() - 1, 1);\n",
     "                                const int i = hDortlu(phy, nodeId_, \"plan\", p.L, v, intuniform(0, v.size() - 1, 1),\n"
     "                                                      [&]() {return int(intuniform(0, v.size() - 1, 1));});\n")
edit(MAC, "    int index = intuniform(0, CSRs.size()-1, 1);\n",
     "    int index = intuniform(0, CSRs.size()-1, 1);\n"
     "    index = hDortlu(check_and_cast<LtePhyVUeMode4*>(getParentModule()->getSubmodule(\"phy\")), nodeId_, \"secim\",\n"
     "                    mode4Grant->getNumSubchannels(), CSRs, index, [&]() {return int(intuniform(0, CSRs.size()-1, 1));});\n")

# Kal: rezervasyon biterken zar yerine son iki yayının 300 m içi raporları.
edit(MAC, "                        const bool tut = tutabilir && dblrand(1) < probResourceKeep_;\n", r'''                        bool tut;
                        if (hKal() > 0 && tutabilir) {
                            int kr[3] = {0, 0, 0}, ka[3] = {0, 0, 0};   // 0: toplam, 1: son-100, 2: son-200
                            for (int m = 1; m <= 2; ++m) {
                                const long s = son - 100L * m;
                                if (s < h.grantBasi || s >= nowMs) continue;
                                const HToplam* q = hToplam(nodeId_, s);
                                if (!q) continue;
                                kr[m] = q->rapor300[h.kanal]; ka[m] = q->ack300[h.kanal];
                                kr[0] += kr[m]; ka[0] += ka[m];
                            }
                            const bool yeter = kr[0] >= WS_MIN_RAPOR;
                            tut = yeter ? ka[0] >= hKal() * kr[0] : dblrand(1) < probResourceKeep_;
                            olcum("KALEV") << nodeId_ << '\t' << son << '\t' << h.grantBasi << '\t' << h.kanal << '\t' << kr[1] << '\t' << ka[1]
                                           << '\t' << kr[2] << '\t' << ka[2] << '\t' << yeter << '\t' << tut << '\n';
                        } else tut = tutabilir && dblrand(1) < probResourceKeep_;
''')

# Hız: her araç her ms'de bütün komşularının HARQ alım kutularını tarıyordu (sürenin yaklaşık %65'i). Kutu yalnız
# insertPdu ile dolar, aynı turda boşalır. Boş kutu atlanır. Olay sırası, rastgele sayılar ve kayıtlar değişmez;
# kapı, anahtarlar kapalıyken arşivle satır satır eşitliği arar.
edit("stack/mac/buffer/harq/LteHarqBufferRx.h", "    bool isMode4_;\n",
     "    bool isMode4_;\n    bool dolu_ = false;   // son taramadan beri PDU girdi mi\n")
edit("stack/mac/buffer/harq/LteHarqBufferRx.h", "    unsigned int purgeCorruptedPdus();\n",
     "    unsigned int purgeCorruptedPdus();\n    bool dolu() const { return dolu_; }\n"
     "    void doluYenile() {\n        dolu_ = false;\n"
     "        for (auto* p : processes_) for (Codeword cw = 0; cw < MAX_CODEWORDS; ++cw)\n"
     "            if (p->getUnitStatus(cw) != RXHARQ_PDU_EMPTY) { dolu_ = true; return; }\n    }\n")
edit("stack/mac/buffer/harq_d2d/LteHarqBufferRxD2D.cc", "    processes_[acid]->insertPdu(cw, pdu);\n",
     "    processes_[acid]->insertPdu(cw, pdu);\n    dolu_ = true;\n")
# Dolu kutuların göndericileri MAC'te sıralı tutulur. Sıra, eski taramadaki harita sırasıyla aynıdır (MacNodeId).
edit("stack/mac/layer/LteMacBase.h", "    HarqRxBuffers harqRxBuffers_;\n",
     "    HarqRxBuffers harqRxBuffers_;\n\n  public:\n    std::set<MacNodeId> hDolu_;\n\n  protected:\n")
edit("stack/mac/buffer/harq_d2d/LteHarqBufferRxD2D.cc", "    dolu_ = true;\n",
     "    dolu_ = true;\n    macOwner_->hDolu_.insert(nodeId_);\n")
edit(MAC, """    for (; hit != het; ++hit)
    {
        pduList=hit->second->extractCorrectPdus();
""", """    const std::vector<MacNodeId> hKutular(hDolu_.begin(), hDolu_.end());
    for (MacNodeId hKim : hKutular)
    {
        hit = harqRxBuffers_.find(hKim);
        if (hit == het) continue;
        pduList=hit->second->extractCorrectPdus();
""")
edit(MAC, """    for (hit= harqRxBuffers_.begin(); hit != het; ++hit)
    {
        purged += hit->second->purgeCorruptedPdus();
    }
""", """    for (MacNodeId hKim : hKutular)
    {
        hit = harqRxBuffers_.find(hKim);
        if (hit == het) {hDolu_.erase(hKim); continue;}
        purged += hit->second->purgeCorruptedPdus();
        hit->second->doluYenile();
        if (!hit->second->dolu()) hDolu_.erase(hKim);
    }
""")

# Bellek: algılama penceresindeki ağaç haritalar düz diziye çevrilir (araç başına 4.000 alt kanal, koşu başına ~1 GB).
shutil.copy2(Path(__file__).with_name("BantHarita.h"), src / "BantHarita.h")
p = src / "stack/phy/layer/Subchannel.h"
s = p.read_text()
assert s.count("std::map<Band, double>") == 6
p.write_text(s.replace("std::map<Band, double>", "BantHarita").replace(
    '#include "common/LteCommon.h"\n', '#include "common/LteCommon.h"\n#include "BantHarita.h"\n', 1))
print("Kal/A4/T2 yaması uygulandı.")

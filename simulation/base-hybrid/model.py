"""Doğrulanmış kısa otoyol modeline W–S, lookahead, anten açığı ve ölçümleri ekle.

Sıra: adim5/model.py (kanal, SCI düzeltmesi, eşlenmiş saat) -> guc-kontrolu/pilot_model.py
-> guc-kontrolu/kisa/model.py (22 s teslim ölçümü) -> bu dosya.
Kol, CV2X_HIBRIT_KOL ortam değişkeniyle seçilir. S kolunda kaynak seçimi değişmez.
"""
from pathlib import Path
import shutil
import sys

src = Path(sys.argv[1]) / "src"
shutil.copy2(Path(__file__).with_name("Hibrit.h"), src / "Hibrit.h")


def edit(path, old, new, count=1):
    p = src / path
    s = p.read_text()
    if s.count(old) != count:
        raise ValueError((path, old[:70], s.count(old)))
    p.write_text(s.replace(old, new))


# --- Ek 7: PSSCH-RSRP eşiği. CV2X_RSRP_ESIK_DBM tanımsızsa OpenCV2X tablosu (1…65) aynen kalır. ---------
edit("stack/phy/layer/LtePhyVUeMode4.cc", """        for (int i = 1; i < 66; i++)
        {
            ThresPSSCHRSRPvector_.push_back(i);
        }""", """        {
            const char* hEsik = std::getenv("CV2X_RSRP_ESIK_DBM");
            for (int i = 1; i < 66; i++)
                ThresPSSCHRSRPvector_.push_back(hEsik ? (std::atoi(hEsik) + 128) / 2 + 1 : i);
        }""")

# --- Ortak başlıklar ve günlük etiketleri -------------------------------------------
edit("ShortStudy.h", '#include "power_link.h"', '#include "power_link.h"\n#include "Hibrit.h"')
edit("ShortStudy.h", "        (success?v.delivered:v.failed)[b->second]++;\n        b->second=-1;",
     "        (success?v.delivered:v.failed)[b->second]++;\n"
     "        hSonuc(v.sender,v.seq,receiver,b->second,success);\n        b->second=-1;")
tags = ["RESEL", "ACKEV", "LAEV", "AWARE", "RUNS", "PAD", "RXLOG", "TXLOG", "ACIK", "HTX", "CSRN", "HUYG"]
edit("Olcum.h", '&& std::strcmp(olay,"CLOCK")) return skip;',
     '&& std::strcmp(olay,"CLOCK")' + "".join(f' && std::strcmp(olay,"{t}")' for t in tags) + ") return skip;")
edit("Olcum.h", "        air.items.erase(id); air.order.pop_front();\n    }\n}",
     r'''        air.items.erase(id); air.order.pop_front();
    }
    if (all) {
        static bool yazildi=false;
        if (!yazildi) {
            yazildi=true;
            const auto& k=hKosu();
            auto& o=olcum("RUNS");
            o << k.basari << '\t' << k.kayip;
            for (int i=1;i<=20;++i) o << '\t' << k.kayipSirasi[i];
            for (int i=1;i<=20;++i) o << '\t' << k.kapananKosu[i];
            o << '\n';
        }
    }
}''')

# --- Kanal: anten/EIRP açığı verici ve alıcı tarafında ek kayıp olarak -----------------
ch = src / "stack/phy/ChannelModel/LteRealisticChannelModel.cc"
s = ch.read_text()
a = s.index("LteRealisticChannelModel::getAttenuation_D2D(")
b = s.index("    noShadowingAttenuation = attenuation;", a)
s = s[:b] + "    attenuation += hAntenKaybi(nodeId, node2_Id);\n" + s[b:]
first = s.index("#include")
s = s[:first] + '#include "Hibrit.h"\n' + s[first:]
ch.write_text(s)

# --- Uygulama: farkındalık, olumlama toplama, anten kayıtları -------------------------
edit("CamOlcum.inc", "    sample.observedMs = simTime().inUnit(SIMTIME_MS);\n",
     r'''    sample.observedMs = simTime().inUnit(SIMTIME_MS);
    hArac(nodeId_).sonAlim[sample.source]=sample.observedMs;
    if (!hAnten()) hToplamaEkle(nodeId_,cam.getTreeId(),sample.distanceCm/100.0);
    else olcum("RXLOG") << nodeId_ << '\t' << sample.source << '\t' << sample.sequence << '\t'
                        << sample.distanceCm << '\t' << sample.rsrpCentiDbm << '\n';
''')
edit("CamOlcum.inc", "    cam.setNorthCm(std::lround(here.y * 100));\n",
     "    cam.setNorthCm(std::lround(here.y * 100));\n"
     "    if (hAnten()) olcum(\"TXLOG\") << nodeId_ << '\\t' << cam.getSno() << '\\t' << here.x << '\\t' << here.y << '\\n';\n")
edit("apps/mode4App/Mode4App.cc", '            olcum("PLAN")', r'''            {
                const auto etiket=hAcikAta(nodeId_,id,seed);
                if (hAnten()) olcum("ACIK") << nodeId_ << '\t' << id << '\t' << etiket.sinif << '\t'
                                            << etiket.acik << '\t' << etiket.tur << '\n';
            }
            olcum("PLAN")''')

# --- PHY ------------------------------------------------------------------------------
edit("stack/phy/layer/LtePhyVUeMode4.h", "class LtePhyVUeMode4 : public LtePhyUeD2D",
     "#include <set>\n#include <tuple>\n#include <unordered_map>\n#include <vector>\n\nclass LtePhyVUeMode4 : public LtePhyUeD2D")
edit("stack/phy/layer/LtePhyVUeMode4.h", "    virtual void computeCSRs(LteMode4SchedulingGrant* &grant);",
     "    virtual void computeCSRs(LteMode4SchedulingGrant* &grant);\n"
     "    std::vector<std::tuple<double, int, int, bool>> candidateList(LteMode4SchedulingGrant* &grant);\n"
     "    std::vector<std::tuple<double, int, int, bool>> hWsSec(std::unordered_map<int, std::set<int>>& possibleCSRs,\n"
     "        LteMode4SchedulingGrant* grant, int totalPossibleCSRs, int sensingWindowLength);\n"
     "    int hKaydirma_ = 0;")
edit("stack/phy/layer/LtePhyVUeMode4.h", "  public:",
     "  public:\n"
     "    std::vector<std::tuple<double, int, int, bool>> hOnSecim(LteMode4SchedulingGrant* grant);\n"
     "    bool hUygun(long n, int c, int L, int priority);")

phy = "stack/phy/layer/LtePhyVUeMode4.cc"
edit(phy, "void LtePhyVUeMode4::computeCSRs(LteMode4SchedulingGrant* &grant) {",
     "std::vector<std::tuple<double, int, int, bool>> LtePhyVUeMode4::candidateList(LteMode4SchedulingGrant* &grant) {")
edit(phy, '''            possibleCSRs.erase(subframeIndex);
        }
    }
''', r'''            possibleCSRs.erase(subframeIndex);
        }
    }

    // Lookahead (Jeon vd.): başkalarının duyurduğu bir sonraki kaynak, algılamaya ek olarak dışlanır.
    int hLaSilinen = 0;
    if (hLA()) {
        auto& ha = hArac(nodeId_);
        const long simdi = NOW.inUnit(SIMTIME_MS);
        for (auto it = ha.alinan.begin(); it != ha.alinan.end();)
            if (it->second.n + 300 < simdi) it = ha.alinan.erase(it); else ++it;
        auto yedek = possibleCSRs;
        std::vector<int> bos;
        for (auto& kv : possibleCSRs) {
            const long hava = simdi + (kv.first - sensingWindowLength) - 1 + hKaydirma_;
            std::vector<int> sil;
            for (int j : kv.second)
                for (const auto& a : ha.alinan)
                    if (hLaCakisir(a.second, hava, j, grantLength)) {sil.push_back(j); break;}
            for (int j : sil) {kv.second.erase(j); ++hLaSilinen;}
            if (kv.second.empty()) bos.push_back(kv.first);
        }
        for (int b : bos) possibleCSRs.erase(b);
        if (possibleCSRs.empty()) {possibleCSRs = yedek; hLaSilinen = -1;}
    }
    if (hWS()) {
        auto secilen = hWsSec(possibleCSRs, grant, totalPossibleCSRs, sensingWindowLength);
        olcum("CSRN") << nodeId_ << '\t' << hKaydirma_ << '\t' << totalPossibleCSRs << '\t' << secilen.size()
                      << '\t' << 0 << '\t' << hLaSilinen << '\n';
        return secilen;
    }
''')
edit(phy, '''    SpsCandidateResources* candidateResourcesMessage = new SpsCandidateResources("CSRs");
    candidateResourcesMessage->setCSRs(optimalCSRs);
    send(candidateResourcesMessage, upperGateOut_);
}''', r'''    // selectBestRSSIs, 20 % payından az aday kaldığında listeyi sıfır demetlerle doldurur.
    // Bu demetler geçmişte bir alt çerçeveyi gösterir. Hepsinde çıkarılır ve sayılır.
    int sifir = 0;
    std::vector<std::tuple<double, int, int, bool>> temiz;
    for (const auto& c : optimalCSRs) {
        if (std::get<1>(c) <= 0) ++sifir; else temiz.push_back(c);
    }
    if (!temiz.empty()) optimalCSRs.swap(temiz);
    olcum("CSRN") << nodeId_ << '\t' << hKaydirma_ << '\t' << totalPossibleCSRs << '\t' << optimalCSRs.size()
                  << '\t' << sifir << '\t' << hLaSilinen << '\n';
    return optimalCSRs;
}

void LtePhyVUeMode4::computeCSRs(LteMode4SchedulingGrant* &grant) {
    auto optimalCSRs = candidateList(grant);
    SpsCandidateResources* candidateResourcesMessage = new SpsCandidateResources("CSRs");
    candidateResourcesMessage->setCSRs(optimalCSRs);
    send(candidateResourcesMessage, upperGateOut_);
}

std::vector<std::tuple<double, int, int, bool>> LtePhyVUeMode4::hOnSecim(LteMode4SchedulingGrant* grant) {
    Enter_Method_Silent();
    hKaydirma_ = 100;
    auto v = candidateList(grant);
    hKaydirma_ = 0;
    return v;
}

// W–S aday puanı. Yarı çift yön dışlaması standarttaki gibi önceden yapılır. Eşik artırımı yoktur.
std::vector<std::tuple<double, int, int, bool>> LtePhyVUeMode4::hWsSec(std::unordered_map<int, std::set<int>>& possibleCSRs,
        LteMode4SchedulingGrant* grant, int totalPossibleCSRs, int Lw) {
    const int gl = grant->getNumSubchannels();
    const long simdi = NOW.inUnit(SIMTIME_MS);
    const double eksi = -std::numeric_limits<double>::infinity();
    auto oran = [](double dbm) {return dbm == -std::numeric_limits<double>::infinity() ? 0.0
        : std::max(0.0, std::min(1.0, (dbm + 110.0) / 110.0));};
    std::vector<std::tuple<double, double, int, int, bool>> puan;
    for (const auto& kv : possibleCSRs) {
        const int S = kv.first;
        for (int j : kv.second) {
            // RSSI: standarttaki gibi önceki dönemlerin ortalaması, en yüksek alt kanal.
            std::vector<double> top(gl, 0.0); std::vector<int> say(gl, 0);
            int idx = S;
            while (idx > Lw) idx -= pStep_;
            while (idx > 0) {
                const int tz = translateIndex(Lw - idx);
                for (int c = j; c < j + gl; ++c) {
                    if (!sensingWindow_[tz][c]->getSensed()) break;
                    const double v = sensingWindow_[tz][c]->getAverageRSSI();
                    if (v != eksi) {top[c-j] += dBmToLinear(v); ++say[c-j];}
                }
                idx -= pStep_;
            }
            double rssi = eksi;
            for (int c = 0; c < gl; ++c) if (say[c]) rssi = std::max(rssi, linearToDBm(top[c] / say[c]));
            // Rezervasyon: bir RRI önceki SCI ve RSRP, en yüksek alt kanal.
            const int tz = translateIndex(Lw - (S - pStep_));
            bool rez = false; double rsrp = eksi;
            for (int c = j; c < j + gl; ++c) {
                auto* sc = sensingWindow_[tz][c];
                if (sc->getReserved() && sc->getResourceReservationInterval() > 0) {
                    rez = true;
                    if (sc->getAverageRSRP() != eksi) rsrp = std::max(rsrp, sc->getAverageRSRP());
                }
            }
            // Olumlama: aynı kaynağın bir RRI önceki alt çerçevesi.
            const long t = simdi + (S - Lw) - 1 - 100;
            const HToplam* g = hToplam(nodeId_, t);
            bool ack = false; double ackOran = 0;
            if (g) for (int c = j; c < j + gl && c < H_KANAL; ++c)
                if (g->ack[c] > 0) {ack = true; ackOran = std::max(ackOran, double(g->ack[c]) / g->rapor[c]);}
            double r = 1000 - WS_RSSI_W * oran(rssi);
            if (rez) r -= WS_RES_PEN + WS_RES_W * oran(rsrp);
            if (ack) r -= WS_ACK_PEN + WS_ACK_W * ackOran;
            puan.emplace_back(r, rssi, S - Lw, j, rez);
        }
    }
    std::random_shuffle(puan.begin(), puan.end());
    std::stable_sort(puan.begin(), puan.end(), [](const std::tuple<double, double, int, int, bool>& a,
        const std::tuple<double, double, int, int, bool>& b) {return std::get<0>(a) > std::get<0>(b);});
    const size_t n = std::min(puan.size(), size_t(std::max(1L, std::lround(totalPossibleCSRs * .2))));
    std::vector<std::tuple<double, int, int, bool>> secilen;
    for (size_t i = 0; i < n; ++i)
        secilen.emplace_back(std::get<1>(puan[i]), std::get<2>(puan[i]), std::get<3>(puan[i]), std::get<4>(puan[i]));
    return secilen;
}

// Lookahead son denetimi: başka bir duyuru veya eşik üstü rezervasyon varsa planı bırak.
bool LtePhyVUeMode4::hUygun(long n, int c, int L, int priority) {
    Enter_Method_Silent();
    const long simdi = NOW.inUnit(SIMTIME_MS);
    const long k = n - simdi + 1;
    if (k < 1 || k > 100) return false;
    bool duyuru = false;
    for (const auto& kv : hArac(nodeId_).alinan)
        if (hLaCakisir(kv.second, n, c, L)) duyuru = true;
    int Lw = pStep_ * 10;
    if (sensingWindowSizeOverride_ > 0) Lw = sensingWindowSizeOverride_;
    const int tz = translateIndex(Lw - (Lw + int(k) - pStep_));
    double lin = 0; bool rez = false; int oncelik = 0;
    for (int x = c; x < c + L; ++x) {
        auto* sc = sensingWindow_[tz][x];
        if (sc->getReserved() && sc->getResourceReservationInterval() > 0) {rez = true; oncelik = sc->getPriority();}
        if (sc->getAverageRSRP() != -std::numeric_limits<double>::infinity()) lin += dBmToLinear(sc->getAverageRSRP());
    }
    bool esikUstu = false;
    const int esik = ThresPSSCHRSRPvector_[priority * 8 + oncelik + 1];
    const double esikDbm = -128 + (esik - 1) * 2;
    if (rez && lin > 0 && linearToDBm(lin / L) > esikDbm) esikUstu = true;
    // Yalnız tanı kaydı. Geri bakış < 0 henüz algılanmamış gelecek alt çerçevedir; translateIndex(-1) pencere başı
    // Lw-1 iken Lw döndürür ve dizinin dışını okur (Ek 7 koşusu 19.18'deki çökme). Bu durumda -1 yazılır.
    auto rezMaske = [&](int ofs) {int m = 0; const int geri = Lw - (Lw + int(k) - pStep_) + ofs;
        if (geri < 0 || geri >= Lw) return -1; const int t2 = translateIndex(geri);
        for (int x = c; x < c + L; ++x) if (sensingWindow_[t2][x]->getReserved()) m |= 1 << (x - c); return m;};
    olcum("HUYG") << nodeId_ << '\t' << n << '\t' << c << '\t' << k << '\t' << duyuru << '\t' << rez << '\t'
                  << (lin > 0 ? linearToDBm(lin / L) : -999) << '\t' << esikDbm << '\t'
                  << rezMaske(1) << '\t' << rezMaske(0) << '\t' << rezMaske(-1) << '\n';
    return !duyuru && !esikUstu;
}''')
edit(phy, '    olcum("SCI_TX") << nodeId_', r'''    hTxKaydet(nodeId_, NOW.inUnit(SIMTIME_MS), sciGrant_->getStartingSubchannel());
    if (!hAnten()) olcum("HTX") << nodeId_ << '\t' << sciGrant_->getStartingSubchannel() << '\t'
                                << SCI->getResourceReservationInterval() << '\n';
    olcum("SCI_TX") << nodeId_''')
edit(phy, "                    sciDecoded_ += 1;", r'''                    if (hLA()) {
                        const auto& kaynak = hArac(lteInfo->getSourceId());
                        const long gonderim = frame->getCreationTime().inUnit(SIMTIME_MS);
                        if (kaynak.plan.gecerli && kaynak.duyuruBasi >= 0 && kaynak.duyuruBasi <= gonderim && kaynak.plan.n > gonderim)
                            hArac(nodeId_).alinan[lteInfo->getSourceId()] = kaynak.plan;
                    }
                    sciDecoded_ += 1;''')
edit(phy, "                auto occupied = decodeRivValue(correspondingSCI, sciInfo);\n",
     "                auto occupied = decodeRivValue(correspondingSCI, sciInfo);\n"
     "                hAckKaydet(nodeId_, radioTxTime.inUnit(SIMTIME_MS), std::get<0>(occupied), std::get<1>(occupied));\n")
edit(phy, "            if (now<6000 || shortArm()==ShortArm::Range)\n", r'''            if (!hAnten()) {
                if (hPencere() < 0) {
                    const long pad = hTbsBit() - 8L * long(mac->getByteLength());
                    hPencere() = int(std::max(0L, std::min(100L, pad / H_KANAL)));
                    olcum("PAD") << nodeId_ << '\t' << hTbsBit() << '\t' << mac->getByteLength() << '\t' << hPencere() << '\n';
                }
                hSnapAl(nodeId_, alert->getTreeId(), now);
                auto& ha = hArac(nodeId_);
                const auto& konum = lteInfo->getCoord();
                if (now >= 7000 && now < 21000 && inCentre(konum.x) && now / 1000 != ha.sonOrnek / 1000) {
                    ha.sonOrnek = now;
                    int B = 0, A = 0;
                    for (const auto* ue : *binder_->getUeList()) {
                        if (ue->id == nodeId_) continue;
                        if (konum.distance(ue->phy->getCoord()) > 300) continue;
                        ++B;
                        auto f = ha.sonAlim.find(ue->id);
                        if (f != ha.sonAlim.end() && now - f->second <= 1000) ++A;
                    }
                    olcum("AWARE") << nodeId_ << '\t' << B << '\t' << A << '\n';
                }
            }
            if (now<6000 || shortArm()==ShortArm::Range)
''')

# --- MAC ------------------------------------------------------------------------------
# Ek 7 madde 8: OpenCV2X yarışı. Bir alıcı, daha önce hiç almadığı bir göndericinin verisini aldığında yeni bir
# HARQ alıcı tamponu açar ve kurucusu göndericinin MAC'ini arar. Gönderici aynı anda yoldan silinmişse arama boş
# döner, check_and_cast simülasyonu durdurur (WSLA-802, t = 17,2 s). Bu durumda paket atılır ve konsola yazılır.
# Gönderici varken davranış aynıdır.
edit("stack/mac/layer/LteMacBase.cc", """            // FIXME: possible memory leak
            LteHarqBufferRx *hrb;""", """            // FIXME: possible memory leak
            if (getMacByMacNodeId(src) == nullptr) {
                std::cout << "HIBRIT_SILINMIS_GONDERICI\\t" << NOW << '\\t' << nodeId_ << '\\t' << src << std::endl;
                delete pdu;
                return;
            }
            LteHarqBufferRx *hrb;""")
mac = "stack/mac/layer/LteMacVUeMode4.cc"
edit(mac, '#include "Olcum.h"\n', '#include "Olcum.h"\n#include "stack/phy/layer/LtePhyVUeMode4.h"\n')
edit(mac, "            if (randomReReserve < probResourceKeep_)",
     "            if (!hLA() && randomReReserve < probResourceKeep_)  // LA kollarında karar duyuru anında verilir")
edit(mac, '''            if (schedulingGrant_ == NULL)
            {
                macGenerateSchedulingGrant(remainingTime_, lteInfo->getPriority(), pkt->getBitLength());
            }
            else if ((schedulingGrant_ != NULL && periodCounter_ > remainingTime_))''', r'''            {
                const long nowMs = NOW.inUnit(SIMTIME_MS);
                auto& h = hArac(nodeId_);
                auto* g = dynamic_cast<LteMode4SchedulingGrant*>(schedulingGrant_);
                if (g && h.grantBasi >= 0 && g->getTotalGrantedBlocks() > 0) {
                    const long son = h.grantBasi + 100L * h.rc;  // OpenCV2X: rc+1 yayın, sonuncusunda RRI=0
                    auto planla = [&](bool tutabilir, bool erken) {
                        HPlan p; p.karar = nowMs; p.erken = erken; p.L = g->getNumSubchannels();
                        const bool tut = tutabilir && dblrand(1) < probResourceKeep_;
                        if (tut) {p.tut = true; p.n = son + 100; p.c = h.kanal; p.gecerli = true;}
                        else {
                            auto* phy = check_and_cast<LtePhyVUeMode4*>(getParentModule()->getSubmodule("phy"));
                            auto v = phy->hOnSecim(g);
                            if (!v.empty()) {
                                const int i = intuniform(0, v.size() - 1, 1);
                                p.n = nowMs + std::get<1>(v[i]) - 1 + 100; p.c = std::get<2>(v[i]); p.gecerli = true;
                            }
                        }
                        h.plan = p; h.duyuruBasi = nowMs;
                        olcum("LAEV") << nodeId_ << "\tplan\t" << p.gecerli << '\t' << p.tut << '\t' << p.erken << '\t'
                                      << p.n << '\t' << p.c << '\t' << son << '\n';
                    };
                    // W–S tepkisi: raporlama penceresi tamamlanmış kendi yayınları değerlendirilir.
                    bool tetik = false;
                    for (const auto& tx : h.kendiTx) {
                        if (tx.first < h.grantBasi || tx.first <= h.sonDeger || nowMs - tx.first < 100) continue;
                        h.sonDeger = tx.first;
                        const HToplam* t = hToplam(nodeId_, tx.first);
                        const int r = t ? t->rapor[tx.second] : 0, a = t ? t->ack[tx.second] : 0;
                        const int r3 = t ? t->rapor300[tx.second] : 0, a3 = t ? t->ack300[tx.second] : 0;
                        olcum("ACKEV") << nodeId_ << '\t' << tx.first << '\t' << tx.second << '\t' << r << '\t' << a
                                       << '\t' << r3 << '\t' << a3 << '\n';
                        tetik = r >= WS_MIN_RAPOR && a < WS_ACK_ESIK * r;
                    }
                    tetik = tetik && hWS() && nowMs - h.sonErken >= WS_HISTEREZ_MS;
                    if (h.zorla && nowMs >= h.zorlaZaman) {
                        h.zorla = false; h.sebep = "zorla";
                        delete schedulingGrant_; schedulingGrant_ = NULL; h.grantBasi = -1;
                    } else if (tetik) {
                        h.sonErken = nowMs;
                        if (hKol() == HKol::WS) {
                            h.sebep = "erken";
                            delete schedulingGrant_; schedulingGrant_ = NULL; h.grantBasi = -1;
                        } else {
                            planla(false, true);
                            h.zorla = true; h.zorlaZaman = nowMs + 50;
                        }
                    } else if (hLA() && !h.plan.gecerli && son >= nowMs && son - 100 < nowMs) {
                        planla(true, false);
                    }
                }
            }
            if (schedulingGrant_ == NULL)
            {
                macGenerateSchedulingGrant(remainingTime_, lteInfo->getPriority(), pkt->getBitLength());
            }
            else if ((schedulingGrant_ != NULL && periodCounter_ > remainingTime_))''')
edit(mac, "    simtime_t selectedStartTime = (simTime() + SimTime(std::get<1>(selectedCR), SIMTIME_MS) - TTI).trunc(SIMTIME_MS);\n",
     r'''    simtime_t selectedStartTime = (simTime() + SimTime(std::get<1>(selectedCR), SIMTIME_MS) - TTI).trunc(SIMTIME_MS);
    auto& hsec = hArac(nodeId_);
    std::string hTur = hsec.sebep;
    hsec.sebep = "dogal"; hsec.zorla = false;
    if (hLA() && hsec.plan.gecerli) {
        auto* phy = check_and_cast<LtePhyVUeMode4*>(getParentModule()->getSubmodule("phy"));
        if (phy->hUygun(hsec.plan.n, hsec.plan.c, hsec.plan.L, mode4Grant->getSpsPriority())) {
            selectedStartTime = SimTime(hsec.plan.n, SIMTIME_MS);
            std::get<2>(selectedCR) = hsec.plan.c;
            hTur += hsec.plan.tut ? "+la_tut" : "+la_tasi";
        } else {
            hTur += "+la_geri";
        }
        hsec.plan.gecerli = false;
    }
''')
edit(mac, "    expirationCounter_= (mode4Grant->getResourceReselectionCounter() * periodCounter_) + 1;\n",
     r'''    expirationCounter_= (mode4Grant->getResourceReselectionCounter() * periodCounter_) + 1;
    hTbsBit() = maximumCapacity_;
    hsec.grantBasi = selectedStartTime.inUnit(SIMTIME_MS);
    hsec.kanal = initiailSubchannel;
    hsec.rc = mode4Grant->getResourceReselectionCounter();
    olcum("RESEL") << nodeId_ << '\t' << hTur << '\t' << hsec.grantBasi << '\t' << hsec.kanal << '\t'
                   << hsec.rc << '\t' << CSRs.size() << '\n';
''')

edit(phy, "    if (sciGrant_->getExpiration() != 0)\n",
     "    if (sciGrant_->getExpiration() != 0 || (hLA() && hArac(nodeId_).plan.gecerli && hArac(nodeId_).plan.tut))\n")

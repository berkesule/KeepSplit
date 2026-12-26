// Hibrit kaynak seçimi ve anten sağlığı deneylerinin ortak durumu.
// W–S: Wendland & Schaefer, "Feedback-Based Hidden-Terminal Mitigation for Distributed
//      Scheduling in Cellular V2X", IFIP Networking 2020.
// LA:  Jeon, Kuk, Kim, "Reducing Message Collisions in Sensing-Based SPS by Using
//      Reselection Lookaheads in Cellular V2X", Sensors 18(12):4388, 2018.
// Tek iş parçacıklı OMNeT++ sürecinde her araç için süreç içi durum tutulur.
#pragma once
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <deque>
#include <map>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>
#include <omnetpp.h>

enum class HKol { S, WS, LA, WSLA, H, D };
inline HKol hKol() {
    static const HKol kol=[]() {
        const char* e=std::getenv("CV2X_HIBRIT_KOL");
        const std::string s=e ? e : "";
        if (s=="S") return HKol::S;
        if (s=="WS") return HKol::WS;
        if (s=="LA") return HKol::LA;
        if (s=="WSLA") return HKol::WSLA;
        if (s=="H") return HKol::H;
        if (s=="D") return HKol::D;
        throw std::logic_error("CV2X_HIBRIT_KOL tanımsız");
    }();
    return kol;
}
inline bool hWS() {return hKol()==HKol::WS || hKol()==HKol::WSLA;}
inline bool hLA() {return hKol()==HKol::LA || hKol()==HKol::WSLA;}
inline bool hAnten() {return hKol()==HKol::H || hKol()==HKol::D;}

// W–S yayımlanmış değerleri: olumlama oranı %60, histerezis 3 s, puan ağırlıkları.
constexpr double WS_ACK_ESIK=0.60;
constexpr long WS_HISTEREZ_MS=3000;
constexpr int WS_MIN_RAPOR=5;          // ön protokolde sabitlenen uygulama seçimi
constexpr double WS_RSSI_W=250, WS_RES_PEN=250, WS_RES_W=250, WS_ACK_PEN=125, WS_ACK_W=125;
constexpr int H_KANAL=4;
constexpr long H_ACIK_BASLANGIC_MS=8000;   // anten/EIRP açığının başladığı an

struct HPlan {bool gecerli=false, tut=false, erken=false; long n=0, karar=0; int c=0, L=2;};
struct HToplam {
    long zaman=-1;
    std::array<uint16_t,H_KANAL> rapor{}, ack{}, rapor300{}, ack300{};
};
struct HSnap {long son=0; int uzunluk=0; std::vector<uint8_t> bilinen, bit;};
struct HArac {
    // Raporlayan taraf: çözülen TB'lerin alt çerçeve ve alt kanalları, kendi yayın anları.
    std::array<long,256> ackZaman, txZaman;
    std::array<uint8_t,256> ackBit;
    // Toplayan taraf: alınan matrislerin alt çerçeve ve alt kanal bazında toplamı.
    std::vector<HToplam> toplam=std::vector<HToplam>(2048);
    // Kendi yayınları ve W–S tepkisi.
    std::deque<std::pair<long,int>> kendiTx;
    long sonDeger=-1, sonErken=-1000000, grantBasi=-1, zorlaZaman=0;
    int kanal=-1, rc=0;
    bool zorla=false;
    std::string sebep="ilk";
    // Lookahead.
    HPlan plan;
    long duyuruBasi=-1;
    std::map<int,HPlan> alinan;
    // Farkındalık.
    std::unordered_map<int,long> sonAlim;
    long sonOrnek=-1;
    HArac() {ackZaman.fill(-1); txZaman.fill(-1); ackBit.fill(0);}
};
inline HArac& hArac(int id) {
    static std::map<int,HArac> filo;
    return filo[id];
}

// Duyurulan kaynak yeni akımın ilk yayınıdır ve her RRI'da tekrar kullanılır. İlk yayın algılandıktan
// sonra SCI rezervasyonu görünür. Bir dönem kaydırmalı ön seçim için n, n+100 ve n+200 dışlanır.
inline bool hLaCakisir(const HPlan& p,long hava,int c,int L) {
    if (hava < p.n || (hava - p.n) % 100 != 0 || (hava - p.n) / 100 > 2) return false;
    return c < p.c + p.L && p.c < c + L;
}
inline void hAckKaydet(int me,long s,int c,int L) {
    auto& a=hArac(me);
    const int i=int(s&255);
    if (a.ackZaman[i]!=s) {a.ackZaman[i]=s; a.ackBit[i]=0;}
    for (int j=c;j<c+L && j<H_KANAL;++j) a.ackBit[i]|=uint8_t(1u<<j);
}
inline void hTxKaydet(int me,long s,int c) {
    auto& a=hArac(me);
    a.txZaman[s&255]=s;
    a.kendiTx.emplace_back(s,c);
    while (a.kendiTx.size()>64) a.kendiTx.pop_front();
}

// Matris, CAM'in taşıma bloğundaki dolgu bitlerinde gider. Paket kimliğiyle saklanır.
inline std::map<long,HSnap>& hSnaplar() {static std::map<long,HSnap> m; return m;}
inline std::deque<std::pair<long,long>>& hSnapSira() {static std::deque<std::pair<long,long>> d; return d;}
inline int& hPencere() {static int w=-1; return w;}
inline long& hTbsBit() {static long b=-1; return b;}
inline void hSnapAl(int me,long tree,long now) {
    const int W=hPencere();
    if (W<=0) return;
    auto& a=hArac(me);
    HSnap s;
    s.son=now-1; s.uzunluk=W; s.bilinen.resize(W); s.bit.resize(W);
    for (int k=0;k<W;++k) {
        const long t=now-1-k;
        const int i=int(t&255);
        const bool yayin=a.txZaman[i]==t;          // yarı çift yön: bilgi yok
        s.bilinen[k]=!yayin;
        s.bit[k]=(!yayin && a.ackZaman[i]==t) ? a.ackBit[i] : 0;
    }
    hSnaplar()[tree]=std::move(s);
    hSnapSira().emplace_back(now,tree);
    while (!hSnapSira().empty() && now-hSnapSira().front().first>1000) {
        hSnaplar().erase(hSnapSira().front().second);
        hSnapSira().pop_front();
    }
}
inline void hToplamaEkle(int me,long tree,double mesafe) {
    auto it=hSnaplar().find(tree);
    if (it==hSnaplar().end()) return;
    const auto& s=it->second;
    auto& a=hArac(me);
    for (int k=0;k<s.uzunluk;++k) {
        if (!s.bilinen[k]) continue;
        const long t=s.son-k;
        auto& g=a.toplam[t&2047];
        if (g.zaman!=t) {g=HToplam(); g.zaman=t;}
        for (int c=0;c<H_KANAL;++c) {
            const bool b=(s.bit[k]>>c)&1;
            ++g.rapor[c]; g.ack[c]+=b;
            if (mesafe<=300) {++g.rapor300[c]; g.ack300[c]+=b;}
        }
    }
}
inline const HToplam* hToplam(int me,long t) {
    const auto& g=hArac(me).toplam[t&2047];
    return g.zaman==t ? &g : nullptr;
}

// Art arda kayıp: merkezdeki yayınların 300 m içindeki alıcı çiftleri.
struct HZincir {int sonSira=-2; int kosu=0;};
struct HKosu {
    std::unordered_map<uint64_t,HZincir> cift;
    std::array<long,21> kayipSirasi{}, kapananKosu{};
    long basari=0, kayip=0;
};
inline HKosu& hKosu() {static HKosu k; return k;}
inline void hSonuc(int sender,int seq,int receiver,int band,bool basari) {
    auto& k=hKosu();
    const uint64_t key=(uint64_t(uint32_t(sender))<<32)|uint32_t(receiver);
    auto& z=k.cift[key];
    if (band>2) {z.sonSira=-2; z.kosu=0; return;}   // 300 m dışı zinciri keser
    if (z.sonSira!=seq-1) z.kosu=0;                 // gözlenmeyen mesaj: sansürlü başlangıç
    z.sonSira=seq;
    if (basari) {
        ++k.basari;
        if (z.kosu>0) ++k.kapananKosu[std::min(z.kosu,20)];
        z.kosu=0;
    } else {
        ++k.kayip;
        ++z.kosu;
        ++k.kayipSirasi[std::min(z.kosu,20)];
    }
}

// Anten/EIRP açığı. Sağlıklı kolda aynı araçlar etiketlenir, açık uygulanmaz.
struct HAcik {double tx=0, rx=0;};
inline std::unordered_map<int,HAcik>& hAciklar() {static std::unordered_map<int,HAcik> m; return m;}
inline double hAntenKaybi(int tx,int rx) {
    static const bool aktif=hKol()==HKol::D;
    if (!aktif) return 0;
    // Arıza 8. saniyede başlar. Öncesi, aracın kendi sağlıklı referansını öğrenebileceği dönemdir.
    if (omnetpp::simTime() < omnetpp::SimTime(H_ACIK_BASLANGIC_MS, omnetpp::SIMTIME_MS)) return 0;
    const auto& m=hAciklar();
    double d=0;
    auto a=m.find(tx); if (a!=m.end()) d+=a->second.tx;
    auto b=m.find(rx); if (b!=m.end()) d+=b->second.rx;
    return d;
}
struct HEtiket {int sinif=-1; double acik=0; int tur=0;};
inline HEtiket hAcikAta(int me,const std::string& dis,int tohum) {
    uint64_t h=1469598103934665603ULL;
    const std::string anahtar=dis+"#"+std::to_string(tohum);
    for (unsigned char ch:anahtar) {h^=ch; h*=1099511628211ULL;}
    const double u=double(h>>11)*(1.0/9007199254740992.0);
    HEtiket e;
    if (u<0.30) {
        static const double D[4]={3,6,8,10};
        e.sinif=std::min(7,int(u/0.0375));
        e.acik=D[e.sinif%4];
        e.tur=e.sinif/4;                      // 0: yalnız verici, 1: verici ve alıcı (anten/kablo)
        if (hKol()==HKol::D) {HAcik a; a.tx=e.acik; a.rx=e.tur==1 ? e.acik : 0.0; hAciklar()[me]=a;}
    }
    return e;
}

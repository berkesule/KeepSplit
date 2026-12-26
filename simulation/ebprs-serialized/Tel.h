// Gerçek paket profili ve EB-PRS kolu. CV2X_TEL tanımsızsa hiçbir davranış ve kayıt değişmez.
//   CV2X_TEL=1       rapor, sonraki yer ve doluluk yalnız CAM'in 32 baytlık alanında gider, yalnız veri bloğu çözülünce okunur
//   CV2X_TEL_IZ=1    teknik kontrol: her alım ayrıca yazılır (TELRX)
// Kol EB (CV2X_HIBRIT_KOL=EB): Hyeon vd., JCN 26(2), 2024, Algoritma 1-3. Yalnız CV2X_TEL=1 ile çalışır.
#pragma once
#include <unordered_map>
#include "Cift.h"
#include "TelCekirdek.h"
inline bool tTel() {static const bool v = hOrtam("CV2X_TEL", 0) > 0; return v;}
inline bool tIz() {static const bool v = hOrtam("CV2X_TEL_IZ", 0) > 0; return v;}
inline bool hEB() {static const bool v = hKol() == HKol::EB; if (v && !tTel()) throw std::logic_error("EB kolu CV2X_TEL ister"); return v;}
constexpr double EB_BETA = .5, EB_KEEP = .8;   // Tablo III

struct TArac {
    uint64_t adres = 0;                        // PLAN anında araç adından
    tel::Eb eb;
    std::unordered_map<long, long> dilim;      // mesaj kimliği -> alıcının kendi ölçtüğü yayın dilimi (yalnız çözülen bloklar)
    long sonFark = -1;                         // sabit saatli farkındalık örneğinin saniyesi
};
inline TArac& tArac(int id) {static std::map<int, TArac> filo; return filo[id];}

// Gönderen: yalnız kendi bildikleriyle 32 bayt. now: yayın dilimi. now-1 henüz çözülmedi (d2dDecodingTimer en son çalışır): bilinmiyor.
inline tel::Alan tGonder(int me, long now) {
    const int cbr = gGuc() ? tel::nicele(gArac(me).duz) : 0;
    if (hEB()) return tArac(me).eb.gonder(now, cbr);
    const auto& a = hArac(me);
    tel::Rapor r;
    r.cbr = cbr;
    for (int k = 0; k < tel::DILIM; ++k) {
        const long t = now - 1 - k;
        const int i = int(t & 255);
        if (k == 0 || t < 0 || a.txZaman[i] == t) {r.durum[k] = 4; continue;}
        const int b = a.ackZaman[i] == t ? a.ackBit[i] : 0;
        if (b != 0 && b != 3 && b != 12 && b != 15) throw std::logic_error("beklenmeyen alt kanal kalıbı");
        r.durum[k] = uint8_t((b & 1) + 2 * (b >> 2 & 1));
    }
    if (a.plan.gecerli && a.duyuruBasi >= 0 && a.duyuruBasi <= now && a.plan.n > now) {
        if (a.plan.L != 2) throw std::logic_error("plan uzunluğu");
        r.plan = true; r.uzak = int(a.plan.n - now); r.kanal = a.plan.c;
    }
    return tel::paketle(r);
}
// Alıcı, fiziksel katman: veri bloğu çözüldü. Dilimi alıcı kendi saatinden bilir.
inline void tCozuldu(int me, int kim, long mesaj, long dilim) {
    auto& a = tArac(me);
    a.dilim[mesaj] = dilim;
    if (hEB()) a.eb.cozuldu(tArac(kim).adres);  // adres ikinci katman başlığındaki kaynak kimliğidir
}
// Alıcı, uygulama: baytlar açılır. Bilgi edinmenin tek yolu budur.
inline void tAl(int me, int kim, long mesaj, const tel::Alan& x, double mesafe, long now) {
    auto& t = tArac(me);
    auto it = t.dilim.find(mesaj);
    if (it == t.dilim.end()) throw std::logic_error("çözülmemiş blok uygulamaya ulaştı");
    const long dilim = it->second;
    t.dilim.erase(it);
    if (hEB()) {
        int cbr; const auto s = tel::acSuzgec(x, cbr);
        t.eb.rapor(s, dilim, t.adres);
        if (gGuc()) gArac(me).duyulan[kim] = {now, cbr / 255.0};
        return;
    }
    const auto r = tel::ac(x);
    auto& a = hArac(me);
    for (int k = 0; k < tel::DILIM; ++k) {
        if (r.durum[k] == 4) continue;
        const long s = dilim - 1 - k;
        auto& g = a.toplam[s & 2047];
        if (g.zaman != s) {g = HToplam(); g.zaman = s;}
        for (int c = 0; c < H_KANAL; ++c) {
            const bool b = r.durum[k] >> (c / 2) & 1;
            ++g.rapor[c]; g.ack[c] += b;
            if (mesafe <= 300) {++g.rapor300[c]; g.ack300[c] += b;}
        }
    }
    if (r.plan) {HPlan p; p.gecerli = true; p.n = dilim + r.uzak; p.c = r.kanal; p.L = 2; a.alinan[kim] = p;}
    if (gGuc()) gArac(me).duyulan[kim] = {now, r.cbr / 255.0};
}
inline std::string tHex(const tel::Alan& a) {
    static const char* d = "0123456789abcdef";
    std::string s;
    for (uint8_t b : a) {s += d[b >> 4]; s += d[b & 15];}
    return s;
}

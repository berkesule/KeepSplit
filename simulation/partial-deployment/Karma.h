// Kısmi yaygınlık. CV2X_KARMA tanımsız ya da 0 ise hiçbir davranış ve kayıt değişmez.
//   CV2X_KARMA=0.5   araçların yaklaşık bu payı donanımlı: kolun kendi yöntemini kullanır, 32 baytlık alanı doldurur ve okur.
//                    Kalanlar standart SB-SPS (kol S) gibi davranır, alanı boş (sıfır) gönderir, gelen alanı okumaz.
// Kollar ve eşikler ortam değişkenlerinden bir kez okunuyor. Karma kipte her bayrak, o anda kodu çalışan aracın
// (OMNeT++ bağlam modülü) donanımına göre yanıt verir. Araç, uygulama katmanı kurulurken (PLAN) kaydedilir.
// Bağlamı bilinmeyen bir sorgu hata fırlatır: teknik kontrol böyle bir yolu yakalamalı.
#pragma once
#include <cstdlib>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <omnetpp.h>
#include "KarmaCekirdek.h"

inline double kPay() {static const double v = []() {const char* e = std::getenv("CV2X_KARMA"); return e && *e ? std::atof(e) : 0.0;}(); return v;}
inline bool kKarma() {return kPay() > 0;}
inline std::unordered_map<int, int>& kModul() {static std::unordered_map<int, int> m; return m;}   // araç modülü kimliği -> 1/0
inline std::unordered_map<int, int>& kDugum() {static std::unordered_map<int, int> m; return m;}   // MAC düğüm kimliği -> 1/0
inline int kKaydet(int modul, int dugum, const std::string& ad, long tohum) {
    const int d = karma::donanimli(ad, tohum, kPay()) ? 1 : 0;
    kModul()[modul] = d;
    kDugum()[dugum] = d;
    return d;
}
// Kodu o anda çalışan aracın donanımı. Karma kip kapalıysa herkes donanımlı sayılır.
inline bool kSimdi() {
    if (!kKarma()) return true;
    const omnetpp::cModule* m = omnetpp::getSimulation()->getContextModule();
    for (; m; m = m->getParentModule()) {
        const auto it = kModul().find(m->getId());
        if (it != kModul().end()) return it->second == 1;
    }
    throw std::logic_error("karma: kodu çalışan araç bilinmiyor");
}
inline bool kDonanimli(int dugum) {
    if (!kKarma()) return true;
    const auto it = kDugum().find(dugum);
    if (it == kDugum().end()) throw std::logic_error("karma: araç kaydı yok");
    return it->second == 1;
}

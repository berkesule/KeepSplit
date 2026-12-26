// Doluluğa göre güç kısma. CV2X_GUC=1 yoksa hiçbir davranış değişmez. Ayar: sonuclar/hibrit/dcc-analiz/SINAMA-PLANI.md
// Araç her 100 ms'de kendi ETSI CBR'sini ölçer (yumuşatma 0,2), son 1 s'de duyduğu komşuların CAM'le bildirdiği değerlerle
// karşılaştırır, en büyüğüne göre gücünü ayarlar: CBR <= 0,60 -> 23 dBm, >= 0,80 -> 14 dBm, arası doğrusal; P += 0,5 (g - P).
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <map>
#include <utility>
constexpr double G_ALT = 0.60, G_UST = 0.80, G_ENCOK = 23, G_ENAZ = 14, G_ADIM = 0.5, G_DUZ = 0.2;
constexpr long G_OMUR_MS = 1000;
inline bool gGuc() {static const bool v = []() {const char* e = std::getenv("CV2X_GUC"); return e && *e == '1';}(); return v;}
inline double gHedef(double u) {return u <= G_ALT ? G_ENCOK : u >= G_UST ? G_ENAZ : G_ENCOK + (G_ENAZ - G_ENCOK) * (u - G_ALT) / (G_UST - G_ALT);}
struct GArac {
    double duz = -1, yayilan = 0, ortak = 0, guc = G_ENCOK;
    std::map<int, std::pair<long, double>> duyulan;          // komşu -> (alım anı ms, bildirdiği doluluk)
    void olc(double cbr, long ms) {
        duz = duz < 0 ? cbr : G_DUZ * cbr + (1 - G_DUZ) * duz;
        ortak = duz;
        for (auto i = duyulan.begin(); i != duyulan.end();) {
            if (ms - i->second.first > G_OMUR_MS) i = duyulan.erase(i);
            else {ortak = std::max(ortak, i->second.second); ++i;}
        }
        guc += G_ADIM * (gHedef(ortak) - guc);
    }
    int dbm() const {return int(std::lround(guc));}           // simülatörün araç başına gücü tam sayıdır
};
inline GArac& gArac(int id) {static std::map<int, GArac> filo; return filo[id];}

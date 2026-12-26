// WSLA-Kal, A4 ve T2 anahtarları. Üç değişken de tanımsızsa hiçbir davranış ve kayıt değişmez.
//   CV2X_T2=99       seçim penceresinin henüz ölçülmemiş son yuvası listeye alınmaz
//   CV2X_CEKILIS=4   A4: listeden geri koyarak dört çekiliş, son ölçümü en temiz olan alınır
//   CV2X_KAL=0.95    Kal: 300 m içindeki komşuların bu payı son yayınları duyduysa rezervasyon korunur
#pragma once
#include <cstdlib>
#include "Hibrit.h"
inline double hOrtam(const char* ad, double yok) {const char* e = std::getenv(ad); return e && *e ? std::atof(e) : yok;}
inline int hT2Kes() {static const int v = 100 - int(hOrtam("CV2X_T2", 100)); return v;}
inline int hCekilis() {static const int v = int(hOrtam("CV2X_CEKILIS", 1)); return v;}
inline double hKal() {static const double v = hOrtam("CV2X_KAL", 0); return v;}
// Kaynak öğesi başına ısıl gürültü (dBm): -173,54 dBm/Hz + 9 dB + 15 kHz
constexpr double K_GURULTU_DBM = -173.54242509439325 + 9 + 41.76091259055681;
// tur 0: bilinmiyor (dinlenmedi) · 1: son SCI tekrar yok diyor · 2: boş · 3: ölçüldü
struct KRisk {double deger = 0; int tur = 0;};

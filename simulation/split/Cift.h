// Çift ayırma: aynı anda gönderen iki yakın araç birbirini duyamaz (yarım çift yön). CV2X_CIFT tanımsızsa hiçbir davranış değişmez.
// Karar yalnız Keep "kal" dediğinde verilir. Sayılar sonuclar/hibrit/sagir-cift/SINAMA-PLANI.md içinde sabitlendi.
#pragma once
#include "Guc.h"
#include "Kal.h"
inline bool hCift() {static const bool v = hOrtam("CV2X_CIFT", 0) > 0; return v;}
constexpr double C_KESIN = .95, C_OLASI = .70, C_TEMIZ_DBM = -104;   // eş payı eşikleri, temiz aday için RSRP eşiği (23 dBm'de)
constexpr int C_AZ = 2, C_COK = 15;                                  // taşınmak için gereken en az temiz aday
inline int hObur(int c) {return (c + 2) % H_KANAL;}                   // mesaj iki alt kanal kaplar: 0 ya da 2'den başlar
inline double hTemizEsik(int me) {return C_TEMIZ_DBM + (gGuc() ? gArac(me).guc - 23 : 0);}
// 0: eş yok, 1: kesin, 2: olası
inline int hEs(int rapor, int ack) {return rapor < WS_MIN_RAPOR ? 0 : ack >= C_KESIN * rapor ? 1 : ack >= C_OLASI * rapor ? 2 : 0;}

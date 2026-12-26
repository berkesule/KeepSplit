// Pakette gerçekten taşınan 32 bayt ve EB-PRS kuralı. Yalnız standart C++; simülatör olmadan sınanır (sinama/).
// Harita profili: 2 bit tür (01) · 8 bit doluluk · 233 bit geçmiş (100 dilim, beş durum) · 9 bit sonraki yer · 4 bit sıfır
// Filtre profili: 1 bayt tür (0x80) · 1 bayt doluluk · 30 bayt Bloom filtresi (Hyeon vd. 2024, L = 240, K = 2)
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <stdexcept>
#include <string>

namespace tel {
constexpr int BOY = 32, DILIM = 100, L_BIT = 240;
using Alan = std::array<uint8_t, BOY>;

// Dilim durumu: 0 hiçbiri · 1 alt çift (alt kanal 0-1) · 2 üst çift (2-3) · 3 ikisi · 4 bilinmiyor (kendi yayını ya da henüz çözülmedi)
struct Rapor {
    std::array<uint8_t, DILIM> durum{};      // durum[k]: yayından k+1 dilim önce
    bool plan = false;
    int uzak = 0, kanal = 0;                 // plan varsa yayından kaç ms sonra ve ilk alt kanal
    int cbr = 0;                             // 0..255
    bool operator==(const Rapor& o) const {return durum == o.durum && plan == o.plan && uzak == o.uzak && kanal == o.kanal && cbr == o.cbr;}
};
inline int nicele(double x) {return int(std::lround(255 * std::max(0.0, std::min(1.0, x))));}

using Buyuk = std::array<uint32_t, 8>;       // 256 bit, küçük uç önce
inline void carpTopla(Buyuk& z, uint32_t m, uint32_t d) {uint64_t t = d; for (auto& x : z) {t += uint64_t(x) * m; x = uint32_t(t); t >>= 32;}}
inline uint32_t bol(Buyuk& z, uint32_t m) {uint64_t r = 0; for (int i = 7; i >= 0; --i) {r = (r << 32) | z[i]; z[i] = uint32_t(r / m); r %= m;} return uint32_t(r);}
inline void bitYaz(Buyuk& z, int yer, int n, uint32_t v) {for (int i = 0; i < n; ++i) if (v >> i & 1) z[(yer + i) / 32] |= 1u << ((yer + i) % 32);}
inline uint32_t bitOku(const Buyuk& z, int yer, int n) {uint32_t v = 0; for (int i = 0; i < n; ++i) v |= (z[(yer + i) / 32] >> ((yer + i) % 32) & 1u) << i; return v;}

inline Alan paketle(const Rapor& r) {
    Buyuk h{};
    for (int k = 0; k < DILIM; ++k) {if (r.durum[k] > 4) throw std::invalid_argument("durum"); carpTopla(h, 5, r.durum[k]);}
    uint32_t kod = 0;
    if (r.plan) {
        if ((r.kanal != 0 && r.kanal != 2) || r.uzak < 1 || r.uzak > 255) throw std::invalid_argument("plan");
        kod = 1 + 2 * (r.uzak - 1) + r.kanal / 2;
    }
    if (r.cbr < 0 || r.cbr > 255) throw std::invalid_argument("doluluk");
    Buyuk z{};
    for (int i = 0; i < 233; ++i) if (h[i / 32] >> (i % 32) & 1) z[(i + 13) / 32] |= 1u << ((i + 13) % 32);
    bitYaz(z, 4, 9, kod); bitYaz(z, 246, 8, uint32_t(r.cbr)); bitYaz(z, 254, 2, 1);
    Alan a;
    for (int i = 0; i < BOY; ++i) a[i] = uint8_t(z[(31 - i) / 4] >> (8 * ((31 - i) % 4)));
    return a;
}
inline Buyuk oku(const Alan& a) {Buyuk z{}; for (int i = 0; i < BOY; ++i) z[(31 - i) / 4] |= uint32_t(a[i]) << (8 * ((31 - i) % 4)); return z;}
inline Rapor ac(const Alan& a) {                // geçersiz alan: std::invalid_argument
    const Buyuk z = oku(a);
    const uint32_t kod = bitOku(z, 4, 9);
    if (bitOku(z, 254, 2) != 1 || bitOku(z, 0, 4) || kod == 511) throw std::invalid_argument("alan");
    Buyuk h{};
    for (int i = 0; i < 233; ++i) if (z[(i + 13) / 32] >> ((i + 13) % 32) & 1) h[i / 32] |= 1u << (i % 32);
    Rapor r;
    for (int k = DILIM - 1; k >= 0; --k) r.durum[k] = uint8_t(bol(h, 5));
    for (uint32_t x : h) if (x) throw std::invalid_argument("gecmis");
    if (kod) {r.plan = true; r.uzak = 1 + int(kod - 1) / 2; r.kanal = 2 * ((kod - 1) % 2);}
    r.cbr = int(bitOku(z, 246, 8));
    return r;
}

// --- EB-PRS ---------------------------------------------------------------------------
using Suzgec = std::array<uint8_t, 30>;
inline uint64_t adres(const std::string& ad) {   // araç adından 48 bitlik sabit adres (FNV-1a)
    uint64_t h = 14695981039346656037ULL;
    for (unsigned char b : "adres|" + ad) {h ^= b; h *= 1099511628211ULL;}
    return (h ^ h >> 48) & 0xFFFFFFFFFFFFULL;
}
inline std::array<int, 2> ozet(uint64_t a) {return {int(a / 2 % L_BIT), int(a / 3 % L_BIT)};}   // V-E: k. asala böl, bölümün L'ye göre kalanı
inline void ekle(Suzgec& s, uint64_t a) {for (int b : ozet(a)) s[b / 8] |= uint8_t(1u << (b % 8));}
inline bool var(const Suzgec& s, uint64_t a) {for (int b : ozet(a)) if (!(s[b / 8] >> (b % 8) & 1)) return false; return true;}
inline Alan paketle(const Suzgec& s, int cbr) {
    if (cbr < 0 || cbr > 255) throw std::invalid_argument("doluluk");
    Alan a; a[0] = 0x80; a[1] = uint8_t(cbr); std::copy(s.begin(), s.end(), a.begin() + 2); return a;
}
inline Suzgec acSuzgec(const Alan& a, int& cbr) {
    if (a[0] != 0x80) throw std::invalid_argument("tur");
    Suzgec s; std::copy(a.begin() + 2, a.end(), s.begin()); cbr = a[1]; return s;
}
// Denklem 1, 3, 4. r: bu aralıktaki yer sayısı, R: en uzun aralıktaki yer sayısı (2 x 100)
inline double yenile(int N, int a, double beta = .5, double r = 200, double R = 200) {
    if (N <= 0) return 0;                        // Algoritma 2, satır 14
    return std::max(0.0, std::min(1.0, beta + (1 - beta) * (r - N) / R - double(a) / N));
}
struct Eb {                                      // Algoritma 1 ve 2'nin araç başına durumu
    long sonTx = -1;                             // son yayın dilimi
    Suzgec duyulan{};                            // son yayından beri çözülen göndericiler
    int N = 0, a = 0;                            // son yayından sonra havaya çıkıp çözülen mesajlar, içinde benim olduğum raporlar
    void cozuldu(uint64_t kim) {ekle(duyulan, kim);}
    void rapor(const Suzgec& s, long dilim, uint64_t ben) {if (dilim > sonTx) {++N; a += var(s, ben);}}
    Alan gonder(long dilim, int cbr) {const Alan x = paketle(duyulan, cbr); duyulan = Suzgec{}; N = a = 0; sonTx = dilim; return x;}
};
}  // namespace tel

// Kısmi yaygınlık: hangi aracın donanımlı olduğu. Yalnız standart C++; simülatörsüz sınanır (sinama/).
// Atama SUMO araç adı ve tohumdan türetilir, bu yüzden aynı tohumun bütün kollarında aynı araçlara gelir.
#pragma once
#include <cstdint>
#include <string>

namespace karma {
// FNV-1a 64 bit, "karma|<ad>#<tohum>", sonra MurmurHash3 karıştırıcısı (fmix64); üst 53 bit [0, 1) aralığına.
// Karıştırıcı şart: FNV-1a'da son karakterin değişmesi üst bitleri neredeyse hiç değiştirmiyor, tohum 991-995 aynı araçları seçiyordu.
inline uint64_t karistir(uint64_t h) {
    h ^= h >> 33; h *= 0xff51afd7ed558ccdULL; h ^= h >> 33; h *= 0xc4ceb9fe1a85ec53ULL; h ^= h >> 33;
    return h;
}
inline double sayi(const std::string& ad, long tohum) {
    uint64_t h = 14695981039346656037ULL;
    for (unsigned char b : "karma|" + ad + "#" + std::to_string(tohum)) {h ^= b; h *= 1099511628211ULL;}
    return double(karistir(h) >> 11) * (1.0 / 9007199254740992.0);
}
inline bool donanimli(const std::string& ad, long tohum, double pay) {return sayi(ad, tohum) < pay;}
}  // namespace karma

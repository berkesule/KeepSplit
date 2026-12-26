// Python ile iki yönlü vektör karşılaştırması ve EB-PRS kuralının elle çözülmüş örnekleri. Simülatör gerekmez.
#include <iostream>
#include <sstream>
#include <cassert>
#include "../TelCekirdek.h"
using namespace tel;
static std::string hex(const Alan& a) {static const char* d = "0123456789abcdef"; std::string s; for (uint8_t b : a) {s += d[b >> 4]; s += d[b & 15];} return s;}
static Alan unhex(const std::string& s) {Alan a; for (int i = 0; i < BOY; ++i) a[i] = uint8_t(std::stoi(s.substr(2 * i, 2), nullptr, 16)); return a;}
int main() {
    std::string satir;
    while (std::getline(std::cin, satir)) {
        std::istringstream g(satir); std::string is; g >> is;
        try {
            if (is == "P") {                                  // P <100 hane> <uzak> <kanal> <cbr>   uzak 0: plan yok
                std::string d; Rapor r; g >> d >> r.uzak >> r.kanal >> r.cbr;
                for (int k = 0; k < DILIM; ++k) r.durum[k] = uint8_t(d[k] - '0');
                r.plan = r.uzak > 0; std::cout << hex(paketle(r)) << "\n";
            } else if (is == "A") {
                std::string h; g >> h; const Rapor r = ac(unhex(h));
                for (int d : r.durum) {std::cout << d;}
                std::cout << ' ' << (r.plan ? r.uzak : 0) << ' ' << r.kanal << ' ' << r.cbr << "\n";
            } else if (is == "H") {uint64_t a; g >> a; const auto o = ozet(a); std::cout << o[0] << ' ' << o[1] << "\n";
            } else if (is == "Q") {int N, a; double b; g >> N >> a >> b; std::cout.precision(17); std::cout << yenile(N, a, b) << "\n";
            } else if (is == "F") {                           // F <cbr> <adres...> -> filtre alanı
                int c; g >> c; Suzgec s{}; uint64_t a; while (g >> a) ekle(s, a); std::cout << hex(paketle(s, c)) << "\n";
            } else if (is == "V") {                           // V <alan> <adres> -> üye mi, cbr
                std::string h; uint64_t a; g >> h >> a; int c; const Suzgec s = acSuzgec(unhex(h), c); std::cout << var(s, a) << ' ' << c << "\n";
            } else if (is == "D") {                           // durum makinesi: C kim · R dilim üye(0/1) · G dilim
                Eb e; std::string o; const uint64_t ben = 123456789; std::string cikti;
                while (g >> o) {
                    if (o == "C") {uint64_t k; g >> k; e.cozuldu(k);}
                    else if (o == "R") {long t; int u; g >> t >> u; Suzgec s{}; if (u) ekle(s, ben); e.rapor(s, t, ben);}
                    else if (o == "G") {long t; g >> t; cikti += hex(e.gonder(t, 7)) + " ";}
                    else if (o == "?") cikti += std::to_string(e.N) + "/" + std::to_string(e.a) + " ";
                }
                std::cout << cikti << "\n";
            } else if (is == "N") {std::string a; g >> a; std::cout << adres(a) << "\n";}
        } catch (const std::invalid_argument&) {std::cout << "HATA\n";}
    }
}

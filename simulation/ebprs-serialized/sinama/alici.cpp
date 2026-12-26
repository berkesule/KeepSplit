// Derlenmiş modelin başlıklarıyla gönderen ve alıcı işlevlerinin sınaması. Simülasyon açmaz. Kol ortam değişkeniyle seçilir.
#include <iostream>
#include <random>
#include "Tel.h"
#define BEKLE(x) do {if (!(x)) {std::cerr << "HATA satır " << __LINE__ << ": " #x "\n"; return 1;}} while (0)
template <class F> bool atar(F f) {try {f();} catch (const std::exception&) {return true;} return false;}
static bool esit(const HToplam& a, const HToplam& b) {return a.rapor == b.rapor && a.ack == b.ack && a.rapor300 == b.rapor300 && a.ack300 == b.ack300;}
int main() {
    std::mt19937 rng(7);
    auto z = [&](int a, int b) {return std::uniform_int_distribution<int>(a, b)(rng);};
    hPencere() = 100;
    if (hEB()) {
        tArac(1).adres = tel::adres("start_0_0_1"); tArac(2).adres = tel::adres("start_0_0_2"); tArac(3).adres = tel::adres("in_1_2_3");
        tGonder(1, 1000);                                  // 1 gönderdi
        tCozuldu(2, 1, 501, 1000); tAl(2, 1, 501, tel::paketle(tel::Suzgec{}, 0), 50, 1002);       // 2 çözdü
        const auto x2 = tGonder(2, 1010);                  // 2'nin raporunda 1 var
        const auto x3 = tGonder(3, 1020);                  // 3 hiçbir şey çözmedi (SCI'yi duymuş olsa da kayıt yok)
        int c; BEKLE(tel::var(tel::acSuzgec(x2, c), tArac(1).adres)); BEKLE(tel::acSuzgec(x3, c) == tel::Suzgec{});
        tCozuldu(1, 2, 502, 1010); tAl(1, 2, 502, x2, 400, 1012);
        tCozuldu(1, 3, 503, 1020); tAl(1, 3, 503, x3, 10, 1022);
        BEKLE(tArac(1).eb.N == 2 && tArac(1).eb.a == 1);
        BEKLE(atar([&] {tAl(1, 3, 504, x3, 10, 1022);})); // çözülmemiş blok
        BEKLE(tArac(1).eb.N == 2);
        const auto x1 = tGonder(1, 1100);
        BEKLE(tArac(1).eb.N == 0 && tel::var(tel::acSuzgec(x1, c), tArac(2).adres) && tel::var(tel::acSuzgec(x1, c), tArac(3).adres));
        BEKLE(hArac(1).alinan.empty());
        std::cout << "EB alıcı yolu doğru\n"; return 0;
    }
    // 1. Yeni yol, eski ortak bellek yoluyla aynı sayımı vermeli. Tek fark: henüz çözülmemiş son dilim (k = 0) artık bilinmiyor.
    long mesaj = 1;
    for (int tur = 0; tur < 3000; ++tur) {
        const int g = 10 + tur % 50, yeni = 100000 + tur, eski = 200000 + tur;
        const long now = 5000 + 137L * tur;
        for (int k = 1; k <= 130; ++k) {
            const int d = z(0, 5);
            if (d == 4) hTxKaydet(g, now - k, 2 * z(0, 1));
            else if (d < 4) {if (d & 1) hAckKaydet(g, now - k, 0, 2); if (d & 2) hAckKaydet(g, now - k, 2, 2);}
        }
        hArac(g).plan = HPlan(); const bool p = z(0, 1);
        if (p) {auto& q = hArac(g).plan; q.gecerli = true; q.n = now + z(1, 198); q.c = 2 * z(0, 1); hArac(g).duyuruBasi = now - z(0, 90);}
        const auto x = tGonder(g, now);
        hSnapAl(g, mesaj, now);
        const double m = z(0, 600);
        tCozuldu(yeni, g, mesaj, now); tAl(yeni, g, mesaj, x, m, now + 2);
        hToplamaEkle(eski, mesaj, m); ++mesaj;
        const HToplam* son = hToplam(yeni, now - 1); BEKLE(!son);
        for (int k = 1; k < 100; ++k) {
            const HToplam *a = hToplam(yeni, now - 1 - k), *b = hToplam(eski, now - 1 - k);
            BEKLE(!a == !b); if (a) BEKLE(esit(*a, *b));
        }
        auto& al = hArac(yeni).alinan;
        BEKLE(p == (al.count(g) == 1));
        if (p) BEKLE(al[g].n == hArac(g).plan.n && al[g].c == hArac(g).plan.c && al[g].L == 2);
    }
    // 2. Sınırlar
    hArac(1).plan = HPlan(); auto& q = hArac(1).plan; q.gecerli = true; q.c = 2; hArac(1).duyuruBasi = 900;
    q.n = 1000; BEKLE(!tel::ac(tGonder(1, 1000)).plan);       // plan yayın anında geçmişte: duyurulmaz
    q.n = 1001; BEKLE(tel::ac(tGonder(1, 1000)).uzak == 1);
    q.n = 1255; BEKLE(tel::ac(tGonder(1, 1000)).uzak == 255);
    q.n = 1256; BEKLE(atar([&] {tGonder(1, 1000);}));
    q.n = 1100; hArac(1).duyuruBasi = 1001; BEKLE(!tel::ac(tGonder(1, 1000)).plan);   // plan yayından sonra yapıldı
    // 3. Çözülmemiş blok bilgi vermez
    const auto x = tGonder(1, 1000);
    BEKLE(atar([&] {tAl(5, 1, 999999, x, 10, 1002);})); BEKLE(hArac(5).alinan.empty() && !hToplam(5, 950));
    // 4. Beklenmeyen alt kanal kalıbı sessizce geçmez
    hAckKaydet(6, 995, 1, 2); BEKLE(atar([&] {tGonder(6, 1000);}));
    // 5. Doluluk yalnız pakette
    if (gGuc()) {
        gArac(7).duz = .7312; gArac(7).yayilan = .99;
        const auto y = tGonder(7, 3000); tCozuldu(8, 7, 777777, 3000); tAl(8, 7, 777777, y, 10, 3002);
        BEKLE(gArac(8).duyulan.at(7).first == 3002 && std::abs(gArac(8).duyulan.at(7).second - .7312) <= .5 / 255);
    }
    std::cout << "Rapor alıcı yolu doğru" << (gGuc() ? " (güç açık)" : "") << "\n";
}

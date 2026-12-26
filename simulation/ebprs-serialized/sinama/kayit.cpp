// Denetim kodunu sınamak için sahte kayıt: gerçek Tel.h işlevleri, radyo ve trafik modeli YOK (alım yazı turadır). Araştırma verisi değildir.
#include <iostream>
#include <iomanip>
#include <random>
#include "Tel.h"
int main() {
    std::mt19937 rng(11); std::cout << std::setprecision(15);
    auto z = [&](int a, int b) {return std::uniform_int_distribution<int>(a, b)(rng);};
    auto u = [&]() {return std::uniform_real_distribution<double>(0, 1)(rng);};
    const int N = 60, SON = 4000;
    struct A {int id, gen, sno = 0, kanal = 0, kalan = 0; long yuva = -1, basi = -1, son = -1; bool bekle = false;};
    struct B {int kim, sno, kanal; long t, mesaj; tel::Alan x;};
    std::vector<A> v; std::vector<B> hava, coz; long mesaj = 1;
    auto S = [&](const char* e, long t, int n) -> std::ostream& {return std::cout << e << '\t' << t / 1000.0 << '\t' << n << '\t';};
    for (int i = 0; i < N; ++i) {A a; a.id = 1025 + i; a.gen = z(0, 99); v.push_back(a); const std::string ad = "start_0_0_" + std::to_string(i); tArac(a.id).adres = tel::adres(ad); S("PLAN", 0, a.id) << ad << "\t1\t" << a.gen << "\t" << i << "\t23\n";}
    auto yer = [&](A& a, long now, long kay) {for (;;) {const long n = now + z(1, 99) - 1 + kay; const long o = n - 100 - kay; if (o < 0 || hArac(a.id).txZaman[o & 255] != o) return n;}};
    for (long t = 1; t < SON; ++t) {
        for (auto& b : coz) for (auto& a : v) {             // uygulamaya teslim (bir önceki ms'de çözülenler)
            const uint64_t k = uint64_t(b.mesaj) * 1000 + a.id;
            if (a.id == b.kim || tArac(a.id).dilim.count(b.mesaj) == 0) continue;
            const double d = double(k * 2654435761u % 50000) / 100;
            hArac(a.id).sonAlim[b.kim] = t; tAl(a.id, b.kim, b.mesaj, b.x, d, t);
            S("TELRX", t, a.id) << b.kim << '\t' << b.sno << '\t' << std::lround(d * 100) << '\n';
        }
        coz.clear();
        for (auto& a : v) {
            auto& h = hArac(a.id);
            if (gGuc() && t % 100 == a.id % 100) {auto& g = gArac(a.id); g.olc(.55 + .3 * u(), t); S("GUC", t, a.id) << 700 << '\t' << g.duz << '\t' << g.ortak << '\t' << g.guc << '\t' << g.duyulan.size() << '\n';}
            if (t % 100 == a.gen && t >= a.gen) {
                a.bekle = true; std::string tur = "dogal";
                if (a.yuva >= 0 && hEB() && tArac(a.id).eb.sonTx >= a.basi) {
                    const auto& e = tArac(a.id).eb; const double q = tel::yenile(e.N, e.a); const bool d = e.N > 0 && u() < q;
                    S("EBEV", t, a.id) << e.sonTx << '\t' << e.N << '\t' << e.a << '\t' << q << '\t' << d << '\n'; if (d) {a.yuva = -1; tur = "eb";}
                }
                if (!hEB() && a.yuva >= 0 && a.kalan == 1 && !h.plan.gecerli) {
                    int r[3] = {0, 0, 0}, k[3] = {0, 0, 0};
                    for (int m = 1; m <= 2; ++m) {const long s = a.yuva - 100 * m; if (s < a.basi || s >= t) continue; const auto* q = hToplam(a.id, s); if (q) {r[m] = q->rapor300[a.kanal]; k[m] = q->ack300[a.kanal];}}
                    const bool yeter = r[1] + r[2] >= 5, tut = yeter ? k[1] + k[2] >= .95 * (r[1] + r[2]) : z(0, 1);
                    S("KALEV", t, a.id) << a.yuva << '\t' << a.basi << '\t' << a.kanal << '\t' << r[1] << '\t' << k[1] << '\t' << r[2] << '\t' << k[2] << '\t' << yeter << '\t' << tut << '\n';
                    HPlan p; p.gecerli = true; p.tut = tut; p.n = tut ? a.yuva + 100 : yer(a, t, 100); p.c = tut ? a.kanal : 2 * z(0, 1); h.plan = p; h.duyuruBasi = t;
                    S("LAEV", t, a.id) << "plan\t1\t" << tut << "\t0\t" << p.n << '\t' << p.c << '\t' << a.yuva << '\n';
                }
                if (a.yuva < 0) {
                    a.yuva = yer(a, t, 0); a.kanal = 2 * z(0, 1);
                    if (h.plan.gecerli) {
                        bool du = false; for (auto& q : h.alinan) du |= hLaCakisir(q.second, h.plan.n, h.plan.c, 2);
                        S("HUYG", t, a.id) << h.plan.n << '\t' << h.plan.c << "\t5\t" << du << "\t0\t-999\t-110\t0\t0\t0\n";
                        if (!du) {a.yuva = h.plan.n; a.kanal = h.plan.c; tur += h.plan.tut ? "+la_tut" : "+la_tasi";} else tur += "+la_geri";
                        h.plan.gecerli = false;
                    }
                    a.basi = a.yuva; a.kalan = z(5, 15);
                    S("RESEL", t, a.id) << tur << '\t' << a.basi << '\t' << a.kanal << '\t' << a.kalan << "\t40\n";
                }
            }
            if (t % 1000 == 500 && t >= 2000) {S("AWAR2", t, a.id) << N - 1; for (auto& b : v) if (b.id != a.id) {auto f = h.sonAlim.find(b.id); if (f == h.sonAlim.end() || t - f->second > 1000) std::cout << '\t' << b.id << ":10";} std::cout << '\n';}
        }
        std::vector<B> yeni;
        for (auto& a : v) if (a.yuva == t && a.bekle) {
            hTxKaydet(a.id, t, a.kanal); S("HTX", t, a.id) << a.kanal << "\t1\n";
            const auto x = tGonder(a.id, t); S("TEL", t, a.id) << a.sno << '\t' << tHex(x) << '\n';
            yeni.push_back({a.id, a.sno++, a.kanal, t, mesaj++, x}); a.bekle = false; a.yuva = --a.kalan ? t + 100 : -1;
        } else if (a.yuva == t) a.yuva += 100;
        for (auto& b : hava) for (auto& a : v) {             // fiziksel katman: önceki ms'nin blokları, o ms'nin sonunda
            if (hArac(a.id).txZaman[b.t & 255] == b.t) continue;
            bool ust = false; for (auto& c : hava) ust |= &c < &b && c.kanal == b.kanal;
            if (ust || u() > .95) continue;
            S("TELSCI", t, a.id) << b.kim << '\t' << b.t << '\n';
            if (u() > .95) continue;                          // SCI çözüldü, veri çözülmedi
            hAckKaydet(a.id, b.t, b.kanal, 2); tCozuldu(a.id, b.kim, b.mesaj, b.t);
        }
        coz = hava; hava = yeni;
    }
}

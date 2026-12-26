// Her satır: ad tohum pay. Çıktı: sayi(ad, tohum) 17 haneli ve donanımlı (0/1).
#include <cstdio>
#include <iostream>
#include <string>
#include "../KarmaCekirdek.h"
int main() {
    std::string ad; long t; double p;
    while (std::cin >> ad >> t >> p) std::printf("%.17g %d\n", karma::sayi(ad, t), int(karma::donanimli(ad, t, p)));
}

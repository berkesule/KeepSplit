# EB-PRS ile karşılaştırma, gerçek paket profiliyle · koşudan önce yazılan plan

**14 Aralık 2026. Hiçbir koşu yapılmadı.** Teknik kontrol ve seri Berke'nin **ayrı ayrı** onayını ister. SHA-256 değeri başlamadan önce `sonuclar/hibrit/rakip/DURUM.md` dosyasına yazılır. Hazırlık ve kanıtlar: [RAKIP-HAZIRLIK.md](RAKIP-HAZIRLIK.md).

## Soru

Aynı trafik, aynı radyo modeli, aynı mesaj boyu ve yalnız alınan paketten öğrenilen bilgiyle, **Keep ve Split hangi koşulda EB-PRS'ten iyi, hangi ölçüde bedel ödüyor?**

## Paket ve bilgi yolu (bütün kollarda aynı)

- Mesaj 361 bayt: 190 temel + 11 kimlik ve konum + **32 yöntem alanı** + 128 sabit yük. Eski komşu ölçümü listesi yok.
- Keep ve Split: 100 dilimlik harita (beş durum, 233 bit), sonraki yer (9 bit), doluluk (8 bit). EB-PRS: 30 baytlık Bloom filtresi, doluluk (1 bayt), tür (1 bayt).
- Alan yalnız kontrol bilgisi ve veri bloğu birlikte çözülünce okunur. Ortak bellekten plan, harita ya da doluluk okunmaz.
- Aracın kendi yayın dilimi bütün kollarda aday olmaz (simülatörün bir dilim kayması ek olarak düzeltilir). Henüz çözülmemiş son dilim "bilinmiyor" sayılır.
- Bu yüzden sonuçlar eski serilerle **karşılaştırılmaz**, çıkarma yapılmaz.

## EB-PRS

Hyeon vd. 2024, Algoritma 1–3, Denklem 1–4: L = 240 bit, K = 2, β = 0,5, sayaç sonunda kalma 0,8, r = R = 200. Karar paket üretilirken, son yayından beri gelen raporlarla verilir. N = 0 ise değişmez. Kaynakta açık olmayan noktalar hazırlık belgesinde. EB-PRS+P bizim güç kuralımızın eklendiği varyanttır, yazarların önerisi değildir.

## Koşular (45)

| Ortam | Kollar | Yeni trafik | Koşu |
|---|---|---|---:|
| Seyrek, DCC kapalı | EB-PRS, Keep, Split | 971–975 | 15 |
| Yoğun, DCC kapalı | EB-PRS, Keep, Split | 961–965 | 15 |
| Yoğun, DCC açık, ortak güç kuralı | EB-PRS+P, Keep+P, Split+P | 981–985 | 15 |

22 s, ölçüm [6, 21) s ve merkez 500 m. Trafik üreticisi 14 Aralık serisiyle aynı, dizilişler yeni. Keep, Split ve güç ayarları değişmez.

## Teknik kontrol (7 koşu, 4 s; teslim oranına bakılmaz)

1. Paket profili kapalıyken yeni derleme, KALC-871 ve KAL-GUC-C-801'in arşivdeki 4 s'lik kayıtlarıyla satır satır aynı.
2. EB-961, KEEP-961, SPLIT-971, EB-P-981, SPLIT-P-981: gönderilen her alan, her rapor toplamı, her son denetim ve her EB-PRS kararı alım kayıtlarından bağımsız yeniden kurulur, **0 hata**.
3. Kontrol bilgisi çözülüp verisi çözülmeyen mesajlar var ve bilgi taşımıyor. Kollarda üretim izi aynı.

Geçmezse seri koşulmaz. Geçse de seri **kendiliğinden başlamaz.**

## Karar (tohum başına eşlenmiş fark, 4 sd, %98,33 aralık, t = 3,961)

| # | Ortam | Birincil fark | "Üstün" | Uygulamada anlamlı |
|---|---|---|---|---|
| 1 | Seyrek | Tam farkındalık, Split − EB-PRS | alt sınır > 0 | ortalama ≥ 5 puan |
| 2 | Yoğun | PRR 0–300 m, Keep − EB-PRS | alt sınır > 0 | ortalama ≥ 1 puan |
| 3 | Yoğun, DCC | PRR 0–300 m, Split+P − EB-PRS+P | alt sınır > 0 | ortalama ≥ 1 puan |

Üst sınır < 0 ise **EB-PRS üstün** yazılır. Aralık sıfırı içeriyorsa "fark gösterilemedi" yazılır, "eşit" denmez. Koruma ölçüsü: 1. ortamda Split − EB-PRS için PRR 0–300 m alt sınırı > −0,5 puan; sağlanmazsa üstünlük bedeliyle birlikte yazılır.

İkincil (%95, düzeltilmemiş), hepsi raporlanır: öbür bütün kol çiftleri, 300–500 m teslim, 10 ve 19 kayba ulaşan diziler, kanal doluluğu, atılan mesaj, güç, sabit saatli tam farkındalık (AWAR2).

Ara sonuca bakılmaz, kol çıkarılmaz, ayar değiştirilmez. Eksik ya da bozuk koşu aynı tohumla yinelenir. Beş diziliş PRR'de yaklaşık 0,5 puandan, farkındalıkta yaklaşık 10 puandan küçük farkları ayıramayabilir.

## Önceden bilinenler

Hızlı modelde Keep − EB-PRS: 60 araç/km'de −0,13, 120'de +0,52, 145'te +1,29, 193'te +5,47; güç kısmayla 193'te +1,59, **220'de −0,63**. Split ile EB-PRS hiç karşılaştırılmadı. Eski profille tam simülatörde Split yoğunda Keep'ten 0,99 puan kötüydü.

## Göstermeyeceği şeyler

Şehir, engel, başka yoğunluk, kuralı uygulamayan araçlar, yazarların kendi kodu ve ayarlarıyla EB-PRS, standart uyumlu bir CAM alanı, 20 kaynak bloklu yerleşimin fiziksel katman etkisi. Farkın kalma kuralından mı, ön duyurudan mı geldiği ayrılamaz: karşılaştırılan şey bütün planlayıcıdır.

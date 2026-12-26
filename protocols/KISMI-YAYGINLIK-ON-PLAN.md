# Kısmi yaygınlık: araçların yarısı alanı desteklemezse · ön plan TASLAĞI

**17 Aralık 2026 taslak, 18 Aralık'ta Berke onayladı ("Evet, kodu yaz"). Kod yazıldı (`simulasyon/kismi/`, `analiz/kismi/seri.py`), hiçbir koşu yapılmadı.** Bu belge onaylanınca sabitlenir (SHA-256 koşudan önce `sonuclar/hibrit/kismi/DURUM.md` dosyasına yazılır). Teknik kontrol ve seri ayrı ayrı onay ister. Kilitli dosyalar (`simulasyon/rakip/*`, `analiz/rakip/seri.py`, `belgeler/RAKIP-ON-PLAN.md`) değiştirilmez. Yeni kod `simulasyon/kismi/` klasörüne, rakip kodunun kopyasından yazılır.

## Soru

Yoldaki araçların yalnız yarısı 32 baytlık rapor alanını taşıyıp Keep ve Split kullanırsa, geri kalanlar standart SB-SPS kullanırsa:

1. **Donanımlı araçlar** hâlâ kazanıyor mu? Raporlar artık yalnız donanımlı komşulardan geliyor.
2. **Donanımsız araçlar** zarar görüyor mu? Keep'in yerini koruması komşuların yer seçimini zorlaştırabilir.

Bu, TVT hakeminin en olası "sahada herkes bunu kullanmaz" sorusunun cevabı.

## Düzen

| | |
|---|---|
| Yol | Trafik çeşitliliği serisiyle aynı üretici, yeni dizilişler |
| Yoğunluk | Yoğun (~190–200 araç/km) ve seyrek (~105–130 araç/km) |
| Tohum | Yoğun 991–995, seyrek 1001–1005 (kullanılmamış; 806–810'a dokunulmaz) |
| DCC | Kapalı |
| Paket | `CV2X_TEL=1` profili: 361 B, 32 B alan. Donanımsız araç alanı boş gönderir (aynı boy), raporu okumaz |
| Kendi dilimini dışlama | Düzeltilmiş (EB-PRS serisindeki gibi) |
| Süre | 22 s, ölçüm [6, 21) s, merkez 500 m |

**Donanım ataması:** SUMO araç adı ve tohumdan türetilen özetle (FNV-1a + MurmurHash3 karıştırıcısı, `simulasyon/kismi/KarmaCekirdek.h`; ayrı yazılmış Python karşılığı `etiket.py`), her araç 0,5 olasılıkla donanımlı. Atama üç kolda aynı araçlara gelir (eşleştirme için), tohumlar arasında bağımsızdır. Donanımlı payı koşudan önce her tohumda denetlenir; %40–60 dışındaysa seri koşulmaz. Not: karıştırıcı olmadan FNV-1a'nın üst biti tohumun son hanesine duyarsızdı ve beş tohumda aynı araçları seçiyordu; 18 Aralık'ta düzeltildi, simülasyonsuz testle doğrulandı.

| Kol | Donanımlı araçlar | Donanımsız araçlar |
|---|---|---|
| **ALL-S** | (yok, herkes S) | S |
| **MIX50** | Split (Keep + Split, raporlar yalnız donanımlılardan) | S |
| **ALL-SPLIT** | Split | (yok, herkes Split) |

S = standart SB-SPS, −110 dBm, kalma olasılığı 0,4 (önceki serilerdeki S ile aynı `probResourceKeep = 0.4` ayarı; 17 Aralık taslağındaki 0,8 yanlıştı). Split'in bütün sayısal ayarları değişmez.

**Koşu sayısı:** 3 kol × 5 tohum × 2 yoğunluk = **30 koşu**. Süre tahmini: EB-PRS serisine göre yaklaşık **7–9 saat** (gece). Kesin süre teknik kontrolde ölçülür.

## Birincil karşılaştırmalar (koşudan önce sabitlenir)

Aynı araçların gönderdiği mesajlar, aynı tohumda eşlenir. PRR 0–300 m. Tohum başına fark, 4 serbestlik derecesi. Dört birincil karşılaştırma, **%98,75 aralık** (Bonferroni).

| # | Yoğunluk | Karşılaştırma | Ölçüt |
|---|---|---|---|
| P1 | Yoğun | Donanımsız göndericiler: MIX50 − ALL-S | Zarar sınırı: alt sınır > −0,5 puan |
| P2 | Seyrek | Donanımsız göndericiler: MIX50 − ALL-S | Zarar sınırı: alt sınır > −0,5 puan |
| P3 | Yoğun | Donanımlı göndericiler: MIX50 − ALL-S | Alt sınır > 0 ve ortalama ≥ +1,0 puan |
| P4 | Seyrek | Donanımlı göndericiler: MIX50 − ALL-S | Alt sınır > 0 ve ortalama ≥ +0,5 puan |

Eşikler öneri. Berke değiştirebilir, ama koşudan önce.

**Yazım kuralı:** P1/P2'de alt sınır −0,5'in üstündeyse "0,5 puandan büyük zarar dışlandı" denir, "zarar yok" denmez. Aralık sıfırı içeriyorsa "fark gösterilemedi" denir.

## İkincil (%95, düzeltmesiz)

- Bütün araçların tam farkındalığı: MIX50 − ALL-S ve ALL-SPLIT − MIX50.
- Donanımlı göndericiler: ALL-SPLIT − MIX50 (yarım yaygınlığın bedeli).
- Alıcı tarafı: donanımsız alıcıların duyduğu PRR.
- CBR ve 10 kayba ulaşan dizi.

## Keşif

- Kilitlenme modeli (`analiz/kilit_modeli.py` mantığıyla): donanımlı–donanımsız çiftlerde r_ℓ/r_g ve π. Split yalnız donanımlı tarafta çalıştığı için karma çiftlerde kilit süresinin artması bekleniyor.

## Teknik kontrol (koşudan önce, ayrı onay)

4 s'lik kısa koşular, teslime bakılmaz:

1. Donanımsız araçların gönderdiği alan boş, okudukları rapor yok, kararları S kuralıyla birebir.
2. Donanımlı araçların R ve A sayımları yalnız donanımlı komşulardan; alım kayıtlarından bağımsız yeniden kurulur, **0 hata**.
3. Üç kolda üretim izleri aynı, donanım ataması aynı araçlarda.

Geçmezse seri koşulmaz. Geçse de seri kendiliğinden başlamaz.

## İsteğe bağlı ek (ayrı karar)

Keep − WSLA99 karşılaştırması düzeltilmiş dilim dışlamayla tam simülatörde hiç tekrarlanmadı (makale VII-C bunu sınır olarak yazıyor). İstenirse: Campaign 2 tohumları 841–845, WSLA99 ve Keep, 10 koşu, yaklaşık 2 saat. Bu planın parçası değil.

## Kod (18 Aralık 2026)

| Dosya | Ne yapıyor |
|---|---|
| `simulasyon/kismi/KarmaCekirdek.h`, `etiket.py` | Donanım ataması (C++ ve ayrı yazılmış Python). `sinama/sina.py` ikisini 4000 örnekte karşılaştırır: 0 fark |
| `simulasyon/kismi/Karma.h` | Karma kipte her bayrak (kol, Keep eşiği, T2, Split) kodu o anda çalışan aracın donanımına göre yanıt verir (OMNeT++ bağlam modülü). Bilinmeyen bağlam hata fırlatır |
| `simulasyon/kismi/model.py` | Rakip katmanının üstüne yama: donanımsız araç S gibi davranır, alanı sıfır gönderir, gelen alanı okumaz; donanımlı alıcı sıfır alanı yok sayar; araç PLAN anında kaydedilir (`KARMA` satırı) |
| `simulasyon/kismi/isci.py`, `yonet.py`, `calistir.sh`, `arka.sh`, `dur.sh` | Koşu düzeni: `derle`, `kuru`, `kapi`, `seri` |
| `simulasyon/kismi/denetle.py` | Etiketler, boş alanlar, donanımsızda karar kaydı olmaması, donanımlıların Keep sayımlarının yalnız donanımlı komşulardan gelmesi, haritaların alımlardan yeniden kurulması |
| `analiz/kismi/seri.py` | Birincil ve ikincil karşılaştırmalar, `sonuclar/hibrit/kismi/seri/rapor.md` |

**Teknik kontrol (4 s):** SPLIT-971 karma kapalıyken rakip kaydıyla satır satır aynı olmalı; MIX50-991, MIX50-1001 (her alım yazılı), ALL-S-991 ve ALL-SPLIT-991 denetimden geçmeli; üç kolun üretim izi aynı olmalı.

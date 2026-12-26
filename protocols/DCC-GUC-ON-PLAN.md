# DCC + güç kısma, tam simülatör · koşudan önce yazılan plan

**13 Aralık 2026.** SHA-256 değeri başlamadan önce [koşu defterine](../sonuclar/hibrit/dcc-guc/DURUM.md) yazılır. Dayanak: [hızlı model incelemesi](../sonuclar/hibrit/dcc-analiz/README.md).

## Soru

ETSI DCC açıkken Keep, mesajları atıldığı için standardın gerisinde kalıyor. **Araçlar doluluğa göre gücünü birlikte kısarsa Keep, DCC açıkken standardı geçer mi?**

## Kollar (hepsinde ETSI DCC açık, sınırı aşan mesaj atılır)

| Kol | Kaynak seçimi | Güç | Koşu |
|---|---|---|---|
| S | Standart | 23 dBm | Arşivden (`makale1-ek/dcc/S-80x`) |
| S-GUC | Standart | Kısılır | Yeni |
| KAL | Keep (T2 = 99, %95) | 23 dBm | Yeni |
| KAL-GUC | Keep | Kısılır | Yeni |

**Güç kuralı** ([Guc.h](../simulasyon/dcc-guc/Guc.h)), hızlı modelde seçildi, değiştirilmez: doluluk ≤ %60 iken 23 dBm, ≥ %80 iken 14 dBm, arası doğrusal, her 100 ms'de farkın yarısı kadar adım. Doluluk, aracın kendi ölçümü (ETSI, yumuşatma 0,2) ile son 1 saniyede duyduğu komşuların bildirdiği değerlerin en büyüğüdür. Simülatörde güç tam dBm'e yuvarlanır. Bildirilen değer için pakette yer ayrılmadı, bu bir varsayımdır.

**Koşu:** tohum 801–805, 3 yeni kol, 15 koşu. 193 araç/km, 22 s, 361 B, MCS 9, ölçüm [6, 21) s ve merkez 500 m. Yol ve trafik arşivdeki S ile aynı. Mesaj atılınca rezervasyon silinir (`reselectAfter = 1`), arşivle aynı.

## Teknik kapı (4 s, PRR'ye bakılmaz)

1. Yeni derlemede S (DCC açık, güç kapalı), tohum 801: arşivdeki S-801 ile ilk 3,99 s satır satır aynı.
2. Yeni derlemede Keep (DCC kapalı, güç kapalı), tohum 841: arşivdeki KAL-841 ile aynı (yeni kayıt satırları ve sütunları hariç).
3. KAL-GUC ve S-GUC, tohum 801: her güç adımı ham kayıttan yeniden hesaplanır; yayın gücü hesaplanan güçle aynı, üretim izi S ile aynı.

Kapı geçmezse ana koşular başlamaz.

## Karar

Ölçü: 0–300 m, üretilen her mesaj için teslim (atılan mesaj kayıptır), tohum başına eşlenmiş fark, %97,5 t aralığı (4 sd, t = 3,495).

| # | Karşılaştırma | "Sağlandı" demek için |
|---|---|---|
| 1 | KAL-GUC − S | Alt sınır > 0 ve ortalama ≥ +2,0 puan |
| 2 | KAL-GUC − S-GUC (aynı destek standarda da verilir) | Alt sınır > 0 ve ortalama ≥ +2,0 puan |

İkisi de sağlanırsa "DCC sorunu bu yoğunlukta güç kısmayla çözüldü" denebilir. Yalnız 1 sağlanırsa kazanç Keep'e değil güç kısmaya yazılır.

İkincil (%95): KAL − S, S-GUC − S, mesafe bantları (**300–500 m kaybı mutlaka yazılır**), atılan mesaj payı, doluluk, ortalama güç, uzun kayıp dizileri, tam farkındalık.

**Boşuna koşma kuralı:** 801 ve 802 bittiğinde KAL-GUC − S iki tohumda da ≤ 0 ise kalan dokuz koşu yapılmaz. Bunun dışında ara sonuçla hiçbir şey değiştirilmez.

## Önceden bilinenler

S arşiv ortalaması %76,61. Hızlı modelde 193 araç/km için: S %78,0, KAL %56,1, KAL-GUC %94,3, S-GUC %82,0. 801–805 tohumları daha önce başka kollarda kullanıldı; güç kuralı bu tohumlarda denenmedi. Bu plan dış bir kuruma kaydedilmedi.

## Göstermeyeceği şeyler

Başka yoğunluk ve trafik, şehir, engel, karışık kullanım (bazı araçların kuralı uygulamaması), EB-PRS kıyası, Keep+A4. Sonucun makaleye girmesine Berke karar verir.

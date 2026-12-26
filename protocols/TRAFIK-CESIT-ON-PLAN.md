# Trafik çeşitliliği deneyi · koşudan önce yazılan plan

**13 Aralık 2026.** Berke "dediklerini uygula" diyerek onayladı. SHA-256 değeri başlamadan önce [koşu defterine](../sonuclar/hibrit/trafik-cesit/DURUM.md) yazılır.

## Soru

Ana seride bütün tohumlarda araçlar aynı yerdeydi ve neredeyse aynı hızla gidiyordu. **Keep'in kazancı, araçların dizilişi ve hızı değişince ve yol daha boşken de sürüyor mu?**

## Düzen

| | Yoğun | Seyrek |
|---|---|---|
| Tohumlar (her biri ayrı trafik) | 861–865 | 871–875 |
| Merkezde araç/km, yalnız SUMO ile ölçüldü | 192–203 | 108–131 |
| Kollar | WSLA99, KAL | WSLA99, KAL |

- 2 × 5 × 2 = **20 koşu**. Her tohumda iki kol aynı trafiği ve aynı mesaj üretim anlarını kullanır.
- Trafik ([trafik.py](../simulasyon/trafik-cesit/trafik.py)): araç araları rastgele (en az aralık + üstel dağılım). Şeritlerin ortalama hızı 15,0, 16,7 ve 18,4 m/s; her aracın istediği hız bunun çevresinde %8 sapar. Araçlar şerit değiştirebilir.
- Yol, kanal, mesaj, 22 s süre, ölçüm penceresi, kolların ayarı ve simülatör derlemesi [ana seriyle](KAL-ON-PROTOKOL.md) aynı. DCC kapalı.
- Keep+A4 bu deneyde yok. Süreyi onaylanan 3–4 saatte tutmak için yalnız ana yöntem sınanıyor.

## Teknik kapı

Tohum 861 ve 871, 4 s, iki kol. Üretim izi ve araç konumları kollarda aynı olmalı, Keep kararları ham raporlarla uyuşmalı. Teslim oranına bakılmaz. Kapı geçmezse ana koşular başlamaz.

## Ölçü ve karar

Ölçü: 0–300 m PRR, tohum başına eşlenmiş KAL − WSLA99. İki birincil karşılaştırma var, her biri %97,5 t aralığıyla verilir (4 sd, t = 3,495).

| Yoğunluk | "Sürüyor" demek için |
|---|---|
| Yoğun | Alt sınır > 0 ve ortalama ≥ +2,0 puan (ana serinin eşiği) |
| Seyrek | Alt sınır > 0 ve ortalama ≥ +0,5 puan |

Seyrek yolda eşik düşük, çünkü taban zaten daha çok mesaj ulaştırır ve kazanacak yer azdır. Üst sınır < 0 ise "Keep zarar veriyor", diğer durumda "gösterilemedi" yazılır.

İkincil (%95, düzeltilmemiş): mesafe bantları, merkez CBR, 10 ve 19 kayba ulaşan diziler, uzun dizilerin ortalaması, 20. ve sonraki kayıplar, tam farkındalık, haber alınamayan komşu sayısı.

## Kurallar

1. Yirmi koşu bitmeden fark hesaplanmaz. Ara bakış yoktur.
2. **Sonuç ne çıkarsa çıksın makaleye yazılır.**
3. Kesilen koşu aynı tohum ve ayarla baştan koşulur. Tohum veya diziliş değiştirilmez.
4. Denetim hata bulursa fark hesaplanmadan önce neden araştırılır.

## Önceden bilinenler

Ana seride fark +4,67 puan. Hızlı modelde 145 araç/km'de +1,81, ±%30 hız farkında kazanç neredeyse aynı. Bu yüzden iki yoğunlukta da artı sonuç bekleniyor. Dizilişler seçilirken yalnız SUMO'ya bakıldı (giren araç, yoğunluk, çarpışma), radyo sonucu görülmedi. Bu plan dış bir kuruma kaydedilmedi.

## Göstermeyeceği şeyler

Şehir, kavşak, engel, yüksek otoyol hızı, DCC açık kullanım, Keep+A4 ve EB-PRS kıyası.

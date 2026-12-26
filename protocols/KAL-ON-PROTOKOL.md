# WSLA-Kal · beş tohumlu seri için ön protokol

**12 Aralık 2026, koşudan önce yazıldı.** Dosyanın SHA-256 değeri [koşu defterine](../sonuclar/hibrit/kal/DURUM.md) başlatmadan önce kaydedilir. İlk denemenin (tohum 801) sonucu görüldükten sonra yazıldığı için hipotezin yönü bellidir. Tohum 801 bu serinin ortalamasına girmez.

## Soru

Yoğun otoyolda, DCC kapalıyken, rezervasyonu biten aracın komşu raporuna göre yerinde kalması (Kal) aynı pencereli WSLA'ya göre teslimi artırır mı? A4 aday seçimi Kal'ın üstüne bir şey ekler mi?

## Düzen

- **Tohumlar:** 841, 842, 843, 844, 845. Bu projede daha önce hiç kullanılmadı.
- **Kollar:** LA99, WSLA99, A4, KAL, KALA4. Tanımlar ve anahtarlar [KAL-HAZIRLIK.md](KAL-HAZIRLIK.md) ile aynı. Eşik %95, dört çekiliş, T2=99, en az 5 rapor. Hiçbiri değiştirilmez.
- **Koşu:** 1.500 m, 3+3 şerit, 193 araç/km, 22 s, ölçüm [6, 21) s ve merkez 500 m, 361 B, MCS 9, iki alt kanal, 10 Hz, 23 dBm, DCC kapalı.
- **Derleme:** `46320412eb948074`, teknik kapıyı ve tam süre arşiv eşitliğini geçen derleme.
- 5 × 5 = 25 koşu. Aynı tohumda bütün kolların CAM üretim izi aynı olmalı.

## Ölçü ve karar

Birincil ölçü: 0–300 m PRR, tohum başına eşlenmiş fark, beş tohuma eşit ağırlık, t aralığı (4 sd).

İki birincil karşılaştırma vardır. Çoklu karşılaştırma için her biri %97,5 aralıkla verilir (t = 3,495).

| # | Karşılaştırma | Doğrulandı sayılması için |
|---|---|---|
| 1 | KAL − WSLA99 | Alt sınır > 0 **ve** ortalama ≥ +2,0 puan |
| 2 | KALA4 − KAL | Alt sınır > 0 **ve** ortalama ≥ +0,5 puan. Sağlanırsa ana yöntem birleşim olur, sağlanmazsa yalnız Kal |

İkincil (%95, t = 2,776, keşif): KAL − LA99, A4 − WSLA99, KALA4 − WSLA99, KALA4 − A4, WSLA99 − LA99 ve etkileşim (KALA4 − KAL) − (A4 − WSLA99). Ayrıca mesafe bantları, merkez CBR, 10 ve 19 kayba ulaşan diziler, tam farkındalık.

## Kurallar

1. Ara bakışla durma yoktur. 25 koşu tamamlanmadan aralık hesaplanmaz.
2. Sonuç ne olursa olsun raporlanır.
3. Çöken veya kesilen koşu aynı tohum ve ayarla baştan koşulur. Tohum değiştirilmez.
4. Üretim izi eşleşmezse veya karar denetçisi ([iz.py](../simulasyon/kal/iz.py)) hata bulursa o tohum yorumlanmadan önce neden araştırılır.

## Kapsam dışı

DCC açık kullanım, tek alt kanallı mesaj, başka yoğunluk, şehir ve EB-PRS ile kıyas. Kal'ın merkez CBR'yi yükselttiği biliniyor. Bu seri DCC altında fayda iddiasını desteklemez.

OpenCV2X'in kendi yuvasını boş sanma kusuru bütün kollarda düzeltilmeden bırakılır. Böylece arşivle aynı taban korunur.

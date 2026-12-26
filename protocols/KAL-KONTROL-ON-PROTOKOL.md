# Kör kalma kontrolü (KOR91) · koşudan önce yazılan plan

**13 Aralık 2026.** Bu dosyanın SHA-256 değeri, ilk koşudan önce [koşu defterine](../sonuclar/hibrit/kal-kontrol/DURUM.md) yazılır. Koşular Berke "çalıştır" deyince başlar.

## Soru

Keep (KAL) araçları rapora bakarak yerinde tutuyor ve WSLA99'a göre +4,67 puan kazandırıyor. Ama KAL'da araçlar kararların %91,3'ünde, WSLA99'da %40,0'ında kalmayı planlıyor. **Kazanç raporlardan mı, yoksa yalnız daha sık kalmaktan mı geliyor?**

## Yeni kol

**KOR91:** WSLA99 ile her şeyi aynı. Tek fark: olağan rezervasyon sonunda kalma olasılığı 0,4 yerine **0,913**. Araç bu kararda rapora bakmaz.

- 0,913, KAL'ın 841–845'teki 17.868 / 19.579 = %91,26 kalma planı oranından alındı ve bütün tohumlarda sabittir. Sonuca göre değiştirilmez.
- Standart en çok 0,8'e izin verir. Bu değer yalnız araştırma kontrolüdür, önerilen yöntem değildir.
- Aday sıralama, %60 ve 3 s erken çıkış, ön duyuru ve son denetim aynen kalır. Simülatörün derlemesi ana seriyle aynıdır (kütüphane SHA-256 `22d0c466…`).

## Koşular

1. **Teknik kapı, tohum 801, 4 s, iki koşu.** `ESIT`: yeni başlatıcı 0,4 ile. Kaydı ana serinin teknik kapısındaki WSLA99-801 ile satır satır aynı olmalı. `KOR91`: üretim izi aynı, kalma planı oranı beklenen aralıkta, kalma planları aynı kaynakta yayına dönmüş olmalı. Teslim oranına bakılmaz. Kapı geçmezse ana koşular başlamaz.
2. **Ana koşular: KOR91, tohum 841–845, 22 s, beş koşu.** Yol, trafik, kanal, mesaj ve ölçüm penceresi [ana seriyle](KAL-ON-PROTOKOL.md) aynı. KAL ve WSLA99 yeniden koşulmaz, arşivden alınır.

## Ölçü ve karar

**Tek birincil karşılaştırma: KAL − KOR91**, 0–300 m PRR, tohum başına eşlenmiş fark, %95 t aralığı (4 sd, t = 2,776).

| Sonuç | Koşul | Makalede ne yazılır? |
|---|---|---|
| **A · Raporun katkısı gösterildi** | Alt sınır > 0 **ve** ortalama ≥ +2,0 puan | Aynı planlanan kalma sıklığında rapora bakmak teslimi bu kadar artırdı |
| **B · Kazanç çoğunlukla sık kalmaktan** | Üst sınır < +2,0 puan | Ana iddia değişir: katkı, daha sık kalmaktır. Rapor ikincil kalır |
| **C · Belirsiz** | Diğer bütün durumlar | Fark ve aralık verilir, kesin cümle kurulmaz |

Eşik +2,0 puan, ana serinin KAL eşiğiyle aynıdır.

**İkincil (%95, düzeltilmemiş):** KOR91 − WSLA99 (yalnız sık kalmanın etkisi), mesafe bantları, merkez CBR, 10 ve 19 kayba ulaşan diziler, bu dizilerin uzunluğu, 20. ve sonraki kayıplar, tam farkındalık. Gerçekleşen kalma planı ve kabul oranı ayrıca yazılır.

## Kurallar

1. Beş koşu bitmeden fark hesaplanmaz. Ara bakış yoktur.
2. **Sonuç ne çıkarsa çıksın makaleye yazılır.**
3. Kesilen koşu aynı tohum ve ayarla baştan koşulur.
4. Üretim izi WSLA99 ile eşleşmezse o tohum yorumlanmadan önce neden araştırılır.

## Önceden bilinenler

KAL ve WSLA99 sonuçları biliniyor. Hızlı modelde sabit 0,8 için WSLA99'a göre +0,17 ve 0,95 için −1,92 puan, KAL için +4,43 puan görüldü. Bu yüzden A sonucu bekleniyor. Bu, körlemesine bir sınama değildir ve dış bir kuruma kaydedilmemiştir.

## Bu kontrolün göstermeyeceği şeyler

- Kalma sıklığı yalnız ortalamada eşittir. Araç ve an bazında eşit değildir; son denetimden sonra gerçekleşen sıklık biraz farklı olabilir.
- Tek trafik düzeni, tek yoğunluk, DCC kapalı. EB-PRS karşılaştırması değildir.
- Keep+A4 için ayrı kontrol yoktur (onun kalma planı oranı %95,2).

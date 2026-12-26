# Çift ayırma, tam simülatör · koşudan önce yazılan plan

**14 Aralık 2026.** SHA-256 değeri başlamadan önce `sonuclar/hibrit/cift/DURUM.md` dosyasına yazılır. Dayanak: [hızlı model](../sonuclar/hibrit/sagir-cift/README.md).

## Soru

Keep, aynı anda gönderen iki yakın aracı uzun süre birbirine sağır bırakıyor. **Öbür alt kanalın raporlarına bakan ek kural bunu teslimi bozmadan giderir mi?**

## Kural

[Cift.h](../simulasyon/cift/Cift.h), hızlı modelde seçildi, değiştirilmez. Keep "kal" dediğinde son iki yayının alt çerçevesinde 300 m içindeki komşuların öbür alt kanalda mesaj çözme payı e'ye bakılır. e ≥ %95 ise (en az 2 temiz aday varsa) veya e ≥ %70 ise (en az 15 temiz aday varsa) araç taşınır. Her yeni yer, öbür alt kanalında −104 dBm/RE'den güçlü rezervasyon duyulmayan adaylardan seçilir. Bu tür aday 2'den azsa öbür alt kanalı en zayıf yarıdan seçilir. Eşik aracın gücüyle kayar. Pakete ek bit girmez.

## Koşular (15)

| Kol | Tohum | Karşılaştırma (arşivden) |
|---|---|---|
| KALC = Keep + çift ayırma, DCC kapalı | 861–865 (yoğun), 871–875 (seyrek) | KAL, WSLA99 |
| KAL-GUC-C = aynısı, DCC açık ve güç kısma | 801–805 | KAL-GUC |

Yol, trafik, süre ve ölçüm arşivdeki eşleriyle aynı.

## Teknik kapı (4 s, PRR'ye bakılmaz)

Kural kapalıyken yeni derleme arşivdeki KAL-871 ve KAL-GUC-801 ile satır satır aynı olmalı. Kural açıkken her karar ham kayıttan yeniden hesaplanır, "eş var" denen her yuvada öbür alt kanalda gerçekten bir yayın bulunmalı, üretim izi değişmemeli. Kapı geçmezse ana koşular başlamaz.

## Karar (tohum başına eşlenmiş fark, dört karşılaştırma, %98,75 t aralığı, 4 sd, t = 4,315)

| Ölçü | Seyrek | Yoğun | "Çözüldü" ölçütü |
|---|---|---|---|
| Tam farkındalık, KALC − WSLA99 | ✓ | ✓ | alt sınır > 0 |
| PRR 0–300 m, KALC − KAL | ✓ | ✓ | alt sınır > −0,5 puan |

Dördü de sağlanırsa kusur "giderildi" denir. Yalnız seyrek ikisi sağlanırsa bu yalnız seyrek için söylenir. Sonuç ne çıkarsa çıksın makalede yazılır.

İkincil (%95): mesafe bantları, 20. ve sonraki kayıplar, CBR, KAL-GUC-C − KAL-GUC. Ara sonuçla hiçbir şey değiştirilmez.

## Önceden bilinenler

861–875 tohumlarında KAL ve WSLA99 sonuçları biliniyor (tam farkındalık seyrekte %56,3 ve %78,7; yoğunda %40,9 ve %17,8). Kural bu trafikte yalnız hızlı modelde, kural sabitlendikten sonra denendi.

## Göstermeyeceği şeyler

Alt kanal düzeni farklı sistemler, kuralı uygulamayan araçların karışması, şehir, A4 ile birleşim (yalnız hızlı modelde).

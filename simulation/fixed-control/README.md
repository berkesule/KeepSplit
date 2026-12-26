# Kör kalma kontrolü (KOR91)

Soru ve karar kuralı: [ön plan](../../belgeler/KAL-KONTROL-ON-PROTOKOL.md). **Henüz koşulmadı, Berke'nin "çalıştır" demesini bekliyor.**

Proje kökünden, PowerShell:

```powershell
wsl -d CV2X-Mode4 --cd "$PWD" -- bash simulasyon/kal-kontrol/arka.sh
```

Sırayla: 4 s'lik iki teknik koşu → kapı → beş ana koşu → denetim → `sonuclar/hibrit/kal-kontrol/seri/rapor.md`. Kapı geçmezse ana koşular başlamaz. Toplam yaklaşık 1,5 saat. Bilgisayar uykuya geçmemeli.

| İş | Komut |
|---|---|
| Durum | `sonuclar/hibrit/kal-kontrol/DURUM.md` |
| Durdur (bitenler kalır, aynı komut kalanı koşar) | `wsl -d CV2X-Mode4 --cd "$PWD" -- bash simulasyon/kal-kontrol/dur.sh` |
| Simülasyonsuz girdi denemesi | `wsl -d CV2X-Mode4 --cd "$PWD" -- bash simulasyon/kal-kontrol/calistir.sh kuru` |

Koşudan önce yapılan kontroller (13 Aralık 2026): altı girdi takımında ana seriyle tek fark `probResourceKeep` satırı; denetçi 15 arşiv koşusunda bağımsız sayımla aynı; ana serinin 20 kaynak dosyası ve derlemesi değişmemiş.

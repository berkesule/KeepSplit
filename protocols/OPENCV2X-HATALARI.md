# OpenCV2X'te iki doğruluk sorunu: Nakagami sönümlemesi ve SCI'siz teslim

**Tarih:** 5 Aralık 2026 · **Kapsam:** OpenCV2X–Veins 1.4.1 (simulte çatalı, `4b5d33d`). Güncel ana dalda `LteRealisticChannelModel.cc` dosyasına son değişiklik 18 Ağustos 2020'de yapıldı (`86991b1`, "Frequency fix (#7)"). Aşağıdaki Nakagami kodu ana dalda da aynıdır. OpenCV2X değişiklik kaydı v1.3.0 için "Fix to the Nakagami fading implementation" yazar. Bu belgedeki kod, o düzeltmeden sonraki koddur.

**Sonuç kısaca:**

- **Sorun 1:** Nakagami sönümleme dalı, alınan güce fiziksel olmayan, ortalaması yaklaşık 100 dB olan rastgele bir kazanç ekler.
- **Sorun 2:** Kontrol bilgisi (SCI) çözülemediği hâlde veri üst katmana teslim edilir.
- İkisi birlikte, OpenCV2X'in örnek Mode 4 yapılandırmasında teslim oranını 1.500 m'ye kadar mesafeden ve güçten bağımsız hale getirir.
- Yazarların kendi doğrulama yapılandırması sönümlemeyi kapattığı için yayımlanan doğrulamaları Sorun 1'den etkilenmez.
- OpenCV2X'in PHY istatistik sayaçları SCI şartını doğru uygular. Sorun 2 yalnız üst katmanda ölçülen teslimi şişirir.

[Denetim raporu ve tablolar](../sonuclar/sonumleme-dogrulama/dizi-1/rapor.md) · [Şekil](../sonuclar/sonumleme-dogrulama/dizi-1/sonumleme-karsilastirma.png) · [Önerilen Nakagami yaması](../simulasyon/sonumleme-dogrulama/nakagami-duzeltme.patch) · [SCI yaması](../simulasyon/sci-dogrulama/sci-teslim.patch) · [Geliştiricilere bildirim taslağı (İngilizce)](opencv2x-issue-taslagi.md)

## 1. Sorun 1 · Nakagami sönümlemesi

`src/stack/phy/ChannelModel/LteRealisticChannelModel.cc`, `getRSRP_D2D` (satır 1004'ten başlar), Nakagami dalı satır 1088–1094:

```cpp
int distance = sourceCoord.distance(destCoord);
double pathLossFree = 20*std::log10(distance) + 46.4 + 20*std::log10(carrierFrequency_ * 1e-9 / 5);
fadingAttenuation = gamma_d(getEnvir()->getRNG(0), shapeFactor_, pathLossFree / 1000.0 / shapeFactor_) * 1000.0;
...
double attenuationFaded = attenuation - fadingAttenuation;   // satır 1097
```

**Kodun yaptığı:** OMNeT++'ta `gamma_d(rng, α, θ)` biçim (α) ve ölçek (θ) parametreli Gamma dağılımıdır. Üretilen değerin ortalaması m·L/(1000·m)·1000 = L, standart sapması L/√m'dir. Burada L, serbest uzay yol kaybının **dB cinsinden sayısal değeri**dir (500 m'de 101,8 dB). Bu sayı dB cinsinden zayıflamadan çıkarılır.

**Sonucu:**
- Ortalamada yol kaybının serbest uzay kısmı tamamen siliniyor.
- Varsayılan m=1'de kalan değer, ortalaması L olan üstel bir rastgele sayı. Yani yaklaşık 100 dB'lik bir saçılım.

**Doğrusu:** Hızlı sönümleme, doğrusal güç üzerinde ortalaması 1 olan bir çarpandır: G ~ Gamma(m, 1/m), dB karşılığı 10·log10(G). m=1 için bu dB değerinin ortalaması −2,51 dB, standart sapması 5,57 dB'dir.

**Girişim sönümlenmez.** Mode 4'te girişim `computeInCellD2DInterference` içinde `getAttenuation_D2D` ile, sönümleme olmadan hesaplanır (satır 2820–2849). Bu yüzden hatalı kazanç yalnız istenen sinyale biner ve SINR'ı yapay olarak büyütür.

**Kimi etkiler?**
- OpenCV2X'in örnek Mode 4 yapılandırmasında (`simulations/Mode4/config_channel.xml`) `fading=true` ve `fading-type=NAKAGAMI`, biçim parametresi tanımsız (varsayılan 1). Bu örnekten başlayan her çalışma bu kanalı kullanır.
- `simulations/Mode4Validation` içindeki MCS 7 ve MCS 9 yapılandırmalarında `fading=false`. Yazarların analitik modelle doğrulaması bu yüzden etkilenmez.

## 2. Sorun 2 · SCI çözülmeden teslim

`src/stack/phy/layer/LtePhyVUeMode4.cc`, `decodeAirFrame`:
- Eşleşen SCI hiç bulunamaz ya da çözülemezse satır 1588'deki dal yalnız sayaçları (`tbFailedDueToNoSCI`) artırır.
- Satır 1663'te üst katmana giden karar, veri SINR'ından hesaplanan `interference_result` olur:

```cpp
if (!foundCorrespondingSci || !sciDecodedSuccessfully) {
    tbFailedDueToNoSCI_ += 1;           // sayaç doğru
    ...
}
...
lteInfo->setDeciderResult(interference_result);   // SCI şartı yok
```

Gerçek alıcı, SCI olmadan verinin hangi kaynakta ve hangi kipte gönderildiğini bilemez. Bu yüzden üst katmana yapılan bu teslim fiziksel değildir. OpenCV2X'in PHY sayaçlarından hesaplanan teslim oranı doğrudur. Uygulama katmanında alınan mesajlardan hesaplanan oran ise şişer.

Uzakta etkisi büyüktür. SCI'nin algılanması (satır 1470) gölgeleme ve sönümleme içermeyen yol kaybına dayanan bir olasılıkla verilir. Verinin çözülmesi ise BLER eğrisiyle SINR'dan hesaplanır. MCS 9'da veri, SCI'nin algılanamadığı mesafelerde de çözülebiliyor.

## 3. Denetim deneyi

Kabul edilmiş doğrulama düzeni (`sonuclar/kanal-dogrulama/kontrol-3`) dört kanal türüyle yeniden koşturuldu:

| Tür | Ayar |
|---|---|
| Kapalı | `fading=false`, kabul edilen kanal |
| Orijinal | `fading=true`, `NAKAGAMI`, m=1, yayımlanan kod |
| Düzeltilmiş | Ortalaması 1 olan Nakagami-m kazancı, m=1 |
| Düzeltilmiş, m=3 | Aynı, m=3 |

Koşular:
- **Sabit bağlantılar:** 50, 200, 500 ve 1.000 m, her mesafede 64 çift, 23 dBm.
- **Seyrek otoyol:** 23 ve 10 dBm, 71 s.

Tohumlar, yollar ve radyo ayarları kontrol-3 ile aynı. SCI yaması uygulanmadı. Her koşu hem üst katmana aktarılan teslimi hem SCI ve verinin birlikte çözüldüğü katı teslimi kaydeder.

**Regresyon:** Sönümleme kapalı tür, kontrol-3'ün altı koşusunu birebir yeniden üretti. Seyrek otoyolda her 50 m diliminde fırsat, teslim ve katı teslim sayıları aynı. Sabit bağlantılarda çift ortalamaları ve saçılımlar 10⁻⁶ dB içinde aynı.

### 3.1 Alınan güç

| Kanal | 50 m | 200 m | 500 m | 1.000 m | Bağlantı içi σ | Verici gücünü aşan örnek | En büyük değer |
|---|---:|---:|---:|---:|---:|---:|---:|
| Yol kaybından beklenen | −58,8 | −72,6 | −88,5 | −100,6 | – | – | – |
| Kapalı | −58,7 | −72,4 | −89,3 | −100,5 | 0 dB | %0 | −50,7 dBm |
| Orijinal Nakagami | **+23,3** | **+21,9** | **+14,7** | **+8,1** | **85–108 dB** | **%32–36** | **+891 dBm** |
| Düzeltilmiş, m=1 (kuram −2,51 dB kayma) | −60,5 | −74,3 | −90,4 | −103,0 | 5,43–5,65 dB (kuram 5,57) | %0 | −46,1 dBm |
| Düzeltilmiş, m=3 (kuram −0,76 dB kayma) | −59,1 | −73,1 | −89,6 | −101,0 | 2,74–2,79 dB (kuram 2,73) | %0 | −46,0 dBm |

Değerler dBm cinsinden ortalama alınan toplam güçtür. Orijinal kodda ortalama alınan güç, verici gücünden yalnızca WINNER+ kaybının serbest uzayı aştığı kadar (50 m'de 0, 1.000 m'de 15,7 dB) düşük çıkıyor. Bu, yukarıdaki matematiğin öngördüğü değer. Düzeltilmiş türde bağlantı içi saçılım kuramla 0,1 dB içinde uyumlu. Ortalama kayma, 64 çiftin gölgeleme örneklemesiyle (standart hata yaklaşık 0,4 dB) tutarlı.

### 3.2 Teslim–mesafe

%50 teslim menzili:

| Kanal | 23 dBm: katı / üst katmana aktarılan | 10 dBm: katı / üst katmana aktarılan | SCI çözülmeden aktarılan (23 / 10 dBm, fırsatların payı) |
|---|---:|---:|---:|
| Kapalı | 550 m / 780 m | 261 m / 371 m | %16,2 / %10,2 |
| Orijinal Nakagami | 561 m / **1.500 m** | 265 m / **1.500 m** | %47,3 / %72,9 |
| Düzeltilmiş, m=1 | 548 m / 775 m | 260 m / 362 m | %15,7 / %9,8 |
| Düzeltilmiş, m=3 | 549 m / 797 m | 261 m / 369 m | %16,4 / %10,2 |

1.500 m, PHY'nin daha uzaktaki çerçeveleri hiç işlemediği sınırdır (`LtePhyVUeMode4.cc` satır 406).

**Okuma:**
- **İki sorun birleşince:** Orijinal Nakagami ve SCI'siz teslim birlikte, üst katmanda ölçülen teslimi her iki güçte de 1.500 m'ye kadar yaklaşık %99'da tutuyor. Projenin eski Aşama 1–2 koşularında görülen "mesafeden ve güçten bağımsız teslim" bu birleşimden geliyor.
- **Yalnız SCI sorunu:** Sönümleme kapalıyken bile üst katmanda ölçülen %50 menzili 23 dBm'de 550 m yerine 780 m, 10 dBm'de 261 m yerine 371 m. Yani yaklaşık %42 fazla.
- **SCI şartı uygulanınca:** Orijinal Nakagami'de de katı teslim mesafeyle düşüyor, çünkü SCI'nin algılanması sönümlenmemiş yol kaybına bağlı. Ama alınan güç, algılama, kanal doluluğu ve RSRP'ye dayanan her ölçüm (örneğin bu projenin güç kestirimi) fiziksel olmaktan çıkıyor. Girişim kayıpları da sönümlenmeyen girişim yüzünden neredeyse kayboluyor.
- **Düzeltilmiş Nakagami:** Katı menzili yalnız 1–2 m değiştiriyor. Bu modelde menzili, sönümlemeyi hesaba katmayan SCI algılama kuralı belirliyor.

## 4. Önerilen düzeltmeler

1. **Nakagami:** [nakagami-duzeltme.patch](../simulasyon/sonumleme-dogrulama/nakagami-duzeltme.patch)

   ```cpp
   double gain = gamma_d(getEnvir()->getRNG(0), shapeFactor_, 1.0 / shapeFactor_);
   fadingAttenuation = 10.0 * std::log10(gain);
   ```

   Doğrulandı: bağlantı içi saçılım kuramla aynı, fiziksel olmayan örnek yok (3.1).
2. **SCI'siz teslim:** [sci-teslim.patch](../simulasyon/sci-dogrulama/sci-teslim.patch). Üst katmana yalnız SCI ve veri birlikte çözüldüğünde teslim edilir. 110/110 mesafe diliminde eski kayıtlardaki katı teslimle eşleşti. [SCI doğrulaması](../sonuclar/sci-dogrulama/dizi-1/rapor.md)
3. **Sınırlı kalan modelleme seçimleri.** Bunlar hata değil, raporda belirtilmeli:
   - Girişim yolunda sönümleme yok.
   - SCI algılaması gölgeleme ve sönümleme içermeyen yol kaybına dayalı.
   - 1.500 m işleme sınırı var.

## 5. Bu projeye etkisi

- Nakagami açıkken yapılan dört deney ailesi geri çekildi: Aşama 1, Aşama 2, ilk yoğun otoyol pilotu ve kestirimli otoyolun ana dizisi. [Geri çekme notu](YONLENDIRME-KANAL-HATASI.md)
- Adım 5 ve sonrası `fading=false` ve SCI yamasıyla koştu, bu iki sorundan etkilenmez.
- Aşama 4 raporundaki 415 dB'lik kestirim hatası ve +13 dBm algılanan RSRP, Sorun 1'in belirtisiydi. 3.1'deki ölçümler aynı büyüklüğü veriyor.

## 6. Yeniden üretim

Proje kökünde, PowerShell'de çalıştırılır. Koşular yaklaşık 15 dakika sürer:

```powershell
wsl -d CV2X-Mode4 --cd "$PWD" -- bash simulasyon/sonumleme-dogrulama/calistir.sh dizi-1
python -X utf8 analiz/sonumleme_dogrulama.py sonuclar/sonumleme-dogrulama/dizi-1
```

Her koşunun girdi ve çıktı özetleri `tamam.json` dosyalarında, kaynak farkı `yama-farki.diff` dosyasında. Ham kayıtlar (`olaylar.tsv.gz`) Git'e alınmaz, yeniden üretilebilir.

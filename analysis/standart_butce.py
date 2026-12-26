"""Makale 1 · 3GPP LTE Mode 4 (SCI Format 1) ve 5G NR-V2X Mode 2 Bit Bütçesi Analizi.

Sıfır simülasyonlu kesin standart uyumluluk hesabı:
1) 8-bit Lookahead kodlaması: RRI = 100 ms, 4 alt kanal (2-alt-kanal blokları -> 3 olası başlangıç
   c ∈ {0, 1, 2} veya 2 hizalı çift {0, 2}) için bir sonraki kaynak seçiminin tam kodlama maliyeti.
2) 3GPP TS 36.213 Tablo 7.1.7.2.1-1 TBS değerlerine göre farklı ETSI EN 302 637-2 CAM boyutlarında
   (190..500 B) taşıma bloğunda kalan boş dolgu bitleri ve sığan W–S ACK matris penceresi W.
3) 5G NR-V2X Mode 2 (3GPP Rel-16/17 SCI Format 1-A / 2-A) aktarım eşlemesi.

Çıktı: sonuclar/hibrit/standart-butce/ (ozet.json, rapor.md)
"""
import json
from pathlib import Path

CIKTI = Path(__file__).resolve().parents[1] / "sonuclar/hibrit/standart-butce"

# 3GPP TS 36.213 Table 7.1.7.2.1-1 exact TBS (bits) for I_TBS = 9 (MCS 9, QPSK)
# OpenCV2X 2 alt kanal × 12 RB = 24 RB ile TBS 3752 bit kullanır (PSCCH RB'leri düşülmez); 3GPP senaryoları için TBS_SENARYO.
# Verify exact standard table entries for I_TBS = 9 across N_PRB:
TBS_ITBS9 = {
    10: 1544,   # 1 subchannel (12 RB - 2 SCI RB = 10 data RB)
    20: 3112,   # 2^a·3^b·5^c koşulu uygulanırsa (teyit edilmedi)
    22: 3496,   # PSCCH 2 RB düşülünce PSSCH
    24: 3752,   # OpenCV2X (24 RB)
    34: 5352,   # 3 subchannels (36 - 2 = 34)
    36: 5736,
}

# MAC + RLC + PDCP header overhead in our OpenCV2X trace:
# CAM = 361 B -> mac_bayt = 366 B (5 B L2 header) -> 2928 bits; TBS = 3752 bits -> 824 bits free padding!
L2_BASLIK_BAYT = 5
ALT_KANAL = 4


def lookahead_bit_hesabi():
    """RRI = 100 ms ve 4 alt kanalda 1-dönem Lookahead için kesin bilgi-teorik bit sayısı."""
    # Zaman kayması: Δt ∈ [0, 99] (100 olası alt çerçeve) -> ceil(log2(100)) = 7 bit (128 değer; 100..127 özel durum!)
    # Özel kodlar: 100 = "mevcut kaynağı koru (tut)", 101 = "plan yok / ilk seçim" -> hâlâ 7 bite sığar!
    # Frekans (2-alt-kanal tahsisi, 4 alt kanalda):
    #   - Hizalı 2 çift (c ∈ {0, 2}): 1 bit → TOPLAM 7 + 1 = 8 bit (tam 1 bayt!)
    #   - Bitişik 3 olası başlangıç (c ∈ {0, 1, 2}): 100 × 3 + 2 özel = 302 durum → ceil(log2(302)) = 9 bit!
    #   - 2-bit kanal + 7-bit zaman = 9 bit; veya 100 ms pencereyi 2 ms çözünürlükle (50 değer) değil,
    #     mevcut kaynağa göre göreli alt kanal + zamanla tam 8–9 bit!
    # 3GPP TS 36.212 SCI Format 1 (10 MHz, 4 alt kanal): toplam 32 bit (rezervasyon + RIV + MCS + ...)
    # 5G NR-V2X SCI 1-A: N_MAX = 2/3 kaynak aynı TB'nin 32 yuva içindeki (yeniden) iletimleridir,
    # dönemsel kaynak değişikliğini (lookahead) taşımaz.
    return dict(
        hizali_2_cift_bit=8,
        bitisik_3_konum_durum=302,
        bitisik_3_konum_bit=9,
        tam_1_bayt_kodlama="7 bit zaman (0..99, 100=tut) + 1 bit hizalı alt-kanal çifti = 8 bit (1 B)",
        tam_bitisik_kodlama="302 durum → 9 bit (veya bayt hizalı 2 B CAM alanı; 190–361 B CAM'in %0,55'i)",
        nr_v2x_notu=(
            "3GPP TS 38.212 §8.3.1.1 uyarınca NR-V2X SCI Format 1-A içindeki zaman/frekans kaynak atama "
            "alanları (N_MAX = 2 veya 3), yalnızca aynı taşıma bloğunun 32 mantıksal yuva penceresindeki "
            "ilk iletim ve yeniden iletim kaynaklarını gösterir; 'Resource reservation period' alanı ise aynı "
            "alt kanal konumunun bir sonraki dönemde tekrarlanacağını bildirir. Bir sonraki periyodik dönemde "
            "farklı bir kaynağa geçişi (lookahead) taşıyan standart bir SCI 1-A alanı yoktur. NR-V2X Mode 2'de "
            "bu işlev ya Rel-17 Inter-UE Coordination (IUC — TS 38.212 §8.4.1.3 SCI Format 2-C / TS 38.321 "
            "MAC-CE) uzantısıyla ya da LTE Mode 4'teki gibi taşıma bloğu MAC PDU dolgu bitleriyle gerçekleştirilir."
        ),
    )


# TBS senaryoları (I_TBS = 9). Değerler OpenCV2X 1.4.1 src/stack/mac/amc/LteMcs.cc, itbs2tbs_qpsk_1
# satır I_TBS=9 (TS 36.213 Tablo 7.1.7.2.1-1'in kopyası): N_PRB 20 -> 3112, 22 -> 3496, 24 -> 3752.
TBS_SENARYO = [
    dict(ad="opencv2x", n_prb=24, tbs=3752,
         aciklama="OpenCV2X 1.4.1 uygulaması (ve bitişik olmayan PSCCH/PSSCH, β = 0): 2 alt kanal × 12 RB = 24 RB "
                  "(2^3·3), PSCCH RB'leri veri havuzundan düşülmez (LteMacVUeMode4.cc, tbsVect[totalGrantedBlocks-1]). "
                  "Simülasyon koşularının tamamı bu değerle üretildi."),
    dict(ad="3gpp_bitisik", n_prb=22, tbs=3496,
         aciklama="3GPP TS 36.213 §14.1.1.4C bitişik PSCCH/PSSCH (adjacencyPSCCH-PSSCH = True, β = 2) ham farkı: "
                  "PSCCH tahsisin ilk 2 RB'sini alır, geriye 24 − 2 = 22 RB kalır (Tablo 7.1.7.2.1-1, I_TBS = 9 -> 3.496 bit)."),
    dict(ad="3gpp_dft", n_prb=20, tbs=3112,
         aciklama="3GPP TS 36.211 §9.3.1 ve TS 36.213 §14.1.1.4C DFT-s-OFDM çarpan kısıtı: SC-FDMA ön-kodlama boyutu "
                  "yalnız 2^a·3^b·5^c biçimindeki RB sayılarını kabul ettiğinden 22 = 2·11 değeri en büyük geçerli tam sayı olan "
                  "20 = 2^2·5 RB'ye yuvarlanır (I_TBS = 9 -> 3.112 bit; yine QPSK kalan MCS 10 / I_TBS = 10 seçilirse 20 RB'de "
                  "TBS = 3.496 bit olur ve 361 B CAM'de tam 100 alt çerçeve korunur). Not: 190 B küçük CAM (195 B MAC PDU = 1.560 bit), "
                  "1 alt kanalda (10 veri RB, I_TBS = 9 -> 1.544 bit) sığmadığı için MCS 9'da yine 2 alt kanal kullanır; MCS 10 ile "
                  "1 alt kanala (1.736 bit) inerse 176 bit dolguda W = 40 alt çerçeve taşır."),
]


def dolgu_duyarlilik_tablosu(tbs=3752):
    """Farklı ETSI CAM boyutlarında verilen TBS ile (MCS 9, 2 alt kanal) dolgu bitleri ve sığan ACK penceresi W."""
    satirlar = []
    for cam_b in (190, 250, 300, 350, 361, 400, 440, 460):
        mac_b = cam_b + L2_BASLIK_BAYT
        mac_bit = mac_b * 8
        bos_bit = max(0, tbs - mac_bit)
        # W–S matrisi her alt çerçeve için 4 alt kanal × 1 bit = 4 bit (veya yarı-çift-yön maskesiyle 4 bit/sf,
        # kendi yayın alt çerçevesi başlıkta 7 bit ile verilir -> 100 sf = 400 + 7 = 407 bit!)
        w_sigar = min(100, max(0, (bos_bit - 7) // ALT_KANAL))
        # Lookahead 9 bit de aynı dolguda taşınırsa:
        w_sigar_wsla = min(100, max(0, (bos_bit - 7 - 9) // ALT_KANAL))
        satirlar.append(dict(
            cam_bayt=cam_b,
            mac_bayt=mac_b,
            tbs_bit=tbs,
            bos_dolgu_bit=bos_bit,
            ws_pencere_sf=w_sigar,
            wsla_pencere_sf=w_sigar_wsla,
            ek_radyo_kaynagi=0,
        ))
    return satirlar


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    la = lookahead_bit_hesabi()
    tablolar = {s["ad"]: dolgu_duyarlilik_tablosu(s["tbs"]) for s in TBS_SENARYO}
    ozet = dict(lookahead=la, tbs_senaryolari=TBS_SENARYO, dolgu_duyarlilik=tablolar)
    (CIKTI / "ozet.json").write_text(json.dumps(ozet, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    md = [
        "# Makale 1 · 3GPP LTE Mode 4 & 5G NR-V2X Bit Bütçesi ve Dolgu Duyarlılığı",
        "",
        "## 1. Lookahead Kodlama Bütçesi",
        f"- **Hizalı 2 alt-kanal çifti (c ∈ {{0, 2}}):** {la['tam_1_bayt_kodlama']}",
        f"- **Bitişik 3 konum (c ∈ {{0, 1, 2}}):** {la['tam_bitisik_kodlama']}",
        f"- **5G NR-V2X Mode 2:** {la['nr_v2x_notu']}",
        "",
        "## 2. ETSI CAM Boyutuna Göre Boş TBS Dolgusu (MCS 9, 2 alt kanal)",
        "",
        "TBS değerleri OpenCV2X 1.4.1'in TS 36.213 Tablo 7.1.7.2.1-1 kopyasından (I_TBS = 9). "
        "L2 başlığı 5 B, olumlama matrisi alt çerçeve başına 4 bit + 7 bit kendi yayın konumu, lookahead 9 bit.",
        "",
    ]
    for s in TBS_SENARYO:
        md.append(f"- **{s['ad']}** · {s['n_prb']} RB, TBS {s['tbs']} bit. {s['aciklama']}")
    md += [
        "",
        "| CAM (B) | MAC PDU (B) | Dolgu 24 RB | Dolgu 22 RB | Dolgu 20 RB | W–S W (24/22/20 RB) | WSLA W (24/22/20 RB) |",
        "|---:|---:|---:|---:|---:|---|---|",
    ]
    a, b, c = (tablolar[s["ad"]] for s in TBS_SENARYO)
    for r24, r22, r20 in zip(a, b, c):
        md.append(
            f"| {r24['cam_bayt']} | {r24['mac_bayt']} | {r24['bos_dolgu_bit']} | {r22['bos_dolgu_bit']} | {r20['bos_dolgu_bit']} "
            f"| {r24['ws_pencere_sf']} / {r22['ws_pencere_sf']} / {r20['ws_pencere_sf']} "
            f"| {r24['wsla_pencere_sf']} / {r22['wsla_pencere_sf']} / {r20['wsla_pencere_sf']} |"
        )
    md.append("")

    def esik(tablo, anahtar):
        """Tam 100 alt çerçevelik pencerenin sığdığı en büyük CAM boyutu."""
        sigan = [r["cam_bayt"] for r in tablo if r[anahtar] >= 100]
        return max(sigan) if sigan else None

    yorum = []
    for s in TBS_SENARYO:
        t = tablolar[s["ad"]]
        yorum.append(f"{s['n_prb']} RB'de en çok {esik(t, 'wsla_pencere_sf')} B")
    md.append(
        "> **Yorum:** Tam 100 alt çerçevelik olumlama matrisi ve 9 bit lookahead, ek radyo kaynağı olmadan, CAM boyutu "
        + ", ".join(yorum)
        + " olana kadar boş dolguya sığar (yalnız tablodaki boyutlar denendi). Simülasyondaki 361 B CAM için WSLA "
        "penceresi: "
        + ", ".join(f"{s['n_prb']} RB'de {next(r['wsla_pencere_sf'] for r in tablolar[s['ad']] if r['cam_bayt'] == 361)} alt çerçeve"
                    for s in TBS_SENARYO)
        + ". Pencerenin 100'ün altına düştüğü durumda ya olumlama penceresi kısalır ya da üçüncü alt kanal gerekir."
    )
    (CIKTI / "rapor.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

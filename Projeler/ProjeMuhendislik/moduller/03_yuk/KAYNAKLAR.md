# Modül 3 — Kaynaklar, formül eşlemesi ve doğrulanamayanlar

## 1. Formül → kaynak tablosu

| `yuk.py` fonksiyonu | Formül | Kaynak |
|---|---|---|
| `kuru_hava_yogunlugu_kg_m3` | `ρ_da = (P − Pv)/(R_d·T)`, `R_d = 287.05 J/(kg.K)` | İdeal gaz yasası; `R_d` değeri Engineering Toolbox ve calctool/Nature yayınıyla dış doğrulandı.[4][5] Pv, Modül 1 eş. 20 ile hesaplanır. |
| `iletim_yuku_W` | `q = U·A·(T_dis − T_icin)` [W] | ASHRAE Ch.18: `q = U*A*(t_b - t_i)`; ayrıca IBSE yük notu `Q = U A (Δt)`.[1][6] **U ve A girdidir**; kaynaksız U değeri üretilmez. |
| `pencere_gunes_yuku_W` | `q = A·SHGC·I` [W] | ASHRAE Ch.17: `SHGC` NFRC dereceli güneş kazanım katsayısı, pencere formülü `PXI × SHGC × IAC`; üniversite notu `q = A·E·SHGC`.[3][6] Gölge/incidence etkisi `I` girdisine dahil kabul edilir (IAC = 1 varsayımı, aşağıda belirtilmiştir). **SHGC ve I girdidir.** |
| `infiltrasyon_yuku` | `V̇ = ACH·V/3600`; `ṁ_da = ρ_da·V̇`; `q_t = ṁ_da·(h_dis − h_icin)`; `q_s = ṁ_da·(1.006+1.86·W_icin)·ΔT`; `q_l = q_t − q_s` | ASHRAE Ch.18: ACH tanımı, `q_t = 1.2·Q·Δh`, infiltrasyonun duyarlı + gizli bileşenleri.[1] Ch.16: `q_s = ρ·c_p·Q·ΔT`, `q_l` nem oranı farkına bağlı.[7] 1.006/1.86 Modül 1'den (ASHRAE eş. 30). |
| `ic_kazanclar_W` | `q_s = N·q_s,kişi + W_aydınlatma + q_s,ekipman`; `q_l = N·q_l,kişi + q_l,ekipman` | ASHRAE Ch.18/Ch.4 iç kazançlar: insan duyarlı/gizli, aydınlatma, ekipman ayrımı.[1][8] **Kişi başı W değerleri girdidir**; ASHRAE tablo sayıları koda kopyalanmadı. |
| `toplam_yuk` | `SHR = q_s/(q_s+q_l)` | Modül 2 `karisim.shr` doğrudan çağrılır, yeniden yazılmaz.[9] |

`P_kPa` hiçbir fonksiyonda varsayılan değildir; infiltrasyon ve yoğunluk basıncı açıkça taşır (Modül 1 API kuralı).

## 2. Dış doğrulama

1. **ASHRAE Tablo 5 çapraz kontrolü:** 21 °C, 101.325 kPa, kuru hava için tablo yoğunluğu `1.200 kg/m³`; kod `1.200025 kg/m³` verir (delta 0.001 test edilir).[2]
2. **PsychroLib 2.5.0 oracle:** `GetHumRatioFromRelHum`, `GetMoistAirEnthalpy`, `GetVapPresFromHumRatio` ile infiltrasyon W ve toplam yük bağımsız hesaplanıp karşılaştırılır. Oracle açıkken 17 test geçti; oracle yokken 16 geçti + 1 skip.
3. **Enerji dengesi:** `q_s + q_l = q_t` ve `oda_yuku` bileşen toplamları test edilir.

Ölçülen çıktı (oracle açık): `17 passed in 0.03s`; üç modül birlikte `61 passed, 16 subtests passed in 0.05s`.

## 3. Gerçek sınır: ASHRAE standart-hava katsayısı ile fark

Test konfigürasyonunda (35 °C dış, 24 °C iç, W_dış = 0.014131654, V̇ = 8.333333 L/s) bu modelin duyarlı infiltrasyon katsayısı **1.146147 W/(L·s·K)** çıktı; ASHRAE'nin deniz seviyesi yuvarlaması **1.23 W/(L·s·K)** relative fark **−%6.817**. Sebep: kod, standart 1.2 kg/m³ yerine dış havanın gerçek kuru-hava yoğunluğunu (sıcaklık ve basınçla değişen) kullanır. Bu bir hata değil, bilinçli model farkıdır; ASHRAE katsayısıyla birebir karşılaştırma için standart şartlarda hesap yapılmalıdır. Katsayı koda sabit yazılmadı; ölçüm `olcum.md`'de kayıtlı.

## 4. Bilinmeyenler / doğrulanamayanlar

- **IAC / güneş açısı etkisi doğrulanamadı:** `pencere_gunes_yuku_W` IAC = 1 varsayar. Gerçek binalarda gölge ve geliş açısı ASHRAE Ch.17 yöntemiyle ayrı hesaplanmalı; bu modülde kaynaklı veri olmadığı için üretilmedi.
- **Çatı/duvar yüzey sıcaklığı (sol-air / CLTD/CTS) uygulanmadı:** `U·A·ΔT` hava sıcaklığı farkına dayalı basit modeldir; zaman gecikmesi ve güneş yükü dinamik etkisi Modül 3 kapsamı dışındadır.
- **İnsan/ekipman katsayıları doğrulanamadı:** Kaynaklı bir ASHRAE tablo sürümü seçilmediği için katsayı üretilmedi; fonksiyon bunları zorunlu girdi ister. Bu bir eksikliktir, gizlenmez.
- **Yoğuşma/nem alma iç kazançları:** yalnızca açıkça verilen `ekipman_gizli_W` kadar gizli yük hesaplanır; süreç bazlı nem üretimi modeli yok.
- **İrtifa/datum (EGM96/EGM2008), DEM ve belirsizlik bandı** Modül 4 kapsamındadır; burada üretilmedi.

## Sources

[1] https://handbook.ashrae.org/Handbooks/F21/SI/F21_Ch18/F21_Ch18_si.aspx
    > "Designers usually predict overall rates of infiltration using the number of air changes per hour (ACH)." / "Total heat gain q_t ... through an enthalpy difference Δh ... 1.2 = kg_da/m^3" / "Infiltration is treated as a room load and has both sensible and latent components."
[2] https://handbook.ashrae.org/Handbooks/F21/SI/F21_Ch01/F21_Ch01_si.aspx (Table 5, 21 °C satırı: ρ_da = 1.200 kg/m³)
[3] https://handbook.ashrae.org/Handbooks/F21/SI/f21_ch17/f21_ch17_si.aspx
    > "SHGC = fenestration rated or estimated NFRC solar heat gain coefficient"; "Q_i = infiltration airflow rate, L/s ... V = building volume, m^3"
[4] https://www.engineeringtoolbox.com/molecular-mass-air-d_679.html
    > "ρ = P / (R T) ... R_air = 287.05 = individual gas constant (J/kg K)"
[5] https://www.nature.com/articles/s41597-026-08802-y
    > "R_d denotes the specific gas constant for dry air, fixed at 287.05 J kg−1 K−1"
[6] http://ibse.hk/MEBS7012/MEBS7012_2021_04-load-part1.pdf → "Q = U A (Δt)"
[7] https://handbook.ashrae.org/Handbooks/F17/SI/F17_Ch16/f17_ch16_si.aspx
    > "q_s = sensible heat load ... ρ = air density ... c_p = specific heat of air ... ΔT" ve q_l'nin ΔW'ye bağlılığı
[8] https://www.ashrae.org/professional-development/self-directed-learning-group-learning-texts/fundamentals-of-heating-and-cooling-loads
    > "Internal Loads - Lighting; power; appliances; people"
[9] https://www.engineeringtoolbox.com/shr-sensible-heat-ratio-d_700.html → "SHR = q_s / q_t"

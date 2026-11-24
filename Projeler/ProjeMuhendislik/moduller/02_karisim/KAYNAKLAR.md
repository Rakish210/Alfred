# Modül 2 — Kaynaklar ve formül eşlemesi

## 1. Formül → kaynak tablosu

| `karisim.py` fonksiyonu | Formül | Kaynak |
|---|---|---|
| `karisim` | `W₃ = (ṁ₁W₁ + ṁ₂W₂)/(ṁ₁+ṁ₂)`, `h₃ = (ṁ₁h₁ + ṁ₂h₂)/(ṁ₁+ṁ₂)` | ASHRAE 2021 Ch.1, *Adiabatic Mixing of Two Moist Airstreams*, eş. 44: karışım noktası (W,h) düzleminde iki akışın durum noktalarını birleştiren doğru üzerindedir ve doğru parçalarını kuru hava kütleleri oranında böler.[1] Testte bu doğrusallık `(W₃−W₁)/(W₂−W₁) = (h₃−h₁)/(h₂−h₁) = ṁ₂/(ṁ₁+ṁ₂)` olarak ayrıca doğrulanır. |
| `karisim` (kuru termometre) | `t₃ = (h₃ − 2501·W₃)/(1.006 + 1.86·W₃)` | ASHRAE Ch.1 eş. 30'un analitik ters çözümü; katsayılar Modül 1'den (`psi.H_FG_0C`, `psi.CP_KURU_HAVA`, `psi.CP_SU_BUHARI`).[1] |
| `karisim`, `_durum` | `RH = Pv/Pws(t)`, `Pv = P·W/(0.621945+W)`, `t_dp` ters çözüm | Modül 1 API'si (`psi.bagil_nem`, `psi.buhar_basinci_ilave_nem_orani`, `psi.ciy_noktasi`); ASHRAE Ch.1 eş. 20, 5/6. Karışım basıncı `P_kPa` açıkça iletilir. |
| `isitma`, `sogutma`, `nemlendirme` | `q = h₂ − h₁` [kJ/kg kuru hava] | Enerji dengesi; entalpi ASHRAE Ch.1 eş. 30 ile hesaplanır.[1] Saf duyarlı proseslerde W sabittir; çiy noktası altında yoğuşmalı soğutma reddedilir (kapsam dışı). |
| `shr` | `SHR = q_s/q_t = q_s/(q_s+q_l)` | Engineering Toolbox, *Sensible Heat Ratio*: "SHR = q_s/q_t" ve "SHR = c_p(t_o−t_i)/(h_o−h_i)".[2] ASHRAE Ch.18 de toplam ısıyı `q_t = 1.2·Q·Δh`, duyarlı/gizli bileşenleri ayrı tanımlar.[3] |
| `shr_proses` | `q_s = (1.006 + 1.86·W)·ΔT`, `q_t = Δh` | Modül 1 entalpi katsayıları (ASHRAE eş. 30) + [2],[3]. Oran birimsizdir; kütle akışıyla (kJ/kg → kW) değişmez — testte her iki birimde hesaplanıp eşitlik kanıtlanır. |

**Yeni katsayı üretilmedi:** Bu modüldeki 1.006, 1.86 ve 2501 sayıları doğrudan `psikrometri.py` sabitleridir; Modül 1'de PsychroLib 2.5.0 kaynak kodu ve ağ doğrulamasıyla doğrulanmıştır. `karisim.py` bu sabitleri kopyalamaz, `psi.*` üzerinden okur.

## 2. Dış doğrulama (uydurma referans yok)

Testler iki bağımsız yolla doğrulanır:

1. **Sabit referans yerine formül tutarlılığı:** ASHRAE eş. 44 doğrusallığı ve entalpi dengesi (kJ/kg ve kW) doğrudan test edilir.
2. **Canlı oracle:** `PYTHONPATH=/opt/data/cache/scratch/psy_lib` ile PsychroLib 2.5.0 `GetMoistAirEnthalpy`, `GetRelHumFromHumRatio` çağrıları karışım ve SHR sonuçlarıyla karşılaştırılır (3 subtest). Oracle kurulu değilse bu testler `skip` olur; geri kalan testler çalışmaya devam eder.[4]

Ölçülen çıktı (oracle açık): `22 passed, 3 subtests passed in 0.03s`.

## 3. Bilinmeyenler / kapsam dışı

- Yoğuşmalı soğutma (sıcaklığı çiy noktası altına indirip W'yi azaltan proses) ve nem alma (dehumidification) bu modülde yok; `sogutma` bu durumda `ValueError` verir. SHR fonksiyonu ise keyifli iki durum arasında (W değişimi dahil) çalışır.
- Karışım RH > 1 çıktığında (sis bölgesi) saf karışım modeli geçersizdir; `_durum` bunu `ValueError` ile reddeder. Yoğuşma sonrası denge durumu Modül 2 kapsamı dışındadır.
- `shr` hangi birimde olduğunu doğrulayamaz (saf oran); çağıranın `sensible` ve `total` değerlerini aynı birimde vermesi sözleşmedir.

## Sources

[1] https://handbook.ashrae.org/Handbooks/F21/SI/F21_Ch01/F21_Ch01_si.aspx
    > "Adiabatic Mixing of Two Moist Airstreams ... governed by three equations ... the state point of the resulting mixture lies on the straight line connecting the state points of the two streams being mixed, and divides the line into two segments, in the same ratio as the masses of dry air in the two streams."
[2] https://www.engineeringtoolbox.com/shr-sensible-heat-ratio-d_700.html
    > "SHR = q_s / q_t = q_s / (q_s + q_l)" ve "SHR = c_p (t_o - t_i) / (h_o - h_i)"
[3] https://handbook.ashrae.org/Handbooks/F21/SI/F21_Ch18/F21_Ch18_si.aspx
    > "Total heat gain q_t corresponding to the change of a given standard flow rate Q_s through an enthalpy difference Δh ... 1.2 = kg_da/m^3" ve "Infiltration is treated as a room load and has both sensible and latent components."
[4] https://github.com/psychrometrics/psychrolib (v2.5.0; yerel oracle: /opt/data/cache/scratch/psy_lib)

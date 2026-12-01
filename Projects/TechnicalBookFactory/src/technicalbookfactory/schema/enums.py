"""Sistemde kullanılan tüm numaralandırmalar (enum).

Değerler YAML/JSON'da görünen **kararlı** metinlerdir; değiştirilirse
mevcut içerik dosyaları geçersizleşir. Bu yüzden yeni değer eklemek
serbest, var olanı yeniden adlandırmak geriye dönük uyumsuzdur.
"""

from __future__ import annotations

from enum import StrEnum


class Dil(StrEnum):
    TR = "tr"
    EN = "en"
    RU = "ru"
    DE = "de"


class HedefKitle(StrEnum):
    MUHENDIS = "muhendis"
    TEKNISYEN = "teknisyen"
    OPERATOR = "operator"
    MUSTERI = "musteri"


class Seviye(StrEnum):
    """Bir modülün hedef okur seviyesi."""

    MUHENDIS = "muhendis"
    TEKNISYEN = "teknisyen"
    IKISI = "ikisi"


class GuvenlikSeviyesi(StrEnum):
    TEHLIKE = "tehlike"
    UYARI = "uyari"
    DIKKAT = "dikkat"
    NOT = "not"
    IPUCU = "ipucu"


class SayfaDuzeni(StrEnum):
    A4_DIKEY = "A4-dikey"
    A4_YATAY = "A4-yatay"


class Gizlilik(StrEnum):
    DAHILI = "dahili"
    MUSTERI = "musteri"
    GENEL = "genel"


class ModulOnayDurumu(StrEnum):
    TASLAK = "taslak"
    INCELEMEDE = "incelemede"
    TEKNIK_ONAYLI = "teknik_onayli"
    YAYIN = "yayin"


class KaynakTuru(StrEnum):
    STANDART = "standart"
    MANUEL = "manuel"
    DATASHEET = "datasheet"
    MAKALE = "makale"
    KITAP = "kitap"
    SAHA_NOTU = "saha_notu"
    WEB = "web"
    AI_OZET = "ai_ozet"


class TelifDurumu(StrEnum):
    """Eserin hukuki statüsü. 'Kamuya açık' bundan ayrı bir kavramdır."""

    KAMU_MALI = "kamu_mali"
    TELIFLI = "telifli"
    ACIK_LISANS = "acik_lisans"
    BILINMIYOR = "bilinmiyor"


class ErisimDurumu(StrEnum):
    """Kaynağa erişim biçimi. Telif durumundan bağımsızdır."""

    KAMUYA_ACIK = "kamuya_acik"
    KURUM_ICI = "kurum_ici"
    SATIN_ALINDI = "satin_alindi"
    GIZLI = "gizli"


class DogrulamaDurumu(StrEnum):
    DOGRULANMADI = "dogrulanmadi"
    INCELENIYOR = "inceleniyor"
    DOGRULANDI = "dogrulandi"
    REDDEDILDI = "reddedildi"


class DogrulamaYontemi(StrEnum):
    BIRINCIL = "birincil"
    IKINCIL = "ikincil"
    CAPRAZ = "capraz"


class GuvenDuzeyi(StrEnum):
    """Sıralı güven düzeyi.

    Sayısal (0-1) güven yerine bilinçli olarak sıralı ölçek kullanılır:
    kalibre edilmemiş bir sayı kesinlik izlenimi yaratır. Ölçütler
    `source.GUVEN_RUBRIGI` içinde belgelenmiştir.
    """

    COK_DUSUK = "cok_dusuk"
    DUSUK = "dusuk"
    ORTA = "orta"
    YUKSEK = "yuksek"


class ClaimTuru(StrEnum):
    OLGU = "olgu"
    HESAP = "hesap"
    PROSEDUR = "prosedur"
    GUVENLIK = "guvenlik"
    GORUS = "gorus"


class ClaimDurumu(StrEnum):
    TASLAK = "taslak"
    INCELEME_BEKLIYOR = "inceleme_bekliyor"
    DOGRULANDI = "dogrulandi"
    CAKISMALI = "cakismali"
    REDDEDILDI = "reddedildi"


class TespitYontemi(StrEnum):
    OTOMATIK = "otomatik"
    INSAN = "insan"
    HIBRIT = "hibrit"


class IsaretTuru(StrEnum):
    """Otomatik tespitin insan incelemesine bıraktığı işaretler."""

    KAYNAKSIZ_ADAY = "kaynaksiz_aday"
    BELIRSIZ = "belirsiz"
    CELISKILI = "celiskili"
    AI_OZET_BAGIMLI = "ai_ozet_bagimli"


class Ilinti(StrEnum):
    """Atıf ile iddia arasındaki bağın türü."""

    DOGRUDAN = "dogrudan"
    DOLAYLI = "dolayli"
    CIKARIM = "cikarim"


class FigureTipi(StrEnum):
    SEMA = "sema"
    ILLUSTRASYON = "illustrasyon"
    FOTOGRAF = "fotograf"
    GRAFIK = "grafik"
    TABLO = "tablo"


class FigureUretimi(StrEnum):
    KOD = "kod"
    CAD = "cad"
    AI = "ai"
    SAHA = "saha"
    VERI = "veri"


class DugumTuru(StrEnum):
    POMPA = "pompa"
    VANA = "vana"
    TANK = "tank"
    BORU = "boru"
    MOTOR = "motor"
    SENSOR = "sensor"
    ENSTRUMAN = "enstruman"
    ELEKTRIK = "elektrik"
    DIGER = "diger"


class KenarTuru(StrEnum):
    BORU = "boru"
    ELEKTRIK = "elektrik"
    SINYAL = "sinyal"
    MEKANIK = "mekanik"
    AKIS = "akis"


class AkisYonu(StrEnum):
    ILERI = "ileri"
    GERI = "geri"
    CIFT_YONLU = "cift_yonlu"


class AdayNedeni(StrEnum):
    ATIF_YOK = "atif_yok"
    BELIRSIZ = "belirsiz"
    CELISKI = "celiski"
    AI_OZET = "ai_ozet"


class AdayDurumu(StrEnum):
    BEKLEMEDE = "beklemede"
    IDDIA_OLDU = "iddia_oldu"
    YOK_SAYILDI = "yok_sayildi"

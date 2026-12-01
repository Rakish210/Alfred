"""Kurgusal (TEST FIXTURE) test verisi üreticileri.

Buradaki tüm sözlükler temsilîdir. Gerçek teknik kaynak, ölçü veya
mühendislik verisi içermez; yalnızca şema doğrulama testlerinde kullanılır.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date
from typing import Any

TEST_FIXTURE = True

_MODUL_ID = "TB-TST-001-M00"


def kaynak_verisi(**degisiklikler: Any) -> dict[str, Any]:
    veri: dict[str, Any] = {
        "id": "SRC-901",
        "tur": "manuel",
        "baslik": "TEST FIXTURE — Kurgusal Kaynak",
        "yayinci": "Kurgusal Yayıncı",
        "yayin_tarihi": date(2026, 1, 15),
        "surum": "1.0",
        "dil": "tr",
        "erisim_durumu": "kamuya_acik",
        "telif_durumu": "telifli",
        "dogrulama": {
            "durum": "dogrulandi",
            "yontem": "birincil",
            "kisi": "Kurgusal Doğrulayıcı",
            "tarih": date(2026, 2, 2),
        },
        "guven": "orta",
        "dosya_yolu": "kurgusal/kilavuz.txt",
    }
    veri.update(deepcopy(degisiklikler))
    return veri


def kitap_verisi(**degisiklikler: Any) -> dict[str, Any]:
    veri: dict[str, Any] = {
        "id": "TB-TST-001",
        "baslik": "TEST FIXTURE — Kurgusal Kitap",
        "alt_baslik": "Kurgusal alt başlık",
        "surum": "R0",
        "tarih": date(2026, 1, 1),
        "dil": "tr",
        "hedef_kitle": ["muhendis", "teknisyen"],
        "sayfa_duzeni": "A4-dikey",
        "font_govde": "Source Serif 4",
        "font_baslik": "Inter",
        "kurum": "Kurgusal Test Kurumu",
        "dokuman_no": "TB-TST-001",
        "gizlilik": "Dahili",
        "moduller": ["00-ornek-modul"],
        "onaylar": {
            "ana_hat": {"kisi": "", "tarih": ""},
            "teknik": {"kisi": "", "tarih": ""},
            "yayin": {"kisi": "", "tarih": ""},
        },
        "revizyonlar": [
            {
                "rev": "R0",
                "tarih": date(2026, 1, 1),
                "aciklama": "Kurgusal ilk taslak",
                "degisen_moduller": [],
            }
        ],
    }
    veri.update(deepcopy(degisiklikler))
    return veri


def modul_verisi(**degisiklikler: Any) -> dict[str, Any]:
    veri: dict[str, Any] = {
        "id": _MODUL_ID,
        "baslik": "TEST FIXTURE — Kurgusal Modül",
        "seviye": "ikisi",
        "sure_dk": 45,
        "on_kosullar": ["Kurgusal ön koşul"],
        "ogrenme_hedefleri": ["Kurgusal hedef: temsilî bir adımı açıklayabilir"],
        "guvenlik": ["uyari"],
        "kaynaklar": ["SRC-901"],
        "onay": {"durum": "taslak", "dogrulayan": "", "tarih": ""},
    }
    veri.update(deepcopy(degisiklikler))
    return veri


def iddia_verisi(**degisiklikler: Any) -> dict[str, Any]:
    veri: dict[str, Any] = {
        "id": "CLM-M00-001",
        "modul_id": _MODUL_ID,
        "metin": "TEST FIXTURE: Kurgusal cihaz kurgusal bir ön kontrol gerektirir.",
        "tur": "olgu",
        "durum": "taslak",
        "guven": "orta",
        "tespit": {"yontem": "hibrit", "insan_inceledi": False, "isaretler": []},
        "atiflar": [
            {
                "kaynak_id": "SRC-901",
                "sayfa": "12",
                "bolum": None,
                "alinti": "Kurgusal cihaz kurgusal bir ön kontrol gerektirir.",
                "ilinti": "dogrudan",
            }
        ],
    }
    veri.update(deepcopy(degisiklikler))
    return veri


def sema_verisi(**degisiklikler: Any) -> dict[str, Any]:
    veri: dict[str, Any] = {
        "id": "FIG-M00-001",
        "modul_id": _MODUL_ID,
        "tip": "sema",
        "uretim": "kod",
        "dosya": "figures/kurgusal-sema.svg",
        "aciklama": "TEST FIXTURE — Kurgusal akış şeması",
        "kaynaklar": ["SRC-901"],
        "teknik_iddia_tasir": True,
        "olcu_var": True,
        "vektor": True,
        "spec": {
            "dugumler": [
                {"id": "P-101", "etiket": "Kurgusal Pompa", "tur": "pompa"},
                {"id": "V-201", "etiket": "Kurgusal Vana", "tur": "vana"},
            ],
            "kenarlar": [
                {"kaynak": "P-101", "hedef": "V-201", "yon": "ileri", "tur": "boru"}
            ],
            "olculer": [{"deger": 50, "birim": "mm", "hedef": "Kurgusal hat"}],
        },
    }
    veri.update(deepcopy(degisiklikler))
    return veri


def illustrasyon_verisi(**degisiklikler: Any) -> dict[str, Any]:
    veri: dict[str, Any] = {
        "id": "FIG-M00-002",
        "modul_id": _MODUL_ID,
        "tip": "illustrasyon",
        "uretim": "ai",
        "dosya": "figures/kurgusal-illustrasyon.png",
        "aciklama": "TEST FIXTURE — Temsili kurgusal illüstrasyon",
        "teknik_iddia_tasir": False,
        "olcu_var": False,
        "vektor": False,
        "dpi": 300,
        "ai_uretim": {
            "model": "kurgusal-test-modeli",
            "prompt": "Kurgusal bir eğitim illüstrasyonu; ölçü ve etiket içermez.",
            "seed": 42,
            "tarih": date(2026, 3, 1),
        },
    }
    veri.update(deepcopy(degisiklikler))
    return veri

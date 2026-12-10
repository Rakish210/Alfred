#!/usr/bin/env python3
"""clean_inbox / clean_outbox için ağsız birim testleri.

Gerçek ağa çıkılmaz ve gerçek anahtar kullanılmaz: ``_istek`` fonksiyonu sahte
bir katmanla değiştirilir, ``_bekle`` gerçek uyku yapmaz. Çalıştırma:
``python test_clean_mail.py`` — sonunda ``N/N PASS`` satırı basılır.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from typing import Any
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import clean_inbox as gelen  # noqa: E402
import clean_outbox as giden  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

TEST_ANAHTAR = "test-anahtar-123"


class SahteApi:
    """``_istek`` yerine geçen sahte HTTP katmanı; istekleri kaydeder."""

    def __init__(
        self,
        sayfalar: list[dict[str, Any]] | None = None,
        yazma_hatalari: list[Any] | None = None,
        okuma_hatalari: list[Any] | None = None,
    ) -> None:
        self.sayfalar = list(sayfalar or [])
        self.yazma_hatalari = list(yazma_hatalari or [])
        self.okuma_hatalari = list(okuma_hatalari or [])
        self.istekler: list[dict[str, Any]] = []

    def __call__(
        self,
        yontem: str,
        url: str,
        anahtar: str,
        govde: dict[str, Any] | None = None,
        zaman_asimi: int | None = None,
    ) -> dict[str, Any]:
        self.istekler.append(
            {"yontem": yontem, "url": url, "govde": govde, "anahtar": anahtar}
        )
        if yontem == "GET":
            if self.okuma_hatalari:
                hata = self.okuma_hatalari.pop(0)
                if hata is not None:
                    raise hata
            if not self.sayfalar:
                return {"count": 0, "messages": []}
            return self.sayfalar.pop(0)
        if self.yazma_hatalari:
            hata = self.yazma_hatalari.pop(0)
            if hata is not None:
                raise hata
        return {"message_id": "x", "labels": ["trash"]}

    def okuma_istekleri(self) -> list[dict[str, Any]]:
        """GET istekleri."""
        return [istek for istek in self.istekler if istek["yontem"] == "GET"]

    def yazma_istekleri(self) -> list[dict[str, Any]]:
        """GET dışındaki (PATCH/DELETE) istekler."""
        return [istek for istek in self.istekler if istek["yontem"] != "GET"]

    def sorgu(self, sira: int = 0) -> dict[str, list[str]]:
        """GET isteğinin query parametrelerini ayrıştırır."""
        url = self.okuma_istekleri()[sira]["url"]
        return urllib.parse.parse_qs(urllib.parse.urlparse(url).query)


def sayfa(mesajlar: list[dict[str, Any]], token: str | None = None) -> dict[str, Any]:
    """API'nin listeleme yanıtını üretir."""
    return {"count": len(mesajlar), "messages": mesajlar, "next_page_token": token}


def mesaj(
    mesaj_id: str,
    *,
    etiket: list[str] | None = None,
    gonderen: str = "a@b.com",
    konu: str = "Deneme",
    zaman: str = "2026-12-01T10:00:00Z",
) -> dict[str, Any]:
    """Test için mesaj metadata'sı üretir."""
    return {
        "message_id": mesaj_id,
        "labels": list(etiket or []),
        "from": gonderen,
        "subject": konu,
        "timestamp": zaman,
        "size": 1024,
    }


class Temel(unittest.TestCase):
    """Ortak kurulum: sahte HTTP, sahte uyku, sabit test anahtarı."""

    def setUp(self) -> None:
        self.depo = SahteApi()
        self.beklemeler: list[float] = []
        yamalar = [
            mock.patch.object(gelen, "_istek", lambda *a, **k: self.depo(*a, **k)),
            mock.patch.object(gelen, "_bekle", self.beklemeler.append),
            mock.patch.dict(os.environ, {"AGENTMAIL_API_KEY": TEST_ANAHTAR}),
        ]
        for yama in yamalar:
            yama.start()
            self.addCleanup(yama.stop)

    def calistir(
        self, argv: list[str], modul: Any | None = None
    ) -> tuple[int, str, str]:
        """Aracı çalıştırır; (çıkış kodu, stdout, stderr) döndürür."""
        arac = modul or gelen
        cikti, hata = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(hata):
            kod = arac.main(argv)
        return kod, cikti.getvalue(), hata.getvalue()


class SayfalamaTestleri(Temel):
    """Sayfalama tüm mesajları toplar, yazmadan önce listeyi sabitler."""

    def test_sayfalama_tum_sayfalari_toplanir(self) -> None:
        self.depo.sayfalar = [
            sayfa([mesaj("m1"), mesaj("m2")], token="tok2"),
            sayfa([mesaj("m3")]),
        ]
        kod, cikti, _ = self.calistir(["--json"])
        self.assertEqual(kod, 0)
        self.assertEqual(json.loads(cikti)["taranan"], 3)
        self.assertEqual(len(self.depo.okuma_istekleri()), 2)
        self.assertIn("page_token=tok2", self.depo.okuma_istekleri()[1]["url"])

    def test_ayni_mesaj_iki_kez_sayilmaz(self) -> None:
        self.depo.sayfalar = [
            sayfa([mesaj("m1"), mesaj("m2")], token="tok2"),
            sayfa([mesaj("m2")]),
        ]
        _, cikti, _ = self.calistir(["--json"])
        self.assertEqual(json.loads(cikti)["taranan"], 2)

    def test_bos_kutu(self) -> None:
        kod, cikti, _ = self.calistir(["--json"])
        ozet = json.loads(cikti)
        self.assertEqual((kod, ozet["taranan"], ozet["uygun"]), (0, 0, 0))
        self.assertEqual(len(self.depo.okuma_istekleri()), 1)


class KuruCalismaTestleri(Temel):
    """Varsayılan mod hiçbir yazma isteği göndermez."""

    def test_kuru_calismada_yazma_yok(self) -> None:
        self.depo.sayfalar = [sayfa([mesaj("m1"), mesaj("m2")])]
        kod, cikti, _ = self.calistir(["--json"])
        ozet = json.loads(cikti)
        self.assertEqual(kod, 0)
        self.assertEqual(ozet["mod"], "kuru")
        self.assertEqual(ozet["islenen"], 0)
        self.assertEqual(ozet["uygun"], 2)
        self.assertEqual(self.depo.yazma_istekleri(), [])

    def test_kalici_tek_basina_kuru_kalir(self) -> None:
        self.depo.sayfalar = [sayfa([mesaj("m1")])]
        kod, _, hata = self.calistir(["--kalici"])
        self.assertEqual(kod, 0)
        self.assertEqual(self.depo.yazma_istekleri(), [])
        self.assertIn("kuru çalışma", hata)

    def test_kuru_calisma_mesaj_satiri_basar(self) -> None:
        self.depo.sayfalar = [sayfa([mesaj("m1", konu="Fatura 42")])]
        _, cikti, _ = self.calistir([])
        self.assertIn("Fatura 42", cikti)
        self.assertIn("KURU ÇALIŞMA", cikti)


class YazmaTestleri(Temel):
    """--uygula ve --kalici yazma isteklerinin biçimini belirler."""

    def test_uygula_varsayilan_cope_tasima(self) -> None:
        self.depo.sayfalar = [sayfa([mesaj("m1"), mesaj("m2")])]
        kod, cikti, _ = self.calistir(["--uygula", "--json"])
        yazmalar = self.depo.yazma_istekleri()
        self.assertEqual(kod, 0)
        self.assertEqual([i["yontem"] for i in yazmalar], ["PATCH", "PATCH"])
        self.assertEqual(yazmalar[0]["govde"], {"add_labels": ["trash"]})
        self.assertTrue(yazmalar[0]["url"].endswith("/messages/m1"))
        self.assertEqual(json.loads(cikti)["islenen"], 2)

    def test_kalici_delete_kullanir(self) -> None:
        self.depo.sayfalar = [sayfa([mesaj("m1")])]
        kod, cikti, _ = self.calistir(["--uygula", "--kalici", "--json"])
        yazmalar = self.depo.yazma_istekleri()
        self.assertEqual(kod, 0)
        self.assertEqual([i["yontem"] for i in yazmalar], ["DELETE"])
        self.assertIsNone(yazmalar[0]["govde"])
        self.assertEqual(json.loads(cikti)["eylem"], "kalici_sil")

    def test_yazmalar_arasi_bekleme(self) -> None:
        self.depo.sayfalar = [sayfa([mesaj("m1"), mesaj("m2"), mesaj("m3")])]
        self.calistir(["--uygula"])
        self.assertEqual(self.beklemeler, [gelen.YAZMA_ARASI_SN] * 2)

    def test_ozel_inbox_kullanilir(self) -> None:
        self.depo.sayfalar = [sayfa([])]
        self.calistir(["--inbox", "baska@agentmail.to"])
        url = self.depo.okuma_istekleri()[0]["url"]
        self.assertIn("/inboxes/baska%40agentmail.to/messages", url)


class FiltreTestleri(Temel):
    """CLI filtreleri API query parametrelerine birebir eşlenir."""

    def test_filtreler_sorguya_eslenir(self) -> None:
        self.depo.sayfalar = [sayfa([])]
        self.calistir(
            [
                "--once", "2026-01-01",
                "--sonra", "2026-02-01",
                "--gonderen", "ali@",
                "--konu", "fatura",
                "--etiket", "bildirim",
                "--etiket", "muhasebe",
                "--spam-dahil",
                "--cop-dahil",
            ]
        )
        sorgu = self.depo.sorgu()
        self.assertEqual(sorgu["limit"], ["100"])
        self.assertEqual(sorgu["labels"], ["bildirim", "muhasebe"])
        self.assertEqual(sorgu["before"], ["2026-01-01T00:00:00Z"])
        self.assertEqual(sorgu["after"], ["2026-02-01T00:00:00Z"])
        self.assertEqual(sorgu["from"], ["ali@"])
        self.assertEqual(sorgu["subject"], ["fatura"])
        self.assertEqual(sorgu["include_spam"], ["true"])
        self.assertEqual(sorgu["include_trash"], ["true"])

    def test_filtre_verilmezse_yok(self) -> None:
        self.depo.sayfalar = [sayfa([])]
        self.calistir([])
        sorgu = self.depo.sorgu()
        for anahtar in ("before", "after", "from", "subject", "labels"):
            self.assertNotIn(anahtar, sorgu)
        self.assertNotIn("include_spam", sorgu)
        self.assertNotIn("include_trash", sorgu)

    def test_gecersiz_tarih_cikis_2(self) -> None:
        kod, cikti, hata = self.calistir(["--once", "2026-13-40"])
        self.assertEqual(kod, 2)
        self.assertEqual(cikti, "")
        self.assertIn("geçersiz tarih", hata)
        self.assertEqual(self.depo.istekler, [])

    def test_once_sonradan_buyuk_olamaz(self) -> None:
        kod, _, hata = self.calistir(["--once", "2026-02-01", "--sonra", "2026-01-01"])
        self.assertEqual(kod, 2)
        self.assertIn("--once", hata)


class GelenGidenTestleri(Temel):
    """clean_inbox sent'i atlar; clean_outbox yalnız sent getirir."""

    def test_gelen_kutusu_sent_atlar(self) -> None:
        self.depo.sayfalar = [
            sayfa([mesaj("m1", etiket=["received"]), mesaj("m2", etiket=["sent"])])
        ]
        kod, cikti, _ = self.calistir(["--uygula", "--json"])
        ozet = json.loads(cikti)
        self.assertEqual(kod, 0)
        self.assertEqual(ozet["uygun"], 1)
        self.assertEqual(ozet["atlanan"]["sent"], 1)
        self.assertEqual(ozet["atlanan"]["toplam"], 1)
        self.assertEqual([i["url"] for i in self.depo.yazma_istekleri()][0].count("m1"), 1)
        self.assertEqual(len(self.depo.yazma_istekleri()), 1)

    def test_giden_dahil_sent_islener(self) -> None:
        self.depo.sayfalar = [
            sayfa([mesaj("m1", etiket=["received"]), mesaj("m2", etiket=["sent"])])
        ]
        _, cikti, _ = self.calistir(["--uygula", "--giden-dahil", "--json"])
        ozet = json.loads(cikti)
        self.assertEqual(ozet["uygun"], 2)
        self.assertEqual(ozet["islenen"], 2)
        self.assertEqual(ozet["atlanan"]["sent"], 0)

    def test_outbox_labels_sent_gonderir(self) -> None:
        self.depo.sayfalar = [sayfa([mesaj("m1", etiket=["sent"])])]
        kod, cikti, _ = self.calistir(["--json"], modul=giden)
        self.assertEqual(kod, 0)
        self.assertEqual(self.depo.sorgu()["labels"], ["sent"])
        self.assertEqual(json.loads(cikti)["uygun"], 1)

    def test_outbox_etiket_filtresi_eklenir(self) -> None:
        self.depo.sayfalar = [sayfa([])]
        self.calistir(["--etiket", "bildirim"], modul=giden)
        self.assertEqual(self.depo.sorgu()["labels"], ["sent", "bildirim"])

    def test_outbox_tekrarli_etiket_uretmez(self) -> None:
        self.depo.sayfalar = [sayfa([])]
        self.calistir(["--etiket", "sent"], modul=giden)
        self.assertEqual(self.depo.sorgu()["labels"], ["sent"])

    def test_outbox_gelen_dahil_reddedilir(self) -> None:
        with self.assertRaises(SystemExit) as baglam, contextlib.redirect_stderr(
            io.StringIO()
        ):
            giden.main(["--gelen-dahil"])
        self.assertEqual(baglam.exception.code, 2)

    def test_outbox_uygula_cope_tasir(self) -> None:
        self.depo.sayfalar = [sayfa([mesaj("m1", etiket=["sent"])])]
        kod, _, _ = self.calistir(["--uygula"], modul=giden)
        yazmalar = self.depo.yazma_istekleri()
        self.assertEqual(kod, 0)
        self.assertEqual(yazmalar[0]["yontem"], "PATCH")
        self.assertEqual(yazmalar[0]["govde"], {"add_labels": ["trash"]})


class YenidenDenemeTestleri(Temel):
    """429/5xx yeniden denenir; diğer 4xx o mesajı hatalı sayar."""

    def test_429_sonrasi_yeniden_deneme(self) -> None:
        self.depo.sayfalar = [sayfa([mesaj("m1")])]
        self.depo.yazma_hatalari = [
            gelen.ApiHatasi(429, "HTTP 429"),
            gelen.ApiHatasi(429, "HTTP 429"),
            None,
        ]
        kod, cikti, _ = self.calistir(["--uygula", "--json"])
        ozet = json.loads(cikti)
        self.assertEqual(kod, 0)
        self.assertEqual(ozet["islenen"], 1)
        self.assertEqual(ozet["hata"], 0)
        self.assertEqual(len(self.depo.yazma_istekleri()), 3)
        self.assertIn(gelen.BEKLEME_TABANI_SN, self.beklemeler)
        self.assertIn(gelen.BEKLEME_TABANI_SN * 2, self.beklemeler)

    def test_5xx_ucta_vazgecer(self) -> None:
        self.depo.sayfalar = [sayfa([mesaj("m1")])]
        self.depo.yazma_hatalari = [gelen.ApiHatasi(503, "HTTP 503")] * 3
        kod, cikti, hata = self.calistir(["--uygula", "--json"])
        ozet = json.loads(cikti)
        self.assertEqual(kod, 1)
        self.assertEqual(ozet["hata"], 1)
        self.assertEqual(ozet["islenen"], 0)
        self.assertEqual(len(self.depo.yazma_istekleri()), 3)
        self.assertIn("kod=503", hata)

    def test_400_devam_eder(self) -> None:
        self.depo.sayfalar = [sayfa([mesaj("m1"), mesaj("m2")])]
        self.depo.yazma_hatalari = [gelen.ApiHatasi(400, "HTTP 400"), None]
        kod, cikti, _ = self.calistir(["--uygula", "--json"])
        ozet = json.loads(cikti)
        self.assertEqual(kod, 1)
        self.assertEqual(ozet["islenen"], 1)
        self.assertEqual(ozet["hata"], 1)
        self.assertEqual(len(self.depo.yazma_istekleri()), 2)
        self.assertEqual(ozet["hatalar"][0]["message_id"], "m1")

    def test_listeleme_hatasi_cikis_1(self) -> None:
        self.depo.okuma_hatalari = [gelen.ApiHatasi(401, "HTTP 401")]
        kod, _, hata = self.calistir([])
        self.assertEqual(kod, 1)
        self.assertIn("listeleme", hata)

    def test_listeleme_5xx_uc_deneme_sonra_cikis_1(self) -> None:
        self.depo.okuma_hatalari = [gelen.ApiHatasi(500, "HTTP 500")] * 3
        kod, _, _ = self.calistir(["--json"])
        self.assertEqual(kod, 1)
        self.assertEqual(len(self.depo.okuma_istekleri()), 3)


class YapilandirmaTestleri(Temel):
    """Anahtar ve env dosyası doğrulaması."""

    def _anahtarsiz_ortam(self) -> dict[str, str]:
        return {
            anahtar: deger
            for anahtar, deger in os.environ.items()
            if anahtar not in ("AGENTMAIL_API_KEY", "EMAIL_API_KEY")
        }

    def test_anahtar_yoksa_cikis_2(self) -> None:
        with mock.patch.dict(os.environ, self._anahtarsiz_ortam(), clear=True), \
                mock.patch.object(gelen, "api_anahtari", return_value=""):
            kod, cikti, hata = self.calistir(["--json"])
        self.assertEqual(kod, 2)
        self.assertEqual(cikti, "")
        self.assertIn("anahtarı bulunamadı", hata)
        self.assertEqual(self.depo.istekler, [])

    def test_env_dosyasindan_anahtar(self) -> None:
        with tempfile.TemporaryDirectory() as gecici:
            yol = Path(gecici) / "vps.env"
            yol.write_text("AGENTMAIL_API_KEY=dosya-anahtari-456\n", encoding="utf-8")
            with mock.patch.dict(os.environ, self._anahtarsiz_ortam(), clear=True):
                self.depo.sayfalar = [sayfa([])]
                kod, _, _ = self.calistir(["--env-dosyasi", str(yol), "--json"])
        self.assertEqual(kod, 0)
        self.assertEqual(self.depo.okuma_istekleri()[0]["anahtar"], "dosya-anahtari-456")

    def test_env_dosyasi_yoksa_cikis_2(self) -> None:
        with tempfile.TemporaryDirectory() as gecici:
            yol = Path(gecici) / "yok.env"
            kod, _, hata = self.calistir(["--env-dosyasi", str(yol)])
        self.assertEqual(kod, 2)
        self.assertIn("env dosyası bulunamadı", hata)

    def test_anahtar_ciktiya_yazilmaz(self) -> None:
        self.depo.sayfalar = [sayfa([mesaj("m1")])]
        _, cikti, hata = self.calistir(["--uygula"])
        birlesik = cikti + hata
        self.assertNotIn(TEST_ANAHTAR, birlesik)
        self.assertEqual(self.depo.yazma_istekleri()[0]["anahtar"], TEST_ANAHTAR)


class OzetTestleri(Temel):
    """Özet sayaçları ve --json çıktısı."""

    def test_ozet_sayaclari(self) -> None:
        self.depo.sayfalar = [
            sayfa(
                [
                    mesaj("m1", etiket=["received"]),
                    mesaj("m2", etiket=["sent"]),
                    mesaj("m3", etiket=["trash"]),
                    mesaj("m4", etiket=["spam"]),
                ]
            )
        ]
        kod, cikti, _ = self.calistir(["--json"])
        ozet = json.loads(cikti)
        self.assertEqual(kod, 0)
        self.assertEqual(ozet["taranan"], 4)
        self.assertEqual(ozet["uygun"], 1)
        self.assertEqual(ozet["islenen"], 0)
        self.assertEqual(ozet["hata"], 0)
        self.assertEqual(
            ozet["atlanan"], {"sent": 1, "trash": 1, "spam": 1, "toplam": 3}
        )

    def test_cop_dahil_copu_atlar(self) -> None:
        """--cop-dahil yalnız listeler; çöpteki mesaj yeniden işlenmez."""
        self.depo.sayfalar = [sayfa([mesaj("m1", etiket=["trash"])])]
        kod, cikti, _ = self.calistir(["--cop-dahil", "--json"])
        ozet = json.loads(cikti)
        self.assertEqual(kod, 0)
        self.assertEqual(ozet["uygun"], 0)
        self.assertEqual(ozet["islenen"], 0)
        self.assertEqual(ozet["atlanan"]["trash"], 1)

    def test_cop_dahil_uygula_copu_yeniden_isaretlemez(self) -> None:
        """--cop-dahil --uygula: çöptekine PATCH atılmaz."""
        self.depo.sayfalar = [
            sayfa([mesaj("m1", etiket=["trash"]), mesaj("m2", etiket=["received"])])
        ]
        kod, cikti, _ = self.calistir(["--cop-dahil", "--uygula", "--json"])
        ozet = json.loads(cikti)
        self.assertEqual(kod, 0)
        self.assertEqual(ozet["islenen"], 1)
        yazmalar = self.depo.yazma_istekleri()
        self.assertEqual(len(yazmalar), 1)
        self.assertEqual(yazmalar[0]["yontem"], "PATCH")
        self.assertIn("/messages/m2", yazmalar[0]["url"])

    def test_cop_dahil_kalici_copu_bosaltir(self) -> None:
        """--cop-dahil --kalici --uygula: çöpteki mesaj DELETE ile silinir."""
        self.depo.sayfalar = [sayfa([mesaj("m1", etiket=["trash"])])]
        kod, cikti, _ = self.calistir(["--cop-dahil", "--kalici", "--uygula", "--json"])
        ozet = json.loads(cikti)
        self.assertEqual(kod, 0)
        self.assertEqual(ozet["uygun"], 1)
        self.assertEqual(ozet["islenen"], 1)
        yazmalar = self.depo.yazma_istekleri()
        self.assertEqual(len(yazmalar), 1)
        self.assertEqual(yazmalar[0]["yontem"], "DELETE")

    def test_json_ciktisi_tek_belge(self) -> None:
        self.depo.sayfalar = [sayfa([mesaj("m1")])]
        _, cikti, _ = self.calistir(["--json"])
        self.assertIsInstance(json.loads(cikti), dict)
        self.assertNotIn("Taranan", cikti)


def _calistir_testler() -> int:
    """Testleri çalıştırır ve ``N/N PASS`` satırıyla sonucu bildirir."""
    paket = unittest.TestLoader().loadTestsFromModule(sys.modules[__name__])
    sonuc = unittest.TextTestRunner(verbosity=2, stream=sys.stdout).run(paket)
    basarisiz = len(sonuc.failures) + len(sonuc.errors)
    toplam = sonuc.testsRun
    print(f"\n{toplam - basarisiz}/{toplam} PASS")
    return 0 if sonuc.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(_calistir_testler())

#!/usr/bin/env python3
"""agentmail_telegram modulu icin birim testleri (ag ve gercek hermes yok)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator
from unittest import mock

import agentmail_telegram as mod

# Hata mesajları Türkçe metin taşır; cp1252 konsolda çökmeyi önler.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


@contextlib.contextmanager
def ortam(**degerler: str) -> Iterator[None]:
    """Telegram degiskenlerini gecici olarak ayarlar; diger ortami korur."""
    yedek = dict(os.environ)
    for ad in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        os.environ.pop(ad, None)
    os.environ.update(degerler)
    try:
        yield
    finally:
        os.environ.clear()
        os.environ.update(yedek)


class SahteYanit:
    """urlopen donusunun test ikamesi."""

    def __init__(self, veri: dict) -> None:
        self.veri = veri

    def read(self) -> bytes:
        return json.dumps(self.veri).encode("utf-8")

    def __enter__(self) -> "SahteYanit":
        return self

    def __exit__(self, *_hata: object) -> bool:
        return False


class SahteWS:
    """websockets baglantisinin test ikamesi."""

    def __init__(self, olaylar: list[dict]) -> None:
        self.olaylar = list(olaylar)
        self.gonderilen: list[str] = []

    async def send(self, veri: str) -> None:
        self.gonderilen.append(veri)

    def __aiter__(self) -> "SahteWS":
        return self

    async def __anext__(self) -> str:
        if not self.olaylar:
            raise StopAsyncIteration
        return json.dumps(self.olaylar.pop(0))


def olay(mesaj_id: str = "<m1@agentmail.to>", gonderen: object = "a@b.com",
         konu: str = "Deneme", etiket: list[str] | None = None) -> dict:
    """message.received olayi uretir."""
    mesaj = {"message_id": mesaj_id, "from": gonderen, "subject": konu}
    if etiket is not None:
        mesaj["labels"] = etiket
    return {"type": "message.received", "message": mesaj}


def forward_kopyasi(konu: str = "Deneme", hedef: str = mod.FORWARD_TO,
                    zaman: str = "2026-12-08T08:36:25.619Z") -> dict:
    """Kutuda gorunen forward edilmis kopyayi taklit eder."""
    return {
        "message_id": "<f1@agentmail.to>",
        "labels": ["sent"],
        "to": [hedef],
        "subject": konu,
        "timestamp": zaman,
        "headers": {"X-AgentMail-Forwarded-By": "krc_info@agentmail.to"},
    }


class SafFonksiyonTestleri(unittest.TestCase):
    """Ag gerektirmeyen yardimci fonksiyonlar."""

    def test_olay_mesaji_turleri(self) -> None:
        self.assertIsNotNone(mod.olay_mesaji(olay()))
        self.assertIsNotNone(mod.olay_mesaji({"event_type": "message.received", "data": {"message_id": "x"}}))
        self.assertIsNone(mod.olay_mesaji({"type": "subscribed"}))
        self.assertIsNone(mod.olay_mesaji({"type": "message.sent"}))

    def test_gonderen_metni(self) -> None:
        self.assertEqual(mod.gonderen_metni("a@b.com"), "a@b.com")
        self.assertEqual(mod.gonderen_metni({"email": "a@b.com", "name": "A"}), "a@b.com")
        self.assertEqual(mod.gonderen_metni({"name": "A"}), "A")
        self.assertEqual(mod.gonderen_metni(None), "")

    def test_duz_metin_kirpmaz(self) -> None:
        uzun = "x" * 300
        self.assertEqual(mod.duz_metin(f"  {uzun}\n "), uzun)
        self.assertEqual(mod.duz_metin(None), "")

    def test_zaman_oku(self) -> None:
        okunan = mod.zaman_oku("2026-12-08T08:36:25.619Z")
        self.assertEqual(okunan, datetime(2026, 12, 8, 8, 36, 25, 619000, tzinfo=timezone.utc))
        self.assertIsNone(mod.zaman_oku(None))
        self.assertIsNone(mod.zaman_oku("bozuk"))

    def test_bildirim_metni_iletildi(self) -> None:
        self.assertEqual(
            mod.bildirim_metni("a@b.com", "Konu", mod.FORWARD_TO, True),
            "📬 Yeni mail: a@b.com — Konu\n"
            "➡️ melih-karaca@hotmail.com adresine iletildi.",
        )

    def test_bildirim_metni_iletilemedi(self) -> None:
        self.assertEqual(
            mod.bildirim_metni("a@b.com", "Konu", mod.FORWARD_TO, False),
            "📬 Yeni mail: a@b.com — Konu\n"
            "⚠️ melih-karaca@hotmail.com adresine iletilemedi.",
        )

    def test_bildirim_metni_dogrulanamadi(self) -> None:
        self.assertEqual(
            mod.bildirim_metni("a@b.com", "Konu", mod.FORWARD_TO, None),
            "📬 Yeni mail: a@b.com — Konu\n"
            "⚠️ melih-karaca@hotmail.com adresine iletildi mi doğrulanamadı.",
        )

    def test_bildirim_metni_placeholders(self) -> None:
        self.assertEqual(
            mod.bildirim_metni("", "", mod.FORWARD_TO, False),
            "📬 Yeni mail: (bilinmeyen) — (konusuz)\n"
            "⚠️ melih-karaca@hotmail.com adresine iletilemedi.",
        )

    def test_bildirim_metni_ozel_hedef(self) -> None:
        self.assertEqual(
            mod.bildirim_metni("a@b.com", "K", "x@y.z", True),
            "📬 Yeni mail: a@b.com — K\n➡️ x@y.z adresine iletildi.",
        )

    def test_env_degeri_ortak_modula_delege(self) -> None:
        with mock.patch.object(mod.tg_bildirim, "env_degeri", return_value="v") as cagri:
            self.assertEqual(mod.env_degeri("AGENTMAIL_API_KEY"), "v")
        cagri.assert_called_once_with("AGENTMAIL_API_KEY")

    def test_temizle_satir_ve_kirpma(self) -> None:
        self.assertEqual(mod.temizle("a\nb\tc"), "a b c")
        self.assertEqual(len(mod.temizle("x" * 500)), mod.KONU_SINIRI)


class ForwardDogrulamaTestleri(unittest.TestCase):
    """forward_var_mi: kopyanin varligina dayali olcum."""

    def _mesaj(self, konu: str = "Deneme") -> dict:
        return {
            "message_id": "<m1@agentmail.to>",
            "subject": konu,
            "timestamp": "2026-12-08T08:36:24.000Z",
            "labels": ["received", "unread"],
        }

    def test_kopya_varsa_iletildi(self) -> None:
        with mock.patch.object(
            mod, "api_get", return_value={"messages": [forward_kopyasi()]}
        ):
            self.assertIs(
                mod.forward_var_mi(self._mesaj(), anahtar="k", deneme=1), True
            )

    def test_kopya_yoksa_iletilemedi(self) -> None:
        with mock.patch.object(
            mod,
            "api_get",
            return_value={"messages": [{"labels": ["received"], "subject": "Deneme"}]},
        ):
            self.assertIs(
                mod.forward_var_mi(self._mesaj(), anahtar="k", deneme=1), False
            )

    def test_baska_hedefe_giden_kopya_sayilmaz(self) -> None:
        with mock.patch.object(
            mod,
            "api_get",
            return_value={"messages": [forward_kopyasi(hedef="baska@x.com")]},
        ):
            self.assertIs(
                mod.forward_var_mi(self._mesaj(), anahtar="k", deneme=1), False
            )

    def test_eski_kopya_sayilmaz(self) -> None:
        with mock.patch.object(
            mod,
            "api_get",
            return_value={"messages": [forward_kopyasi(zaman="2026-12-08T08:00:00.000Z")]},
        ):
            self.assertIs(
                mod.forward_var_mi(self._mesaj(), anahtar="k", deneme=1), False
            )

    def test_api_hatasi_dogrulanamadi(self) -> None:
        with mock.patch.object(
            mod, "api_get", side_effect=urllib.error.URLError("yok")
        ):
            self.assertIsNone(
                mod.forward_var_mi(self._mesaj(), anahtar="k", deneme=1)
            )

    def test_baslik_eslesmezse_iletilemedi(self) -> None:
        with mock.patch.object(
            mod, "api_get", return_value={"messages": [forward_kopyasi(konu="Baska")]}
        ):
            self.assertIs(
                mod.forward_var_mi(self._mesaj(), anahtar="k", deneme=1), False
            )


class OlayIslemeTestleri(unittest.IsolatedAsyncioTestCase):
    """olay_isle ve oturum davranisi; ag cagrilari taklit edilir."""

    def setUp(self) -> None:
        self._gecici = tempfile.TemporaryDirectory()
        kok = Path(self._gecici.name)
        self._kok = kok
        self._eski = (mod.SEEN_FILE, mod.LOCK_FILE, mod.LOG_FILE)
        mod.SEEN_FILE = kok / "seen.json"
        mod.LOCK_FILE = kok / "kil.lock"
        mod.LOG_FILE = kok / "log.txt"
        self.gonderilen: list[str] = []
        self._api = mock.patch.object(mod, "api_anahtari", return_value="k")
        self._api.start()
        self.addCleanup(self._api.stop)
        self._oku = mock.patch.object(mod, "mesaj_getir", return_value={})
        self._oku.start()
        self.addCleanup(self._oku.stop)

    def tearDown(self) -> None:
        mod.SEEN_FILE, mod.LOCK_FILE, mod.LOG_FILE = self._eski
        self._gecici.cleanup()

    async def _sahte_gonder(self, metin: str) -> bool:
        self.gonderilen.append(metin)
        return True

    def _forward(self, deger: bool | None) -> None:
        yama = mock.patch.object(mod, "forward_var_mi", return_value=deger)
        yama.start()
        self.addCleanup(yama.stop)

    async def test_oturum_abonelik_ve_bildirim(self) -> None:
        self._forward(True)
        ws = SahteWS([olay()])
        with mock.patch.object(mod, "telegram_gonder", self._sahte_gonder):
            await mod.oturum(ws)
        abonelik = json.loads(ws.gonderilen[0])
        self.assertEqual(abonelik["type"], "subscribe")
        self.assertEqual(abonelik["event_types"], ["message.received"])
        self.assertEqual(abonelik["inbox_ids"], ["krc_info@agentmail.to"])
        self.assertEqual(
            self.gonderilen,
            [
                "📬 Yeni mail: a@b.com — Deneme\n"
                "➡️ melih-karaca@hotmail.com adresine iletildi."
            ],
        )

    async def test_forward_yoksa_iletilemedi_yazilir(self) -> None:
        self._forward(False)
        with mock.patch.object(mod, "telegram_gonder", self._sahte_gonder):
            await mod.olay_isle(olay())
        self.assertEqual(
            self.gonderilen,
            [
                "📬 Yeni mail: a@b.com — Deneme\n"
                "⚠️ melih-karaca@hotmail.com adresine iletilemedi."
            ],
        )

    async def test_bounce_mesaji_iletilemedi_bildirir(self) -> None:
        """Iletilmeyen bounce kutusuna duser; forward kopyasi olmadigi icin uyari gider."""
        self._forward(False)
        with mock.patch.object(mod, "telegram_gonder", self._sahte_gonder):
            await mod.olay_isle(
                olay(
                    mesaj_id="<dsn@email.amazonses.com>",
                    gonderen="mailer-daemon@amazonses.com",
                    konu="Delivery Status Notification (Failure)",
                )
            )
        self.assertEqual(
            self.gonderilen,
            [
                "📬 Yeni mail: mailer-daemon@amazonses.com — "
                "Delivery Status Notification (Failure)\n"
                "⚠️ melih-karaca@hotmail.com adresine iletilemedi."
            ],
        )

    async def test_api_anahtari_yoksa_dogrulanamadi(self) -> None:
        with mock.patch.object(mod, "api_anahtari", return_value=""), \
                mock.patch.object(mod, "telegram_gonder", self._sahte_gonder):
            await mod.olay_isle(olay())
        self.assertIn("doğrulanamadı", self.gonderilen[0])

    async def test_sent_etiketli_mesaj_bildirilmez(self) -> None:
        with mock.patch.object(mod, "telegram_gonder", self._sahte_gonder):
            sonuc = await mod.olay_isle(olay(etiket=["sent"]))
        self.assertFalse(sonuc)
        self.assertEqual(self.gonderilen, [])

    async def test_ayni_mesaj_iki_kez_bildirilmez(self) -> None:
        self._forward(True)
        with mock.patch.object(mod, "telegram_gonder", self._sahte_gonder):
            await mod.olay_isle(olay("<m1@agentmail.to>"))
            await mod.olay_isle(olay("<m1@agentmail.to>"))
        self.assertEqual(len(self.gonderilen), 1)

    async def test_handled_etiketli_mesaj_atlanir(self) -> None:
        with mock.patch.object(mod, "telegram_gonder", self._sahte_gonder):
            sonuc = await mod.olay_isle(olay(etiket=["handled"]))
        self.assertFalse(sonuc)
        self.assertEqual(self.gonderilen, [])

    async def test_farkli_olay_yok_sayilir(self) -> None:
        with mock.patch.object(mod, "telegram_gonder", self._sahte_gonder):
            sonuc = await mod.olay_isle({"type": "subscribed"})
        self.assertFalse(sonuc)
        self.assertEqual(self.gonderilen, [])

    async def test_gonderim_hatasi_seen_e_yazilmaz(self) -> None:
        async def _basarisiz(_metin: str) -> bool:
            return False

        self._forward(True)
        with mock.patch.object(mod, "telegram_gonder", _basarisiz):
            sonuc = await mod.olay_isle(olay("<m2@agentmail.to>"))
        self.assertFalse(sonuc)
        self.assertEqual(mod.gorulenleri_yukle(), [])

    @contextlib.contextmanager
    def _tg_yollari(self) -> Iterator[None]:
        """Ortak modulun .env ve log yollarini gecici dizine yonlendirir."""
        with mock.patch.object(mod.tg_bildirim, "ENV_YOLU", self._kok / "yok.env"), \
                mock.patch.object(mod.tg_bildirim, "LOG_YOLU", self._kok / "tg.log"):
            yield

    async def test_telegram_gonder_govdesi(self) -> None:
        sahte = SahteYanit({"ok": True, "result": {"message_id": 1}})
        with ortam(TELEGRAM_BOT_TOKEN="123:abc", TELEGRAM_CHAT_ID="42"), \
                self._tg_yollari(), \
                mock.patch.object(mod.tg_bildirim.urllib.request, "urlopen",
                                  return_value=sahte) as cagri:
            sonuc = await mod.telegram_gonder("📬 Yeni mail: a@b.com — Deneme")
        self.assertTrue(sonuc)
        istek = cagri.call_args.args[0]
        self.assertTrue(istek.full_url.endswith("/bot123:abc/sendMessage"))
        govde = json.loads(istek.data.decode("utf-8"))
        self.assertEqual(govde["chat_id"], "42")
        self.assertEqual(govde["text"], "📬 Yeni mail: a@b.com — Deneme")

    async def test_telegram_gonder_senkron_delege(self) -> None:
        with mock.patch.object(mod.tg_bildirim, "gonder", return_value=True) as cagri:
            self.assertTrue(mod.telegram_gonder_senkron("x"))
        cagri.assert_called_once_with("x")

    async def test_telegram_gonder_async_delege(self) -> None:
        with mock.patch.object(mod.tg_bildirim, "gonder_async",
                               mock.AsyncMock(return_value=True)) as cagri:
            self.assertTrue(await mod.telegram_gonder("y"))
        cagri.assert_awaited_once_with("y")

    async def test_telegram_gonder_hata_kodu(self) -> None:
        sahte = SahteYanit({"ok": False, "description": "Bad Request: chat not found"})
        with ortam(TELEGRAM_BOT_TOKEN="123:abc"), self._tg_yollari(), \
                mock.patch.object(mod.tg_bildirim.urllib.request, "urlopen",
                                  return_value=sahte):
            self.assertFalse(await mod.telegram_gonder("deneme"))

    async def test_telegram_gonder_http_hatasi(self) -> None:
        hata = urllib.error.HTTPError(
            "https://api.telegram.org", 400, "Bad Request", {},
            io.BytesIO(b'{"ok":false,"description":"chat not found"}'),
        )
        with ortam(TELEGRAM_BOT_TOKEN="123:abc"), self._tg_yollari(), \
                mock.patch.object(mod.tg_bildirim.urllib.request, "urlopen",
                                  side_effect=hata):
            self.assertFalse(await mod.telegram_gonder("deneme"))

    async def test_telegram_gonder_token_yok(self) -> None:
        with ortam(), self._tg_yollari(), \
                mock.patch.object(mod.tg_bildirim.urllib.request, "urlopen") as cagri:
            self.assertFalse(await mod.telegram_gonder("deneme"))
        cagri.assert_not_called()


class GorulenListesiTestleri(unittest.TestCase):
    """seen dosyasi okuma/yazma."""

    def setUp(self) -> None:
        self._gecici = tempfile.TemporaryDirectory()
        self._eski = (mod.SEEN_FILE, mod.LOCK_FILE, mod.LOG_FILE)
        kok = Path(self._gecici.name)
        mod.SEEN_FILE = kok / "seen.json"
        mod.LOCK_FILE = kok / "kil.lock"
        mod.LOG_FILE = kok / "log.txt"

    def tearDown(self) -> None:
        mod.SEEN_FILE, mod.LOCK_FILE, mod.LOG_FILE = self._eski
        self._gecici.cleanup()

    def test_kaydet_ve_yukle(self) -> None:
        mod.gorulenleri_kaydet(["a", "b"])
        mod.gorulenleri_kaydet(["b", "c"])
        self.assertEqual(mod.gorulenleri_yukle(), ["a", "b", "c"])

    def test_bozuk_dosya_bos_doner(self) -> None:
        mod.SEEN_FILE.write_text("{bozuk", encoding="utf-8")
        self.assertEqual(mod.gorulenleri_yukle(), [])

    def test_kilit_giris_cikis(self) -> None:
        with mod.Kilit(mod.LOCK_FILE):
            self.assertTrue(mod.LOCK_FILE.exists())


if __name__ == "__main__":
    unittest.main()

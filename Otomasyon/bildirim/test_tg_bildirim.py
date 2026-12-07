#!/usr/bin/env python3
"""tg_bildirim modülü için birim testleri (ağ yok, urlopen taklit edilir)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from typing import Iterator
from unittest import mock

import tg_bildirim as mod

# Hata mesajları Türkçe metin taşır; cp1252 konsolda çökmeyi önler.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


class SahteYanit:
    """``urlopen`` dönüşünün test ikamesi."""

    def __init__(self, veri: dict) -> None:
        self.veri = veri

    def read(self) -> bytes:
        return json.dumps(self.veri).encode("utf-8")

    def __enter__(self) -> "SahteYanit":
        return self

    def __exit__(self, *_hata: object) -> bool:
        return False


@contextlib.contextmanager
def ortam(**degerler: str) -> Iterator[None]:
    """Telegram değişkenlerini geçici olarak ayarlar; diğer ortamı korur."""
    yedek = dict(os.environ)
    for ad in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        os.environ.pop(ad, None)
    os.environ.update(degerler)
    try:
        yield
    finally:
        os.environ.clear()
        os.environ.update(yedek)


class BildirimTestleri(unittest.TestCase):
    """Gönderim, günlük ve yapılandırma okuma davranışı."""

    def setUp(self) -> None:
        self._gecici = tempfile.TemporaryDirectory()
        kok = Path(self._gecici.name)
        self._eski = (mod.ENV_YOLU, mod.LOG_YOLU)
        mod.ENV_YOLU = kok / "yok.env"
        mod.LOG_YOLU = kok / "bildirim.log"

    def tearDown(self) -> None:
        mod.ENV_YOLU, mod.LOG_YOLU = self._eski
        self._gecici.cleanup()

    def test_token_yok_gondermez(self) -> None:
        with ortam(), mock.patch.object(mod.urllib.request, "urlopen") as cagri:
            self.assertFalse(mod.gonder("deneme"))
        cagri.assert_not_called()

    def test_basari_govdesi_ve_url(self) -> None:
        sahte = SahteYanit({"ok": True, "result": {"message_id": 1}})
        with ortam(TELEGRAM_BOT_TOKEN="123:abc", TELEGRAM_CHAT_ID="42"), \
                mock.patch.object(mod.urllib.request, "urlopen", return_value=sahte) as cagri:
            self.assertTrue(mod.gonder("Merhaba dünya"))
        istek = cagri.call_args.args[0]
        self.assertEqual(
            istek.full_url, "https://api.telegram.org/bot123:abc/sendMessage"
        )
        govde = json.loads(istek.data.decode("utf-8"))
        self.assertEqual(govde["chat_id"], "42")
        self.assertEqual(govde["text"], "Merhaba dünya")
        self.assertIs(govde["disable_web_page_preview"], True)
        self.assertEqual(cagri.call_args.kwargs["timeout"], 30)

    def test_varsayilan_chat_id(self) -> None:
        sahte = SahteYanit({"ok": True})
        with ortam(TELEGRAM_BOT_TOKEN="123:abc"), \
                mock.patch.object(mod.urllib.request, "urlopen", return_value=sahte) as cagri:
            self.assertTrue(mod.gonder("x"))
        govde = json.loads(cagri.call_args.args[0].data.decode("utf-8"))
        self.assertEqual(govde["chat_id"], mod.VARSAYILAN_CHAT_ID)

    def test_http_400_hata(self) -> None:
        hata = urllib.error.HTTPError(
            "https://api.telegram.org", 400, "Bad Request", {},
            io.BytesIO(b'{"ok":false,"description":"chat not found"}'),
        )
        with ortam(TELEGRAM_BOT_TOKEN="123:abc"), \
                mock.patch.object(mod.urllib.request, "urlopen", side_effect=hata):
            self.assertFalse(mod.gonder("deneme"))
        self.assertIn("HTTP 400", mod.LOG_YOLU.read_text(encoding="utf-8"))

    def test_ok_false_hata(self) -> None:
        sahte = SahteYanit({"ok": False, "description": "Bad Request"})
        with ortam(TELEGRAM_BOT_TOKEN="123:abc"), \
                mock.patch.object(mod.urllib.request, "urlopen", return_value=sahte):
            self.assertFalse(mod.gonder("deneme"))
        self.assertIn("reddetti", mod.LOG_YOLU.read_text(encoding="utf-8"))

    def test_baglanti_hatasi(self) -> None:
        with ortam(TELEGRAM_BOT_TOKEN="123:abc"), \
                mock.patch.object(mod.urllib.request, "urlopen",
                                  side_effect=urllib.error.URLError("kopuk")):
            self.assertFalse(mod.gonder("deneme"))

    def test_env_degeri_dotenv_okur(self) -> None:
        mod.ENV_YOLU.write_text(
            '# yorum\nTG_TEST_DEGER="abc"\n', encoding="utf-8"
        )
        os.environ.pop("TG_TEST_DEGER", None)
        self.assertEqual(mod.env_degeri("TG_TEST_DEGER"), "abc")
        self.assertEqual(mod.env_degeri("TG_YOK_BOYLE"), "")

    def test_env_degiskeni_dotenv_onunde(self) -> None:
        mod.ENV_YOLU.write_text("TG_TEST_DEGER=dosyadan\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {"TG_TEST_DEGER": "ortamdan"}):
            self.assertEqual(mod.env_degeri("TG_TEST_DEGER"), "ortamdan")

    def test_cli_stdin_ve_bos_mesaj(self) -> None:
        with mock.patch.object(mod, "gonder", return_value=True) as gonder, \
                mock.patch.object(mod.sys, "stdin", io.StringIO("satırdan\n")):
            self.assertEqual(mod.main([]), 0)
        gonder.assert_called_once_with("satırdan")

        with mock.patch.object(mod, "gonder", return_value=True) as gonder, \
                mock.patch.object(mod.sys, "stdin", io.StringIO("   ")):
            self.assertEqual(mod.main([]), 1)
        gonder.assert_not_called()

    def test_cli_hata_kodu(self) -> None:
        with mock.patch.object(mod, "gonder", return_value=False):
            self.assertEqual(mod.main(["mesaj"]), 1)


if __name__ == "__main__":
    unittest.main()

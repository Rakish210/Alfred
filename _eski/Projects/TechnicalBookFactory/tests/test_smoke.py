"""Paket sürümünü ve tanı komutunu doğrulayan duman testleri.

Not: `pytest` kurulu değilken de çalışsın diye düz assert kullanılır.
"""

import io
from contextlib import redirect_stderr, redirect_stdout

from technicalbookfactory import __version__
from technicalbookfactory.cli import main


def test_surum_bicimi() -> None:
    parcalar = __version__.split(".")
    assert len(parcalar) == 3
    assert all(p.isdigit() for p in parcalar)


def test_doctor_calisir() -> None:
    # Dönüş kodu 0 veya 1 olabilir (eksik bağımlılık); çökmemeli.
    tampon = io.StringIO()
    with redirect_stdout(tampon), redirect_stderr(tampon):
        kod = main(["doctor"])
    assert kod in (0, 1)
    assert "SONUÇ" in tampon.getvalue()

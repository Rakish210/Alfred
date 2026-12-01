"""Komut satırı giriş noktası.

Bilinçli olarak yalnızca standart kütüphane kullanır: `pip install` yapılmadan da
`python -m technicalbookfactory.cli doctor` çalışır.
"""

from __future__ import annotations

import argparse
import importlib.util
import shutil
import sys
from pathlib import Path

from . import __version__

PROJE_KOKU = Path(__file__).resolve().parents[2]

# (klasör, zorunlu mu, açıklama)
YAPI = [
    ("books", True, "kitap içerikleri"),
    ("sources", True, "ham kaynaklar (salt okunur)"),
    ("library/kartlar", True, "doğrulanmış bilgi kartları"),
    ("glossary", True, "terim ve birim sözlüğü"),
    ("templates", True, "HTML/CSS şablonları"),
    ("assets", True, "font, logo, ikon"),
    ("src/technicalbookfactory", True, "motor"),
    ("docs", True, "mimari kararlar"),
    ("tests", True, "testler"),
    ("qa/reports", True, "kalite raporları"),
    ("dist", True, "nihai PDF çıktıları"),
]

# (modül adı, pip paketi, gerekli mi, açıklama)
BAGIMLILIKLAR = [
    ("pydantic", "pydantic", True, "içerik şeması"),
    ("yaml", "PyYAML", True, "YAML okuma"),
    ("jinja2", "Jinja2", True, "HTML şablonları"),
    ("markdown_it", "markdown-it-py", True, "Markdown → HTML"),
    ("typer", "typer", False, "komut satırı arayüzü"),
    ("weasyprint", "weasyprint", False, "PDF motoru (birincil)"),
    ("playwright", "playwright", False, "PDF motoru (yedek)"),
]


def _ok(etiket: str, deger: str) -> None:
    print(f"  [OK] {etiket:<22} {deger}")


def _uyari(etiket: str, deger: str) -> None:
    print(f"  [--] {etiket:<22} {deger}")


def _hata(etiket: str, deger: str) -> None:
    print(f"  [X ] {etiket:<22} {deger}")


def _surum(komut: str) -> str | None:
    exe = shutil.which(komut)
    if not exe:
        return None
    try:
        import subprocess

        out = subprocess.run(
            [exe, "--version"], capture_output=True, text=True, timeout=10, check=False
        )
        return (out.stdout or out.stderr).strip().splitlines()[0]
    except Exception:  # noqa: BLE001 - tanı komutu asla çökmemeli
        return "kurulu (sürüm okunamadı)"


def cmd_doctor() -> int:
    print(f"TechnicalBookFactory {__version__} — ortam kontrolü")
    print(f"Proje kökü: {PROJE_KOKU}\n")

    hatalar = 0

    print("Platform")
    py = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if sys.version_info >= (3, 12):
        _ok("Python", py)
    else:
        _hata("Python", f"{py} (>= 3.12 gerekli)")
        hatalar += 1

    for komut in ("git", "node", "npm"):
        s = _surum(komut)
        if s:
            _ok(komut, s)
        else:
            _uyari(komut, "bulunamadı (zorunlu değil)")

    print("\nPython bağımlılıkları")
    for modul, paket, zorunlu, aciklama in BAGIMLILIKLAR:
        var = importlib.util.find_spec(modul) is not None
        if var:
            _ok(paket, aciklama)
        elif zorunlu:
            _hata(paket, f"eksik — pip install -e . ({aciklama})")
            hatalar += 1
        else:
            _uyari(paket, f"kurulu değil (opsiyonel: {aciklama})")

    print("\nKlasör yapısı")
    for klasor, zorunlu, aciklama in YAPI:
        yol = PROJE_KOKU / klasor
        if yol.is_dir():
            _ok(klasor, aciklama)
        elif zorunlu:
            _hata(klasor, f"yok ({aciklama})")
            hatalar += 1

    print()
    if hatalar:
        print(f"SONUÇ: {hatalar} kritik sorun bulundu.")
        return 1
    print("SONUÇ: Ortam hazır.")
    return 0


def main(argv: list[str] | None = None) -> int:
    # Windows konsolu varsayılan olarak cp1252/cp1254 olabilir; Türkçe metin için UTF-8'e geç.
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    except Exception:  # noqa: BLE001 - eski konsollarda sessizce devam et
        pass

    parser = argparse.ArgumentParser(
        prog="tbk",
        description="TechnicalBookFactory — teknik eğitim kitapçığı üretim hattı",
    )
    parser.add_argument("--version", action="version", version=f"tbk {__version__}")
    parser.add_argument(
        "komut",
        nargs="?",
        default="doctor",
        choices=["doctor", "build", "check", "new"],
        help="doctor: ortamı kontrol et (varsayılan)",
    )
    args = parser.parse_args(argv)

    if args.komut == "doctor":
        return cmd_doctor()

    print(f"'{args.komut}' komutu henüz uygulanmadı (Sprint 1).")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

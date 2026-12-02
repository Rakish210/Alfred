"""Fixture politikası: test verileri açıkça 'TEST FIXTURE' olarak işaretlenmeli."""

from __future__ import annotations

from pathlib import Path

FIXTURE_KOKU = Path(__file__).resolve().parent / "fixtures"


def _fixture_dosyalari() -> list[Path]:
    return sorted(p for p in FIXTURE_KOKU.rglob("*") if p.is_file())


def test_fixture_klasoru_var() -> None:
    assert FIXTURE_KOKU.is_dir()
    assert (FIXTURE_KOKU / "README.md").is_file()


def test_tum_fixture_dosyalari_isaretli() -> None:
    isaretsiz: list[str] = []
    for dosya in _fixture_dosyalari():
        metin = dosya.read_text(encoding="utf-8")
        if "TEST FIXTURE" not in metin:
            isaretsiz.append(str(dosya.relative_to(FIXTURE_KOKU)))
    assert isaretsiz == [], f"İşaretsiz fixture dosyaları: {isaretsiz}"


def test_fixture_kimlikleri_kurgusal_aralikta() -> None:
    # Gerçek proje kimlikleriyle (TB-MEK-*) karışmaması için test aralığı.
    for dosya in FIXTURE_KOKU.rglob("*.yaml"):
        metin = dosya.read_text(encoding="utf-8")
        assert "TB-MEK-" not in metin
        assert "SRC-0" not in metin or "SRC-901" in metin

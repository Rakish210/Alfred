#!/usr/bin/env python3
"""AgentMail giden kutusunu güvenli biçimde temizler.

Giden mesajlar kutu listesinde ``sent`` etiketiyle görünür; araç yalnızca bu
etiketi taşıyan mesajları getirir (``labels=sent``). Gelen kutusu için
``clean_inbox.py`` kullanılır.

Davranış ``clean_inbox`` ile aynıdır: varsayılan **kuru çalışma**, varsayılan
eylem **çöpe taşıma** (``PATCH add_labels=["trash"]``), kalıcı silme yalnızca
``--kalici`` ile (``DELETE``). Yazmak için ``--uygula`` zorunludur.

Örnekler:
    python clean_outbox.py                              # kuru çalışma
    python clean_outbox.py --once 2026-06-01            # eski gidenler
    python clean_outbox.py --uygula --gonderen noreply@
    python clean_outbox.py --uygula --kalici --json
"""

from __future__ import annotations

import argparse

from clean_inbox import filtre_argumanlari, yapilandir_ve_calistir

ZORUNLU_ETIKETLER: tuple[str, ...] = ("sent",)


def main(argv: list[str] | None = None) -> int:
    """Giden kutusu temizleme aracının giriş noktası."""
    ayristirici = argparse.ArgumentParser(
        prog="clean_outbox.py",
        description=(
            "AgentMail giden kutusunu (sent etiketli mesajlar) temizler. "
            "Varsayılan kuru çalışmadır; yazmak için --uygula gerekir."
        ),
        epilog=(
            "Örnek:\n"
            "  python clean_outbox.py --once 2026-06-01\n"
            "  python clean_outbox.py --uygula --gonderen noreply@ --json\n"
            "  python clean_outbox.py --uygula --kalici --etiket bildirim"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    filtre_argumanlari(ayristirici)
    argumanlar = ayristirici.parse_args(argv)
    return yapilandir_ve_calistir(
        argumanlar,
        giden_dahil=True,
        zorunlu_etiketler=ZORUNLU_ETIKETLER,
    )


if __name__ == "__main__":
    raise SystemExit(main())

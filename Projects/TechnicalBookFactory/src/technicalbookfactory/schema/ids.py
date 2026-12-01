"""Merkezi kimlik (ID) biçimleri ve ortak metin desenleri.

Tüm ID kuralları **burada** tanımlanır; modeller bu tipleri kullanır.
Bir ID biçimi değişecekse yalnızca bu dosya değişir.

Not: Desenler `^...$` ile çapalanmıştır; `pattern` doğrulaması arama
semantiği kullansa bile kısmi eşleşme kabul edilmez.
"""

from __future__ import annotations

import re
from typing import Annotated

from pydantic import BeforeValidator, StringConstraints

# --- Kimlik desenleri -------------------------------------------------------

BOOK_ID_DESENI = r"^TB-[A-Z]{2,4}-\d{3}$"
MODULE_ID_DESENI = r"^TB-[A-Z]{2,4}-\d{3}-M\d{2}$"
SOURCE_ID_DESENI = r"^SRC-\d{3,4}$"
CLAIM_ID_DESENI = r"^CLM-M\d{2}-\d{3}$"
FIGURE_ID_DESENI = r"^FIG-M\d{2}-\d{3}$"
ADAY_ID_DESENI = r"^ADY-\d{4}$"
REVIZYON_DESENI = r"^R\d+$"
SHA256_DESENI = r"^[a-f0-9]{64}$"

#: `book.yaml` içindeki `moduller` girdisi: "03-pompa-devreye-alma"
MODUL_DOSYA_DESENI = r"^\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*$"

#: Teknik şema düğüm etiketi (ISA-5.1 esinli): P-101, V-201, TI-305A
DUGUM_ETIKET_DESENI = r"^[A-Z]{1,3}-\d{2,4}[A-Z]?$"


def _kucuk_harfe_cevir(deger: object) -> object:
    return deger.lower() if isinstance(deger, str) else deger


BookId = Annotated[str, StringConstraints(pattern=BOOK_ID_DESENI)]
ModuleId = Annotated[str, StringConstraints(pattern=MODULE_ID_DESENI)]
SourceId = Annotated[str, StringConstraints(pattern=SOURCE_ID_DESENI)]
ClaimId = Annotated[str, StringConstraints(pattern=CLAIM_ID_DESENI)]
FigureId = Annotated[str, StringConstraints(pattern=FIGURE_ID_DESENI)]
AdayId = Annotated[str, StringConstraints(pattern=ADAY_ID_DESENI)]
RevizyonKodu = Annotated[str, StringConstraints(pattern=REVIZYON_DESENI)]
ModulDosyaAdi = Annotated[str, StringConstraints(pattern=MODUL_DOSYA_DESENI)]
DugumEtiketi = Annotated[str, StringConstraints(pattern=DUGUM_ETIKET_DESENI)]

#: SHA-256 özeti; büyük harfle yazılmış olsa bile küçük harfe çevrilir.
Sha256 = Annotated[
    str,
    BeforeValidator(_kucuk_harfe_cevir),
    StringConstraints(pattern=SHA256_DESENI),
]


def sha256_gecerli_mi(deger: str) -> bool:
    """Yardımcı: bir metnin SHA-256 biçiminde olup olmadığını söyler."""
    return re.fullmatch(SHA256_DESENI, deger) is not None

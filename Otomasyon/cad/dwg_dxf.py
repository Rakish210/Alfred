#!/usr/bin/env python3
"""DWG -> DXF donusturucu (AutoCAD accoreconsole ile).

Neden bu yol: 08.12.2026 olcumu. Ayni DWG uzerinde uc yontem denendi:

======================  ==========  ==========  ==================================
yontem                  sure        cikti       sonuc
======================  ==========  ==========  ==================================
accoreconsole (yerel)   2 sn        6,37 MB     birebir, audit 0 hata, birim korunur
ezdwg (saf Python)      14,6 sn     4,80 MB     birim 6'ya kaymis, bloklar dagilmis
CloudConvert            -           -           ucretsiz kota ile sinirli
======================  ==========  ==========  ==================================

Bu yuzden bu modul yalnizca accoreconsole kullanir. Kaynak DWG'ye asla dokunmaz:
dosya gecici klasore kopyalanir ve cikista ``QUIT``/``Y`` ile degisiklikler
atilir; ayrica kaynak dosyanin ozeti (SHA-256) is oncesi/sonrasi karsilastirilir.

Kullanim:
    python dwg_dxf.py dosya.dwg
    python dwg_dxf.py klasor/ -o cikti/ --surum R2018
    python dwg_dxf.py a.dwg b.dwg --json

Cikis kodu: 0 hepsi basarili, 1 en az bir dosya basarisiz, 2 kullanim hatasi.
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Sequence

# DXF surum adi -> dosya basligindaki $ACADVER kodu.
SURUM_KODLARI = {
    "R12": "AC1009",
    "2000": "AC1015",
    "2004": "AC1018",
    "2007": "AC1021",
    "2010": "AC1024",
    "2013": "AC1027",
    "2018": "AC1032",
}
VARSAYILAN_SURUM = "2018"
VARSAYILAN_HASSASIYET = 16
VARSAYILAN_ZAMAN_ASIMI = 300
ACCORECONSOLE_ENV = "ALFRED_ACCORECONSOLE"

_ACAD_DESENLERI = (
    r"C:\Program Files\Autodesk\AutoCAD *\accoreconsole.exe",
    r"C:\Program Files (x86)\Autodesk\AutoCAD *\accoreconsole.exe",
)

_ACADVER_DESENI = re.compile(r"\$ACADVER\s*\n\s*1\s*\n\s*(AC\d{4})")
_INSUNITS_DESENI = re.compile(r"\$INSUNITS\s*\n\s*70\s*\n\s*(\d+)")


class DonusumHatasi(Exception):
    """Donusum yapilamadiginda firlatilir; mesaj kullaniciya oldugu gibi gosterilir."""


def surum_kodu(surum: str) -> str:
    """DXF surum adini (``R2018``/``2018``) $ACADVER koduna cevirir."""
    anahtar = str(surum or "").strip().upper()
    kisa = {ad.lstrip("R"): kod for ad, kod in SURUM_KODLARI.items()}
    if anahtar.lstrip("R") in kisa:
        return kisa[anahtar.lstrip("R")]
    gecerli = ", ".join(SURUM_KODLARI)
    raise DonusumHatasi(f"Gecersiz DXF surumu: {surum!r} (gecerli: {gecerli})")


def accoreconsole_bul(explicit: str | os.PathLike[str] | None = None) -> Path:
    """accoreconsole.exe yolunu bulur.

    Sirasi: acik parametre -> ``ALFRED_ACCORECONSOLE`` ortam degiskeni -> kurulu
    AutoCAD surumleri (en yeniden eskiye).
    """
    if explicit:
        yol = Path(explicit)
        if not yol.is_file():
            raise DonusumHatasi(f"accoreconsole bulunamadi: {yol}")
        return yol

    ortam = os.environ.get(ACCORECONSOLE_ENV, "").strip()
    if ortam:
        yol = Path(ortam)
        if not yol.is_file():
            raise DonusumHatasi(
                f"{ACCORECONSOLE_ENV} bir dosyaya isaret etmiyor: {yol}"
            )
        return yol

    bulunan: list[Path] = []
    for desen in _ACAD_DESENLERI:
        bulunan.extend(Path(p) for p in glob.glob(desen))
    if not bulunan:
        raise DonusumHatasi(
            "accoreconsole.exe bulunamadi. AutoCAD kurulu degilse donusum yapilamaz; "
            f"yolu {ACCORECONSOLE_ENV} ortam degiskeniyle ver."
        )
    return sorted(bulunan, reverse=True)[0]


def betik_metni(dxf_yolu: Path, surum: str, hassasiyet: int) -> str:
    """accoreconsole'a verilecek komut betigini uretir.

    ``FILEDIA=0`` dosya iletişim kutusunu kapatir (sunucuda kutu yok).
    ``QUIT`` ardindan ``Y``, cizimde biriken degisikliklerin kaydedilmemesini
    saglar; boylece calisilan DWG kopyasi diske geri yazilmaz.
    """
    hedef = str(dxf_yolu).replace("\\", "/")
    if " " in hedef:
        hedef = f'"{hedef}"'
    return "\n".join(
        [
            "_.FILEDIA",
            "0",
            "_.DXFOUT",
            hedef,
            "V",
            str(surum).strip().upper().lstrip("R"),
            str(int(hassasiyet)),
            "_.QUIT",
            "Y",
            "",
        ]
    )


def _ozet(yol: Path) -> str:
    """Dosyanin SHA-256 ozetini dondurur."""
    ozet = hashlib.sha256()
    with open(yol, "rb") as dosya:
        for parca in iter(lambda: dosya.read(1 << 20), b""):
            ozet.update(parca)
    return ozet.hexdigest()


def _metne_cevir(ham: bytes) -> str:
    """accoreconsole ciktisini metne cevirir (UTF-16LE veya UTF-8)."""
    if not ham:
        return ""
    if ham.count(b"\x00") > len(ham) // 4:
        return ham.decode("utf-16-le", "replace")
    return ham.decode("utf-8", "replace")


def dxf_bilgisi(yol: Path) -> dict[str, Any]:
    """DXF dosyasinin surumunu ve birim kodunu basliktan okur."""
    with open(yol, "r", encoding="utf-8", errors="replace") as dosya:
        bas = dosya.read(8192)
    surum = _ACADVER_DESENI.search(bas)
    birim = _INSUNITS_DESENI.search(bas)
    return {
        "acadver": surum.group(1) if surum else None,
        "insunits": int(birim.group(1)) if birim else None,
    }


def _denetle(yol: Path) -> dict[str, Any]:
    """ezdxf varsa DXF'i okur ve denetler; yoksa dogrulanamadi der."""
    try:
        import logging

        import ezdxf
    except ImportError:
        return {"denetlendi": False, "hata": 0, "duzeltme": 0}
    logging.getLogger("ezdxf").setLevel(logging.CRITICAL)
    try:
        belge = ezdxf.readfile(str(yol))
        denetim = belge.audit()
    except Exception as istisna:  # noqa: BLE001 - bozuk DXF de bir sonuctur
        return {
            "denetlendi": True,
            "okunamadi": f"{type(istisna).__name__}: {istisna}",
            "hata": None,
            "duzeltme": None,
        }
    return {
        "denetlendi": True,
        "hata": len(denetim.errors),
        "duzeltme": len(denetim.fixes),
        "katman": len(belge.layers),
        "blok": len(belge.blocks),
        "model_nesne": len(belge.modelspace()),
    }


def cevir(
    dwg: Path,
    hedef: Path,
    *,
    accoreconsole: Path | None = None,
    surum: str = VARSAYILAN_SURUM,
    hassasiyet: int = VARSAYILAN_HASSASIYET,
    zaman_asimi: int = VARSAYILAN_ZAMAN_ASIMI,
    uzerine_yaz: bool = False,
    denetle: bool = True,
    calistirici: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Tek bir DWG dosyasini DXF'e cevirir ve olcumen sonucu dondurur.

    Args:
        dwg: Kaynak DWG. Degistirilmez; gecici klasore kopyalanarak islenir.
        hedef: Uretilecek DXF yolu.
        accoreconsole: accoreconsole.exe yolu; verilmezse otomatik bulunur.
        surum: DXF surumu (R12..R2018).
        hassasiyet: Ondalik hassasiyet (0-16).
        zaman_asimi: Surec zaman asimi (saniye).
        uzerine_yaz: Var olan DXF'in uzerine yazilsin mi.
        denetle: ezdxf ile denetim yapilsin mi.
        calistirici: Surec komutunun basi (test icin); varsayilan accoreconsole.

    Raises:
        DonusumHatasi: Girdi yok, surum gecersiz, cikti olusmadi gibi hallerde.
    """
    dwg = Path(dwg)
    hedef = Path(hedef)
    if not dwg.is_file():
        raise DonusumHatasi(f"DWG bulunamadi: {dwg}")
    if dwg.suffix.lower() != ".dwg":
        raise DonusumHatasi(f"Girdi DWG olmali: {dwg.name}")
    kod = surum_kodu(surum)
    if not 0 <= int(hassasiyet) <= 16:
        raise DonusumHatasi(f"Hassasiyet 0-16 araliginda olmali: {hassasiyet}")
    if hedef.exists() and not uzerine_yaz:
        raise DonusumHatasi(f"Cikti zaten var (uzerine yazmak icin --uzerine-yaz): {hedef}")
    hedef.parent.mkdir(parents=True, exist_ok=True)

    if calistirici is None:
        acc = Path(accoreconsole) if accoreconsole else accoreconsole_bul()
        calistirici = [str(acc)]

    onceki_ozet = _ozet(dwg)
    baslangic = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="dwg-dxf-") as gecici:
        # accoreconsole betigi ASCII okur; Turkce karakterli dosya adlari
        # betigi bozar. Bu yuzden calisma her zaman ASCII adlarla gecici
        # klasorde yapilir, cikti sonra asil hedefe tasinir.
        kopya = Path(gecici) / "girdi.dwg"
        shutil.copy2(dwg, kopya)
        gecici_hedef = Path(gecici) / "cikti.dxf"
        betik = Path(gecici) / "cevir.scr"
        betik.write_text(
            betik_metni(gecici_hedef, surum, hassasiyet), encoding="ascii"
        )
        komut = [*calistirici, "/i", str(kopya), "/s", str(betik)]
        try:
            surec = subprocess.run(
                komut, capture_output=True, timeout=max(10, int(zaman_asimi))
            )
        except subprocess.TimeoutExpired as istisna:
            raise DonusumHatasi(
                f"accoreconsole {zaman_asimi} sn icinde bitmedi: {dwg.name}"
            ) from istisna
        except OSError as istisna:
            raise DonusumHatasi(f"accoreconsole calistirilamadi: {istisna}") from istisna
        cikti = _metne_cevir(surec.stdout or b"") + _metne_cevir(surec.stderr or b"")
        uretilen = gecici_hedef if gecici_hedef.is_file() else None
        if uretilen is not None:
            shutil.move(str(uretilen), str(hedef))

    sure = round(time.perf_counter() - baslangic, 2)
    if _ozet(dwg) != onceki_ozet:
        raise DonusumHatasi(f"Kaynak DWG degisti, donusum guvenilir degil: {dwg}")

    if not hedef.is_file() or hedef.stat().st_size == 0:
        ayrinti = cikti.strip().splitlines()[-3:]
        raise DonusumHatasi(
            "DXF olusmadi: " + (dwg.name) + (" | " + " / ".join(ayrinti) if ayrinti else "")
        )

    bilgi = dxf_bilgisi(hedef)
    if bilgi["acadver"] and bilgi["acadver"] != kod:
        raise DonusumHatasi(
            f"Beklenen surum {kod}, uretilen {bilgi['acadver']}: {hedef.name}"
        )
    sonuc: dict[str, Any] = {
        "kaynak": str(dwg),
        "hedef": str(hedef),
        "basarili": True,
        "sure_sn": sure,
        "bayt": hedef.stat().st_size,
        "acadver": bilgi["acadver"],
        "insunits": bilgi["insunits"],
    }
    if denetle:
        sonuc.update(_denetle(hedef))
    return sonuc


def _girdileri_topla(yollar: Sequence[str], alt_klasor: bool = False) -> list[Path]:
    """Dosya ve klasor karisik girdiyi DWG listesine cevirir."""
    dwgler: list[Path] = []
    for ham in yollar:
        yol = Path(ham)
        if yol.is_dir():
            desen = "**/*.dwg" if alt_klasor else "*.dwg"
            dwgler.extend(sorted(yol.glob(desen)))
        elif yol.is_file():
            dwgler.append(yol)
        else:
            raise DonusumHatasi(f"Girdi bulunamadi: {yol}")
    tekil: list[Path] = []
    for yol in dwgler:
        if yol.suffix.lower() == ".dwg" and yol not in tekil:
            tekil.append(yol)
    if not tekil:
        raise DonusumHatasi("Donusturulecek DWG bulunamadi")
    return sorted(tekil, key=lambda p: (str(p.parent).lower(), p.name.lower()))


def _insan_boyut(bayt: int) -> str:
    """Bayt degerini okunur birime cevirir."""
    for birim in ("B", "KB", "MB", "GB"):
        if bayt < 1024 or birim == "GB":
            return f"{bayt:.0f} {birim}" if birim == "B" else f"{bayt:.1f} {birim}"
        bayt /= 1024.0
    return f"{bayt:.1f} GB"


def _argumanlar(argv: Sequence[str] | None) -> argparse.Namespace:
    ayristirici = argparse.ArgumentParser(
        description="DWG dosyalarini AutoCAD accoreconsole ile DXF'e cevirir.",
    )
    ayristirici.add_argument("girdi", nargs="+", help="DWG dosyalari veya klasor")
    ayristirici.add_argument(
        "-o", "--cikti", help="Cikti klasoru (verilmezse DXF, DWG'nin yanina yazilir)"
    )
    ayristirici.add_argument(
        "-s",
        "--surum",
        default=VARSAYILAN_SURUM,
        choices=sorted(SURUM_KODLARI, key=lambda k: SURUM_KODLARI[k]),
        help=f"DXF surumu (varsayilan {VARSAYILAN_SURUM})",
    )
    ayristirici.add_argument(
        "-p", "--hassasiyet", type=int, default=VARSAYILAN_HASSASIYET,
        help=f"Ondalik hassasiyet 0-16 (varsayilan {VARSAYILAN_HASSASIYET})",
    )
    ayristirici.add_argument(
        "--accoreconsole", help="accoreconsole.exe yolu (varsayilan: otomatik bul)"
    )
    ayristirici.add_argument(
        "--uzerine-yaz", action="store_true", help="Var olan DXF'in uzerine yaz"
    )
    ayristirici.add_argument(
        "--alt-klasor", action="store_true", help="Klasor girdisinde alt klasorleri de tara"
    )
    ayristirici.add_argument(
        "--denetleme", action="store_true", help="ezdxf denetimini atla (daha hizli)"
    )
    ayristirici.add_argument(
        "--zaman-asimi", type=int, default=VARSAYILAN_ZAMAN_ASIMI,
        help=f"Dosya basina zaman asimi sn (varsayilan {VARSAYILAN_ZAMAN_ASIMI})",
    )
    ayristirici.add_argument("--json", action="store_true", help="Sonucu JSON yaz")
    return ayristirici.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Komut satiri giris noktasi."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    arguman = _argumanlar(argv)
    try:
        dwgler = _girdileri_topla(arguman.girdi, arguman.alt_klasor)
        acc = accoreconsole_bul(arguman.accoreconsole)
    except DonusumHatasi as hata:
        print(f"⚠️ {hata}", file=sys.stderr)
        return 2

    sonuclar: list[dict[str, Any]] = []
    basarisiz = 0
    for dwg in dwgler:
        hedef = (
            Path(arguman.cikti) / f"{dwg.stem}.dxf"
            if arguman.cikti
            else dwg.with_suffix(".dxf")
        )
        try:
            sonuc = cevir(
                dwg,
                hedef,
                accoreconsole=acc,
                surum=arguman.surum,
                hassasiyet=arguman.hassasiyet,
                zaman_asimi=arguman.zaman_asimi,
                uzerine_yaz=arguman.uzerine_yaz,
                denetle=not arguman.denetleme,
            )
            sonuclar.append(sonuc)
            if not arguman.json:
                denetim = (
                    f", audit {sonuc.get('hata')} hata"
                    if sonuc.get("denetlendi")
                    else ""
                )
                print(
                    f"✅ {dwg.name} -> {hedef.name} "
                    f"({_insan_boyut(sonuc['bayt'])}, {sonuc['acadver']}, "
                    f"{sonuc['sure_sn']} sn{denetim})"
                )
        except DonusumHatasi as hata:
            basarisiz += 1
            sonuclar.append(
                {"kaynak": str(dwg), "hedef": str(hedef), "basarili": False,
                 "hata": str(hata)}
            )
            if not arguman.json:
                print(f"❌ {dwg.name}: {hata}", file=sys.stderr)

    if arguman.json:
        print(json.dumps(sonuclar, ensure_ascii=False, indent=1))
    elif len(dwgler) > 1:
        basarili = len(dwgler) - basarisiz
        print(f"{basarili}/{len(dwgler)} dosya donusturuldu.")
    return 0 if basarisiz == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

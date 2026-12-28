"""Resmî formu (EK-1, EK-1A, EK-2) öğrencinin yazdıklarıyla doldurur.

Okulun boş Word formu (bos_formlar/) açılır, yalnızca boş kutular doldurulur; formun metni, başlık
kutusu ve düzeni değişmez. İmza, kaşe, onay tarihi ve komisyon bölümü boş kalır: çıktı üzerinde elle
tamamlanır. Kutuların yeri tablo ve satır sırasıyla bulunur; okul formu değiştirirse testler uyarır.
"""

import io
import re
from datetime import date
from pathlib import Path


from app.form_alanlari import kacinci_staj
from app.modeller import Basvuru, StajTuru
from app.okuma_denemesi.karsilastirma import tutar_coz
from app.tarih import CUMARTESI
from app.yapilandirma import yapilandirma

WORD_TURU = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
BOLUM = "Bilgisayar"
# 9 ve 8 punto, Word'ün birimiyle (1 pt = 12700 EMU); docx yalnızca form doldurulurken yüklenir
YAZI, KUCUK_YAZI = 9 * 12700, 8 * 12700
# EK-1 tek sayfa kalmalı (başlık kutusunda "1/1" yazar); uzun değer küçük yazılır.
UZUN = 34


def _yaz(hucre, metin: str | None, boyut=None, orta: bool = False) -> None:
    paragraf = hucre.paragraphs[0]
    parca = paragraf.add_run(metin or "")
    parca.font.size = boyut or (KUCUK_YAZI if len(metin or "") > UZUN else YAZI)
    parca.font.bold = False
    if orta:
        paragraf.alignment = 1


def _degistir(paragraf, metin: str) -> None:
    """Paragrafın yazısını değiştirir; ilk parçanın biçimi kalır."""
    paragraf.runs[0].text = metin
    for r in paragraf.runs[1:]:
        r.text = ""


def _gun(gun: date) -> str:
    return gun.strftime("%d.%m.%Y")


def _eh(deger) -> str:
    return "E" if deger else "H"


def staj_adi(basvuru: Basvuru, gun_sayisi: int) -> str:
    tur = "Dönem içi staj" if basvuru.staj_turu == StajTuru.donem_ici.value else "Yaz stajı"
    return f"{tur} {basvuru.kacinci_staj}, {gun_sayisi} iş günü"


def _iban(deger: str) -> str:
    sade = re.sub(r"\s", "", deger).upper()
    return " ".join(sade[i:i + 4] for i in range(0, len(sade), 4))


def tutar_metni(deger: str) -> str:
    """8500 -> 8.500,00"""
    return f"{tutar_coz(deger):,.2f}".translate(str.maketrans(",.", ".,"))


def kabul_formu_doldur(belge, basvuru: Basvuru, f: dict, gun_sayisi: int) -> None:
    ogrenci = basvuru.ogrenci
    # "……….Mühendisliği Bölümünde": noktalı yer üç parçadır
    giris = next(p for p in belge.paragraphs if "Mühendisliği Bölümünde" in p.text)
    noktali = [r for r in giris.runs if r.text and not r.text.strip("….")]
    noktali[0].text = BOLUM + " "
    for r in noktali[1:]:
        r.text = ""

    kimlik, isyeri, yetkili = belge.tables[:3]
    for (satir, sutun), deger in {
        (0, 1): f"{f['tc_kimlik_no']} / {f.get('uyruk') or 'T.C.'}",
        (1, 1): ogrenci.ad_soyad,
        (2, 1): _gun(date.fromisoformat(f["dogum_tarihi"])),
        (3, 1): ogrenci.ogrenci_no,
        (0, 3): f["onceki_stajlar"] if kacinci_staj(f) > 1 else "Yok",
        (3, 3): f"{ogrenci.eposta} / {f['telefon']}",
    }.items():
        _yaz(kimlik.cell(satir, sutun), deger)
    for (satir, sutun), deger in {
        (0, 1): f["isyeri_adi"], (0, 3): _eh(f.get("yurt_disi")),
        (1, 1): f["faaliyet_alani"], (1, 3): _gun(basvuru.baslangic),
        (2, 1): f["isyeri_telefon"], (2, 3): _gun(basvuru.bitis),
        (3, 1): f.get("faks") or "-", (3, 3): staj_adi(basvuru, gun_sayisi),
        (4, 1): f["isyeri_eposta"],
        (5, 1): f["calisan_sayisi"], (5, 3): _eh(basvuru.cumartesi),
        (6, 1): f"{f['muhendis_sayisi']} ({f['muhendis_alanlari']})", (6, 3): _eh(f.get("ucret_alacak")),
    }.items():
        _yaz(isyeri.cell(satir, sutun), deger)
    for satir, alan in enumerate(("yetkili_ad", "yetkili_unvan", "yetkili_eposta", "yetkili_telefon")):
        _yaz(yetkili.cell(satir, 1), f[alan])
    if basvuru.isaretli_gunler is not None:
        gunler = belge.tables[3]
        for gun in range(CUMARTESI + 1):
            if gun in basvuru.isaretli_gunler:
                _yaz(gunler.cell(1, gun), "X", orta=True)


def ek2_doldur(belge, basvuru: Basvuru, f: dict, gun_sayisi: int) -> None:
    ogrenci = basvuru.ogrenci
    tarihler = f"{_gun(basvuru.baslangic)} - {_gun(basvuru.bitis)}"
    bosluk = "…/…/202…-…/…/202..."
    for r in belge.paragraphs[0].runs:
        if bosluk in r.text:
            r.text = r.text.replace(bosluk, tarihler)

    kisi, isletme = belge.tables[:2]
    for satir, deger in enumerate((
        ogrenci.ad_soyad, f["tc_kimlik_no"], _gun(date.fromisoformat(f["dogum_tarihi"])), ogrenci.ogrenci_no,
        f"{BOLUM} Mühendisliği",
    ), start=1):
        _yaz(kisi.cell(satir, 1), f" {deger}", YAZI)
    _degistir(kisi.cell(6, 1).paragraphs[0], f": {f['telefon']}          E-posta: {ogrenci.eposta}")

    telefon_faks = f["isyeri_telefon"] + (f" / {f['faks']}" if f.get("faks") else "")
    for satir, deger in enumerate((
        f["vergi_no"], f["sgk_no"], f["vergi_dairesi"], f["isyeri_adi"], f["calisan_sayisi"], telefon_faks,
        f["isyeri_adresi"], f["banka_sube"],
    )):
        _yaz(isletme.cell(satir, 2), deger, YAZI)
    _degistir(isletme.cell(8, 2).paragraphs[0], _iban(f["iban"]))
    _degistir(isletme.cell(9, 2).paragraphs[0], f"{tutar_metni(f['ucret'])} TL (Rakamla)")
    _degistir(isletme.cell(10, 2).paragraphs[0], tarihler)
    _yaz(isletme.cell(11, 2), str(gun_sayisi), YAZI)


def doldur(tur: str, basvuru: Basvuru, gun_sayisi: int) -> bytes:
    """Doldurulmuş Word dosyası. Çağıran, 1-4. adımların tamam olduğundan emin olmalıdır."""
    from docx import Document   # ağır kütüphane; sunucu uyanırken yüklenmesin

    belge = Document(Path(yapilandirma().bos_formlar_klasoru) / f"{tur}.docx")
    (ek2_doldur if tur == "EK-2" else kabul_formu_doldur)(belge, basvuru, basvuru.form.bilgiler, gun_sayisi)
    cikti = io.BytesIO()
    belge.save(cikti)
    return cikti.getvalue()

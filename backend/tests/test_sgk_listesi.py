"""Haftalık SGK giriş listesi ve komisyona hatırlatma (hocanın 10. isteği; app.sgk_listesi)."""

import io
from datetime import date, datetime, timezone

import pytest
from openpyxl import load_workbook
from sqlalchemy import select

from app import hatirlatma, saat, sgk_listesi
from app.modeller import Basvuru, Bildirim, IslemKaydi, Kullanici, Okuma
from tests.test_basvuru import _hazirlik, okuyucu  # noqa: F401
from tests.test_hoca import baskan, buro, danisman, gonderilmis, incelemeye_al
from tests.test_toplu import TOPLU, durum, h, onaylanmis  # noqa: F401


def listeler(c):
    return c.get(f"{TOPLU}/sgk-listeleri").json()


def indir(c, hafta="2027-07-05"):
    return c.get(f"{TOPLU}/sgk.xlsx", params={"hafta": hafta})


def numaralar(cevap):
    assert cevap.status_code == 200, cevap.text
    sayfa = load_workbook(io.BytesIO(cevap.content)).worksheets[0]
    return [sayfa[f"E{s}"].value for s in range(3, 10) if sayfa[f"A{s}"].value]


def hatirlatmalar(db, eposta="baskan@ornek.test"):
    db.expire_all()
    return db.scalars(select(Bildirim).join(Kullanici, Kullanici.id == Bildirim.kullanici_id)
                      .where(Kullanici.eposta == eposta, Bildirim.baslik.like("SGK%")).order_by(Bildirim.id)).all()


def gunde(db, *gun):
    saat.bugunu_ayarla(date(*gun))
    sonuc = sgk_listesi.hatirlat(db)
    db.commit()
    return sonuc


# --- liste ---------------------------------------------------------------------------------


def test_liste_yalnizca_o_hafta_baslayanlar(h, okuyucu, db):  # noqa: F811
    _, birinci = onaylanmis("01", okuyucu, h)            # 5 Temmuz
    _, ikinci = onaylanmis("02", okuyucu, h)             # 12 Temmuz
    ozet = listeler(h)
    assert [(x["hafta"], x["son_gun"], x["ogrenci"], x["iletilmeyen"]) for x in ozet] == [
        ("2027-07-05", "2027-06-30", 1, 1), ("2027-07-12", "2027-07-07", 1, 1)]
    cevap = indir(h)
    assert "SGK_giris_listesi_2027-07-05.xlsx" in cevap.headers["content-disposition"]
    assert numaralar(cevap) == [db.get(Basvuru, birinci).ogrenci.ogrenci_no]
    assert (durum(db, birinci), durum(db, ikinci)) == ("buroda", "onaylandi")
    assert [x["iletilmeyen"] for x in listeler(h)] == [0, 1]
    kayit = db.scalar(select(IslemKaydi).where(IslemKaydi.islem == "sgk_listesi_indirildi"))
    assert kayit.ayrinti == {"hafta": "2027-07-05", "basvurular": [birinci]} and kayit.kullanici_id


def test_haftanin_ortasinda_baslayan_da_o_haftanin_listesinde(h, okuyucu, db):  # noqa: F811
    _, bid = onaylanmis("01", okuyucu, h)
    db.get(Basvuru, bid).baslangic = date(2027, 7, 7)
    db.commit()
    assert listeler(h)[0]["hafta"] == "2027-07-05"
    assert len(numaralar(indir(h, "2027-07-08"))) == 1


def test_sgk_girisi_yapilan_listeden_cikar(h, okuyucu):  # noqa: F811
    _, bid = onaylanmis("01", okuyucu, h)
    indir(h)
    assert buro().post(f"{TOPLU}/basvurular/{bid}/sgk").status_code == 200
    assert listeler(h) == [] and indir(h).status_code == 409


def test_karar_bekleyen_sayilir_listeye_yazilmaz(h, okuyucu):  # noqa: F811
    gonderilmis("01", okuyucu)
    assert [(x["ogrenci"], x["karar_bekleyen"]) for x in listeler(h)] == [(0, 1)]
    assert indir(h).status_code == 409


def test_yurt_disi_stajinda_sgk_istenmez(h, okuyucu, db):  # noqa: F811
    _, bid = onaylanmis("01", okuyucu, h)
    okuma = db.scalar(select(Okuma))
    okuma.duzeltmeler = {"yurt_disi": {"deger": "E"}}
    db.commit()
    assert [(x["ogrenci"], x["yurt_disi"]) for x in listeler(h)] == [(0, 1)]
    assert indir(h).status_code == 409 and durum(db, bid) == "onaylandi"


@pytest.mark.parametrize("istemci", [danisman, buro])
def test_listeyi_yalnizca_komisyon_indirir(istemci, okuyucu):  # noqa: F811
    c = istemci()
    assert c.get(f"{TOPLU}/sgk-listeleri").status_code == indir(c).status_code == 403


# --- hatırlatma ------------------------------------------------------------------------------


def test_hafta_basinda_ve_carsamba_iki_uyeye_de_hatirlatilir(h, okuyucu, db):  # noqa: F811
    onaylanmis("01", okuyucu, h)
    assert not gunde(db, 2027, 6, 27)                    # önceki haftanın pazarı
    assert gunde(db, 2027, 6, 28) and not gunde(db, 2027, 6, 28) and not gunde(db, 2027, 6, 29)
    assert gunde(db, 2027, 6, 30) and not gunde(db, 2027, 6, 30)
    gelen = hatirlatmalar(db)
    assert [b.baslik for b in gelen] == ["SGK giriş listesini hazırla", "SGK giriş listesi için bugün son gün"]
    assert "5 Temmuz 2027 Pazartesi" in gelen[0].metin and "30 Haziran 2027 Çarşamba" in gelen[0].metin
    assert "1 öğrenci henüz büroya iletilmedi" in gelen[0].metin
    assert len(hatirlatmalar(db, "uye@ornek.test")) == 2 and not hatirlatmalar(db, "buro@ornek.test")


def test_liste_iletildiyse_hatirlatilmaz(h, okuyucu, db):  # noqa: F811
    onaylanmis("01", okuyucu, h)
    indir(h)
    assert not gunde(db, 2027, 6, 30)


def test_carsambadan_sonra_iletilmeyen_varsa_her_gun(h, okuyucu, db):  # noqa: F811
    onaylanmis("01", okuyucu, h)
    assert gunde(db, 2027, 7, 1) and gunde(db, 2027, 7, 2)
    assert hatirlatmalar(db)[-1].baslik == "SGK giriş listesi gecikti"
    indir(h)
    assert not gunde(db, 2027, 7, 3)


def test_kararsiz_basvuru_carsambaya_kadar_hatirlatilir(okuyucu, db):  # noqa: F811
    _, bid = gonderilmis("01", okuyucu)
    incelemeye_al(baskan(), bid)
    assert gunde(db, 2027, 6, 30) and "1 başvuru kararını bekliyor" in hatirlatmalar(db)[0].metin
    assert not gunde(db, 2027, 7, 1)


def test_gece_hatirlatma_gitmez(h, okuyucu, db, monkeypatch):  # noqa: F811
    onaylanmis("01", okuyucu, h)
    saat.bugunu_ayarla(date(2027, 6, 30))
    monkeypatch.setattr(saat, "simdi", lambda: datetime(2027, 6, 30, 4, 59, tzinfo=timezone.utc))
    hatirlatma.calistir_ve_gonder()
    assert not hatirlatmalar(db)
    monkeypatch.setattr(saat, "simdi", lambda: datetime(2027, 6, 30, 5, 0, tzinfo=timezone.utc))
    hatirlatma.calistir_ve_gonder()
    assert [b.eposta_durumu for b in hatirlatmalar(db)] == ["gonderilmedi"]      # uydurma adrese e-posta gitmez

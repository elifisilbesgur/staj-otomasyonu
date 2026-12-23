"""İmza ve kaşe kontrolü: sonuç ve gerekçe, öğrenciye uyarı, komisyon ekranı, "elle kontrol gerekli", otomatik ret yok.

Yapay zekâ sahtedir; internete çıkmaz.
"""

import pytest
from sqlalchemy import select

from app import imza_kontrolu
from app.imza_kontrolu_api import kontrolcu
from app.main import app
from app.modeller import Belge
from app.okuma.temel import ServisHatasi
from app.veritabani import OturumYap
from tests.test_basvuru import _hazirlik, detay, okuyucu  # noqa: F401
from tests.test_hoca import baskan, gonderilmis


def madde(sonuc, gerekce="Uydurma gerekçe."):
    return {"sonuc": sonuc, "gerekce": gerekce}


TAM = {"ogrenci_imzasi": madde("var"), "isyeri_imzasi": madde("var"), "isyeri_kasesi": madde("var"),
       "islaklik": madde("islak")}


class SahteYZ:
    saglayici = "sahte"
    model = "sahte"

    def __init__(self, cevap=None, hata=None):
        self.cevap, self.hata, self.parcalar = cevap, hata, []

    def json_iste(self, talimat, parcalar, sema):
        self.parcalar.append(parcalar)
        if self.hata:
            raise self.hata
        return self.cevap


def kontrol_et(yz):
    return imza_kontrolu.bekleyenleri_kontrol_et(OturumYap, lambda: yz)


def kabul_belgesi(db, bid):
    db.expire_all()
    return db.scalar(select(Belge).where(Belge.basvuru_id == bid, Belge.tur == "EK-1").order_by(Belge.id.desc()))


def test_yuklenen_form_kontrol_edilir_sonuc_ve_gerekce_ogrenciye_ve_komisyona_gorunur(okuyucu, db):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    assert kabul_belgesi(db, bid).imza_kontrolu == {"durum": "bekliyor"}
    yz = SahteYZ({**TAM, "isyeri_kasesi": madde("yok", "Kaşe kutusu boş.")})
    assert kontrol_et(yz) == 1
    # Yapay zekâya yalnızca belge ve talimat gider, dosya adı gitmez
    belge_parcasi = yz.parcalar[0][0]
    assert belge_parcasi.mime_turu == "application/pdf" and belge_parcasi.icerik.startswith(b"%PDF")

    ogrenci = detay(c, bid)["belgeler"]["EK-1"]["imza_kontrolu"]
    assert ogrenci["durum"] == "tamam" and ogrenci["uyari"] is True
    kase = next(m for m in ogrenci["maddeler"] if m["ad"] == "isyeri_kasesi")
    assert (kase["sonuc_metni"], kase["gerekce"]) == ("Yok", "Kaşe kutusu boş.")

    hoca = baskan().get(f"/api/hoca/basvurular/{bid}").json()
    assert hoca["belgeler"]["EK-1"]["imza_kontrolu"]["uyari"] is True
    # Yapay zekâ reddetmez: başvuru komisyonda bekler
    assert hoca["durum"] == "komisyonda"


def test_her_sey_tamamsa_uyari_yok(okuyucu, db):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    kontrol_et(SahteYZ(TAM))
    sonuc = detay(c, bid)["belgeler"]["EK-1"]["imza_kontrolu"]
    assert sonuc["uyari"] is False and [m["sonuc"] for m in sonuc["maddeler"]] == ["var", "var", "var", "islak"]


@pytest.mark.parametrize("yz, neden", [
    (None, "Yapay zekâ kapalı."),
    (SahteYZ(hata=ServisHatasi("ulaşılamadı")), "Yapay zekâ servisi çalışmadı."),
    (SahteYZ({"ogrenci_imzasi": madde("belki")}), "Yapay zekânın cevabı anlaşılamadı."),
])
def test_servis_calismazsa_elle_kontrol_gerekli_yazar(okuyucu, db, yz, neden):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    kontrol_et(yz)
    sonuc = detay(c, bid)["belgeler"]["EK-1"]["imza_kontrolu"]
    assert (sonuc["durum"], sonuc["metin"], sonuc["neden"]) == ("elle", "Elle kontrol gerekli", neden)


def test_komisyon_kontrolu_yeniden_baslatir(okuyucu, db):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    kontrol_et(None)
    belge_id = kabul_belgesi(db, bid).id
    app.dependency_overrides[kontrolcu] = lambda: SahteYZ(TAM)
    try:
        cevap = baskan().post(f"/api/hoca/belgeler/{belge_id}/imza-kontrolu")
    finally:
        app.dependency_overrides.pop(kontrolcu, None)
    assert cevap.status_code == 200 and cevap.json()["durum"] == "tamam"
    assert c.post(f"/api/hoca/belgeler/{belge_id}/imza-kontrolu").status_code == 403


def test_ek2_ve_okul_belgeleri_kontrol_edilmez():
    assert imza_kontrolu.gorunum(Belge(tur="EK-2", imza_kontrolu={"durum": "bekliyor"})) is None
    b = Belge(tur="PROGRAM")
    imza_kontrolu.bekliyor_isaretle(b)
    assert b.imza_kontrolu is None

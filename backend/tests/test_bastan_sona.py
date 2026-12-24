"""Baştan sona senaryolar: öğrenci ve komisyon rolleriyle, hocanın istediği sırayla.

Her senaryo öğrencinin başvurusundan komisyonun kararına (ve gerekiyorsa staj sonuna) kadar API üzerinden yürür.
Okuyucu ve yapay zekâ sahtedir; internete çıkmaz. Kişi bilgileri uydurmadır.
"""

from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app import okuma_isi, saat
from app.modeller import AkademikTakvim, Bildirim, Kullanici
from app.okuma.alanlar import EK1
from app.okuma.sahte import SahteOkuyucu, beklenenden_cevap
from tests.test_basvuru import (  # noqa: F401
    FORMLAR, ORNEKLER, _form, _hazirlik, basvur, detay, engelleyen_maddeler, istemci_ac, okuyucu, onayla_gonder,
    ornek_basvuru, yukle_dosya,
)
from tests.test_basvuru_formu import DONEM_ICI, EK1A, FORM_10, doldur, form_yukle, okul_yukle
from tests.test_hoca import gonderilmis, incelemeye_al, karar_ver
from tests.test_imza_kontrolu import TAM, SahteYZ, kontrol_et, madde
from tests.test_okul_belgeleri import MEZUN
from tests.test_staj_sonu import NOTLAR, VLOG, staj, teslim_al
from tests.test_staj_sonu import gonder as staj_sonu_gonder
from tests.test_staj_sonu import islem
from tests.test_staj_sonu import yukle as staj_sonu_yukle
from tests.test_talepler import IPTAL, karar, talep
from tests.test_toplu import _pdf, h  # noqa: F401


def basliklar(db, eposta):
    db.expire_all()
    return [b.baslik for b in db.scalars(select(Bildirim).join(Kullanici, Kullanici.id == Bildirim.kullanici_id)
                                          .where(Kullanici.eposta == eposta).order_by(Bildirim.id))]


def komisyon_onaylar(h, bid):  # noqa: F811
    cevap = karar_ver(h, bid, {"karar": "onayla"})
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


def staj_sonunu_tamamla(c, h, bid, gun_sayisi=20, dekont=False):  # noqa: F811
    """Öğrenci defter, vlog ve danışmanı verir; komisyon elden teslimi işaretler, notları yazar, stajı kabul eder."""
    assert staj_sonu_yukle(c, bid, icerik=_pdf(gun_sayisi + 1)).status_code == 201
    if dekont:
        assert staj_sonu_yukle(c, bid, "DEKONT", icerik=_pdf(1), ad="dekont.pdf").status_code == 201
    danisman_id = staj(c)["danismanlar"][0]["id"]
    assert c.put(f"/api/basvurular/{bid}/staj-sonu", json={"vlog_baglantisi": VLOG, "danisman_id": danisman_id}).status_code == 200
    cevap = staj_sonu_gonder(c, bid)
    assert cevap.status_code == 200, cevap.text
    teslim_al(h, bid)
    cevap = islem(h, bid, "sicil-notlari", notlar=NOTLAR)
    assert cevap.status_code == 200, cevap.text
    cevap = islem(h, bid, "sonuc", kabul_gun=gun_sayisi)
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


# --- 1. Yaz stajı: başvurudan staj sonuna ---------------------------------------------------------


def test_yaz_staji_basvurudan_danismana_bildirime(okuyucu, h, db):  # noqa: F811
    db.add(AkademikTakvim(akademik_yil="2027-2028", olay="guz_yariyili", baslangic=date(2027, 9, 27), bitis=date(2028, 1, 7)))
    db.commit()
    c, bid = gonderilmis("01", okuyucu)
    assert detay(c, bid)["durum"] == "komisyonda"
    komisyon_onaylar(h, bid)
    assert detay(c, bid)["durum"] == "onaylandi"
    assert any("onaylandı" in b.lower() for b in basliklar(db, "ogrenci1@ornek.test"))

    saat.bugunu_ayarla(date(2027, 8, 3))                     # staj 2 Ağustos'ta bitti
    assert staj(c)["son_teslim"] == "2027-10-27"            # güz başlangıcı + 30 gün
    staj_sonunu_tamamla(c, h, bid)
    assert detay(c, bid)["durum"] == "tamamlandi"
    assert basliklar(db, "danisman@ornek.test"), "danışmana bildirim gitmedi"


# --- 2-3. Dönem içi staj: dersi devam eden ve mezun durumda -----------------------------------------


@pytest.mark.parametrize("tarihler, belgeler", [(DONEM_ICI, ("PROGRAM", "TRANSKRIPT")), (MEZUN, ("TRANSKRIPT",))],
                         ids=["dersi_devam_eden", "mezun"])
def test_donem_ici_staj_komisyon_onayina_kadar(tarihler, belgeler, okuyucu, h):  # noqa: F811
    c, _, b = doldur(4, FORM_10, tarihler)
    bid = b["id"]
    assert [x["tur"] for x in b["okul_belgeleri"]] == list(belgeler)
    okul_yukle(c, bid, *belgeler)
    assert form_yukle(c, bid, (FORMLAR / EK1A).read_bytes()).status_code == 202
    okuma_isi.bekleyenleri_isle(okuyucu=okuyucu)
    d = detay(c, bid)
    assert d["durum"] == "onay_bekliyor", engelleyen_maddeler(d)
    assert onayla_gonder(c, bid).status_code == 200
    hoca = h.get(f"/api/hoca/basvurular/{bid}").json()
    assert "EK-1A" in hoca["belgeler"] and [o["tur"] for o in hoca["okul_belgeleri"]] == list(belgeler)
    komisyon_onaylar(h, bid)
    assert detay(c, bid)["durum"] == "onaylandi"


# --- 4. EK-2'li ücretli staj ------------------------------------------------------------------------


def test_ek2li_ucretli_staj_ek3_ve_dekont(okuyucu, h, db):  # noqa: F811
    c, bid = gonderilmis("02", okuyucu, ek2=True)
    ek3 = c.get(f"/api/basvurular/{bid}/ek3").json()
    assert ek3["ucretli"] and ek3["tamam"]
    komisyon_onaylar(h, bid)
    assert h.get("/api/hoca/toplu/ek3.xlsx").status_code == 200
    db.add(AkademikTakvim(akademik_yil="2027-2028", olay="guz_yariyili", baslangic=date(2027, 9, 27), bitis=date(2028, 1, 7)))
    db.commit()
    bitis = date.fromisoformat(detay(c, bid)["bitis"])
    saat.bugunu_ayarla(bitis + timedelta(days=1))
    assert "DEKONT" in {b["tur"] for b in staj(c)["belgeler"]}
    assert staj_sonu_gonder(c, bid).status_code in (409, 422)          # defter ve dekont yokken gönderilemez
    staj_sonunu_tamamla(c, h, bid, dekont=True)


# --- 5. Bayrama denk gelen tarih --------------------------------------------------------------------


def test_bayrama_denk_gelen_tarihler(okuyucu):  # noqa: F811
    saat.bugunu_ayarla(date(2027, 4, 1))
    c = istemci_ac(5)
    gunler = lambda g, **p: c.get("/api/takvim/staj-gunleri", params={"baslangic": g, **p}).json()  # noqa: E731
    # Kurban Bayramı (16-19 Mayıs 2027) dönem içi stajın içinde: bayram günleri sayılmaz, bitiş uzar
    sonuc = gunler("2027-05-10", staj_turu="donem_ici", gun=[0, 1, 2, 3, 4])
    metin = str(sonuc)
    assert "Kurban Bayramı" in metin, sonuc
    # Bayramın ilk günü başlangıç olamaz, gerekçeyle de
    saat.bugunu_ayarla(date(2027, 2, 1))
    cevap = basvur(c, date(2027, 3, 9), tur="donem_ici")
    assert cevap.status_code == 422, cevap.text


# --- 6. 10 günden az kala başvuru -------------------------------------------------------------------


def test_on_gunden_az_kala_basvuru_uyarilir_komisyon_gerekceyle_onaylar(okuyucu, h, db):  # noqa: F811
    c, bid = ornek_basvuru("01", okuyucu)                   # 5 Temmuz başlangıç; son gün 25 Haziran
    saat.bugunu_ayarla(date(2027, 6, 30))
    d = detay(c, bid)
    assert "en az 10 gün önce" in d["sure_uyarisi"]       # ekranda "Stajınız geçersiz sayılabilir" başlığıyla
    cevap = onayla_gonder(c, bid)
    assert cevap.status_code == 200, cevap.text
    hoca = h.get(f"/api/hoca/basvurular/{bid}").json()
    assert hoca.get("gec_basvuru") or hoca.get("sure_uyarisi"), "komisyon geç başvuruyu görmüyor"
    # Gerekçe yazmadan onaylanamaz, yazınca onaylanır ve kayda geçer
    incelemeye_al(h, bid)
    assert h.post(f"/api/hoca/basvurular/{bid}/karar", json={"karar": "onayla"}).status_code == 422
    cevap = h.post(f"/api/hoca/basvurular/{bid}/karar", json={"karar": "onayla", "gerekce": "İşyeri geç bildirdi."})
    assert cevap.status_code == 200, cevap.text


# --- 7. İncelemeye alınmış başvuruyu geri çekme ------------------------------------------------------


def test_incelemeye_alinan_basvuru_geri_cekilemez_once_cekilebilir(okuyucu, h):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    assert detay(c, bid)["geri_cekilebilir"]
    assert c.post(f"/api/basvurular/{bid}/geri-cek").status_code == 200
    assert detay(c, bid)["durum"] != "komisyonda"
    assert onayla_gonder(c, bid).status_code == 200
    assert incelemeye_al(h, bid).status_code == 200
    d = detay(c, bid)
    assert not d["geri_cekilebilir"]
    assert c.post(f"/api/basvurular/{bid}/geri-cek").status_code == 409


# --- 8. İmzasız form --------------------------------------------------------------------------------


def test_imzasiz_form_ogrenciyi_uyarir_komisyon_karar_verir(h, db):  # noqa: F811
    cevap = beklenenden_cevap(_form("01"), EK1)
    cevap["isaretler"]["ogrenci_imzasi"] = "yok"
    c, bid = ornek_basvuru("01", SahteOkuyucu(lambda belge, tanim: cevap if tanim is EK1 else None))
    d = detay(c, bid)
    imza_maddesi = [k for k in d["kontroller"] if "imza" in (k.get("mesaj") or k.get("baslik") or "").lower() and k["sonuc"] != "tamam"]
    assert imza_maddesi, "imzasız form fark edilmedi"
    # Yapay zekâ imza kontrolü de eksikliği söyler; reddetmez
    assert kontrol_et(SahteYZ({**TAM, "ogrenci_imzasi": madde("yok", "Öğrenci imza kutusu boş.")})) == 1
    ik = detay(c, bid)["belgeler"]["EK-1"]["imza_kontrolu"]
    assert ik["uyari"] is True and detay(c, bid)["durum"] not in ("reddedildi",)


# --- 9. Onaydan sonra iptal talebi ------------------------------------------------------------------


def test_iptal_talebi_komisyon_kabul_edince_staj_iptal(okuyucu, h, db):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    komisyon_onaylar(h, bid)
    cevap = talep(c, bid, IPTAL)
    assert cevap.status_code == 201, cevap.text
    assert detay(c, bid)["durum"] == "onaylandi"            # karar verilene kadar staj geçerli
    assert karar(h, bid, kabul=True).status_code == 200
    assert detay(c, bid)["durum"] == "iptal"


# --- 10. Defter teslimi ve düzeltme isteği ------------------------------------------------------------


def test_defter_duzeltme_istenir_yeniden_yuklenir_kabul_edilir(okuyucu, h, db):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    komisyon_onaylar(h, bid)
    saat.bugunu_ayarla(date(2027, 8, 3))
    assert staj_sonu_yukle(c, bid, icerik=_pdf(21)).status_code == 201
    danisman_id = staj(c)["danismanlar"][0]["id"]
    c.put(f"/api/basvurular/{bid}/staj-sonu", json={"vlog_baglantisi": VLOG, "danisman_id": danisman_id})
    assert staj_sonu_gonder(c, bid).status_code == 200
    cevap = islem(h, bid, "duzeltme", notu="12. günün sayfasında kaşe yok.")
    assert cevap.status_code == 200, cevap.text
    assert any("defter" in b.lower() or "düzeltme" in b.lower() for b in basliklar(db, "ogrenci1@ornek.test"))
    assert staj_sonu_yukle(c, bid, icerik=_pdf(21)).status_code == 201
    assert staj_sonu_gonder(c, bid).status_code == 200
    teslim_al(h, bid)
    assert islem(h, bid, "sicil-notlari", notlar=NOTLAR).status_code == 200
    assert islem(h, bid, "sonuc", kabul_gun=20).status_code == 200
    assert detay(c, bid)["durum"] == "tamamlandi"


# --- 11. Soru-cevap -----------------------------------------------------------------------------------


def test_soru_cevap_ogrenciden_komisyona_herkese_acik_listeye(h, db):  # noqa: F811
    c = istemci_ac(3)
    soru = c.post("/api/soru-cevap/sorular", json={"metin": "Staj defterini kaç punto yazmalıyım?"})
    assert soru.status_code == 200, soru.text
    assert soru.json()["tur"] == "komisyonda"               # yapay zekâ kapalı: komisyona gider
    bekleyen = h.get("/api/hoca/soru-cevap", params={"durum": "bekleyen"}).json()["sorular"]
    sid = next(x["id"] for x in bekleyen if "punto" in x["soru"])
    assert "ogrenci3" not in str(bekleyen) and "@" not in str(bekleyen)
    assert h.post(f"/api/hoca/soru-cevap/{sid}/cevap", json={"cevap": "12 punto.", "yayinla": True}).status_code == 200
    assert any("cevap" in b.lower() for b in basliklar(db, "ogrenci3@ornek.test"))
    liste = istemci_ac(4).get("/api/soru-cevap", params={"ara": "punto"}).json()
    assert any(x["cevap"] == "12 punto." for x in liste) and "@" not in str(liste)

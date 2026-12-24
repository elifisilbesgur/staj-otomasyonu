"""Staj sonu: teslim süresi, defter, elden teslimler, sicil fişi, düzeltme ve sonuç (app.staj_sonu, app.hatirlatma)."""

from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app import ayarlar, hatirlatma, saat, staj_sonu
from app.modeller import AkademikTakvim, Basvuru, Bildirim, IslemKaydi, Kullanici
from tests.test_basvuru import _hazirlik, istemci_ac, okuyucu  # noqa: F401
from tests.test_hoca import buro, danisman
from tests.test_talepler import IPTAL, basliklar, karar, talep
from tests.test_toplu import _pdf, durum, h, onaylanmis  # noqa: F401

VLOG = "https://www.youtube.com/watch?v=uydurma"
NOTLAR = dict.fromkeys(staj_sonu.SICIL_BASLIKLARI, "A")
GUZ = date(2027, 9, 27)
BITIS = date(2027, 8, 2)                       # 01 numaralı örnek: 5 Temmuz - 2 Ağustos


def staj(c):
    return c.get("/api/staj-sonu").json()[0]


def yukle(c, bid, tur="DEFTER", icerik=None, ad="defter.pdf"):
    return c.post(f"/api/basvurular/{bid}/staj-sonu/belgeler/{tur}", files={"dosya": (ad, _pdf(21) if icerik is None else icerik)})


def bilgi(c, bid, vlog=VLOG, danisman_id=...):
    if danisman_id is ...:
        danisman_id = staj(c)["danismanlar"][0]["id"]
    return c.put(f"/api/basvurular/{bid}/staj-sonu", json={"vlog_baglantisi": vlog, "danisman_id": danisman_id})


def gonder(c, bid):
    return c.post(f"/api/basvurular/{bid}/staj-sonu/gonder")


def islem(h, bid, uc, **veri):  # noqa: F811
    return h.post(f"/api/hoca/basvurular/{bid}/staj-sonu/{uc}", json=veri)


def teslim_al(h, bid, *neler):  # noqa: F811
    for ne in neler or ("basvuru_belgesi", "sicil_fisi"):
        cevap = islem(h, bid, "elden-teslim", ne=ne, alindi=True)
        assert cevap.status_code == 200, cevap.text


@pytest.fixture
def biten(h, okuyucu, db):  # noqa: F811
    """Stajı bitmiş, onaylı başvuru; güz yarıyılının başlangıcı girilmiş."""
    db.add(AkademikTakvim(akademik_yil="2027-2028", olay="guz_yariyili", baslangic=GUZ, bitis=date(2028, 1, 7)))
    db.commit()
    c, bid = onaylanmis("01", okuyucu, h)
    saat.bugunu_ayarla(BITIS + timedelta(days=1))
    return c, bid


@pytest.fixture
def gonderilmis(biten):
    c, bid = biten
    assert yukle(c, bid).status_code == 201 and bilgi(c, bid).status_code == 200
    cevap = gonder(c, bid)
    assert cevap.status_code == 200, cevap.text
    return c, bid


# --- süre --------------------------------------------------------------------------------


def test_yaz_stajinda_sure_guz_yariyilindan_sayilir(biten):
    c, _ = biten
    s = staj(c)
    assert s["son_teslim"] == "2027-10-27" and "güz yarıyılı" in s["teslim_kurali"]


def test_guz_girilmediyse_gun_yazilmaz(h, okuyucu):  # noqa: F811
    c, _ = onaylanmis("01", okuyucu, h)
    assert staj(c)["son_teslim"] is None and "30 gündür" in staj(c)["teslim_kurali"]


def test_donem_ici_stajda_sure_bitisten_sayilir(biten, db):
    _, bid = biten
    b = db.get(Basvuru, bid)
    b.staj_turu = "donem_ici"
    assert staj_sonu.son_teslim(db, b) == BITIS + timedelta(days=30)


def test_guz_panelden_girilir(h, db, okuyucu):  # noqa: F811
    c, bid = onaylanmis("01", okuyucu, h)
    donem_id = db.get(Basvuru, bid).donem_id
    cevap = h.post("/api/yonetim/kaydet", json={"donem_id": donem_id,
        "tur": "takvim", "anahtar": "sonraki_guz_yariyili", "deger": {"baslangic": "2027-09-20", "bitis": "2027-12-31"}})
    assert cevap.status_code == 200, cevap.text
    assert staj(c)["son_teslim"] == "2027-10-20"
    assert db.scalar(select(AkademikTakvim.akademik_yil).where(AkademikTakvim.olay == "guz_yariyili")) == "2027-2028"


# --- öğrencinin teslimi ---------------------------------------------------------------------


def test_staj_bitmeden_yuklenmez(h, okuyucu):  # noqa: F811
    c, bid = onaylanmis("01", okuyucu, h)
    assert yukle(c, bid).status_code == 409 and not staj(c)["yuklenebilir"]
    saat.bugunu_ayarla(BITIS)                              # son gün yüklenir ama gönderilmez
    assert yukle(c, bid).status_code == 201 and bilgi(c, bid).status_code == 200
    assert gonder(c, bid).status_code == 409


def test_staj_bitince_teslim_asamasina_gecer(biten, db):
    c, bid = biten
    s = staj(c)
    assert s["durum"] == "belgeler_bekleniyor" and s["yuklenebilir"] and not s["gonderilebilir"]
    assert basliklar(db, "ogrenci1@ornek.test")[-1] == "Stajın bitti, belgelerini teslim et"
    staj(c)
    assert basliklar(db, "ogrenci1@ornek.test").count("Stajın bitti, belgelerini teslim et") == 1


def test_eksik_varken_gonderilemez(biten):
    c, bid = biten
    cevap = gonder(c, bid)
    assert cevap.status_code == 422
    for parca in ("defteri", "Vlog", "Danışman"):
        assert parca in cevap.json()["detail"]["mesaj"]


@pytest.mark.parametrize("icerik, kod", [(b"\x89PNG\r\n\x1a\nresim", 415), (b"metin", 415), (b"%PDF-bozuk", 422), (b"", 422)])
def test_defter_tek_pdf_olmali(biten, icerik, kod):
    c, bid = biten
    assert yukle(c, bid, icerik=icerik).status_code == kod


def test_defter_dosya_siniri_ayri(biten, db):
    c, bid = biten
    ayarlar.degistir(db, db.get(Basvuru, bid).donem_id, "en_buyuk_defter_mb", degistiren_id=None, yeni_deger=0.0001)
    db.commit()
    assert yukle(c, bid).status_code == 413


def test_her_gune_bir_sayfa_gerekir(biten):
    c, bid = biten
    yukle(c, bid, icerik=_pdf(19))
    bilgi(c, bid)
    cevap = gonder(c, bid)
    assert cevap.status_code == 422 and "19 sayfa" in cevap.json()["detail"]["mesaj"]
    yukle(c, bid, icerik=_pdf(20))
    assert gonder(c, bid).status_code == 200


@pytest.mark.parametrize("adres", ["youtube.com/x", "javascript:alert(1)", "ftp://a.com/x", "https://", "https://a b.com", "https://kisi@a.com/"])
def test_vlog_baglantisi_denetlenir(biten, adres):
    c, bid = biten
    assert bilgi(c, bid, vlog=adres).status_code == 422


def test_danisman_listeden_secilir(biten, db):
    c, bid = biten
    baskan_id = db.scalar(select(Kullanici.id).where(Kullanici.eposta == "baskan@ornek.test"))
    assert bilgi(c, bid, danisman_id=baskan_id).status_code == 422


def test_vlog_kapaliysa_istenmez(biten, db):
    c, bid = biten
    ayarlar.degistir(db, db.get(Basvuru, bid).donem_id, "vlog", degistiren_id=None, yeni_acik=False)
    db.commit()
    yukle(c, bid)
    bilgi(c, bid, vlog=None)
    assert gonder(c, bid).status_code == 200 and not staj(c)["vlog_isteniyor"]


def test_ek2li_stajda_dekont_istenir(h, okuyucu):  # noqa: F811
    c, bid = onaylanmis("02", okuyucu, h)
    saat.bugunu_ayarla(date(2027, 9, 1))
    assert [b["tur"] for b in staj(c)["belgeler"]] == ["DEFTER", "DEKONT"]
    yukle(c, bid)
    bilgi(c, bid)
    assert "dekont" in gonder(c, bid).json()["detail"]["mesaj"]
    assert yukle(c, bid, "DEKONT", b"\x89PNG\r\n\x1a\nresim", "dekont.png").status_code == 201
    assert gonder(c, bid).status_code == 200


def test_ucretsiz_stajda_dekont_yuklenmez(biten):
    c, bid = biten
    assert yukle(c, bid, "DEKONT").status_code == 422 and yukle(c, bid, "SICIL").status_code == 404


def test_gonderince_kilitlenir_komisyona_bildirilir(gonderilmis, db):
    c, bid = gonderilmis
    assert durum(db, bid) == "degerlendirmede"
    assert yukle(c, bid).status_code == 409 and bilgi(c, bid).status_code == 409 and gonder(c, bid).status_code == 409
    assert basliklar(db, "uye@ornek.test")[-1] == "Staj defteri geldi"


def test_baskasi_erisemez(gonderilmis, h):  # noqa: F811
    _, bid = gonderilmis
    baska = istemci_ac(2)
    assert baska.get("/api/staj-sonu").json() == []
    assert yukle(baska, bid).status_code == 404 and gonder(baska, bid).status_code == 404
    assert h.get("/api/staj-sonu").status_code == 403
    for c in (baska, danisman(), buro()):
        for uc, veri in (("elden-teslim", {"ne": "sicil_fisi", "alindi": True}), ("sonuc", {"kabul_gun": 20}),
                         ("duzeltme", {"notu": "x"}), ("sicil-notlari", {"notlar": NOTLAR})):
            assert islem(c, bid, uc, **veri).status_code == 403


# --- komisyon --------------------------------------------------------------------------------


def test_defter_yuklenmeden_sicil_fisi_alinmaz(biten, h):  # noqa: F811
    c, bid = biten
    staj(c)
    assert islem(h, bid, "elden-teslim", ne="sicil_fisi", alindi=True).status_code == 409
    teslim_al(h, bid, "basvuru_belgesi")
    yukle(c, bid)
    teslim_al(h, bid, "sicil_fisi")
    assert [e["gun"] for e in staj(c)["elden"]] == ["2027-08-03", "2027-08-03"]


def test_teslim_isareti_geri_alinir(gonderilmis, h, db):  # noqa: F811
    c, bid = gonderilmis
    teslim_al(h, bid)
    islem(h, bid, "elden-teslim", ne="sicil_fisi", alindi=False)
    assert staj(c)["elden"][1]["gun"] is None
    kayit = db.scalars(select(IslemKaydi).where(IslemKaydi.islem == "elden_teslim")).all()
    assert len(kayit) == 3 and kayit[0].kullanici_id


def test_fiziksel_defter_yalnizca_istenince(gonderilmis, h, db):  # noqa: F811
    c, bid = gonderilmis
    assert islem(h, bid, "elden-teslim", ne="defter", alindi=True).status_code == 422
    assert islem(h, bid, "defter-iste", notu="Sayfalar okunmuyor.").status_code == 200
    assert "defter" in [e["ne"] for e in staj(c)["elden"]]
    assert basliklar(db, "ogrenci1@ornek.test")[-1] == "Komisyon defterinin kendisini istiyor"
    teslim_al(h, bid)
    islem(h, bid, "sicil-notlari", notlar=NOTLAR)
    assert islem(h, bid, "sonuc", kabul_gun=20).status_code == 409
    teslim_al(h, bid, "defter")
    assert islem(h, bid, "sonuc", kabul_gun=20).status_code == 200


def test_duzeltme_istenir_ogrenci_yeniden_gonderir(gonderilmis, h, db):  # noqa: F811
    c, bid = gonderilmis
    assert islem(h, bid, "duzeltme", notu="  ").status_code == 422
    assert islem(h, bid, "duzeltme", notu="7. sayfa kaşesiz.").status_code == 200
    s = staj(c)
    assert s["durum"] == "belgeler_bekleniyor" and s["duzeltme_notu"] == "7. sayfa kaşesiz." and s["yuklenebilir"]
    assert "kaşesiz" not in db.scalars(select(Bildirim.metin).order_by(Bildirim.id.desc())).first()
    saat.bugunu_ayarla(date(2027, 11, 5))                  # süre ilk gönderime göre ölçülür
    assert yukle(c, bid).status_code == 201 and gonder(c, bid).status_code == 200
    assert staj(c)["duzeltme_notu"] is None and basliklar(db, "uye@ornek.test")[-1] == "Düzeltilen defter geldi"
    assert not [u for u in h.get(f"/api/hoca/basvurular/{bid}").json()["staj_sonu"]["uyarilar"] if "geç" in u]


def test_gec_teslim_isaretlenir_durdurulmaz(biten, h):  # noqa: F811
    c, bid = biten
    saat.bugunu_ayarla(date(2027, 10, 30))
    yukle(c, bid)
    bilgi(c, bid)
    assert gonder(c, bid).status_code == 200
    uyarilar = h.get(f"/api/hoca/basvurular/{bid}").json()["staj_sonu"]["uyarilar"]
    assert any("3 gün geç" in u for u in uyarilar)


def test_sicil_notlari_ve_ortalama(gonderilmis, h):  # noqa: F811
    _, bid = gonderilmis
    assert islem(h, bid, "sicil-notlari", notlar=NOTLAR).status_code == 409      # zarf teslim alınmadı
    teslim_al(h, bid)
    assert islem(h, bid, "sicil-notlari", notlar={"devam": "E"}).status_code == 422
    assert islem(h, bid, "sicil-notlari", notlar={"baska": "A"}).status_code == 422
    v = islem(h, bid, "sicil-notlari", notlar={**NOTLAR, "grup": "D", "gelisim": "C"}).json()["staj_sonu"]
    assert v["ortalama"] == 3.0 and any("D (Başarısız)" in u for u in v["uyarilar"])
    v = islem(h, bid, "sicil-notlari", notlar={**dict.fromkeys(NOTLAR, "D"), "devam": "C"}).json()["staj_sonu"]
    assert any("ortalaması 1,2; geçme sınırı 2" in u for u in v["uyarilar"])


def test_sicil_fisi_gizli(gonderilmis, h):  # noqa: F811
    c, bid = gonderilmis
    teslim_al(h, bid)
    islem(h, bid, "sicil-notlari", notlar=NOTLAR)
    cevap = h.post(f"/api/hoca/basvurular/{bid}/staj-sonu/sicil-fisi", files={"dosya": ("fis.pdf", _pdf(1))})
    belge = cevap.json()["staj_sonu"]["sicil_belgesi"]["id"]
    assert h.get(f"/api/belgeler/{belge}/dosya").status_code == 200
    assert c.get(f"/api/belgeler/{belge}/dosya").status_code == 404 and c.get(f"/api/belgeler/{belge}").status_code == 404
    assert "sicil_basliklari" not in staj(c) and "ortalama" not in staj(c)
    for k in (danisman(), buro()):
        v = k.get(f"/api/hoca/basvurular/{bid}").json()["staj_sonu"]
        assert "sicil_basliklari" not in v and v["vlog_baglantisi"] is None
        assert k.get(f"/api/belgeler/{belge}/dosya").status_code == 403


def test_basarili_staj_danismana_bildirilir(gonderilmis, h, db):  # noqa: F811
    c, bid = gonderilmis
    cevap = islem(h, bid, "sonuc", kabul_gun=20)
    assert cevap.status_code == 409 and "beş not" in cevap.text and "başvuru belgesi" in cevap.text
    teslim_al(h, bid)
    islem(h, bid, "sicil-notlari", notlar=NOTLAR)
    assert islem(h, bid, "sonuc", kabul_gun=20).status_code == 200
    assert durum(db, bid) == "tamamlandi" and staj(c)["sonuc"]["basarili"]
    assert basliklar(db, "ogrenci1@ornek.test")[-1] == "Stajın kabul edildi"
    assert basliklar(db, "danisman@ornek.test") == ["Staj başarılı, OBS'ye işlenecek"]
    assert islem(h, bid, "sonuc", kabul_gun=20).status_code == 409


@pytest.mark.parametrize("gun, baslik", [(12, "Stajının bir bölümü kabul edilmedi"), (0, "Stajın kabul edilmedi")])
def test_kabul_edilmeyen_gunler(gonderilmis, h, db, gun, baslik):  # noqa: F811
    c, bid = gonderilmis
    assert islem(h, bid, "sonuc", kabul_gun=gun).status_code == 422              # neden zorunlu
    assert islem(h, bid, "sonuc", kabul_gun=21).status_code == 422
    assert islem(h, bid, "sonuc", kabul_gun=gun, notu="Defterde eksik günler var.").status_code == 200
    s = staj(c)["sonuc"]
    assert not s["basarili"] and s["red_gun"] == 20 - gun and s["notu"] and durum(db, bid) == "basarisiz"
    assert basliklar(db, "ogrenci1@ornek.test")[-1] == baslik and basliklar(db, "danisman@ornek.test") == []


def test_sonuc_geri_alinir(gonderilmis, h, db):  # noqa: F811
    c, bid = gonderilmis
    teslim_al(h, bid)
    islem(h, bid, "sicil-notlari", notlar=NOTLAR)
    islem(h, bid, "sonuc", kabul_gun=20)
    assert islem(h, bid, "sonuc-geri-al", notu="").status_code == 422
    assert islem(h, bid, "sonuc-geri-al", notu="Yanlış öğrenci.").status_code == 200
    assert durum(db, bid) == "degerlendirmede" and staj(c)["sonuc"] is None
    assert basliklar(db, "danisman@ornek.test")[-1] == "Staj sonucu geri alındı"


def test_danismani_kapanan_ogrencinin_sonucu_komisyona_duser(gonderilmis, h, db):  # noqa: F811
    _, bid = gonderilmis
    db.scalar(select(Kullanici).where(Kullanici.eposta == "danisman@ornek.test")).aktif = False
    db.commit()
    teslim_al(h, bid)
    islem(h, bid, "sicil-notlari", notlar=NOTLAR)
    islem(h, bid, "sonuc", kabul_gun=20)
    assert basliklar(db, "uye@ornek.test")[-1] == "Danışmana bildirilemedi"


def test_sekmeler(gonderilmis, h, db):  # noqa: F811
    _, bid = gonderilmis
    assert [b["id"] for b in h.get("/api/hoca/basvurular?sekme=degerlendirme").json()["basvurular"]] == [bid]
    islem(h, bid, "sonuc", kabul_gun=0, notu="Defter boş.")
    assert [b["id"] for b in h.get("/api/hoca/basvurular?sekme=biten").json()["basvurular"]] == [bid]


def test_defter_sablonlari_girissiz_iner(istemci):
    for tur in ("DEFTER-KAPAGI", "DEFTER-SAYFASI"):
        assert istemci.get(f"/api/bos-formlar/{tur}").content[:2] == b"PK"


# --- hatırlatmalar ---------------------------------------------------------------------------


def gunde(db, gun):
    saat.bugunu_ayarla(gun)
    hatirlatma.calistir(db)
    db.commit()


def test_teslim_hatirlatmalari(biten, db):
    _, bid = biten
    gunde(db, BITIS + timedelta(days=1))
    assert durum(db, bid) == "belgeler_bekleniyor"
    once = len(basliklar(db, "ogrenci1@ornek.test"))
    for gun in (date(2027, 10, 16), date(2027, 10, 17), date(2027, 10, 18), date(2027, 10, 24), date(2027, 10, 26),
                date(2027, 10, 27), date(2027, 10, 28), date(2027, 10, 29)):
        gunde(db, gun)
        gunde(db, gun)
    assert basliklar(db, "ogrenci1@ornek.test")[once:] == [
        "Teslim için 10 gün kaldı", "Teslim için 3 gün kaldı", "Teslim için 1 gün kaldı", "Teslim süresi geçti"]


def test_teslim_tamamsa_hatirlatilmaz(gonderilmis, h, db):  # noqa: F811
    _, bid = gonderilmis
    teslim_al(h, bid)
    once = basliklar(db, "ogrenci1@ornek.test")
    gunde(db, date(2027, 10, 26))
    assert basliklar(db, "ogrenci1@ornek.test") == once


def test_bekleyen_iptal_talebi_varken_teslime_gecmez(h, okuyucu, db):  # noqa: F811
    c, bid = onaylanmis("01", okuyucu, h)
    saat.bugunu_ayarla(BITIS)
    assert talep(c, bid, IPTAL).status_code == 201
    gunde(db, BITIS + timedelta(days=1))
    assert durum(db, bid) == "onaylandi" and staj(c)["talep_bekliyor"] and not staj(c)["yuklenebilir"]
    assert karar(h, bid).status_code == 200 and durum(db, bid) == "iptal"
    assert c.get("/api/staj-sonu").json() == []


def test_sgk_kaydi_hatirlatilir(h, okuyucu, db):  # noqa: F811
    onaylanmis("01", okuyucu, h)
    gunde(db, date(2027, 7, 1))
    assert "SGK kaydını kontrol et" not in basliklar(db, "ogrenci1@ornek.test")
    gunde(db, date(2027, 7, 2))
    gunde(db, date(2027, 7, 3))
    assert basliklar(db, "ogrenci1@ornek.test").count("SGK kaydını kontrol et") == 1


def test_onay_gelmeyince_hatirlatilir(okuyucu, db):  # noqa: F811
    from tests.test_hoca import gonderilmis as gonder_
    gonder_("01", okuyucu)
    gunde(db, date(2027, 6, 24))
    assert basliklar(db, "ogrenci1@ornek.test") == []
    gunde(db, date(2027, 6, 25))
    gunde(db, date(2027, 6, 26))
    assert basliklar(db, "ogrenci1@ornek.test") == ["Başvurun henüz onaylanmadı"]


def test_taslak_icin_son_gun_hatirlatilir(db):
    from tests.test_basvuru import basvur
    basvur(istemci_ac(1), date(2027, 7, 5))
    for gun in (21, 22, 23, 25, 26, 28):                     # son gün 25 Haziran
        gunde(db, date(2027, 6, gun))
    assert basliklar(db, "ogrenci1@ornek.test") == ["Başvurunu göndermeyi unutma"] * 2


def test_duzeltme_uc_kez_hatirlatilir_sonra_komisyona(okuyucu, h, db, monkeypatch):  # noqa: F811
    from tests.test_hoca import gonderilmis as gonder_, karar_ver
    _, bid = gonder_("01", okuyucu)
    karar_ver(h, bid, {"karar": "duzeltme", "kisimlar": ["form"], "gerekce": "Kaşe okunmuyor."})
    bas, gercek = basliklar(db, "ogrenci1@ornek.test"), saat.simdi()
    for gun in range(1, 14):
        monkeypatch.setattr(saat, "simdi", lambda gun=gun: gercek + timedelta(days=gun, minutes=gun))
        hatirlatma.calistir(db)
        db.commit()
    assert basliklar(db, "ogrenci1@ornek.test")[len(bas):] == ["Başvurun düzeltilmeyi bekliyor"] * 3
    assert basliklar(db, "uye@ornek.test").count("Öğrenci düzeltmeyi yapmadı") == 1



def test_basvuru_formu_acilinca_teslim_asamasina_gecer(h, okuyucu):  # noqa: F811
    """Öğrenci ana sayfasını açınca da stajı biten başvuru teslim aşamasına geçer."""
    c, _ = onaylanmis("01", okuyucu, h)
    saat.bugunu_ayarla(BITIS + timedelta(days=1))
    cevap = c.get("/api/basvuru-formu").json()["basvuru"]
    assert cevap["durum"] == "belgeler_bekleniyor" and cevap["durum_metni"] == "Belgeler bekleniyor"

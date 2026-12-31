"""Adım adım başvuru (hocanın 5. isteği): taslak, adımlar, EK-2 seçimi, dönem içi staj, dolu form, tek PDF."""

import io
import json
from datetime import date

import pytest
from docx import Document
from fastapi.testclient import TestClient
from pypdf import PdfReader, PdfWriter
from sqlalchemy import select, text

from app import belge_dosyasi, giris, okuma_isi, saat
from app.baslangic_verisi import yukle
from app.form_alanlari import MUHENDIS_YOK, adim_durumu
from app.modeller import BasvuruFormu, IslemKaydi, Kullanici
from app.okuma.sahte import SahteOkuyucu, beklenenden_cevap, ornek_form_cevaplayici

from .test_basvuru import FORMLAR, detay, engelleyen_maddeler, istemci_ac, onayla_gonder, yukle_dosya
from .test_hoca import karar_ver

pytestmark = pytest.mark.skipif(not (FORMLAR / "beklenen.json").exists(), reason="ornek_formlar bağlı değil")

EK1A = "EK-1A_10_donem_ici.pdf"
TEK_PDF = "EK-1_ve_EK-2_02_tek_pdf.pdf"
IBAN = "TR849999900000000000012345"

# EK-1_02 ve EK-2_02 örneklerinde yazanlar
FORM_02 = {
    "bilgiler": {"tc_kimlik_no": "10000072662", "dogum_tarihi": "2004-11-02", "telefon": "0555 000 00 02",
                 "onceki_staj_var": False},
    "isyeri": {"yurt_disi": False, "isyeri_adi": "Körfez Uydurma Bilişim A.Ş.", "faaliyet_alani": "Mobil uygulama",
               "isyeri_telefon": "0266 000 00 11", "faks": "0266 000 01 11", "isyeri_eposta": "bilgi@firma2.test",
               "isyeri_adresi": "Deneme Cad. No:12 Balıkesir", "calisan_sayisi": "32", "sorumlu_muhendis_var": True,
               "muhendis_sayisi": "6", "muhendis_alanlari": "Yazılım", "sorumlu_muhendis_ad": "Tolga Uydurur",
               "sorumlu_muhendis_unvan": "Yazılım Mühendisi", "ucret_alacak": True, "devlet_katkisi": True,
               "ucret": "15000", "vergi_no": "0000000027", "vergi_dairesi": "Örnek",
               "sgk_no": "26201010100000010100100000", "banka_sube": "Uydurma Bank / Örnek Şubesi", "iban": IBAN},
    "yetkili": {"yetkili_ad": "Selda Denemez", "yetkili_unvan": "İK Müdürü", "yetkili_eposta": "yetkili@firma2.test",
                "yetkili_telefon": "0266 000 00 11"},
}
# EK-1A_10 örneğinde yazanlar
FORM_10 = {
    "bilgiler": {"tc_kimlik_no": "10000075250", "dogum_tarihi": "2005-02-09", "telefon": "0555 000 00 04",
                 "onceki_staj_var": False},
    "isyeri": {"isyeri_adi": "Zeytin Dalı Yazılım A.Ş.", "faaliyet_alani": "Web yazılımı",
               "isyeri_telefon": "0266 000 00 14", "isyeri_eposta": "bilgi@firma4.test",
               "isyeri_adresi": "Uydurma Mah. Deneme Sok. No:4 Balıkesir", "calisan_sayisi": "18",
               "sorumlu_muhendis_var": True, "muhendis_sayisi": "4", "muhendis_alanlari": "Bilgisayar, Yazılım",
               "sorumlu_muhendis_ad": "Tolga Uydurur", "sorumlu_muhendis_unvan": "Bilgisayar Mühendisi"},
    "yetkili": {"yetkili_ad": "Selda Denemez", "yetkili_unvan": "Yazılım Müdürü",
                "yetkili_eposta": "yetkili@firma4.test", "yetkili_telefon": "0266 000 00 14"},
}
YAZ_02 = {"staj_turu": "yaz", "baslangic": "2027-07-12", "cumartesi": True}
DONEM_ICI = {"staj_turu": "donem_ici", "baslangic": "2027-06-14", "isaretli_gunler": [0, 1, 2],
             "ders_durumu": "devam", "ders_gunleri": [3, 4], "ders_beyani": True}


@pytest.fixture(autouse=True)
def _hazirlik(db, tmp_path, monkeypatch):
    yukle(db)
    db.commit()
    saat.bugunu_ayarla(date(2027, 6, 1))
    monkeypatch.setattr(belge_dosyasi, "kok", lambda: tmp_path)
    monkeypatch.setattr(giris.secrets, "randbelow", lambda _: 123456)


@pytest.fixture
def okuyucu():
    return SahteOkuyucu(ornek_form_cevaplayici(FORMLAR))


def baslat(c) -> int:
    cevap = c.post("/api/basvuru-formu")
    assert cevap.status_code == 201, cevap.text
    return cevap.json()["form"]["id"]


def adim(c, fid, ad, bilgiler):
    return c.put(f"/api/basvuru-formu/{fid}/{ad}", json=bilgiler)


def adim_bilgisi(cevap, ad) -> dict:
    return next(a for a in cevap.json()["form"]["adimlar"] if a["adim"] == ad)


def doldur(n: int, form: dict, tarihler: dict | None):
    c = istemci_ac(n)
    fid = baslat(c)
    for ad, bilgiler in form.items():
        cevap = adim(c, fid, ad, bilgiler)
        assert cevap.status_code == 200, cevap.text
        assert adim_bilgisi(cevap, ad)["tamam"], cevap.json()["form"]["adimlar"]
    if tarihler is None:
        return c, fid, None
    cevap = adim(c, fid, "tarihler", tarihler)
    assert cevap.status_code == 200, cevap.text
    return c, fid, cevap.json()["basvuru"]


def form_yukle(c, bid, icerik: bytes):
    return c.post(f"/api/basvurular/{bid}/imzali-form", files={"dosya": ("tarama.pdf", icerik, "application/pdf")})


def okul_yukle(c, bid, *turler):
    for tur in turler:
        cevap = c.post(f"/api/basvurular/{bid}/belgeler/{tur}", files={"dosya": ("okul.pdf", b"%PDF-1.4 uydurma", "application/pdf")})
        assert cevap.status_code == 202, cevap.text


# --- taslak ---------------------------------------------------------------------------


def test_taslak_yarim_kaydedilir_ve_kaldigi_yerden_devam_edilir():
    c = istemci_ac(2)
    assert c.get("/api/basvuru-formu").json() == {"form": None, "basvuru": None, "yeni_baslatabilir": True}
    fid = baslat(c)
    # Yarım ve sıra atlanarak yazılan bilgi de saklanır.
    cevap = adim(c, fid, "yetkili", {"yetkili_ad": "Selda Denemez", "yetkili_eposta": "yarım"})
    assert cevap.status_code == 200
    d = adim_bilgisi(cevap, "yetkili")
    assert not d["tamam"] and "yetkili_eposta" in d["hatalar"]
    assert [e["alan"] for e in d["eksikler"]] == ["yetkili_unvan", "yetkili_telefon"]
    # Yeniden girince aynı taslak gelir; ikinci kez başlatmak yeni taslak açmaz.
    yeni_giris = TestClient(c.app, cookies=c.cookies)
    form = yeni_giris.get("/api/basvuru-formu").json()["form"]
    assert form["id"] == fid and form["bilgiler"]["yetkili_ad"] == "Selda Denemez"
    assert form["bilgiler"]["telefon"] == "0555 000 00 02"             # hesaptaki telefon hazır gelir
    assert baslat(yeni_giris) == fid


def test_taslagi_hoca_listesinde_ve_baska_ogrencide_gorunmez():
    c, fid, _ = doldur(2, FORM_02, None)
    baska = istemci_ac(1)
    assert adim(baska, fid, "yetkili", {"yetkili_ad": "Kötü Niyet"}).status_code == 404
    assert adim(baska, fid, "tarihler", YAZ_02).status_code == 404
    assert baska.get(f"/api/basvuru-formu/{fid}/resmi-form/EK-1").status_code == 404
    hoca = istemci_ac(eposta="uye@ornek.test")
    assert hoca.get("/api/hoca/basvurular", params={"sekme": "hepsi"}).json()["basvurular"] == []
    assert hoca.get("/api/basvuru-formu").status_code == 403


def test_tc_ve_iban_sifreli_saklanir_gizli_gelir(db):
    c, fid, _ = doldur(2, FORM_02, None)
    ham = db.scalar(text("SELECT bilgiler::text FROM basvuru_formlari"))
    assert "10000072662" not in ham and IBAN not in ham
    bilgiler = c.get("/api/basvuru-formu").json()["form"]["bilgiler"]
    assert "10000072662" not in bilgiler["tc_kimlik_no"] and bilgiler["iban"].endswith("2345")
    # Gizli gelen değer aynen dönerse numara değişmez; yarım gizli değer kabul edilmez.
    assert adim(c, fid, "bilgiler", {"tc_kimlik_no": bilgiler["tc_kimlik_no"]}).status_code == 200
    assert db.scalar(select(BasvuruFormu)).bilgiler["tc_kimlik_no"] == "10000072662"
    assert adim(c, fid, "bilgiler", {"tc_kimlik_no": bilgiler["tc_kimlik_no"] + "9"}).status_code == 422


def test_bilinmeyen_alan_ve_adim_reddedilir():
    c = istemci_ac(2)
    fid = baslat(c)
    assert adim(c, fid, "bilgiler", {"iban": IBAN}).status_code == 422
    assert adim(c, fid, "olmayan", {}).status_code == 404
    assert adim(c, fid, "isyeri", {"ucret_alacak": "belki"}).status_code == 422


# --- alan kuralları -------------------------------------------------------------------


@pytest.mark.parametrize("ad, degisen, hatali", [
    ("bilgiler", {"tc_kimlik_no": "10000072663"}, "tc_kimlik_no"),
    ("bilgiler", {"dogum_tarihi": "2027-06-02"}, "dogum_tarihi"),
    ("bilgiler", {"telefon": "0266 000 00 11"}, "telefon"),
    ("isyeri", {"isyeri_telefon": "1234"}, "isyeri_telefon"),
    ("isyeri", {"calisan_sayisi": "0"}, "calisan_sayisi"),
    ("isyeri", {"iban": "TR849999900000000000012346"}, "iban"),
    ("isyeri", {"vergi_no": "0000000028"}, "vergi_no"),
    ("isyeri", {"sgk_no": "123"}, "sgk_no"),
    ("isyeri", {"ucret": "sıfır"}, "ucret"),
    ("yetkili", {"yetkili_eposta": "yetkili@"}, "yetkili_eposta"),
])
def test_yanlis_bilgi_adimi_tamamlatmaz(ad, degisen, hatali):
    d = adim_durumu({**FORM_02["bilgiler"], **FORM_02["isyeri"], **FORM_02["yetkili"], **degisen}, ad)
    assert list(d.hatalar) == [hatali] and not d.tamam


def test_sorumlu_muhendis_yoksa_devam_edilemez():
    c, fid, _ = doldur(2, FORM_02, None)
    cevap = adim(c, fid, "isyeri", {"sorumlu_muhendis_var": False})
    assert adim_bilgisi(cevap, "isyeri")["hatalar"] == {"sorumlu_muhendis_var": MUHENDIS_YOK}
    adim(c, fid, "tarihler", YAZ_02)
    indir = c.get(f"/api/basvuru-formu/{fid}/resmi-form/EK-1")
    assert indir.status_code == 409 and "İşyeri adımı tamam değil" in indir.json()["detail"]["mesaj"]


def test_ek2_bilgileri_yalnizca_secilince_istenir():
    form = {**FORM_02["isyeri"], "devlet_katkisi": False}
    for alan in ("ucret", "vergi_no", "vergi_dairesi", "sgk_no", "banka_sube", "iban"):
        form[alan] = None
    assert adim_durumu(form, "isyeri").tamam
    assert adim_durumu({**form, "devlet_katkisi": True}, "isyeri").eksikler == [
        "ucret", "vergi_no", "vergi_dairesi", "sgk_no", "banka_sube", "iban"]
    # Ücret yoksa devlet katkısı da yoktur.
    assert adim_durumu({**form, "ucret_alacak": False, "devlet_katkisi": True}, "isyeri").tamam


def test_yurt_disinda_ulke_kodlu_telefon_kabul_edilir():
    form = {**FORM_10["isyeri"], "isyeri_telefon": "+49 30 1234567"}
    assert list(adim_durumu(form, "isyeri").hatalar) == ["isyeri_telefon"]
    assert adim_durumu({**form, "yurt_disi": True}, "isyeri").tamam


# --- resmî form -----------------------------------------------------------------------


def _form_metni(icerik: bytes) -> str:
    belge = Document(io.BytesIO(icerik))
    return "\n".join([p.text for p in belge.paragraphs] + [h.text for t in belge.tables for s in t.rows for h in s.cells])


def test_resmi_form_dolu_iner():
    c, fid, basvuru = doldur(2, FORM_02, YAZ_02)
    assert basvuru["kabul_formu"] == "EK-1" and basvuru["ek2_gerekli"] and basvuru["bitis"] == "2027-08-04"
    ek1 = c.get(f"/api/basvuru-formu/{fid}/resmi-form/EK-1")
    assert ek1.status_code == 200 and "EK-1_202313709902.docx" in ek1.headers["content-disposition"]
    metin = _form_metni(ek1.content)
    for beklenen in ("10000072662 / T.C.", "Ege Örnekçi", "02.11.2004", "Körfez Uydurma Bilişim A.Ş.", "12.07.2027",
                     "04.08.2027", "Yaz stajı 1, 20 iş günü", "6 (Yazılım)", "Selda Denemez"):
        assert beklenen in metin, beklenen
    ek2 = _form_metni(c.get(f"/api/basvuru-formu/{fid}/resmi-form/EK-2").content)
    for beklenen in ("0000000027", "26201010100000010100100000", "Uydurma Bank / Örnek Şubesi", "15.000,00 TL",
                     "TR84 9999 9000 0000 0000 0123 45", "Deneme Cad. No:12 Balıkesir"):
        assert beklenen in ek2, beklenen
    assert c.get(f"/api/basvuru-formu/{fid}/resmi-form/EK-1A").status_code == 404


def test_donem_ici_formunda_gunler_isaretli():
    c, fid, basvuru = doldur(4, FORM_10, DONEM_ICI)
    assert basvuru["kabul_formu"] == "EK-1A" and basvuru["bitis"] == "2027-07-27"
    icerik = c.get(f"/api/basvuru-formu/{fid}/resmi-form/EK-1A").content
    tablo = next(t for t in Document(io.BytesIO(icerik)).tables if t.rows[0].cells[0].text.strip() == "Pazartesi")
    assert [h.text.strip() for h in tablo.rows[1].cells] == ["X", "X", "X", "", "", ""]
    assert c.get(f"/api/basvuru-formu/{fid}/resmi-form/EK-2").status_code == 404      # EK-2 seçilmedi


# --- tek PDF --------------------------------------------------------------------------


def test_tek_pdf_ek1_ve_ek2_olarak_ayrilir_ve_gonderilir(okuyucu, db):
    c, fid, basvuru = doldur(2, FORM_02, YAZ_02)
    cevap = form_yukle(c, basvuru["id"], (FORMLAR / TEK_PDF).read_bytes())
    assert cevap.status_code == 202, cevap.text
    okuma_isi.bekleyenleri_isle(okuyucu=okuyucu)
    d = detay(c, basvuru["id"])
    assert d["durum"] == "onay_bekliyor", [k for k in d["kontroller"] if k["sonuc"] != "gecti"]
    assert d["belgeler"]["EK-1"] and d["belgeler"]["EK-2"] and engelleyen_maddeler(d) == set()
    assert next(k for k in d["kontroller"] if k["no"] == 56)["sonuc"] == "gecti"
    assert onayla_gonder(c, basvuru["id"]).json()["durum"] == "komisyonda"
    # Gönderilince form kilitlenir.
    assert adim(c, fid, "yetkili", {"yetkili_unvan": "Müdür"}).status_code == 409
    assert db.scalar(select(BasvuruFormu)).bilgiler["yetkili_unvan"] == "İK Müdürü"


def test_ek2_gerekirken_tek_sayfa_ve_pdf_olmayan_dosya_reddedilir():
    c, _, basvuru = doldur(2, FORM_02, YAZ_02)
    tek = form_yukle(c, basvuru["id"], (FORMLAR / "EK-1_02_hatasiz_ucretli.pdf").read_bytes())
    assert tek.status_code == 422 and "önce kabul formu, sonra EK-2" in tek.json()["detail"]["mesaj"]
    resim = form_yukle(c, basvuru["id"], (FORMLAR / "EK-1_08_bulanik_fotograf.jpg").read_bytes())
    assert resim.status_code == 415
    assert detay(c, basvuru["id"])["belgeler"] == {"EK-1": None, "EK-2": None}


def test_ek2_secilmediyse_ucretli_stajda_da_istenmez(okuyucu):
    form = {**FORM_02, "isyeri": {**FORM_02["isyeri"], "devlet_katkisi": False}}
    c, _, basvuru = doldur(2, form, YAZ_02)
    assert basvuru["ek2_gerekli"] is False
    form_yukle(c, basvuru["id"], (FORMLAR / "EK-1_02_hatasiz_ucretli.pdf").read_bytes())
    okuma_isi.bekleyenleri_isle(okuyucu=okuyucu)
    assert detay(c, basvuru["id"])["durum"] == "onay_bekliyor"
    assert c.get(f"/api/basvurular/{basvuru['id']}/ek3").json()["isletme_bilgileri"] == []
    assert onayla_gonder(c, basvuru["id"]).status_code == 200


def test_formdan_farkli_yazilan_bilgi_komisyona_isaretlenir(okuyucu):
    form = {**FORM_02, "yetkili": {**FORM_02["yetkili"], "yetkili_ad": "Başka Biri"}}
    c, _, basvuru = doldur(2, form, YAZ_02)
    form_yukle(c, basvuru["id"], (FORMLAR / TEK_PDF).read_bytes())
    okuma_isi.bekleyenleri_isle(okuyucu=okuyucu)
    d = detay(c, basvuru["id"])
    k56 = next(k for k in d["kontroller"] if k["no"] == 56)
    assert k56["sonuc"] == "hocaya_duser" and "yetkili" in k56["mesaj"].lower()
    assert d["durum"] == "onay_bekliyor"                       # başvuruyu durdurmaz


def test_eksik_adimla_gonderilemez(okuyucu):
    c, fid, basvuru = doldur(2, FORM_02, YAZ_02)
    form_yukle(c, basvuru["id"], (FORMLAR / TEK_PDF).read_bytes())
    okuma_isi.bekleyenleri_isle(okuyucu=okuyucu)
    adim(c, fid, "yetkili", {"yetkili_unvan": None})
    d = detay(c, basvuru["id"])
    assert d["durum"] == "eksik_var"
    cevap = c.post(f"/api/basvurular/{basvuru['id']}/gonder")
    assert cevap.status_code == 409 and "Yetkilinin unvanı" in json.dumps(cevap.json(), ensure_ascii=False)


# --- dönem içi staj -------------------------------------------------------------------


def _tarih(c, fid, **degisen):
    return adim(c, fid, "tarihler", {**DONEM_ICI, **degisen})


def test_donem_ici_kurallari():
    c, fid, _ = doldur(4, FORM_10, None)
    beyansiz = _tarih(c, fid, ders_beyani=False)
    assert beyansiz.status_code == 422 and "devam zorunluluğu" in beyansiz.json()["detail"]["mesaj"]
    iki_gun = _tarih(c, fid, isaretli_gunler=[0, 1])
    assert iki_gun.status_code == 422 and "3" in iki_gun.json()["detail"]["mesaj"]
    isaretsiz_gun = _tarih(c, fid, baslangic="2027-06-17")            # perşembe işaretli değil
    assert isaretsiz_gun.status_code == 422
    assert c.get("/api/basvuru-formu").json()["basvuru"] is None       # hiçbirinde başvuru açılmadı
    # Başlamış staja başvuru gönderilemez (18. kontrol).
    baslamis = _tarih(c, fid, baslangic="2027-05-31").json()["basvuru"]
    assert baslamis["donem_engeli"] and 18 in engelleyen_maddeler(baslamis)


def test_donem_ici_gunleri_ornegi():
    """1 Mart 2027'de başlayan, pazartesi-salı-çarşamba stajı tatiller atlanınca 19 Nisan'da biter (yarım gün sayılır)."""
    saat.bugunu_ayarla(date(2027, 2, 1))
    c, _, basvuru = doldur(4, FORM_10, {**DONEM_ICI, "baslangic": "2027-03-01"})
    assert basvuru["bitis"] == "2027-04-19" and basvuru["isaretli_gunler"] == [0, 1, 2]


def test_donem_ici_bastan_sona(okuyucu):
    c, _, basvuru = doldur(4, FORM_10, DONEM_ICI)
    bid = basvuru["id"]
    okul_yukle(c, bid, "PROGRAM", "TRANSKRIPT")
    assert form_yukle(c, bid, (FORMLAR / EK1A).read_bytes()).status_code == 202
    okuma_isi.bekleyenleri_isle(okuyucu=okuyucu)
    d = detay(c, bid)
    assert d["durum"] == "onay_bekliyor", [k for k in d["kontroller"] if k["sonuc"] != "gecti"]
    assert {21, 22} <= {k["no"] for k in d["kontroller"] if k["sonuc"] == "gecti"}
    ek3 = {h["sutun"]: h["deger"] for h in c.get(f"/api/basvurular/{bid}/ek3").json()["ogrenci_bilgileri"]}
    assert ek3["M"] == "Dönem içi staj 1" and ek3["K"] == "20"
    assert onayla_gonder(c, bid).status_code == 200
    hoca = istemci_ac(eposta="uye@ornek.test")
    donemler = hoca.get("/api/hoca/basvurular", params={"sekme": "hepsi"}).json()
    donem_ici = next(x["id"] for x in donemler["donemler"] if x["staj_turu"] == "donem_ici")
    liste = hoca.get("/api/hoca/basvurular", params={"sekme": "hepsi", "donem_id": donem_ici}).json()["basvurular"]
    assert [b["id"] for b in liste] == [bid]
    karar = karar_ver(hoca, bid, {"karar": "onayla"})
    assert karar.status_code == 200, karar.text


@pytest.mark.parametrize("degisen, madde", [
    ({"isaretli_gunler": "Pazartesi, Salı"}, 21), ({"isaretli_gunler": "Salı, Çarşamba, Cuma"}, 22), ({"cumartesi": "E"}, 22),
])
def test_ek1a_gunleri_secimle_ayni_olmali(degisen, madde):
    form = next(f for f in json.loads((FORMLAR / "beklenen.json").read_text(encoding="utf-8"))["formlar"]
                if f["dosya"] == EK1A)
    form = {**form, "alanlar": {**form["alanlar"], **{k: {"durum": "dolu", "deger": v} for k, v in degisen.items()}}}
    c, _, basvuru = doldur(4, FORM_10, DONEM_ICI)
    form_yukle(c, basvuru["id"], (FORMLAR / EK1A).read_bytes())
    okuma_isi.bekleyenleri_isle(okuyucu=SahteOkuyucu(lambda _, tanim: beklenenden_cevap(form, tanim)))
    assert madde in engelleyen_maddeler(detay(c, basvuru["id"]))


def test_donem_ici_basvuruya_ek1_yuklenmez(okuyucu):
    c, _, basvuru = doldur(4, FORM_10, DONEM_ICI)
    assert yukle_dosya(c, basvuru["id"], "EK-1", b"%PDF-1.4").status_code in (404, 409, 422)
    form_yukle(c, basvuru["id"], (FORMLAR / "EK-1_01_hatasiz_ucretsiz.pdf").read_bytes())
    okuma_isi.bekleyenleri_isle(okuyucu=okuyucu)
    assert 2 in engelleyen_maddeler(detay(c, basvuru["id"]))


def test_staj_turu_degisince_kabul_formu_da_degisir():
    c, fid, basvuru = doldur(2, FORM_02, YAZ_02)
    cevap = adim(c, fid, "tarihler", DONEM_ICI)
    assert cevap.status_code == 200, cevap.text
    yeni = cevap.json()["basvuru"]
    assert yeni["id"] == basvuru["id"] and yeni["kabul_formu"] == "EK-1A" and set(yeni["belgeler"]) == {"EK-1A", "EK-2"}
    geri = adim(c, fid, "tarihler", YAZ_02).json()
    assert geri["basvuru"]["kabul_formu"] == "EK-1" and geri["form"]["bilgiler"]["ders_beyani"] is None
    assert geri["form"]["bilgiler"]["ders_durumu"] is None and geri["form"]["bilgiler"]["ders_gunleri"] is None


# --- komisyon ekranı ------------------------------------------------------------------


def test_komisyon_yazilanlari_gorur_danisman_kisisel_bilgiyi_gormez(okuyucu, db):
    c, _, basvuru = doldur(2, FORM_02, YAZ_02)
    form_yukle(c, basvuru["id"], (FORMLAR / TEK_PDF).read_bytes())
    okuma_isi.bekleyenleri_isle(okuyucu=okuyucu)
    onayla_gonder(c, basvuru["id"])
    yol = f"/api/hoca/basvurular/{basvuru['id']}"

    def bilgiler(eposta):
        return {b["alan"]: b["deger"] for b in istemci_ac(eposta=eposta).get(yol).json()["form_bilgileri"]}

    uye, danisman = bilgiler("uye@ornek.test"), bilgiler("danisman@ornek.test")
    assert uye["sorumlu_muhendis_ad"] == danisman["sorumlu_muhendis_ad"] == "Tolga Uydurur"
    assert uye["dogum_tarihi"] == "02.11.2004" and uye["devlet_katkisi"] == "Evet"
    for alan in ("tc_kimlik_no", "dogum_tarihi", "telefon", "iban"):
        assert danisman[alan] == "Gizli", alan
    # Değerler işlem kaydına yazılmaz.
    assert "10000072662" not in str(db.scalars(select(IslemKaydi.ayrinti)).all())
    assert db.scalar(select(Kullanici.ad_soyad).where(Kullanici.eposta == "ogrenci2@ornek.test")) == "Ege Örnekçi"


def test_sayfa_ayirma_kalan_sayfalari_korur():
    from app.pdf_inceleme import ilk_sayfayi_ayir

    yazici = PdfWriter()
    for en in (100, 200, 300):
        yazici.add_blank_page(en, 100)
    cikti = io.BytesIO()
    yazici.write(cikti)
    ilk, kalan = ilk_sayfayi_ayir(cikti.getvalue())
    genislik = [[int(s.mediabox.width) for s in PdfReader(io.BytesIO(p)).pages] for p in (ilk, kalan)]
    assert genislik == [[100], [200, 300]]

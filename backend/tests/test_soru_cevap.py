"""Soru-cevap: benzer soru, yapay zekâ cevabı (sahte), komisyona gidiş, onay, toplu yükleme ve gizlilik.

Testler gerçek yapay zekâya gitmez; cevaplayıcı sahtedir.
"""

import json

import pytest
from openpyxl import Workbook
from sqlalchemy import select

from app import soru_cevap
from app.main import app
from app.modeller import Bildirim, Kullanici, Soru
from app.okuma.temel import ServisHatasi
from app.okuma.yapay_zeka import ClaudeYapayZeka, Parca
from app.soru_cevap_api import cevaplayici
from tests.test_basvuru import _hazirlik, istemci_ac  # noqa: F401


class SahteYZ:
    saglayici = "sahte"
    model = "sahte"

    def __init__(self, cevap=None, hata=None):
        self.cevap = cevap
        self.hata = hata
        self.istekler = []

    def json_iste(self, talimat, parcalar, sema):
        self.istekler.append([p.metin for p in parcalar])
        if self.hata:
            raise self.hata
        return self.cevap


@pytest.fixture
def yz():
    sahte = SahteYZ()
    app.dependency_overrides[cevaplayici] = lambda: sahte
    yield sahte
    app.dependency_overrides.pop(cevaplayici, None)


@pytest.fixture
def yz_kapali():
    app.dependency_overrides[cevaplayici] = lambda: None
    yield
    app.dependency_overrides.pop(cevaplayici, None)


def baskan():
    return istemci_ac(eposta="baskan@ornek.test")


def yayinla(db, soru, cevap):
    db.add(Soru(metin=soru, cevap=cevap, durum="cevaplandi", yayinda=True, kaynak="gecmis_yil",
                zaman=soru_cevap.saat.simdi(), cevap_zamani=soru_cevap.saat.simdi()))
    db.commit()


def bildirim_basliklari(db, eposta):
    db.expire_all()
    kisi = db.scalar(select(Kullanici).where(Kullanici.eposta == eposta))
    return [b.baslik for b in db.scalars(select(Bildirim).where(Bildirim.kullanici_id == kisi.id).order_by(Bildirim.id))]


def test_benzer_soru_varsa_yapay_zekaya_gitmeden_gosterilir(db, yz):
    yayinla(db, "Staj defterini kaç gün içinde teslim etmeliyim?", "Güz yarıyılı başladıktan sonra 30 gün içinde.")
    c = istemci_ac(1)
    cevap = c.post("/api/soru-cevap/sorular", json={"metin": "Staj defterini kaç gün içinde teslim etmem gerekiyor?"}).json()
    assert cevap["tur"] == "benzer"
    assert cevap["sorular"][0]["cevap"] == "Güz yarıyılı başladıktan sonra 30 gün içinde."
    assert yz.istekler == [] and db.scalar(select(Soru).where(Soru.kaynak == "ogrenci")) is None   # kaydedilmedi


def test_tatmin_olmayan_ogrenci_yine_de_sorar_soru_komisyona_gider(db, yz):
    yayinla(db, "Staj defterini kaç gün içinde teslim etmeliyim?", "30 gün içinde.")
    c = istemci_ac(1)
    cevap = c.post("/api/soru-cevap/sorular", json={"metin": "Staj defterini kaç gün içinde teslim etmeliyim?",
                                                     "yine_de_sor": True}).json()
    assert cevap["tur"] == "komisyonda" and cevap["soru"]["tatmin_olmadi"]
    assert "Yeni soru" in bildirim_basliklari(db, "baskan@ornek.test")


def test_yapay_zeka_eminse_cevap_gosterilir_ve_komisyona_bildirilir(db, yz):
    yz.cevap = {"benzer_no": 0, "emin": True, "cevap": "Başvuruyu stajdan en az 10 gün önce yapmalısın.",
                "gerekce": "Kurallar 4. bölüm."}
    c = istemci_ac(1)
    cevap = c.post("/api/soru-cevap/sorular", json={"metin": "Başvuruyu stajdan ne kadar önce yapmalıyım?"}).json()
    assert cevap["tur"] == "yapay_zeka"
    assert cevap["soru"]["yapay_zeka_cevabi"] == "Başvuruyu stajdan en az 10 gün önce yapmalısın."
    assert "Yapay zekâ bir soruyu cevapladı" in bildirim_basliklari(db, "baskan@ornek.test")
    # Kaynaklar gitti, soru en sonda
    kaynaklar, _, soru = yz.istekler[0]
    assert "Bölümün staj kuralları" in kaynaklar and soru.endswith("Başvuruyu stajdan ne kadar önce yapmalıyım?")
    # Herkesin listesinde komisyon onaylamadan görünmez
    assert c.get("/api/soru-cevap").json() == []


def test_yapay_zeka_emin_degilse_ya_da_calismazsa_soru_komisyona_gider(db, yz):
    c = istemci_ac(1)
    yz.cevap = {"benzer_no": 0, "emin": False, "cevap": "", "gerekce": "Kaynakta yok."}
    assert c.post("/api/soru-cevap/sorular", json={"metin": "Yurt dışında staj yapabilir miyim?"}).json()["tur"] == "komisyonda"
    yz.cevap, yz.hata = None, ServisHatasi("ulaşılamadı")
    assert c.post("/api/soru-cevap/sorular", json={"metin": "Uzaktan staj kabul ediliyor mu?"}).json()["tur"] == "komisyonda"
    sonuclar = [s.yapay_zeka_sonucu for s in db.scalars(select(Soru).order_by(Soru.id))]
    assert sonuclar == ["emin_degil", "hata"]


def test_yapay_zeka_kapaliysa_soru_komisyona_gider(db, yz_kapali):
    c = istemci_ac(1)
    assert c.post("/api/soru-cevap/sorular", json={"metin": "Yurt dışında staj yapabilir miyim?"}).json()["tur"] == "komisyonda"
    assert db.scalar(select(Soru)).yapay_zeka_sonucu == "kapali"


def test_yapay_zeka_adaylardan_benzerini_secer(db, yz):
    yayinla(db, "Cumartesi günleri staj sayılıyor mu?", "Evet, beyan edersen sayılır.")
    yz.cevap = {"benzer_no": 1, "emin": True, "cevap": "", "gerekce": "Aynı soru."}
    c = istemci_ac(1)
    cevap = c.post("/api/soru-cevap/sorular", json={"metin": "Hafta sonu cumartesi çalışırsam gün sayılır mı?"}).json()
    assert cevap["tur"] == "benzer" and cevap["sorular"][0]["cevap"] == "Evet, beyan edersen sayılır."


def test_ogrenci_tatmin_olmazsa_komisyon_cevaplar_ogrenciye_bildirilir_yayina_girer(db, yz):
    yz.cevap = {"benzer_no": 0, "emin": True, "cevap": "Yaz stajı 15 Temmuz'a kadar.", "gerekce": "Panel."}
    c = istemci_ac(1)
    sid = c.post("/api/soru-cevap/sorular", json={"metin": "Yaz stajı başvurusu ne zamana kadar?"}).json()["soru"]["id"]
    assert c.post(f"/api/soru-cevap/sorular/{sid}/tatmin-olmadim").json()["durum"] == "komisyonda"
    assert "Öğrenci yapay zekânın cevabından tatmin olmadı" in bildirim_basliklari(db, "baskan@ornek.test")

    b = baskan()
    bekleyen = b.get("/api/hoca/soru-cevap?durum=bekleyen").json()
    assert bekleyen["bekleyen"] == 1 and bekleyen["sorular"][0]["yapay_zeka_cevabi"] == "Yaz stajı 15 Temmuz'a kadar."
    sonuc = b.post(f"/api/hoca/soru-cevap/{sid}/cevap", json={"cevap": "Son gün 15 Temmuz; o gün de başvurabilirsin."})
    assert sonuc.status_code == 200 and sonuc.json()["durum"] == "cevaplandi"
    assert bildirim_basliklari(db, "ogrenci1@ornek.test")[-1] == "Sorun cevaplandı"
    liste = c.get("/api/soru-cevap").json()
    assert [s["cevap"] for s in liste] == ["Son gün 15 Temmuz; o gün de başvurabilirsin."]
    assert c.get("/api/soru-cevap/sorularim").json()[0]["cevap"].startswith("Son gün 15 Temmuz")


def test_komisyon_yapay_zeka_cevabini_onaylar(db, yz):
    yz.cevap = {"benzer_no": 0, "emin": True, "cevap": "Komisyon iki kişidir.", "gerekce": "Kurallar."}
    c = istemci_ac(1)
    sid = c.post("/api/soru-cevap/sorular", json={"metin": "Komisyonda kaç kişi var acaba?"}).json()["soru"]["id"]
    baskan().post(f"/api/hoca/soru-cevap/{sid}/cevap", json={"cevap": "Komisyon iki kişidir."})
    assert bildirim_basliklari(db, "ogrenci1@ornek.test")[-1] == "Cevabın onaylandı"


def test_soranin_bilgisi_hicbir_yerde_gorunmez_ve_kisisel_bilgi_gizlenir(db, yz_kapali):
    c = istemci_ac(1)
    sid = c.post("/api/soru-cevap/sorular", json={
        "metin": "Numaram 12345678901, telefonum 0555 123 45 67, ogrenci1@ornek.test. Staj ücretli olur mu?"}).json()["soru"]["id"]
    b = baskan()
    komisyonda = b.get("/api/hoca/soru-cevap?durum=bekleyen").json()["sorular"][0]
    metin = json.dumps(komisyonda, ensure_ascii=False)
    for gizli in ("12345678901", "0555", "ogrenci1@ornek.test", "ogrenci1", "Öğrenci"):
        assert gizli not in metin
    assert "soran_id" not in komisyonda
    b.post(f"/api/hoca/soru-cevap/{sid}/cevap", json={"cevap": "EK-2 ile olur."})
    herkes = json.dumps(c.get("/api/soru-cevap").json(), ensure_ascii=False)
    assert "12345678901" not in herkes and "[gizlendi]" in herkes


def test_ogrenci_bos_ya_da_kisa_soru_soramaz_komisyon_da_sorulari_listeleyemez_ogrenci(yz_kapali):
    c = istemci_ac(1)
    assert c.post("/api/soru-cevap/sorular", json={"metin": "staj?"}).status_code == 422
    assert c.get("/api/hoca/soru-cevap").status_code == 403


def test_gecmis_yillar_excel_ve_csv_ile_toplu_yuklenir(db, tmp_path):
    kitap = Workbook()
    sayfa = kitap.active
    sayfa.append(["Soru", "Cevap", "Yıl"])
    sayfa.append(["Staj yerini kendim mi bulmalıyım?", "Evet, öğrenci kendisi bulur.", "2025"])
    sayfa.append(["", "Cevapsız satır", ""])
    yol = tmp_path / "gecmis.xlsx"
    kitap.save(yol)
    b = baskan()
    sonuc = b.post("/api/hoca/soru-cevap/toplu", files={"dosya": ("gecmis.xlsx", yol.read_bytes())}).json()
    assert sonuc == {"eklenen": 1, "atlanan": [{"satir": 3, "neden": "Soru ya da cevap boş"}]}
    csv_ = "Soru;Cevap\nStaj yerini kendim mi bulmalıyım?;Evet, öğrenci kendisi bulur.\nSigorta kim yapar?;Üniversite yapar.\n"
    sonuc = b.post("/api/hoca/soru-cevap/toplu", files={"dosya": ("gecmis.csv", csv_.encode("utf-8"))}).json()
    assert sonuc["eklenen"] == 1 and sonuc["atlanan"][0]["neden"] == "Zaten var"
    assert b.post("/api/hoca/soru-cevap/toplu", files={"dosya": ("a.txt", b"x")}).status_code == 415
    liste = b.get("/api/soru-cevap?ara=sigorta").json()
    assert liste[0]["cevap"] == "Üniversite yapar."
    assert b.get("/api/hoca/soru-cevap/ornek.csv").status_code == 200


def test_komisyon_cevabi_yayindan_kaldirir(db):
    yayinla(db, "Staj defterini kaç gün içinde teslim etmeliyim?", "30 gün.")
    b = baskan()
    sid = db.scalar(select(Soru.id))
    assert b.post(f"/api/hoca/soru-cevap/{sid}/yayin", json={"yayinda": False}).json()["yayinda"] is False
    assert b.get("/api/soru-cevap").json() == []


def test_gizleme_ve_benzerlik():
    assert soru_cevap.gizle("TC 12345678901 tel +90 532 111 22 33") == "TC [gizlendi] tel [gizlendi]"
    assert soru_cevap.benzerlik("Staj defteri nasıl teslim edilir?", "Staj defterini nasıl teslim ederim?") > 0.5
    assert soru_cevap.benzerlik("Staj defteri nasıl teslim edilir?", "Sigorta girişi ne zaman yapılır?") < 0.2


def test_claude_istegi_sema_ve_dosya_sirasiyla_kurulur():
    """Gerçek istek gönderilmez; istemci sahtedir."""
    gonderilen = {}

    class Blok:
        type = "text"
        text = '{"benzer_no": 0, "emin": true, "cevap": "x", "gerekce": "y"}'

    class Cevap:
        stop_reason = "end_turn"
        content = [Blok()]

    class Mesajlar:
        def create(self, **kw):
            gonderilen.update(kw)
            return Cevap()

    class Istemci:
        class beta:
            messages = Mesajlar()

    yz = ClaudeYapayZeka("anahtar-deneme", istemci=Istemci())
    sonuc = yz.json_iste("talimat", [Parca.yazi("soru"), Parca.dosya(b"%PDF-1.4", "application/pdf")], soru_cevap.SEMA)
    assert sonuc["emin"] is True
    assert gonderilen["model"] == "claude-opus-5-6"
    assert gonderilen["output_config"]["format"]["schema"] == soru_cevap.SEMA
    icerik = gonderilen["messages"][0]["content"]
    assert [b["type"] for b in icerik] == ["document", "text"]
    assert "anahtar-deneme" not in repr(yz)

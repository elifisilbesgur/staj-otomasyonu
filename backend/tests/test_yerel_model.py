"""Yerel görsel dil modeli (Ollama): form okuma ve imza/kaşe kontrolü kurumun sunucusunda kalır.

Ollama sahtedir (httpx.MockTransport); internete çıkmaz. Soru-cevap ve sohbetin ayarı ayrıdır.
"""

import base64
import json
from pathlib import Path

import httpx
import pytest
from pydantic import SecretStr

from app.okuma import okuyucu_olustur
from app.okuma.alanlar import EK1
from app.okuma.sahte import beklenenden_cevap
from app.okuma.temel import Belge, OkumaHatasi, ServisHatasi
from app.okuma.yapay_zeka import (
    ClaudeYapayZeka, OllamaYapayZeka, Parca, imza_yapay_zekasi_olustur, pdf_sayfalari, yapay_zeka_olustur,
)
from app.okuma.yerel import YerelOkuyucu
from app.yapilandirma import Yapilandirma

FORMLAR = Path("/ornek_formlar")
PNG = b"\x89PNG\r\n\x1a\n"


def ayar(**degerler) -> Yapilandirma:
    return Yapilandirma(jwt_gizli_anahtar="x" * 40, **degerler)


def ollama(cevap, istekler, kod=200):
    def sunucu(istek: httpx.Request):
        istekler.append((str(istek.url), json.loads(istek.content)))
        return httpx.Response(kod, json={"message": {"role": "assistant", "content": json.dumps(cevap)}})
    return httpx.Client(transport=httpx.MockTransport(sunucu))


def test_istek_yerel_adrese_semayla_gider_pdf_resme_cevrilir():
    istekler = []
    yz = OllamaYapayZeka("http://ollama:11434/", "qwen3-vl:8b", istemci=ollama({"a": 1}, istekler))
    pdf = (FORMLAR / "EK-1_01_hatasiz_ucretsiz.pdf").read_bytes()
    sema = {"type": "object", "properties": {"a": {"type": "integer"}}, "required": ["a"]}
    assert yz.json_iste("Talimat", [Parca.dosya(pdf, "application/pdf"), Parca.yazi("Alanlar")], sema) == {"a": 1}
    adres, govde = istekler[0]
    assert adres == "http://ollama:11434/api/chat"
    assert govde["model"] == "qwen3-vl:8b" and govde["format"] == sema and govde["stream"] is False
    assert govde["think"] is False and govde["options"]["num_ctx"] == 8192
    assert govde["messages"][0] == {"role": "system", "content": "Talimat"}
    kullanici = govde["messages"][1]
    assert kullanici["content"] == "Alanlar"
    assert kullanici["images"] and all(base64.b64decode(r).startswith(PNG) for r in kullanici["images"])


def test_resim_oldugu_gibi_gider():
    istekler = []
    yz = OllamaYapayZeka("http://ollama:11434", "m", istemci=ollama({}, istekler))
    yz.json_iste("T", [Parca.dosya(b"\xff\xd8\xffresim", "image/jpeg")], {"type": "object"})
    assert base64.b64decode(istekler[0][1]["messages"][1]["images"][0]) == b"\xff\xd8\xffresim"


def test_pdf_sayfa_siniri():
    from pypdf import PdfWriter
    import io

    yazici = PdfWriter()
    for _ in range(6):
        yazici.add_blank_page(width=200, height=200)
    tampon = io.BytesIO()
    yazici.write(tampon)
    assert len(pdf_sayfalari(tampon.getvalue())) == 4
    with pytest.raises(OkumaHatasi):
        pdf_sayfalari(b"%PDF-bozuk")


@pytest.mark.parametrize("kod, hata, parca", [(503, ServisHatasi, "cevap vermiyor"), (404, OkumaHatasi, "ollama pull"),
                                              (400, OkumaHatasi, "reddetti")])
def test_hatalar(kod, hata, parca):
    yz = OllamaYapayZeka("http://ollama:11434", "qwen3-vl:8b", istemci=ollama({}, [], kod=kod))
    with pytest.raises(hata, match=parca):
        yz.json_iste("T", [Parca.yazi("x")], {"type": "object"})


def test_ulasilamazsa_servis_hatasi():
    def kapali(_):
        raise httpx.ConnectError("yok")
    yz = OllamaYapayZeka("http://ollama:11434", "m", istemci=httpx.Client(transport=httpx.MockTransport(kapali)))
    with pytest.raises(ServisHatasi):
        yz.json_iste("T", [Parca.yazi("x")], {"type": "object"})


def test_yerel_okuyucu_formu_okur():
    import json as j

    form = next(f for f in j.loads((FORMLAR / "beklenen.json").read_text(encoding="utf-8"))["formlar"]
                if f["dosya"] == "EK-1_01_hatasiz_ucretsiz.pdf")
    istekler = []
    okuyucu = YerelOkuyucu("http://ollama:11434", "qwen3-vl:8b", istemci=ollama(beklenenden_cevap(form, EK1), istekler))
    belge = Belge(icerik=(FORMLAR / form["dosya"]).read_bytes(), mime_turu="application/pdf")
    sonuc = okuyucu.oku(belge, EK1)
    assert sonuc.saglayici == "yerel" and sonuc.model == "qwen3-vl:8b"
    assert sonuc.veri["alanlar"]["isyeri_adi"]["deger"] == form["alanlar"]["isyeri_adi"]["deger"]
    assert form["dosya"] not in json.dumps(istekler[0][1])          # dosya adı gitmez


def test_alanlar_gruplar_halinde_sorulur_cevaplar_birlesir():
    import json as j

    form = next(f for f in j.loads((FORMLAR / "beklenen.json").read_text(encoding="utf-8"))["formlar"]
                if f["dosya"] == "EK-1_01_hatasiz_ucretsiz.pdf")
    tam = beklenenden_cevap(form, EK1)
    istekler = []

    def sunucu(istek: httpx.Request):
        govde = json.loads(istek.content)
        istekler.append(govde)
        sema = govde["format"]["properties"]
        # Yalnızca sorulan alanları ve bölümleri cevapla: birleştirme gerçekten parçalardan yapılsın.
        if list(sema) == ["alanlar"]:           # alan grubu: yalnızca değerler
            return httpx.Response(200, json={"message": {"content": json.dumps(
                {"alanlar": {a: tam["alanlar"][a]["deger"] for a in sema["alanlar"]["properties"]}})}})
        cevap = {"belge_okunuyor": "evet"}
        for k, v in sema.items():
            if k != "belge_okunuyor":
                cevap[k] = {a: tam[k][a] for a in v["properties"]}
        return httpx.Response(200, json={"message": {"content": json.dumps(cevap)}})

    okuyucu = YerelOkuyucu("http://ollama:11434", "m", istemci=httpx.Client(transport=httpx.MockTransport(sunucu)),
                           alan_grubu=8)
    belge = Belge(icerik=(FORMLAR / form["dosya"]).read_bytes(), mime_turu="application/pdf")
    sonuc = okuyucu.oku(belge, EK1)
    gruplar = -(-len(EK1.alanlar) // 8)
    assert len(istekler) == gruplar + 1
    assert all(len(g["format"]["properties"]["alanlar"]["properties"]) <= 8 for g in istekler[:-1])
    assert "durum" not in json.dumps(istekler[0]["format"])            # alan grubunda yalnızca değer istenir
    assert list(istekler[0]["format"]["properties"]) == ["alanlar"]                    # imzalar son istekte
    assert not istekler[-1]["format"]["properties"]["alanlar"]["properties"]
    assert sonuc.veri["isaretler"] == tam["isaretler"]
    for anahtar, d in tam["alanlar"].items():
        okunan = sonuc.veri["alanlar"][anahtar]
        assert okunan["deger"] == (d["deger"].strip() if d["deger"] else None)
        assert okunan["durum"] == ("dolu" if d["deger"] else "bos")


def test_bir_parca_okuyamazsa_belge_okunmuyor():
    from app.okuma.yerel import birlestir

    assert birlestir([{"belge_okunuyor": "evet", "alanlar": {"a": 1}},
                      {"belge_okunuyor": "hayir", "alanlar": {"b": 2}}]) == {
        "belge_okunuyor": "hayir", "alanlar": {"a": 1, "b": 2}, "isaretler": {}, "kase_metinleri": {}}


def test_ayarlar_ayri_imza_yerel_soru_cevap_bulut():
    a = ayar(okuma_saglayici="yerel", imza_kontrolu_saglayici="yerel", yapay_zeka_saglayici="claude",
             staj_claude_key=SecretStr("sahte-anahtar"), yerel_model="qwen3-vl:8b")
    assert isinstance(okuyucu_olustur(a), YerelOkuyucu)
    imza = imza_yapay_zekasi_olustur(a)
    assert isinstance(imza, OllamaYapayZeka) and imza.model == "qwen3-vl:8b"
    assert isinstance(yapay_zeka_olustur(a), ClaudeYapayZeka)


def test_imza_kontrolu_ayarsizsa_kapali_soru_cevap_ayari_acmaz():
    # Eskiden imza kontrolü soru-cevabın ayarını kullanıyordu; artık kendi ayarı boşsa kapalıdır
    a = ayar(yapay_zeka_saglayici="claude", staj_claude_key=SecretStr("sahte-anahtar"))
    assert imza_yapay_zekasi_olustur(a) is None

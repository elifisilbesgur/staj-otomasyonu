"""Başvuru uç noktaları (öğrenci). Ekranlar frontend/src/sayfalar altında.

Ekranlar ve kullandıkları uçlar (docs/taslaklar):
1. Ana sayfa: GET /api/basvurular, GET /api/basvuru-donemi
2. Staj günleri: GET /api/basvuru-donemi, GET /api/takvim/staj-gunleri,
   POST /api/basvurular, PUT /api/basvurular/{id}/gunler
3. EK-1 ve EK-2 yükleme: POST /api/basvurular/{id}/belgeler/{tur}, GET /api/belgeler/{id},
   GET /api/belgeler/{id}/dosya, GET /api/basvurular/{id}, PUT /api/basvurular/{id}/duzeltme
4. EK-3 onayı: GET /api/basvurular/{id}/ek3, PUT /api/basvurular/{id}/duzeltme,
   POST /api/basvurular/{id}/onay, POST /api/basvurular/{id}/gonder, POST /api/basvurular/{id}/geri-cek
5. Okul belgeleri (dönem içi staj): POST /api/basvurular/{id}/belgeler/PROGRAM ya da TRANSKRIPT
6. İmzalı form (tek PDF): POST /api/basvurular/{id}/imzali-form
Başvurunun ilk dört adımı ve dolu resmî form: app.form_api
Boş EK-1, EK-1A ve EK-2: GET /api/bos-formlar/{tur}
Başvuru özetindeki son_teslim: defter ve vlogun son teslim günü.

Öğrenci yalnızca kendi başvurusunu ve belgesini görür; belgeyi sahibi ve komisyon üyesi açabilir.
"""

from datetime import date, timedelta

from fastapi.concurrency import run_in_threadpool
from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from pathlib import Path, PurePosixPath
from urllib.parse import quote

from app import ayarlar, basvuru_islemleri as bi, belge_dosyasi, imza_kontrolu, okuma_isi, pdf_inceleme, saat, staj_sonu
from app.form_alanlari import OKUL_BELGELERI, okul_belgeleri
from app.sifreleme import gizle, hassas_mi
from app.kontroller import etiket
from app.yapilandirma import yapilandirma
from app.giris import gecerli_kullanici, rol_gerekli
from app.kontrol_listesi import donem_maddeleri
from app.modeller import (
    KARAR_BEKLEYEN_DURUMLAR, KOMISYON, OGRENCIDE_DURUMLAR, Basvuru, BasvuruDurumu, Belge, KontrolSonucuKaydi, Kullanici,
    Rol,
)
from app.takvim import bahar_butunlemesi_son_gun, takvimi_yukle
from app.tarih import (
    PAZARTESI, SAYILMAMA_NEDENLERI, TakvimEksikHatasi, en_erken_baslangic, sayilir_mi, sayilmama_nedeni,
)
from app.veritabani import db_oturumu

router = APIRouter(prefix="/api")

# Belgeyi sahibinden başka yalnızca komisyon üyesi açabilir; danışman ve büro açamaz.
BELGE_ACABILEN = KOMISYON
OGRENCI = rol_gerekli(Rol.ogrenci)

SURE_UYARISI_DURUMLARI = {d.value for d in OGRENCIDE_DURUMLAR | KARAR_BEKLEYEN_DURUMLAR}

SIRADAKI_ADIM = {
    "taslak": "İmzalı formu yükle",
    "eksik_var": "Eksikleri düzelt",
    "onay_bekliyor": "EK-3'ü kontrol edip onayla, sonra gönder",
    "komisyonda": "Başvurun hocanda, incelenmeyi bekliyor",
    "incelemede": "Hocan inceliyor",
    "duzeltme_istendi": "Hocanın istediği düzeltmeyi yap",
}


def _hata(e: bi.IsKuraliHatasi) -> HTTPException:
    return HTTPException(e.durum_kodu, {"mesaj": str(e), **e.ayrinti})


def _kendi_basvurusu(db: Session, basvuru_id: int, kullanici: Kullanici, kilitle: bool = False) -> Basvuru:
    """kilitle: değişiklik yapan istekler. Komisyon aynı anda "İncelemeye Al"a basarsa biri diğerini bekler."""
    basvuru = db.get(Basvuru, basvuru_id, with_for_update={"of": Basvuru} if kilitle else None, populate_existing=kilitle)
    if basvuru is None or basvuru.ogrenci_id != kullanici.id:
        raise HTTPException(404, "Başvuru bulunamadı.")
    return basvuru


# --- dönem ve takvim ---------------------------------------------------------------


def _donem_ici_en_az_gun(db: Session, yil: int) -> int:
    """Dönem içi stajda haftada en az kaç gün işaretlenir. Bu yılın dönemi açılmadıysa sonrakine bakılır."""
    for y in (yil, yil + 1):
        try:
            return ayarlar.deger(db, bi.donem_bul(db, "donem_ici", y).id, "donem_ici_haftalik_en_az_gun")
        except bi.IsKuraliHatasi:
            continue
    return 3


@router.get("/basvuru-donemi")
def basvuru_donemi(
    _: Kullanici = Depends(gecerli_kullanici), db: Session = Depends(db_oturumu)
) -> dict:
    """Ana sayfa ve staj günleri ekranı için: dönemin tarihleri, en erken başlangıç, seçenekler."""
    bugun = saat.bugun()
    yil = bi.guncel_yaz_yili()
    try:
        donem = bi.yaz_donemi(db, yil)
    except bi.IsKuraliHatasi as e:
        raise _hata(e)
    butunleme = bahar_butunlemesi_son_gun(db, bi.akademik_yil(yil))
    en_erken = en_erken_baslangic(butunleme) if butunleme else None
    secenekler = []
    if en_erken:
        takvim = takvimi_yukle(db, donem.id)
        gun = en_erken
        while gun.year == yil and gun.month <= 8:
            try:
                # Başlamış staja başvurulamaz (18. kontrol)
                if gun > bugun and sayilir_mi(gun, takvim, frozenset({PAZARTESI})):
                    secenekler.append(gun.isoformat())
            except TakvimEksikHatasi:
                break
            gun += timedelta(days=7)
    acik = bi.donem_acik_mi(db, donem)
    return {
        "yil": donem.yil,
        "staj_turleri": [{"tur": "yaz"}, {"tur": "donem_ici"}],
        "donem_ici_en_az_gun": _donem_ici_en_az_gun(db, bugun.year),
        "acilis": donem.acilis, "kapanis": donem.kapanis, "acik": acik,
        "gun_sayisi": ayarlar.deger(db, donem.id, "staj_suresi_is_gunu"),
        # Yazılan son günden sonraki ek günde sayı verilmez; öğrenciye her zaman son gün yazılır.
        "kalan_gun": (donem.kapanis - bugun).days if acik and bugun <= donem.kapanis else None,
        "en_erken_baslangic": en_erken,
        "baslangic_secenekleri": secenekler,
        "zorunlu_staj_sayisi": ayarlar.deger(db, donem.id, "zorunlu_staj_sayisi"),
        "bugun": bugun,
    }


@router.get("/takvim/staj-gunleri")
def staj_gunleri(
    baslangic: date, cumartesi: bool = False, staj_turu: str = "yaz",
    gun: list[int] | None = Query(default=None), gun_sayisi: int | None = None,
    kullanici: Kullanici = Depends(gecerli_kullanici), db: Session = Depends(db_oturumu),
) -> dict:
    """Seçilen başlangıçla bitişi ve takvimdeki her günün sayılıp sayılmadığını, sayılmıyorsa nedenini gösterir.
    gun: dönem içi stajda işaretlenen günler (0 pazartesi ... 5 cumartesi)."""
    isaretli = (gun or []) if staj_turu == "donem_ici" else None
    try:
        donem = bi.donem_bul(db, staj_turu, baslangic.year)
        tamamlama = bi.tamamlanacak_gunler(db, kullanici.id)
        sonuc = bi.gunleri_hesapla(db, donem, baslangic, cumartesi, isaretli, gun_sayisi, tamamlama)
    except bi.IsKuraliHatasi as e:
        raise _hata(e)
    bitis = sonuc.bitis
    takvim = takvimi_yukle(db, donem.id)
    sayilan = bi.sayilan_gunler(cumartesi, isaretli)
    gunler, sira, gun = [], 0, baslangic - timedelta(days=baslangic.weekday())
    son = bitis + timedelta(days=6 - bitis.weekday())
    sayilmayanlar: dict[str, list[dict]] = {n: [] for n in SAYILMAMA_NEDENLERI}
    while gun <= son:
        staj_icinde = baslangic <= gun <= bitis
        neden = sayilmama_nedeni(gun, takvim, sayilan) if staj_icinde else None
        sayilir = staj_icinde and neden is None
        sira += sayilir
        gunler.append({"tarih": gun, "sayilir": sayilir, "sira": sira if sayilir else None,
                       "neden": neden, "tatil": takvim.adlar.get(gun)})
        if neden:
            sayilmayanlar[neden].append({"tarih": gun, "ad": takvim.adlar.get(gun)})
        gun += timedelta(days=1)
    return {"baslangic": baslangic, "bitis": bitis, "cumartesi": cumartesi,
            "gun_sayisi": sonuc.gun_sayisi, "gun_sayisi_sorunu": sonuc.gun_sayisi_sorunu,
            "gerekce_gerekli": sonuc.gerekce_gerekli, "tamamlanacak_gunler": sorted(tamamlama), "gunler": gunler,
            "sayilmayanlar": [{"neden": n, "baslik": SAYILMAMA_NEDENLERI[n], "gunler": g}
                              for n, g in sayilmayanlar.items() if g],
            "sure_uyarisi": bi.sure_uyarisi(db, donem, baslangic, saat.bugun())}


# --- başvurular --------------------------------------------------------------------


class GunlerIstegi(BaseModel):
    kacinci_staj: int = Field(ge=1, le=9)
    baslangic: date
    cumartesi: bool = False
    # Dönem içi stajda çalışılan günler: 0 pazartesi ... 5 cumartesi
    isaretli_gunler: list[int] | None = None
    # Verilmezse dönemin kuralındaki süre
    gun_sayisi: int | None = None
    # Staj önerilen günde (pazartesi) başlamıyorsa zorunlu
    baslangic_gerekcesi: str | None = Field(default=None, max_length=500)


class BasvuruIstegi(GunlerIstegi):
    staj_turu: str = "yaz"


def _belge_bilgisi(belge: Belge | None) -> dict | None:
    if belge is None:
        return None
    return {
        "id": belge.id, "tur": belge.tur, "ad": belge.ozgun_ad, "yukleme": belge.yukleme,
        "okuma_durumu": belge.okuma_durumu, "okuma_hatasi": None if belge.okuma_durumu != "hata" else belge.okuma_hatasi,
        "sonraki_deneme": belge.sonraki_deneme,
        "imza_kontrolu": imza_kontrolu.gorunum(belge),
    }


def _geri_cekme_uyarisi(db: Session, basvuru: Basvuru) -> str | None:
    """Geri çekmenin öğrenciye bedeli: gönderim günü silinir, bugün artık gönderilemiyorsa yeniden gönderemez."""
    if basvuru.durum != BasvuruDurumu.komisyonda.value or basvuru.duzeltme_kisimlari is not None:
        return None
    if saat.bugun() >= basvuru.baslangic or bi.donem_kapandi_mi(db, basvuru.donem):
        return "Başvuru süresi bitti. Geri çekersen başvurunu bu tarihlerle yeniden gönderemezsin."
    return "Geri çekersen gönderim tarihin silinir; başvurun yeniden gönderdiğin gün yapılmış sayılır."


def _ozet(db: Session, basvuru: Basvuru) -> dict:
    belgeler = bi.gecerli_belgeler(basvuru)
    sonuclar = db.scalars(select(KontrolSonucuKaydi).where(KontrolSonucuKaydi.basvuru_id == basvuru.id)).all()
    return {
        "id": basvuru.id, "staj_turu": basvuru.staj_turu, "kacinci_staj": basvuru.kacinci_staj,
        "baslangic": basvuru.baslangic, "bitis": basvuru.bitis, "cumartesi": basvuru.cumartesi,
        "gun_sayisi": basvuru.gun_sayisi, "baslangic_gerekcesi": basvuru.baslangic_gerekcesi,
        "isaretli_gunler": basvuru.isaretli_gunler,
        "kabul_formu": bi.kabul_formu(basvuru.staj_turu),          # EK-1 ya da EK-1A
        "son_teslim": staj_sonu.son_teslim(db, basvuru),
        "teslim_kurali": staj_sonu.teslim_kurali(db, basvuru),
        "durum": basvuru.durum, "durum_metni": bi.DURUM_METINLERI[basvuru.durum],
        "siradaki_adim": SIRADAKI_ADIM.get(basvuru.durum),
        "donem_kapanis": basvuru.donem.kapanis,
        "belgeler": {t: _belge_bilgisi(belgeler.get(t)) for t in (bi.kabul_formu(basvuru.staj_turu), "EK-2")},
        "eksik_sayisi": sum(s.sonuc in ("ogrenci_duzeltmeli", "durur") for s in sonuclar),
        "gonderim_zamani": basvuru.gonderim_zamani,
        "hoca_notu": bi.hoca_notu(db, basvuru),
        # Öğrencinin şu an değiştirebildiği adımlar; komisyonun düzeltme isterken seçtikleri
        "acik_kisimlar": bi.acik_kisimlar(basvuru),
        "duzeltme_kisimlari": basvuru.duzeltme_kisimlari
        if basvuru.durum == BasvuruDurumu.duzeltme_istendi.value else None,
        "geri_cekilebilir": basvuru.durum == BasvuruDurumu.komisyonda.value,
        "geri_cekme_uyarisi": _geri_cekme_uyarisi(db, basvuru),
        "inceleme_zamani": basvuru.inceleme_zamani if basvuru.durum == BasvuruDurumu.incelemede.value else None,
        # Karar verilince kalkar
        "sure_uyarisi": bi.basvuru_sure_uyarisi(db, basvuru)
        if basvuru.durum in SURE_UYARISI_DURUMLARI else None,
    }


@router.get("/basvurular")
def basvurularim(kullanici: Kullanici = Depends(OGRENCI), db: Session = Depends(db_oturumu)) -> list[dict]:
    basvurular = db.scalars(select(Basvuru).where(Basvuru.ogrenci_id == kullanici.id).order_by(Basvuru.id))
    return [_ozet(db, b) for b in basvurular]


@router.post("/basvurular", status_code=201)
def basvuru_ac(istek: BasvuruIstegi, kullanici: Kullanici = Depends(OGRENCI),
               db: Session = Depends(db_oturumu)) -> dict:
    try:
        basvuru = bi.basvuru_olustur(db, kullanici, istek.staj_turu, istek.kacinci_staj,
                                     istek.baslangic, istek.cumartesi, istek.baslangic_gerekcesi,
                                     isaretli_gunler=istek.isaretli_gunler, gun_sayisi=istek.gun_sayisi)
    except bi.IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()
    return basvuru_detay(db, basvuru)


@router.put("/basvurular/{basvuru_id}/gunler")
def gunler(basvuru_id: int, istek: GunlerIstegi, kullanici: Kullanici = Depends(OGRENCI),
           db: Session = Depends(db_oturumu)) -> dict:
    basvuru = _kendi_basvurusu(db, basvuru_id, kullanici, kilitle=True)
    try:
        bi.gunleri_degistir(db, basvuru, kullanici, istek.kacinci_staj, istek.baslangic, istek.cumartesi,
                            istek.baslangic_gerekcesi, isaretli_gunler=istek.isaretli_gunler,
                            gun_sayisi=istek.gun_sayisi)
    except bi.IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()
    return basvuru_detay(db, basvuru)


def basvuru_detay(db: Session, basvuru: Basvuru) -> dict:
    durum = bi.durum_hesapla(db, basvuru)
    maddeler = donem_maddeleri(db, basvuru.donem_id)
    kayitli = db.scalars(select(KontrolSonucuKaydi).where(KontrolSonucuKaydi.basvuru_id == basvuru.id)
                         .order_by(KontrolSonucuKaydi.madde_no)).all()
    engeller = bi.gonderim_engelleri(db, basvuru, durum)
    # 33 numaralı madde gönderimde çalışır; ekranda onay eksikliğini önceden de gösteriyoruz.
    onay_gerekli = ayarlar.acik_mi(db, basvuru.donem_id, "ek3_onay_kutusu")
    if onay_gerekli and durum.gecerli_onay is None and engeller != ["Başvuru zaten gönderildi."]:
        engeller.append("EK-3'ü okuyup onay kutusunu işaretlemelisin.")
    belgeler = {}
    for tur, gb in ((durum.kabul, durum.ek1), ("EK-2", durum.ek2)):
        bilgi = _belge_bilgisi(gb.belge if gb else None)
        if bilgi and gb.okunuyor is not None:
            bilgi["okunabildi"] = gb.okunuyor
            bilgi["okunamama_nedenleri"] = gb.nedenler
            if gb.okunuyor:
                bilgi["alanlar"] = {k: {"etiket": etiket(k), "deger": gizle(k, a.deger),
                                        "okunan": gizle(k, a.okunan), "gizli": hassas_mi(k),
                                        "durum": a.durum, "duzeltildi": a.duzeltildi}
                                    for k, a in gb.alanlar.items()}
                bilgi["isaretler"] = {k: {"etiket": etiket(k), "deger": i.deger, "okunan": i.okunan,
                                          "duzeltildi": i.duzeltildi} for k, i in gb.isaretler.items()}
        belgeler[tur] = bilgi
    yuklenen = bi.gecerli_belgeler(basvuru)
    donem_ici = basvuru.staj_turu == "donem_ici"
    return {
        **_ozet(db, basvuru),
        "belgeler": belgeler,
        # Dönem içi stajda öğrencinin durumuna göre istenen belgeler; yaz stajında boş
        "okul_belgeleri": [{"tur": t, "ad": OKUL_BELGELERI[t], "belge": _belge_bilgisi(yuklenen.get(t))}
                           for t in (okul_belgeleri(bi.form_bilgileri(basvuru)) if donem_ici else [])],
        # Komisyonun imzaladığı EK-1 (toplu işlemde dağıtılır); öğrenci indirir
        "imzali_ek1": _belge_bilgisi(bi.gecerli_belgeler(basvuru).get("EK-1-imza")),
        "ek2_gerekli": durum.ek2_gerekli,
        # Öğrenci başvuru adımlarını doldurdu mu (eski başvurularda doldurulmamış olabilir)
        "form_var": basvuru.form is not None,
        "kontroller": [{
            "no": k.madde_no, "belge": maddeler[k.madde_no].belge, "aciklama": maddeler[k.madde_no].aciklama,
            "sonuc": k.sonuc, "mesaj": k.mesaj,
            "alanlar": [{**a, "etiket": etiket(a["alan"])} for a in k.alanlar or []],
            "duzeltilebilir": k.duzeltilebilir, "dikkat": k.dikkat,
        } for k in kayitli],
        # Dönem kapalıysa ya da staj başladıysa bu başvuru gönderilemez
        "donem_engeli": any(s.no == 18 and s.sonuc == "durur" for s in durum.sonuclar),
        "onay": None if durum.gecerli_onay is None else {"zaman": durum.gecerli_onay.zaman},
        "onay_gerekli": onay_gerekli,
        "gonderilebilir": not engeller,
        "engeller": engeller,
        "hocaya_isaretli": bi.hocaya_isaretli(durum),
        "duzeltilen_bilgiler": gizli_duzeltmeler(bi.duzeltilen_bilgiler(durum)),
    }


def gizli_duzeltmeler(liste: list[dict]) -> list[dict]:
    """TC ve IBAN ekrana gizlenmiş gider."""
    return [{**d, "okunan": gizle(d["alan"], d["okunan"]), "duzeltilen": gizle(d["alan"], d["duzeltilen"])}
            for d in liste]


def gizli_ek3(ek3: dict) -> dict:
    """EK-3 hücrelerindeki TC ve IBAN gizlenir; hücrede "gizli" işareti olur (düzeltme kutusu boş açılır)."""
    def hucre(h: dict) -> dict:
        return {**h, "deger": gizle(h["alan"], h["deger"]), "okunan": gizle(h["alan"], h["okunan"]),
                "gizli": hassas_mi(h["alan"])}
    return {**ek3, "ogrenci_bilgileri": [hucre(h) for h in ek3["ogrenci_bilgileri"]],
            "isletme_bilgileri": [hucre(h) for h in ek3["isletme_bilgileri"]]}


@router.get("/basvurular/{basvuru_id}")
def basvuru(basvuru_id: int, kullanici: Kullanici = Depends(OGRENCI), db: Session = Depends(db_oturumu)) -> dict:
    return basvuru_detay(db, _kendi_basvurusu(db, basvuru_id, kullanici))


def tam_degerler(db: Session, basvuru: Basvuru) -> dict:
    """TC kimlik no ve IBAN'ın gizlenmemiş geçerli değeri; belgede yoksa None."""
    ek3 = bi.ek3_olustur(bi.durum_hesapla(db, basvuru))
    return {h["alan"]: h["deger"] for h in ek3["ogrenci_bilgileri"] + ek3["isletme_bilgileri"] if hassas_mi(h["alan"])}


@router.get("/basvurular/{basvuru_id}/gizli-bilgiler")
def gizli_bilgiler(basvuru_id: int, kullanici: Kullanici = Depends(OGRENCI), db: Session = Depends(db_oturumu)) -> dict:
    """Öğrencinin kendi TC kimlik no ve IBAN'ı."""
    return tam_degerler(db, _kendi_basvurusu(db, basvuru_id, kullanici))


# --- belgeler ----------------------------------------------------------------------


def _belge_sakla(db: Session, basvuru: Basvuru, kullanici: Kullanici, tur: str, icerik: bytes, mime: str,
                 uzanti: str, ad: str | None) -> Belge:
    belge = bi.belge_ekle(
        db, basvuru, kullanici, tur, belge_dosyasi.kaydet(icerik, uzanti), belge_dosyasi.ozgun_ad_temizle(ad),
        belge_dosyasi.ozet(icerik), mime, len(icerik),
        resimler=pdf_inceleme.resimleri_bul(icerik)
        if mime == "application/pdf" and tur not in OKUL_BELGELERI else None)
    imza_kontrolu.bekliyor_isaretle(belge)
    return belge


async def _dosyayi_oku(db: Session, basvuru_id: int, kullanici: Kullanici,
                       dosya: UploadFile) -> tuple[Basvuru, bytes, float]:
    """Dosya kilit alınmadan okunur: kilit tutulurken beklenirse aynı başvuruya gelen ikinci yükleme sunucuyu durdurur."""
    en_cok_mb = ayarlar.deger(db, _kendi_basvurusu(db, basvuru_id, kullanici).donem_id, "en_buyuk_dosya_mb")
    icerik = await dosya.read(int(en_cok_mb * 1024 * 1024) + 1)
    return _kendi_basvurusu(db, basvuru_id, kullanici, kilitle=True), icerik, en_cok_mb


@router.post("/basvurular/{basvuru_id}/imzali-form", status_code=202)
async def imzali_form_yukle(
    basvuru_id: int, dosya: UploadFile = File(...),
    kullanici: Kullanici = Depends(OGRENCI), db: Session = Depends(db_oturumu),
) -> dict:
    """İmzalı ve kaşeli formların tek PDF taraması. EK-2 de gerekiyorsa ilk sayfa kabul formu (EK-1 ya da
    EK-1A), kalan sayfalar EK-2 olarak ayrılır; her biri kendi türünde okunur ve kontrol edilir."""
    basvuru, icerik, en_cok_mb = await _dosyayi_oku(db, basvuru_id, kullanici, dosya)
    kabul = bi.kabul_formu(basvuru.staj_turu)
    try:
        bi.belge_yuklenebilir_mi(db, basvuru, kabul)
        belge_dosyasi.boyutu_denetle(icerik, en_cok_mb)
        if not icerik.startswith(b"%PDF-"):
            raise bi.IsKuraliHatasi(415, "İmzalı formu tek PDF dosyası olarak tarayıp yükle.")
        parcalar = {kabul: icerik}
        if bi.durum_hesapla(db, basvuru).ek2_gerekli:
            parcalar = dict(zip((kabul, "EK-2"), pdf_inceleme.ilk_sayfayi_ayir(icerik)))
    except bi.IsKuraliHatasi as e:
        raise _hata(e)
    except belge_dosyasi.DosyaHatasi as e:
        raise HTTPException(e.durum_kodu, {"mesaj": str(e)})
    for tur, parca in parcalar.items():
        _belge_sakla(db, basvuru, kullanici, tur, parca, "application/pdf", ".pdf", dosya.filename)
    db.commit()
    await run_in_threadpool(okuma_isi.hemen_calistir)
    return basvuru_detay(db, basvuru)


@router.post("/basvurular/{basvuru_id}/belgeler/{tur}", status_code=202)
async def belge_yukle(
    basvuru_id: int, tur: str, dosya: UploadFile = File(...),
    kullanici: Kullanici = Depends(OGRENCI), db: Session = Depends(db_oturumu),
) -> dict:
    """Belge yüklenir, okuma arka planda yapılır. Durum GET /api/belgeler/{id} ile sorulur."""
    basvuru, icerik, en_cok_mb = await _dosyayi_oku(db, basvuru_id, kullanici, dosya)
    tur = tur.upper()
    try:
        bi.belge_yuklenebilir_mi(db, basvuru, tur)
        belge_dosyasi.boyutu_denetle(icerik, en_cok_mb)
        mime, uzanti = belge_dosyasi.tur_bul(icerik)
    except bi.IsKuraliHatasi as e:
        raise _hata(e)
    except belge_dosyasi.DosyaHatasi as e:
        raise HTTPException(e.durum_kodu, {"mesaj": str(e)})
    belge = _belge_sakla(db, basvuru, kullanici, tur, icerik, mime, uzanti, dosya.filename)
    db.commit()
    await run_in_threadpool(okuma_isi.hemen_calistir)
    return {"belge": _belge_bilgisi(belge), "basvuru_durumu": basvuru.durum}


def _gorebilir_mi(db: Session, belge: Belge, kullanici: Kullanici) -> bool:
    if kullanici.rol in BELGE_ACABILEN:
        return True
    if kullanici.rol != Rol.ogrenci:
        # Danışman ve staj bürosu komisyondan belge açamaz; denemesi de kaydedilir.
        bi.islem_yaz(db, "belge_acma_reddedildi", kullanici_id=kullanici.id, basvuru_id=belge.basvuru_id,
                     belge_id=belge.id, neden="Belgeyi yalnızca komisyon üyesi açabilir.")
        db.commit()
        raise HTTPException(403, "Belgeyi yalnızca komisyon üyesi açabilir.")
    # Sicil fişi gizlidir; öğrenci kendi fişini de açamaz
    return belge.tur != staj_sonu.SICIL and db.get(Basvuru, belge.basvuru_id).ogrenci_id == kullanici.id


@router.get("/belgeler/{belge_id}")
def belge_durumu(belge_id: int, kullanici: Kullanici = Depends(gecerli_kullanici),
                 db: Session = Depends(db_oturumu)) -> dict:
    belge = db.get(Belge, belge_id)
    if belge is None or not _gorebilir_mi(db, belge, kullanici):
        raise HTTPException(404, "Belge bulunamadı.")
    return _belge_bilgisi(belge)


@router.get("/belgeler/{belge_id}/dosya")
def belge_ac(belge_id: int, kullanici: Kullanici = Depends(gecerli_kullanici), db: Session = Depends(db_oturumu)):
    """Belgeyi yalnızca sahibi ve komisyon üyesi açabilir; her açılış işlem kaydına yazılır."""
    belge = db.get(Belge, belge_id)
    if belge is None or not _gorebilir_mi(db, belge, kullanici):
        raise HTTPException(404, "Belge bulunamadı.")
    try:
        icerik = belge_dosyasi.oku(belge.dosya_adi)
    except belge_dosyasi.DosyaHatasi:
        raise HTTPException(404, "Belge bulunamadı.")
    bi.islem_yaz(db, "belge_acildi", kullanici_id=kullanici.id, basvuru_id=belge.basvuru_id, belge_id=belge.id)
    db.commit()
    uzanti = PurePosixPath(belge.dosya_adi).suffix
    return Response(
        icerik, media_type=belge.mime_turu,
        headers={"Content-Disposition": f"inline; filename*=utf-8''{quote(belge.tur + uzanti)}",
                 "X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"},
    )


# --- düzeltme, EK-3, onay, gönderim --------------------------------------------------


class DuzeltmeIstegi(BaseModel):
    belge: str
    alan: str
    deger: str | None = Field(default=None, max_length=300)


@router.put("/basvurular/{basvuru_id}/duzeltme")
def duzeltme(basvuru_id: int, istek: DuzeltmeIstegi, kullanici: Kullanici = Depends(OGRENCI),
             db: Session = Depends(db_oturumu)) -> dict:
    """"Yanlış okunmuş" deyip doğrusunu yaz ya da imza/kaşe için "formumda var" de (deger: "var").
    deger boş gönderilirse düzeltme geri alınır."""
    basvuru = _kendi_basvurusu(db, basvuru_id, kullanici, kilitle=True)
    try:
        bi.duzelt(db, basvuru, kullanici, istek.belge.upper(), istek.alan, istek.deger)
    except bi.IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()
    return basvuru_detay(db, basvuru)


@router.get("/basvurular/{basvuru_id}/ek3")
def ek3(basvuru_id: int, kullanici: Kullanici = Depends(OGRENCI), db: Session = Depends(db_oturumu)) -> dict:
    basvuru = _kendi_basvurusu(db, basvuru_id, kullanici)
    durum = bi.durum_hesapla(db, basvuru)
    return {**gizli_ek3(bi.ek3_olustur(durum)), "onay": None if durum.gecerli_onay is None
            else {"zaman": durum.gecerli_onay.zaman}}


@router.post("/basvurular/{basvuru_id}/onay")
def onay(basvuru_id: int, kullanici: Kullanici = Depends(OGRENCI), db: Session = Depends(db_oturumu)) -> dict:
    basvuru = _kendi_basvurusu(db, basvuru_id, kullanici, kilitle=True)
    try:
        bi.onayla(db, basvuru, kullanici)
    except bi.IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()
    return basvuru_detay(db, basvuru)


@router.post("/basvurular/{basvuru_id}/gonder")
def gonder(basvuru_id: int, kullanici: Kullanici = Depends(OGRENCI), db: Session = Depends(db_oturumu)):
    basvuru = _kendi_basvurusu(db, basvuru_id, kullanici, kilitle=True)
    try:
        bi.gonder(db, basvuru, kullanici)
    except bi.IsKuraliHatasi as e:
        return JSONResponse(status_code=e.durum_kodu, content={"detail": {"mesaj": str(e), **e.ayrinti}})
    db.commit()
    return basvuru_detay(db, basvuru)



@router.post("/basvurular/{basvuru_id}/geri-cek")
def geri_cek(basvuru_id: int, kullanici: Kullanici = Depends(OGRENCI), db: Session = Depends(db_oturumu)) -> dict:
    """Komisyon incelemeye almadan başvuruyu geri çeker; öğrenci yeniden değiştirebilir."""
    basvuru = _kendi_basvurusu(db, basvuru_id, kullanici, kilitle=True)
    try:
        bi.geri_cek(db, basvuru, kullanici)
    except bi.IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()
    return basvuru_detay(db, basvuru)


# --- boş formlar ---------------------------------------------------------------------

BOS_FORMLAR = {"EK-1": "EK-1.docx", "EK-1A": "EK-1A.docx", "EK-2": "EK-2.docx",
               "SICIL-FISI": "Sicil_fisi.docx", "DEFTER-KAPAGI": "Defter_kapagi.docx",
               "DEFTER-SAYFASI": "Defter_sayfasi.docx"}


@router.get("/bos-formlar/{tur}")
def bos_form(tur: str):
    """Kökteki bos_formlar/ klasöründeki boş resmî formlar. Okulun sitesinde de açık oldukları için giriş istenmez."""
    ad = BOS_FORMLAR.get(tur.upper())
    yol = Path(yapilandirma().bos_formlar_klasoru) / ad if ad else None
    if yol is None or not yol.is_file():
        raise HTTPException(404, "Boş form bulunamadı.")
    return FileResponse(
        yol, filename=ad,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"X-Content-Type-Options": "nosniff"},
    )

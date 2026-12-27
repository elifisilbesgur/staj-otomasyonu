"""Başlangıç verisi: takvim, tatiller, 2027 yaz dönemi, ayarlar ve uydurma kullanıcılar.

Kaç kez çalıştırılırsa çalıştırılsın aynı sonucu verir: var olan kaydı tekrar eklemez.
Bütün kullanıcılar uydurmadır; komisyon başkanı ve üyesi dışındakiler @ornek.test adresindedir.

Çalıştırma: python -m app.baslangic_verisi
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import ayarlar
from app.kontrol_listesi import maddeleri_yaz
from app.modeller import (
    AkademikTakvim,
    Donem,
    Kullanici,
    Rol,
    StajTuru,
    Tatil,
    TatilTuru,
)
from app.takvim_verisi import (
    AKADEMIK_TAKVIM_2026_2027,
    AKADEMIK_YIL,
    TAM_TATILLER_2027,
    YARIM_GUNLER_2027,
)
from app.tarih import yaz_basvuru_donemi
from app.veritabani import OturumYap
from app.yapilandirma import yapilandirma

# ornek_formlar/beklenen.json'daki 01-08 formlarının kişileri. Ad ve numara formdakiyle aynı
# olmalı; yoksa 6 numaralı kontrol (hesapla aynı mı) hep hata verir.
UYDURMA_OGRENCILER = [
    ("ogrenci1@ornek.test", "Deniz Uydurma", "202313709901", "0555 000 00 01"),
    ("ogrenci2@ornek.test", "Ege Örnekçi", "202313709902", "0555 000 00 02"),
    ("ogrenci3@ornek.test", "Ceren Denemeci", "202313709903", "0555 000 00 03"),
    ("ogrenci4@ornek.test", "Barış Hayalioğlu", "202313709904", "0555 000 00 04"),
    ("ogrenci5@ornek.test", "İrem Testsoy", "202313709905", "0555 000 00 05"),
    ("ogrenci6@ornek.test", "Kaan Sahteoğlu", "202313709906", "0555 000 00 06"),
    ("ogrenci7@ornek.test", "Melis Kurgu", "202313709907", "0555 000 00 07"),
    ("ogrenci8@ornek.test", "Onur Yapmacık", "202313709908", "0555 000 00 08"),
]


def _kullanici(
    db: Session, eposta: str, ad: str, rol: Rol, ogrenci_no: str | None = None, telefon: str | None = None
) -> None:
    """Hesap yoksa açar. Uydurma öğrenci hesabı varsa adını, numarasını ve telefonunu
    örnek formlara göre günceller (yerelde önceden açılmış hesaplar için)."""
    eposta = eposta.lower()
    if ogrenci_no and db.scalar(select(Kullanici.id).where(
            Kullanici.ogrenci_no == ogrenci_no, Kullanici.eposta != eposta)) is not None:
        return          # denerken bu numarayla başka hesap açılmış; numara tek hesapta olur
    kullanici = db.scalar(select(Kullanici).where(Kullanici.eposta == eposta))
    if kullanici is None:
        db.add(Kullanici(eposta=eposta, ad_soyad=ad, rol=rol, ogrenci_no=ogrenci_no, telefon=telefon))
    elif rol == Rol.ogrenci:
        kullanici.ad_soyad, kullanici.ogrenci_no = ad, ogrenci_no
        kullanici.telefon = kullanici.telefon or telefon


def yukle(db: Session) -> None:
    for olay, bas, son in AKADEMIK_TAKVIM_2026_2027:
        if db.scalar(select(AkademikTakvim).where(
            AkademikTakvim.akademik_yil == AKADEMIK_YIL, AkademikTakvim.olay == olay
        )) is None:
            db.add(AkademikTakvim(akademik_yil=AKADEMIK_YIL, olay=olay, baslangic=bas, bitis=son))

    mevcut_tatiller = set(db.scalars(select(Tatil.tarih)))
    for liste, tur in ((TAM_TATILLER_2027, TatilTuru.tam), (YARIM_GUNLER_2027, TatilTuru.yarim)):
        for tarih, ad in liste:
            if tarih not in mevcut_tatiller:
                db.add(Tatil(tarih=tarih, tur=tur, ad=ad))
    db.flush()

    # 2027 yaz dönemi: 1 Haziran - 15 Temmuz (öğrenciye yazılan son gün).
    donem = db.scalar(select(Donem).where(Donem.yil == 2027, Donem.staj_turu == StajTuru.yaz))
    if donem is None:
        acilis, kapanis = yaz_basvuru_donemi(2027)
        donem = Donem(yil=2027, staj_turu=StajTuru.yaz, acilis=acilis, kapanis=kapanis)
        db.add(donem)
        db.flush()
    # Dönem içi staj: açılış ve kapanış günü yok, staj başlamadan başvurulur.
    donem_ici = db.scalar(select(Donem).where(Donem.yil == 2027, Donem.staj_turu == StajTuru.donem_ici))
    if donem_ici is None:
        donem_ici = Donem(yil=2027, staj_turu=StajTuru.donem_ici)
        db.add(donem_ici)
        db.flush()
    for d in (donem, donem_ici):
        ayarlar.varsayilanlari_yaz(db, d)
        maddeleri_yaz(db, d)

    _kullanici(db, yapilandirma().baskan_eposta, "Komisyon Başkanı (deneme)", Rol.baskan)
    # Gerçek başkan adresi girilmişse tanıtım için uydurma bir başkan hesabı da açılır (DEMO_GIRIS_KODU ile girer).
    if yapilandirma().baskan_eposta.lower() != "baskan@ornek.test":
        _kullanici(db, "baskan@ornek.test", "Komisyon Başkanı (deneme)", Rol.baskan)
    _kullanici(db, yapilandirma().komisyon_uyesi_eposta, "Komisyon Üyesi (deneme)", Rol.uye)
    _kullanici(db, "danisman@ornek.test", "Danışman Hoca (deneme)", Rol.danisman)
    _kullanici(db, "buro@ornek.test", "Staj Bürosu (deneme)", Rol.buro)
    for eposta, ad, no, telefon in UYDURMA_OGRENCILER:
        _kullanici(db, eposta, ad, Rol.ogrenci, no, telefon)


def main() -> None:
    with OturumYap() as db:
        yukle(db)
        db.commit()
    print("Başlangıç verisi hazır.")


if __name__ == "__main__":
    main()

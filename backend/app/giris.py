"""Üyelik ve e-posta koduyla giriş (güncel_ayarlar 4. bölüm).

Şifre yoktur: e-postaya gelen tek kullanımlık kod hem e-postayı doğrular hem oturumu açar.

Üyelik (öğrenci):
1. Öğrenci numarasını, adını, telefonunu ve okul e-postasını yazar. Numara kullanıcı adı olur.
   Okul adresi numara@ogr.balikesir.edu.tr olduğu için adresteki numara yazılanla aynı olmalıdır.
2. E-postasına gelen kodu yazar; hesap ancak o zaman açılır. Rolü her zaman öğrencidir.

Giriş:
1. Kullanıcı öğrenci numarasını ya da e-postasını yazar, hesabındaki e-postaya kod gider.
   Kodun kendisi saklanmaz, yalnızca özeti (HMAC-SHA256) saklanır. E-posta sunucusu ayarlı değilse
   geliştirmede kod terminale yazılır.
2. Kod doğruysa rol bilgisi taşıyan JWT, httpOnly çereze yazılır; sayfadaki JavaScript onu okuyamaz.
   Öğrenci alan adından gelen kayıtsız kişinin hesabı da burada açılır, eksik bilgisi ilk girişte sorulur.
3. Her istekte çerezdeki JWT doğrulanır; rol ve hesabın açık olduğu veritabanından okunur.

Görevli hesaplarını (komisyon üyesi, danışman, büro) komisyon başkanı açar (app.hesap_api).
"""

import hashlib
import hmac
import logging
import secrets
from datetime import timedelta

import jwt
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from pydantic import AliasChoices, BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import eposta as eposta_kutusu, hesaplar, saat
from app.modeller import GirisKodu, Kullanici, Rol
from app.veritabani import db_oturumu
from app.yapilandirma import yapilandirma

log = logging.getLogger("uvicorn.error")

KOD_HANE = 6
KOD_GECERLILIK = timedelta(minutes=10)
EN_COK_YANLIS = 5
YENI_KOD_BEKLEME = timedelta(seconds=60)
OTURUM_SURESI = timedelta(hours=8)
CEREZ_ADI = "staj_oturum"
JWT_ALGORITMA = "HS256"

GENEL_MESAJ = ("E-posta adresi kayıtlıysa giriş kodu gönderildi. Birkaç dakikada gelmezse Gereksiz (Önemsiz) "
               "klasörüne de bak.")
NUMARA_MESAJI = "Öğrenci numarası kayıtlıysa hesaptaki e-postaya giriş kodu gönderildi."
KOD_HATASI = "Kod yanlış ya da süresi dolmuş. Yeni kod isteyin."

router = APIRouter(prefix="/api/giris", tags=["giriş"])


# --- Yardımcılar -------------------------------------------------------------


def kod_ozeti(kod: str) -> str:
    anahtar = yapilandirma().jwt_gizli_anahtar.encode()
    return hmac.new(anahtar, kod.encode(), hashlib.sha256).hexdigest()


def _alan_adi(eposta: str) -> str | None:
    if eposta.count("@") != 1 or not eposta.split("@")[0]:
        return None
    return eposta.rsplit("@", 1)[1]


def alan_adi_izinli(eposta: str) -> bool:
    return _alan_adi(eposta) in yapilandirma().alan_adlari


def ogrenci_alan_adi_mi(eposta: str) -> bool:
    return _alan_adi(eposta) in yapilandirma().ogrenci_alan_adlari_kumesi


def jwt_uret(kullanici: Kullanici) -> str:
    simdi = saat.simdi()
    yuk = {
        "sub": str(kullanici.id),
        "rol": kullanici.rol.value,
        "iat": simdi,
        "exp": simdi + OTURUM_SURESI,
    }
    return jwt.encode(yuk, yapilandirma().jwt_gizli_anahtar, algorithm=JWT_ALGORITMA)


def _kullanici_bul(db: Session, eposta: str) -> Kullanici | None:
    return db.scalar(select(Kullanici).where(Kullanici.eposta == eposta))


# --- Uç noktalar -------------------------------------------------------------


class KodIstegi(BaseModel):
    # Öğrenci numarası ya da e-posta
    kullanici_adi: str = Field(max_length=255, validation_alias=AliasChoices("kullanici_adi", "eposta"))


class KodGirisi(KodIstegi):
    # Yalnızca bu iki alan okunur; istekte "rol" gönderilse de dikkate alınmaz.
    kod: str = Field(max_length=20)


def _epostaya_cevir(db: Session, kullanici_adi: str) -> str | None:
    """Numara yazıldıysa hesaptaki e-postayı bulur; numara kayıtlı değilse None."""
    ad = kullanici_adi.strip().lower()
    if "@" in ad:
        return ad
    return db.scalar(select(Kullanici.eposta).where(Kullanici.ogrenci_no == ad, Kullanici.rol == Rol.ogrenci))


def _kod_gonder(db: Session, eposta: str) -> None:
    simdi = saat.simdi()
    son_kod = db.scalar(
        select(GirisKodu)
        .where(GirisKodu.eposta == eposta)
        .order_by(GirisKodu.olusturma.desc())
        .limit(1)
    )
    if son_kod is not None and simdi - son_kod.olusturma < YENI_KOD_BEKLEME:
        kalan = YENI_KOD_BEKLEME - (simdi - son_kod.olusturma)
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"Yeni kod için {int(kalan.total_seconds()) + 1} saniye bekleyin.",
        )

    # Yeni kod gelince eskiler geçersiz olur.
    db.execute(
        update(GirisKodu)
        .where(GirisKodu.eposta == eposta, GirisKodu.kullanildi.is_(False))
        .values(iptal=True)
    )
    kod = f"{secrets.randbelow(10**KOD_HANE):0{KOD_HANE}d}"
    if yapilandirma().gelistirme and yapilandirma().e2e_giris_kodu:
        kod = yapilandirma().e2e_giris_kodu   # yalnızca uçtan uca testlerde (e2e/)
    # Yalnızca var olan uydurma hesaplar; sabit kodla yeni hesap açılamaz.
    demo = yapilandirma().demo_hesabi_mi(eposta) and db.scalar(
        select(Kullanici.id).where(Kullanici.eposta == eposta)) is not None
    if demo:
        kod = yapilandirma().demo_giris_kodu.get_secret_value()   # tanıtım: uydurma hesaba e-posta gitmez
    kayit = GirisKodu(
        eposta=eposta,
        kod_ozeti=kod_ozeti(kod),
        olusturma=simdi,
        son_gecerlilik=simdi + KOD_GECERLILIK,
    )
    db.add(kayit)
    db.commit()
    if demo:
        return

    try:
        gitti = eposta_kutusu.gonder(
            eposta, "Staj sistemi giriş kodun",
            f"Giriş kodun: {kod}\n\nKod {int(KOD_GECERLILIK.total_seconds()) // 60} dakika geçerlidir ve bir kez "
            "kullanılır. Bu kodu sen istemediysen bu e-postayı yok say.\n",
        )
    except eposta_kutusu.EpostaHatasi as e:
        log.error("Giriş kodu e-postası gönderilemedi: %s", e)
        db.delete(kayit)            # hemen yeniden denenebilsin
        db.commit()
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "E-posta gönderilemedi. Biraz sonra yeniden deneyin.") from None
    if not gitti and yapilandirma().gelistirme:
        log.warning("[GELİŞTİRME] %s için giriş kodu: %s", eposta, kod)


def _kodu_dogrula(db: Session, eposta: str | None, kod: str) -> GirisKodu:
    """Kod doğruysa kaydını döndürür; kullanıldı işaretini çağıran koyar."""
    hata = HTTPException(status.HTTP_400_BAD_REQUEST, KOD_HATASI)
    if eposta is None:
        raise hata
    kayit = db.scalar(
        select(GirisKodu)
        .where(
            GirisKodu.eposta == eposta,
            GirisKodu.kullanildi.is_(False),
            GirisKodu.iptal.is_(False),
        )
        .order_by(GirisKodu.olusturma.desc())
        .limit(1)
        .with_for_update()
    )
    if kayit is None or saat.simdi() > kayit.son_gecerlilik:
        raise hata

    if not hmac.compare_digest(kayit.kod_ozeti, kod_ozeti(kod.strip())):
        kayit.yanlis_deneme += 1
        if kayit.yanlis_deneme >= EN_COK_YANLIS:
            kayit.iptal = True
            db.commit()
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                f"{EN_COK_YANLIS} kez yanlış girildi, kod iptal edildi. Yeni kod isteyin.",
            )
        db.commit()
        kalan = EN_COK_YANLIS - kayit.yanlis_deneme
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Kod yanlış. {kalan} hakkınız kaldı.")
    return kayit


def oturum_ac(cevap: Response, kullanici: Kullanici) -> None:
    cevap.set_cookie(
        CEREZ_ADI,
        jwt_uret(kullanici),
        max_age=int(OTURUM_SURESI.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=not yapilandirma().gelistirme,
        path="/",
    )


def _giris_cevabi(kullanici: Kullanici) -> dict:
    return {"ad_soyad": kullanici.ad_soyad, "rol": kullanici.rol.value, "profil_eksik": kullanici.profil_eksik}


@router.get("/secenekler")
def secenekler() -> dict:
    return {"microsoft": yapilandirma().microsoft_acik}


@router.post("/kod-iste")
def kod_iste(istek: KodIstegi, db: Session = Depends(db_oturumu)) -> dict:
    numara_mi = "@" not in istek.kullanici_adi
    mesaj = NUMARA_MESAJI if numara_mi else GENEL_MESAJ
    eposta = _epostaya_cevir(db, istek.kullanici_adi)
    if eposta is not None and not alan_adi_izinli(eposta):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Okul e-posta adresinizle giriş yapın.")

    kullanici = None if eposta is None else _kullanici_bul(db, eposta)
    kayitsiz = kullanici is None and (eposta is None or not ogrenci_alan_adi_mi(eposta))
    if kayitsiz or (kullanici is not None and not kullanici.aktif):
        # Kimin kayıtlı olduğu dışarıdan anlaşılmasın diye aynı mesaj döner.
        if yapilandirma().gelistirme:
            log.info("[GELİŞTİRME] %s kayıtlı değil ya da hesabı kapalı, kod üretilmedi.", istek.kullanici_adi)
        return {"mesaj": mesaj}
    _kod_gonder(db, eposta)
    return {"mesaj": mesaj}


@router.post("/kod-gir")
def kod_gir(istek: KodGirisi, response: Response, db: Session = Depends(db_oturumu)) -> dict:
    eposta = _epostaya_cevir(db, istek.kullanici_adi)
    kayit = _kodu_dogrula(db, eposta, istek.kod)
    kullanici = _kullanici_bul(db, eposta)
    if kullanici is None:
        if not ogrenci_alan_adi_mi(eposta):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, KOD_HATASI)
        # Hesap ancak kod doğrulandıktan sonra açılır; rol her zaman öğrencidir.
        kullanici = Kullanici(eposta=eposta, rol=Rol.ogrenci)
        db.add(kullanici)
    elif not kullanici.aktif:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, KOD_HATASI)

    kayit.kullanildi = True
    db.commit()
    oturum_ac(response, kullanici)
    return _giris_cevabi(kullanici)


# --- Üyelik ------------------------------------------------------------------


class UyelikIstegi(BaseModel):
    ogrenci_no: str = Field(max_length=20)
    ad_soyad: str = Field(max_length=200)
    telefon: str = Field(max_length=20)
    eposta: str = Field(max_length=255)


class UyelikOnayi(UyelikIstegi):
    kod: str = Field(max_length=20)


def _uyelik_denetle(db: Session, istek: UyelikIstegi) -> dict:
    """Temizlenmiş bilgileri döndürür; kurala uymuyorsa HTTPException."""
    eposta = istek.eposta.strip().lower()
    b = {"ad_soyad": " ".join(istek.ad_soyad.split()), "telefon": istek.telefon.strip()}
    if not all(b.values()):
        raise HTTPException(422, "Bütün alanları doldurun.")
    if not ogrenci_alan_adi_mi(eposta):
        raise HTTPException(422, "Okulun verdiği öğrenci e-postasını yaz.")
    var = _kullanici_bul(db, eposta)
    if var is not None and not var.profil_eksik:
        raise HTTPException(409, "Bu e-postayla açılmış bir hesap var. Giriş yap.")
    try:
        b["ogrenci_no"] = hesaplar.numara_denetle(istek.ogrenci_no)
        hesaplar.eposta_numarayla_uyumlu(eposta, b["ogrenci_no"])
        hesaplar.numara_bos_mu(db, b["ogrenci_no"], haric_id=var.id if var else None)
    except hesaplar.HesapHatasi as e:
        raise HTTPException(e.durum, str(e)) from None
    return {**b, "eposta": eposta}


@router.post("/uye-ol")
def uye_ol(istek: UyelikIstegi, db: Session = Depends(db_oturumu)) -> dict:
    """Bilgileri denetler ve e-postaya doğrulama kodu gönderir. Hesap henüz açılmaz."""
    bilgi = _uyelik_denetle(db, istek)
    var = _kullanici_bul(db, bilgi["eposta"])
    if var is None or var.aktif:
        _kod_gonder(db, bilgi["eposta"])
    return {"mesaj": f"{bilgi['eposta']} adresine doğrulama kodu gönderdik."}


@router.post("/uyelik-tamamla", status_code=201)
def uyelik_tamamla(istek: UyelikOnayi, response: Response, db: Session = Depends(db_oturumu)) -> dict:
    """Kod doğruysa hesabı açar ve oturumu başlatır."""
    bilgi = _uyelik_denetle(db, istek)
    kayit = _kodu_dogrula(db, bilgi["eposta"], istek.kod)
    kullanici = _kullanici_bul(db, bilgi["eposta"])
    if kullanici is None:
        kullanici = Kullanici(eposta=bilgi["eposta"], rol=Rol.ogrenci)
        db.add(kullanici)
    elif not kullanici.aktif:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, KOD_HATASI)
    kullanici.ad_soyad, kullanici.telefon = bilgi["ad_soyad"], bilgi["telefon"]
    kullanici.ogrenci_no = bilgi["ogrenci_no"]
    kayit.kullanildi = True
    try:
        db.commit()
    except IntegrityError:          # aynı anda aynı numarayla ikinci bir üyelik
        db.rollback()
        raise HTTPException(409, hesaplar.NUMARA_ALINMIS) from None
    oturum_ac(response, kullanici)
    return _giris_cevabi(kullanici)


@router.post("/cikis")
def cikis(response: Response) -> dict:
    response.delete_cookie(CEREZ_ADI, path="/")
    return {"mesaj": "Çıkış yapıldı."}


# --- Diğer uç noktaların kullandığı bağımlılıklar ----------------------------


def gecerli_kullanici(
    staj_oturum: str | None = Cookie(default=None),
    db: Session = Depends(db_oturumu),
) -> Kullanici:
    yetkisiz = HTTPException(status.HTTP_401_UNAUTHORIZED, "Giriş yapın.")
    if not staj_oturum:
        raise yetkisiz
    try:
        yuk = jwt.decode(staj_oturum, yapilandirma().jwt_gizli_anahtar, algorithms=[JWT_ALGORITMA])
    except jwt.PyJWTError:
        raise yetkisiz
    kullanici = db.get(Kullanici, int(yuk["sub"]))
    if kullanici is None or not kullanici.aktif:
        raise yetkisiz
    return kullanici


def rol_gerekli(*roller: Rol):
    """Uç noktayı yalnızca verilen rollere açar. Rol JWT'den değil veritabanından okunur."""

    def kontrol(kullanici: Kullanici = Depends(gecerli_kullanici)) -> Kullanici:
        if kullanici.rol not in roller:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Bu sayfaya erişim yetkiniz yok.")
        return kullanici

    return kontrol

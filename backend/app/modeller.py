"""Veritabanı tabloları (2. aşama). Kalan tablolar ait oldukları aşamada eklenecek.

Tablolar ve ilişkileri:
- kullanicilar: herkesin hesabı; rol buradan gelir, e-posta alan adından değil.
- giris_kodlari: e-postaya giden kodların yalnızca özeti (hash). E-posta adresine bağlıdır,
  çünkü kayıtsız öğrencinin hesabı kod doğrulandıktan sonra açılır.
- donemler: yıl ve staj türüne göre başvuru dönemi.
- ayarlar: her dönemin kendi ayarları (dönem -> ayarlar). Bir dönemin ayarı değişince
  başka dönem etkilenmez.
- ayar_gecmisi: her değişikliğin eski ve yeni değeri, kim, ne zaman (ayar -> geçmiş).
- akademik_takvim, tatiller: bütünleme, ders dönemleri, resmi tatiller ve yarım günler.

Başvuru tabloları (3. aşama):
- basvurular: öğrencinin bir stajı (dönem, tür, kaçıncı staj, günler, durum).
- basvuru_formlari: başvurunun ilk üç adımında yazılanlar. Taslakken başvuruya bağlı değildir;
  staj tarihleri seçilince başvuru açılır ve form ona bağlanır.
- belgeler: yüklenen dosyalar. Eskisi silinmez; aynı türde son yüklenen geçerlidir.
- okumalar: bir belgenin okuma sonucu (modelin değerleri) ve öğrencinin düzeltmeleri.
- onaylar: EK-3 onay kutusunun ne zaman, hangi bilgilerle işaretlendiği; sıfırlanınca geçersiz olur.
- izinler: farklı başlangıç günü ve geç başvuru istekleri; hocanın cevabı.
- kontrol_maddeleri: her dönemin kontrol listesi, madde açık mı, sorun olunca ne olur.
- kontrol_sonuclari: her başvuruda her maddenin son sonucu.
- talepler: onaylanan staj için öğrencinin iptal ya da tarih değişikliği talebi ve komisyonun kararı.
- staj_sonu: staj bitince teslim edilenler, komisyonun değerlendirmesi ve sonuç.
- bildirimler: kişiye giden bildirimler; okundu mu, e-postası gitti mi.
- islem_kaydi: durum geçişleri, yüklemeler, belge açmalar, düzeltmeler: kim, ne, ne zaman, neden.
"""

from __future__ import annotations

import enum
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.sifreleme import SifreliDuzeltmeler, SifreliEk3Ozeti, SifreliFormBilgileri, SifreliOkumaVerisi
from app.veritabani import Taban


class Rol(str, enum.Enum):
    ogrenci = "ogrenci"
    baskan = "baskan"        # komisyon başkanı: üyenin yaptığı her şey ve hesap yönetimi
    uye = "uye"              # komisyon üyesi: kararlar, toplu işlem ve yönetim paneli
    danisman = "danisman"
    buro = "buro"            # staj bürosu


# Karar, belge, toplu işlem ve yönetim panelinde ikisinin yetkisi aynıdır; birinin onayı yeterlidir.
KOMISYON = (Rol.baskan, Rol.uye)


class StajTuru(str, enum.Enum):
    yaz = "yaz"
    donem_ici = "donem_ici"


class TatilTuru(str, enum.Enum):
    tam = "tam"
    yarim = "yarim"


class Kullanici(Taban):
    __tablename__ = "kullanicilar"

    id: Mapped[int] = mapped_column(primary_key=True)
    eposta: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    # Kendiliğinden açılan öğrenci hesabında ilk girişte sorulur, o zamana kadar boştur.
    ad_soyad: Mapped[str | None] = mapped_column(String(200))
    rol: Mapped[Rol] = mapped_column(Enum(Rol, name="rol"))
    # Öğrencinin kullanıcı adı; bir numara tek hesapta olur.
    ogrenci_no: Mapped[str | None] = mapped_column(String(20), unique=True)
    telefon: Mapped[str | None] = mapped_column(String(20))
    # Kapatılan hesap giremez; kayıtları durur.
    aktif: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    # Microsoft ile bir kez girildiyse o hesabın değişmeyen kimliği
    microsoft_oid: Mapped[str | None] = mapped_column(String(36), unique=True)
    whatsapp_izni: Mapped[bool] = mapped_column(Boolean, default=False)
    # Kullanıcının seçtiği bildirim kanalları ve konuları; boşsa varsayılanlar (app.bildirimler.ayarlari)
    bildirim_ayarlari: Mapped[dict] = mapped_column(JSON, default=dict, server_default=text("'{}'"))
    # Telegram'da bota bağlandıysa sohbetin numarası (app.kanallar.telegram)
    telegram_sohbet_id: Mapped[str | None] = mapped_column(String(30))
    olusturma: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    @property
    def profil_eksik(self) -> bool:
        """Öğrencinin ilk girişte doldurması gereken bilgiler eksik mi?"""
        if self.rol != Rol.ogrenci:
            return False
        return not (self.ad_soyad and self.ogrenci_no and self.telefon)


class GirisKodu(Taban):
    __tablename__ = "giris_kodlari"

    id: Mapped[int] = mapped_column(primary_key=True)
    eposta: Mapped[str] = mapped_column(String(255), index=True)
    kod_ozeti: Mapped[str] = mapped_column(String(64))
    olusturma: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    son_gecerlilik: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    yanlis_deneme: Mapped[int] = mapped_column(Integer, default=0)
    kullanildi: Mapped[bool] = mapped_column(Boolean, default=False)
    iptal: Mapped[bool] = mapped_column(Boolean, default=False)


class Donem(Taban):
    __tablename__ = "donemler"
    __table_args__ = (UniqueConstraint("yil", "staj_turu"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    yil: Mapped[int] = mapped_column(Integer)
    staj_turu: Mapped[StajTuru] = mapped_column(Enum(StajTuru, name="staj_turu"))
    acilis: Mapped[date | None] = mapped_column(Date)
    kapanis: Mapped[date | None] = mapped_column(Date)

    ayarlar: Mapped[list[Ayar]] = relationship(back_populates="donem")


class Ayar(Taban):
    __tablename__ = "ayarlar"
    __table_args__ = (UniqueConstraint("donem_id", "ad"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    donem_id: Mapped[int] = mapped_column(ForeignKey("donemler.id", ondelete="CASCADE"), index=True)
    ad: Mapped[str] = mapped_column(String(100))
    deger: Mapped[Any] = mapped_column(JSON, nullable=True)
    acik: Mapped[bool] = mapped_column(Boolean, default=True)

    donem: Mapped[Donem] = relationship(back_populates="ayarlar")


class AyarGecmisi(Taban):
    __tablename__ = "ayar_gecmisi"

    id: Mapped[int] = mapped_column(primary_key=True)
    ayar_id: Mapped[int] = mapped_column(ForeignKey("ayarlar.id", ondelete="CASCADE"), index=True)
    eski_deger: Mapped[Any] = mapped_column(JSON, nullable=True)
    yeni_deger: Mapped[Any] = mapped_column(JSON, nullable=True)
    eski_acik: Mapped[bool] = mapped_column(Boolean)
    yeni_acik: Mapped[bool] = mapped_column(Boolean)
    degistiren_id: Mapped[int | None] = mapped_column(ForeignKey("kullanicilar.id"))
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PanelGecmisi(Taban):
    """Yönetim panelindeki her değişiklik: kim, ne zaman, neyi değiştirdi; geri alınabilir.

    tur: ayar, madde, madde_ekle, donem, takvim. anahtar: ayarın adı, madde no, "acilis"/"kapanis"
    ya da takvim olayı."""

    __tablename__ = "panel_gecmisi"

    id: Mapped[int] = mapped_column(primary_key=True)
    donem_id: Mapped[int] = mapped_column(ForeignKey("donemler.id", ondelete="CASCADE"), index=True)
    tur: Mapped[str] = mapped_column(String(20))
    anahtar: Mapped[str] = mapped_column(String(100))
    eski: Mapped[Any] = mapped_column(JSON, nullable=True)
    yeni: Mapped[Any] = mapped_column(JSON, nullable=True)
    etkilenen: Mapped[int] = mapped_column(Integer, default=0)      # durumu değişen başvuru sayısı
    geri_alinan_id: Mapped[int | None] = mapped_column(ForeignKey("panel_gecmisi.id"))
    degistiren_id: Mapped[int | None] = mapped_column(ForeignKey("kullanicilar.id"))
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AkademikTakvim(Taban):
    __tablename__ = "akademik_takvim"
    __table_args__ = (UniqueConstraint("akademik_yil", "olay"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    akademik_yil: Mapped[str] = mapped_column(String(9))     # ör. "2026-2027"
    olay: Mapped[str] = mapped_column(String(50))             # ör. "bahar_butunlemesi"
    baslangic: Mapped[date] = mapped_column(Date)
    bitis: Mapped[date] = mapped_column(Date)


class Tatil(Taban):
    __tablename__ = "tatiller"

    id: Mapped[int] = mapped_column(primary_key=True)
    tarih: Mapped[date] = mapped_column(Date, unique=True)
    tur: Mapped[TatilTuru] = mapped_column(Enum(TatilTuru, name="tatil_turu"))
    ad: Mapped[str] = mapped_column(String(100))


# --- Başvuru (3. aşama) ---------------------------------------------------------


class BasvuruDurumu(str, enum.Enum):
    """yol_haritası 7. bölüm."""

    taslak = "taslak"                          # belgeler yükleniyor
    eksik_var = "eksik_var"                    # alan, belge ya da tarih hatalı
    onay_bekliyor = "onay_bekliyor"            # EK-3 ekranında, kutu işaretlenmedi
    komisyonda = "komisyonda"                  # gönderildi; öğrenci geri çekebilir
    incelemede = "incelemede"                  # komisyon incelemeye aldı; öğrenciye kilitli
    duzeltme_istendi = "duzeltme_istendi"
    onaylandi = "onaylandi"
    buroda = "buroda"
    stajda = "stajda"
    belgeler_bekleniyor = "belgeler_bekleniyor"
    degerlendirmede = "degerlendirmede"
    tamamlandi = "tamamlandi"
    basarisiz = "basarisiz"                    # günlerin hepsi ya da bir bölümü kabul edilmedi
    reddedildi = "reddedildi"
    iptal = "iptal"


# Öğrencinin belge yükleyip bilgi düzeltebildiği durumlar
OGRENCIDE_DURUMLAR = {
    BasvuruDurumu.taslak, BasvuruDurumu.eksik_var, BasvuruDurumu.onay_bekliyor,
    BasvuruDurumu.duzeltme_istendi,
}


# Gönderilmiş, kararı verilmemiş başvurular
KARAR_BEKLEYEN_DURUMLAR = {BasvuruDurumu.komisyonda, BasvuruDurumu.incelemede}


class OkumaDurumu(str, enum.Enum):
    sirada = "sirada"                  # yüklendi, okunmayı bekliyor
    okunuyor = "okunuyor"
    okundu = "okundu"
    okuma_bekliyor = "okuma_bekliyor"  # servis hatası; belge saklandı, sonra yeniden denenir
    hata = "hata"                      # servis dışı bir okuma hatası


class Basvuru(Taban):
    __tablename__ = "basvurular"

    id: Mapped[int] = mapped_column(primary_key=True)
    donem_id: Mapped[int] = mapped_column(ForeignKey("donemler.id"), index=True)
    ogrenci_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"), index=True)
    staj_turu: Mapped[str] = mapped_column(String(20))
    kacinci_staj: Mapped[int] = mapped_column(Integer)
    baslangic: Mapped[date] = mapped_column(Date)
    bitis: Mapped[date] = mapped_column(Date)            # tarih.py hesaplar
    gun_sayisi: Mapped[int] = mapped_column(Integer, default=20, server_default="20")   # öğrencinin yazdığı iş günü
    # Staj önerilen günde (pazartesi) başlamıyorsa öğrencinin yazdığı gerekçe
    baslangic_gerekcesi: Mapped[str | None] = mapped_column(Text)
    cumartesi: Mapped[bool] = mapped_column(Boolean, default=False)
    # Dönem içi stajda çalışılan günler: 0 pazartesi ... 5 cumartesi. Yaz stajında boş.
    isaretli_gunler: Mapped[Any] = mapped_column(JSON(none_as_null=True), nullable=True)
    durum: Mapped[str] = mapped_column(String(30), default=BasvuruDurumu.taslak.value)
    gonderim_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # İlk gönderimin günü (app.saat "bugün"ü). Süre kuralı buna bakar; düzeltip yeniden göndermek değiştirmez.
    ilk_gonderim_gunu: Mapped[date | None] = mapped_column(Date)
    # "İncelemeye Al"a son basan komisyon üyesi ve zamanı; hepsi işlem kaydında da durur
    inceleyen_id: Mapped[int | None] = mapped_column(ForeignKey("kullanicilar.id"))
    inceleme_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Komisyonun düzeltilmesini istediği kısımlar (basvuru_islemleri.KISIMLAR). Boşsa hepsi açıktır.
    duzeltme_kisimlari: Mapped[Any] = mapped_column(JSON(none_as_null=True), nullable=True)
    olusturma: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    donem: Mapped[Donem] = relationship()
    ogrenci: Mapped[Kullanici] = relationship(foreign_keys=[ogrenci_id])
    inceleyen: Mapped[Kullanici | None] = relationship(foreign_keys=[inceleyen_id])
    belgeler: Mapped[list[Belge]] = relationship(back_populates="basvuru", order_by="Belge.id")
    form: Mapped[BasvuruFormu | None] = relationship(back_populates="basvuru", uselist=False)
    talepler: Mapped[list[Talep]] = relationship(back_populates="basvuru", order_by="Talep.id")
    staj_sonu: Mapped[StajSonu | None] = relationship(back_populates="basvuru", uselist=False)


class BasvuruFormu(Taban):
    """Öğrencinin başvuru adımlarında yazdıkları (app.basvuru_formu). Eksik ya da yanlış da saklanır."""

    __tablename__ = "basvuru_formlari"

    id: Mapped[int] = mapped_column(primary_key=True)
    ogrenci_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"), index=True)
    # Boşsa staj tarihleri henüz seçilmedi: yalnızca öğrencinin gördüğü taslak
    basvuru_id: Mapped[int | None] = mapped_column(ForeignKey("basvurular.id", ondelete="CASCADE"), unique=True)
    # {alan: değer}; TC ve IBAN şifreli durur
    bilgiler: Mapped[Any] = mapped_column(SifreliFormBilgileri, default=dict)
    guncelleme: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    basvuru: Mapped[Basvuru | None] = relationship(back_populates="form")
    ogrenci: Mapped[Kullanici] = relationship()


class Belge(Taban):
    __tablename__ = "belgeler"

    id: Mapped[int] = mapped_column(primary_key=True)
    basvuru_id: Mapped[int] = mapped_column(ForeignKey("basvurular.id", ondelete="CASCADE"), index=True)
    tur: Mapped[str] = mapped_column(String(10))                 # EK-1, EK-1A, EK-2, PROGRAM, TRANSKRIPT, EK-1-imza, DEFTER, DEKONT, SICIL
    dosya_adi: Mapped[str] = mapped_column(String(100))          # veri/ altında rastgele ad
    ozgun_ad: Mapped[str | None] = mapped_column(String(200))    # yalnızca ekranda gösterilir
    ozet: Mapped[str] = mapped_column(String(64), index=True)    # içeriğin SHA-256 özeti
    mime_turu: Mapped[str] = mapped_column(String(50))
    boyut: Mapped[int] = mapped_column(BigInteger)
    yukleyen_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"))
    yukleme: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Sistemin "bugün"ü (app.saat): 54 numaralı kontrol onay tarihini buna göre denetler
    yukleme_gunu: Mapped[date | None] = mapped_column(Date)
    # PDF iç yapısı incelendi mi (resimler tablosu dolu ya da boş); PDF değilse ya da incelenemediyse False
    pdf_incelendi: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    okuma_durumu: Mapped[str] = mapped_column(String(20), default=OkumaDurumu.sirada.value, index=True)
    okuma_denemesi: Mapped[int] = mapped_column(Integer, default=0)
    sonraki_deneme: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    okuma_hatasi: Mapped[str | None] = mapped_column(Text)
    # İmzalı formda yapay zekânın imza ve kaşe kontrolü (app.imza_kontrolu); yalnızca EK-1 ve EK-1A
    imza_kontrolu: Mapped[dict | None] = mapped_column(JSON)

    basvuru: Mapped[Basvuru] = relationship(back_populates="belgeler")
    okuma: Mapped[Okuma | None] = relationship(back_populates="belge", uselist=False)
    resimler: Mapped[list[BelgeResmi]] = relationship(order_by="BelgeResmi.id")


class BelgeResmi(Taban):
    """PDF içinde ayrı resim olarak eklenmiş görüntü (app.pdf_inceleme). Sayfa taramaları yazılmaz."""

    __tablename__ = "belge_resimleri"

    id: Mapped[int] = mapped_column(primary_key=True)
    belge_id: Mapped[int] = mapped_column(ForeignKey("belgeler.id", ondelete="CASCADE"), index=True)
    sayfa: Mapped[int] = mapped_column(Integer)
    ozet: Mapped[str] = mapped_column(String(64), index=True)    # resmin SHA-256 özeti
    oran: Mapped[float] = mapped_column(Float)                   # sayfada kapladığı alan oranı


class Okuma(Taban):
    __tablename__ = "okumalar"

    id: Mapped[int] = mapped_column(primary_key=True)
    belge_id: Mapped[int] = mapped_column(ForeignKey("belgeler.id", ondelete="CASCADE"), unique=True)
    saglayici: Mapped[str] = mapped_column(String(20))
    model: Mapped[str] = mapped_column(String(100))
    # Aynı dosya aynı ayarlarla yeniden yüklenirse bu anahtarla önceki okuma bulunur.
    onbellek_anahtari: Mapped[str] = mapped_column(String(64), index=True)
    onbellekten: Mapped[bool] = mapped_column(Boolean, default=False)
    # Modelin cevabı, olduğu gibi; yalnızca TC ve IBAN şifreli durur (app.sifreleme)
    veri: Mapped[Any] = mapped_column(SifreliOkumaVerisi)
    # Öğrencinin düzeltmeleri: {alan: {"deger": ..., "zaman": ...}}. Okunan değer veri'de kalır.
    duzeltmeler: Mapped[Any] = mapped_column(SifreliDuzeltmeler, default=dict)
    giris_token: Mapped[int] = mapped_column(Integer, default=0)
    cikis_token: Mapped[int] = mapped_column(Integer, default=0)
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    belge: Mapped[Belge] = relationship(back_populates="okuma")


class Onay(Taban):
    __tablename__ = "onaylar"

    id: Mapped[int] = mapped_column(primary_key=True)
    basvuru_id: Mapped[int] = mapped_column(ForeignKey("basvurular.id", ondelete="CASCADE"), index=True)
    ogrenci_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"))
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    bilgiler: Mapped[Any] = mapped_column(SifreliEk3Ozeti)   # onay anındaki EK-3 (TC ve IBAN şifreli)
    belge_idleri: Mapped[Any] = mapped_column(JSON)      # onay anındaki geçerli belgeler
    gecerli: Mapped[bool] = mapped_column(Boolean, default=True)
    sifirlanma_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sifirlanma_nedeni: Mapped[str | None] = mapped_column(Text)


class Izin(Taban):
    __tablename__ = "izinler"

    id: Mapped[int] = mapped_column(primary_key=True)
    basvuru_id: Mapped[int | None] = mapped_column(ForeignKey("basvurular.id", ondelete="CASCADE"), index=True)
    ogrenci_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"), index=True)
    # gec_basvuru (dönem kapandıktan sonra başvuru) ve sure_esnetme (10 gün kuralı): yalnızca komisyon
    # verir, öğrenciye giden veride yer almaz. farkli_gun eski kayıttır; artık gerekçe yazılıyor.
    tur: Mapped[str] = mapped_column(String(20))
    istenen_gun: Mapped[date | None] = mapped_column(Date)
    durum: Mapped[str] = mapped_column(String(20), default="bekliyor")  # bekliyor/onaylandi/reddedildi/iptal
    aciklama: Mapped[str | None] = mapped_column(Text)
    olusturma: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    cevaplayan_id: Mapped[int | None] = mapped_column(ForeignKey("kullanicilar.id"))
    cevap_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cevap_notu: Mapped[str | None] = mapped_column(Text)


class KontrolMaddesi(Taban):
    __tablename__ = "kontrol_maddeleri"
    __table_args__ = (UniqueConstraint("donem_id", "no"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    donem_id: Mapped[int] = mapped_column(ForeignKey("donemler.id", ondelete="CASCADE"), index=True)
    no: Mapped[int] = mapped_column(Integer)
    belge: Mapped[str] = mapped_column(String(50))
    aciklama: Mapped[str] = mapped_column(String(300))
    karar_veren: Mapped[str] = mapped_column(String(50))
    sorun_olursa: Mapped[str] = mapped_column(String(20))   # mesaj, soru, hocaya_duser, durur
    sabit: Mapped[bool] = mapped_column(Boolean, default=False)
    acik: Mapped[bool] = mapped_column(Boolean, default=True)


class KontrolSonucuKaydi(Taban):
    __tablename__ = "kontrol_sonuclari"
    __table_args__ = (UniqueConstraint("basvuru_id", "madde_no"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    basvuru_id: Mapped[int] = mapped_column(ForeignKey("basvurular.id", ondelete="CASCADE"), index=True)
    madde_no: Mapped[int] = mapped_column(Integer)
    sonuc: Mapped[str] = mapped_column(String(20))   # gecti, ogrenci_duzeltmeli, hocaya_duser, durur
    mesaj: Mapped[str | None] = mapped_column(Text)
    alanlar: Mapped[Any] = mapped_column(JSON, default=list)   # [{"belge": "EK-1", "alan": "..."}]
    duzeltilebilir: Mapped[bool] = mapped_column(Boolean, default=True)
    # Hocaya düşen madde bu başvuruya özgü mü (rutin bakılanlardan ayrı tutulur)
    dikkat: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Talep(Taban):
    """Onaylanan stajın iptali ya da tarihinin değişmesi için öğrencinin talebi (app.talepler).

    Neden sağlıkla ilgili olabilir; yalnızca öğrenci ve komisyon görür."""

    __tablename__ = "talepler"
    # Bir başvurunun aynı anda en çok bir bekleyen talebi olur
    __table_args__ = (Index("ix_talepler_tek_bekleyen", "basvuru_id", unique=True,
                            postgresql_where=text("durum = 'bekliyor'")),)

    id: Mapped[int] = mapped_column(primary_key=True)
    basvuru_id: Mapped[int] = mapped_column(ForeignKey("basvurular.id", ondelete="CASCADE"), index=True)
    tur: Mapped[str] = mapped_column(String(10))                 # iptal, tarih
    neden_turu: Mapped[str] = mapped_column(String(10))          # isyeri, saglik, diger
    aciklama: Mapped[str] = mapped_column(Text)
    # Talep anındaki tarihler; tarih değişince başvuruda yenisi yazar, eskisi burada kalır
    eski_baslangic: Mapped[date] = mapped_column(Date)
    eski_bitis: Mapped[date] = mapped_column(Date)
    yeni_baslangic: Mapped[date | None] = mapped_column(Date)
    yeni_bitis: Mapped[date | None] = mapped_column(Date)
    baslangic_gerekcesi: Mapped[str | None] = mapped_column(Text)    # yeni başlangıç önerilen günde değilse
    durum: Mapped[str] = mapped_column(String(20), default="bekliyor")  # bekliyor/onaylandi/reddedildi/geri_alindi
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    gun: Mapped[date] = mapped_column(Date)                      # talebin yapıldığı gün (app.saat "bugün"ü)
    cevaplayan_id: Mapped[int | None] = mapped_column(ForeignKey("kullanicilar.id"))
    cevap_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cevap_notu: Mapped[str | None] = mapped_column(Text)

    basvuru: Mapped[Basvuru] = relationship(back_populates="talepler")
    cevaplayan: Mapped[Kullanici | None] = relationship()


class StajSonu(Taban):
    """Staj bittikten sonraki teslim ve değerlendirme (app.staj_sonu). Yüklenen dosyalar belgeler tablosundadır."""

    __tablename__ = "staj_sonu"

    id: Mapped[int] = mapped_column(primary_key=True)
    basvuru_id: Mapped[int] = mapped_column(ForeignKey("basvurular.id", ondelete="CASCADE"), unique=True)
    vlog_baglantisi: Mapped[str | None] = mapped_column(String(500))
    danisman_id: Mapped[int | None] = mapped_column(ForeignKey("kullanicilar.id"))
    defter_sayfa: Mapped[int | None] = mapped_column(Integer)         # yüklenen PDF'in sayfa sayısı
    gonderim_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Süre buna göre ölçülür; düzeltip yeniden göndermek değiştirmez
    ilk_gonderim_gunu: Mapped[date | None] = mapped_column(Date)
    duzeltme_notu: Mapped[str | None] = mapped_column(Text)
    # Komisyon defterin kendisini de istediyse
    defter_istendi: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    defter_istek_notu: Mapped[str | None] = mapped_column(Text)
    # Elden teslim alınanlar: {"sicil_fisi": {"gun", "zaman", "uye_id"}}
    teslimler: Mapped[Any] = mapped_column(JSON, default=dict)
    # {"devam": "A", ...}; gizlidir, yalnızca komisyona gider
    sicil_notlari: Mapped[Any] = mapped_column(JSON, default=dict)
    kabul_gun: Mapped[int | None] = mapped_column(Integer)
    sonuc_notu: Mapped[str | None] = mapped_column(Text)
    sonuc_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sonuc_uye_id: Mapped[int | None] = mapped_column(ForeignKey("kullanicilar.id"))

    basvuru: Mapped[Basvuru] = relationship(back_populates="staj_sonu")


class Bildirim(Taban):
    """Öğrenciye, komisyona ya da staj bürosuna giden bildirim (app.bildirimler)."""

    __tablename__ = "bildirimler"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"), index=True)
    basvuru_id: Mapped[int | None] = mapped_column(ForeignKey("basvurular.id", ondelete="CASCADE"))
    baslik: Mapped[str] = mapped_column(String(100))
    metin: Mapped[str] = mapped_column(Text)
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    okunma: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # durum, duzeltme, hatirlatma, soru, komisyon (app.bildirimler.KATEGORILER)
    kategori: Mapped[str] = mapped_column(String(20), default="durum", server_default="durum")
    # Sitede açılacak sayfa, ör. /staj-sonu
    adres: Mapped[str | None] = mapped_column(String(200))
    # Dış kanallara (e-posta, Telegram ...) gönderim kayıtları açıldıysa zamanı; açılmadıysa sırada
    dagitim: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    gonderimler: Mapped[list["BildirimGonderimi"]] = relationship(
        back_populates="bildirim", cascade="all, delete-orphan", order_by="BildirimGonderimi.id")


class BildirimGonderimi(Taban):
    """Bir bildirimin bir kanaldan gönderilişi. Gidemezse artan aralıklarla yeniden denenir (app.bildirimler)."""

    __tablename__ = "bildirim_gonderimleri"

    id: Mapped[int] = mapped_column(primary_key=True)
    bildirim_id: Mapped[int] = mapped_column(ForeignKey("bildirimler.id", ondelete="CASCADE"), index=True)
    kanal: Mapped[str] = mapped_column(String(20))
    # bekliyor, gonderildi, gonderilmedi (uydurma adres ya da kanal ayarsız), hata (denemeler bitti)
    durum: Mapped[str] = mapped_column(String(20), index=True)
    deneme: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    sonraki_deneme: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    hata: Mapped[str | None] = mapped_column(String(200))
    bildirim: Mapped[Bildirim] = relationship(back_populates="gonderimler")


class Soru(Taban):
    """Soru-cevap bölümündeki soru (app.soru_cevap). Soranın kim olduğu hiçbir ekranda gösterilmez;
    soran_id yalnızca cevap gelince ona bildirim gitsin diye tutulur."""

    __tablename__ = "sorular"

    id: Mapped[int] = mapped_column(primary_key=True)
    metin: Mapped[str] = mapped_column(Text)
    # komisyonda (cevap bekliyor), yapay_zeka (yapay zekâ cevapladı, komisyon bakacak), cevaplandi
    durum: Mapped[str] = mapped_column(String(20), index=True)
    cevap: Mapped[str | None] = mapped_column(Text)
    # Yapay zekânın cevabı; komisyon değiştirse de saklanır
    yapay_zeka_cevabi: Mapped[str | None] = mapped_column(Text)
    yapay_zeka_gerekcesi: Mapped[str | None] = mapped_column(Text)
    # kapali, emin, emin_degil, hata
    yapay_zeka_sonucu: Mapped[str | None] = mapped_column(String(20))
    tatmin_olmadi: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    # ogrenci ya da gecmis_yil (toplu yükleme)
    kaynak: Mapped[str] = mapped_column(String(20), default="ogrenci", server_default="ogrenci")
    yil: Mapped[str | None] = mapped_column(String(20))
    yayinda: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", index=True)
    soran_id: Mapped[int | None] = mapped_column(ForeignKey("kullanicilar.id", ondelete="SET NULL"))
    cevaplayan_id: Mapped[int | None] = mapped_column(ForeignKey("kullanicilar.id"))
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    cevap_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class KanalBaglantiKodu(Taban):
    """Telegram'ı hesaba bağlamak için tek kullanımlık kod (t.me/<bot>?start=<kod>)."""

    __tablename__ = "kanal_baglanti_kodlari"

    id: Mapped[int] = mapped_column(primary_key=True)
    kod: Mapped[str] = mapped_column(String(40), unique=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True)
    kanal: Mapped[str] = mapped_column(String(20))
    son_gecerlilik: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PushAboneligi(Taban):
    """Telefon ya da bilgisayar tarayıcısının bildirim aboneliği (PWA, Web Push)."""

    __tablename__ = "push_abonelikleri"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True)
    endpoint: Mapped[str] = mapped_column(String(1000), unique=True)
    p256dh: Mapped[str] = mapped_column(String(200))
    auth: Mapped[str] = mapped_column(String(100))
    olusturma: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Duyuru(Taban):
    """Portalın ana sayfasındaki duyuru. Silinmez, yayından kaldırılır."""

    __tablename__ = "duyurular"

    id: Mapped[int] = mapped_column(primary_key=True)
    baslik: Mapped[str] = mapped_column(String(150))
    metin: Mapped[str] = mapped_column(Text)
    yayinda: Mapped[bool] = mapped_column(Boolean, default=True)
    ekleyen_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"))
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    degisiklik_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class IslemKaydi(Taban):
    __tablename__ = "islem_kaydi"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int | None] = mapped_column(ForeignKey("kullanicilar.id"))   # boşsa sistem
    basvuru_id: Mapped[int | None] = mapped_column(ForeignKey("basvurular.id", ondelete="CASCADE"), index=True)
    belge_id: Mapped[int | None] = mapped_column(ForeignKey("belgeler.id", ondelete="CASCADE"))
    islem: Mapped[str] = mapped_column(String(40))
    eski: Mapped[str | None] = mapped_column(String(100))
    yeni: Mapped[str | None] = mapped_column(String(100))
    neden: Mapped[str | None] = mapped_column(Text)
    ayrinti: Mapped[Any] = mapped_column(JSON, nullable=True)
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { ApiHatasi, ben, cikis, HOCA_ROLLERI, OTURUM_BITTI, type Kullanici } from "./api";
import { hocaOgesiAcik, MENU } from "./menu";
import { Cerceve, Kutu, SayfaBasi } from "./ortak";
import { AnaSayfa } from "./sayfalar/AnaSayfa";
import { Belgeler } from "./sayfalar/Belgeler";
import { Bilgilerin, Isyeri, KalinanAdim, Yetkili } from "./sayfalar/BasvuruAdimlari";
import { BildirimSayfasi } from "./sayfalar/Bildirimler";
import { BizeUlasin } from "./sayfalar/BizeUlasin";
import { Ek3Onayi } from "./sayfalar/Ek3";
import { Formlar } from "./sayfalar/Formlar";
import { Giris, IlkGiris } from "./sayfalar/Giris";
import { Hesaplar } from "./sayfalar/hoca/Hesaplar";
import { Duyurular } from "./sayfalar/hoca/Duyurular";
import { HocaSorular } from "./sayfalar/hoca/Sorular";
import { SoruCevap } from "./sayfalar/SoruCevap";
import { HocaBasvurular } from "./sayfalar/hoca/Basvurular";
import { Inceleme } from "./sayfalar/hoca/Inceleme";
import { TopluIslem } from "./sayfalar/hoca/TopluIslem";
import { YonetimPaneli } from "./sayfalar/hoca/YonetimPaneli";
import { Sonuc } from "./sayfalar/Sonuc";
import { OkulBelgeleri } from "./sayfalar/OkulBelgeleri";
import { Portal } from "./sayfalar/Portal";
import { Rehber } from "./sayfalar/Rehber";
import { StajGunleri } from "./sayfalar/StajGunleri";
import { StajSonu } from "./sayfalar/StajSonu";
import { Uyelik } from "./sayfalar/Uyelik";
import { portaliOnceIste } from "./kancalar";
import { hizmetCalisaniniKaydet } from "./telefon";
import { ADRESLER, git, HERKESE_ACIK, incelemeNo, useAdres } from "./yonlendirme";
import "./tema.css";
import "./stil.css";
import "./sahne.css";

const OGRENCI_SAYFALARI: string[] = [
  ADRESLER.anaSayfa, ADRESLER.form, ADRESLER.bilgiler, ADRESLER.isyeri, ADRESLER.yetkili, ADRESLER.gunler,
  ADRESLER.okulBelgeleri, ADRESLER.belgeler, ADRESLER.ek3, ADRESLER.sonuc, ADRESLER.stajSonu, ADRESLER.bildirimler,
];

const hocaSayfasi = (adres: string) =>
  adres === ADRESLER.hocaBasvurular || incelemeNo(adres) !== null || adres === ADRESLER.topluIslem || adres === ADRESLER.yonetim
  || adres === ADRESLER.hesaplar || adres === ADRESLER.duyurular || adres === ADRESLER.bildirimler || adres === ADRESLER.hocaSorular;
const hocaMi = (k: Kullanici) => HOCA_ROLLERI.includes(k.rol);

/** Hoca sayfasını bu rol açabilir mi? Toplu işlem komisyon ve büroda, yönetim paneli komisyonda, hesaplar başkanda. */
function hocaAcabilir(k: Kullanici, adres: string): boolean {
  const oge = MENU.find((o) => o.adres === adres);
  return hocaSayfasi(adres) && (!oge || hocaOgesiAcik(oge, k.rol));
}

/** Kullanıcının açabildiği sayfa mı? Öğrenci hoca sayfalarını, hoca öğrenci sayfalarını açamaz. */
const acabilir = (k: Kullanici, adres: string) => (hocaMi(k) ? hocaAcabilir(k, adres) : OGRENCI_SAYFALARI.includes(adres));
const baslangicSayfasi = (k: Kullanici) => (hocaMi(k) ? ADRESLER.hocaBasvurular : ADRESLER.anaSayfa);

/** Girişten sonra dönülecek adres; yalnızca kullanıcının açabildiği sayfalar kabul edilir. */
function donusAdresi(k: Kullanici): string {
  const sonra = new URLSearchParams(window.location.search).get("sonra");
  return sonra && acabilir(k, sonra) ? sonra : baslangicSayfasi(k);
}

function Uygulama() {
  const adres = useAdres();
  const [kullanici, setKullanici] = useState<Kullanici | null>(null);
  const [yukleniyor, setYukleniyor] = useState(true);
  const [baglantiHatasi, setBaglantiHatasi] = useState("");
  const [girisUyarisi, setGirisUyarisi] = useState("");

  useEffect(() => {
    ben()
      .then(setKullanici)
      .catch((e) => {
        setKullanici(null);
        if (e instanceof ApiHatasi && e.durum !== 401) setBaglantiHatasi(e.message);
      })
      .finally(() => setYukleniyor(false));
  }, []);

  // Oturum süresi dolunca herhangi bir istek 401 alır; kullanıcı giriş sayfasına döner.
  useEffect(() => {
    const bitti = () => {
      setKullanici(null);
      setGirisUyarisi("Oturumun sona erdi. Kaldığın yerden devam etmek için yeniden giriş yap.");
    };
    window.addEventListener(OTURUM_BITTI, bitti);
    return () => window.removeEventListener(OTURUM_BITTI, bitti);
  }, []);

  // Adresi kullanıcının durumuna göre düzelt: giriş yoksa giriş sayfası, profil eksikse ilk giriş.
  useEffect(() => {
    if (yukleniyor || baglantiHatasi) return;
    if (HERKESE_ACIK.includes(adres)) return;
    if (!kullanici) {
      if (adres !== ADRESLER.giris && adres !== ADRESLER.uyeOl) {
        const bilinen = (OGRENCI_SAYFALARI.includes(adres) || hocaSayfasi(adres)) && adres !== ADRESLER.anaSayfa;
        const sonra = bilinen ? `?sonra=${encodeURIComponent(adres)}` : "";
        git(ADRESLER.giris + sonra, true);
      }
    } else if (kullanici.profil_eksik) {
      if (adres !== ADRESLER.ilkGiris) git(ADRESLER.ilkGiris, true);
    } else if (adres === ADRESLER.giris || adres === ADRESLER.ilkGiris || !acabilir(kullanici, adres)) {
      git(adres === ADRESLER.giris ? donusAdresi(kullanici) : baslangicSayfasi(kullanici), true);
    }
  }, [yukleniyor, baglantiHatasi, kullanici, adres]);

  function girdi(k: Kullanici) {
    setGirisUyarisi("");
    setKullanici(k);
  }

  function cikisYap() {
    cikis().finally(() => {
      setKullanici(null);
      git(ADRESLER.giris);
    });
  }

  // Oturum sorulurken (sunucu uykudan uyanıyorsa birkaç saniye) boş ekran yerine çerçeve çizilir.
  if (yukleniyor) {
    // Kime açık olduğu fark etmeyen sayfalar hemen çizilir; giriş düğmeleri oturum cevabı gelince görünür.
    const hemen = adres === ADRESLER.portal ? <Portal kullanici={null} bekleniyor />
      : adres === ADRESLER.formlar ? <Formlar />
      : adres === ADRESLER.bizeUlasin ? <BizeUlasin /> : null;
    return <Cerceve kullanici={null} cikisYap={cikisYap} bekleniyor>{hemen}</Cerceve>;
  }
  if (baglantiHatasi) {
    return (
      <main id="icerik" className="ortala">
        <div className="kart">
          <Kutu renk="hata" baslik="Sayfa açılamadı">{baglantiHatasi}</Kutu>
          <button type="button" className="dugme" onClick={() => window.location.reload()}>Yeniden dene</button>
        </div>
      </main>
    );
  }
  if (HERKESE_ACIK.includes(adres)) {
    return (
      <Cerceve kullanici={kullanici} cikisYap={cikisYap}>
        {adres === ADRESLER.portal ? <Portal kullanici={kullanici} />
          : adres === ADRESLER.rehber ? <Rehber kullanici={kullanici} />
          : adres === ADRESLER.formlar ? <Formlar />
          : adres === ADRESLER.soruCevap ? <SoruCevap kullanici={kullanici} />
          : <BizeUlasin />}
      </Cerceve>
    );
  }
  if (!kullanici) {
    return (
      <Cerceve kullanici={null} cikisYap={cikisYap}>
        {adres === ADRESLER.uyeOl ? <Uyelik girdi={girdi} /> : <Giris girdi={girdi} uyari={girisUyarisi} />}
      </Cerceve>
    );
  }
  if (kullanici.profil_eksik) {
    return (
      <Cerceve kullanici={kullanici} cikisYap={cikisYap}>
        <IlkGiris eposta={kullanici.eposta} kaydedildi={setKullanici} />
      </Cerceve>
    );
  }

  if (hocaMi(kullanici)) {
    const no = incelemeNo(adres);
    return (
      <Cerceve kullanici={kullanici} cikisYap={cikisYap}>
        {no !== null ? <Inceleme key={no} id={no} />
          : adres === ADRESLER.topluIslem ? <TopluIslem kullanici={kullanici} />
          : adres === ADRESLER.yonetim ? <YonetimPaneli />
          : adres === ADRESLER.hesaplar ? <Hesaplar />
          : adres === ADRESLER.duyurular ? <Duyurular />
          : adres === ADRESLER.hocaSorular ? <HocaSorular />
          : adres === ADRESLER.bildirimler ? <BildirimSayfasi />
          : <HocaBasvurular kullanici={kullanici} />}
      </Cerceve>
    );
  }
  if (kullanici.rol !== "ogrenci") {
    return (
      <Cerceve kullanici={kullanici} cikisYap={cikisYap}>
        <SayfaBasi baslik="Bu hesapla açılacak sayfa yok">
          Hesabının rolü tanınmadı. Komisyon başkanına başvur.
        </SayfaBasi>
      </Cerceve>
    );
  }

  let sayfa;
  if (adres === ADRESLER.form) sayfa = <KalinanAdim />;
  else if (adres === ADRESLER.bilgiler) sayfa = <Bilgilerin />;
  else if (adres === ADRESLER.isyeri) sayfa = <Isyeri />;
  else if (adres === ADRESLER.yetkili) sayfa = <Yetkili />;
  else if (adres === ADRESLER.gunler) sayfa = <StajGunleri />;
  else if (adres === ADRESLER.okulBelgeleri) sayfa = <OkulBelgeleri />;
  else if (adres === ADRESLER.belgeler) sayfa = <Belgeler />;
  else if (adres === ADRESLER.ek3) sayfa = <Ek3Onayi />;
  else if (adres === ADRESLER.sonuc) sayfa = <Sonuc />;
  else if (adres === ADRESLER.stajSonu) sayfa = <StajSonu />;
  else if (adres === ADRESLER.bildirimler) sayfa = <BildirimSayfasi />;
  else sayfa = <AnaSayfa kullanici={kullanici} kullaniciDegisti={setKullanici} />;

  return (
    <Cerceve kullanici={kullanici} cikisYap={cikisYap}>
      {sayfa}
    </Cerceve>
  );
}

hizmetCalisaniniKaydet();
// Herkese açık sayfalarda ana sayfa bilgisi, oturum cevabı beklenmeden istenir.
if (HERKESE_ACIK.includes(window.location.pathname)) portaliOnceIste();

createRoot(document.getElementById("kok")!).render(
  <StrictMode>
    <Uygulama />
  </StrictMode>,
);

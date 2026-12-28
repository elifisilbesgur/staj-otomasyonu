// Bütün sayfalarda kullanılan parçalar: çerçeve (menüyle birlikte yüzen üst çubuk), rozet, mesaj kutusu.
import { Children, useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { HOCA_ROLLERI, type Kullanici } from "./api";
import type { Renk } from "./durum";
import { hocaOgesiAcik, MENU, type MenuOgesi } from "./menu";
import { useTema } from "./tema";
import { useOkunmamis, Zil } from "./sayfalar/Bildirimler";
import { ADRESLER, Bag, useAdres } from "./yonlendirme";
import { Sahne, useAdresSahnesi, type SahneAdi } from "./sahne";
// public/ klasöründen gelir; index.html bunu sayfa açılırken önceden ister.
const logo = "/baun-logo.webp";

const TELEFON = "(max-width: 1100px)";

function MenuListesi({ ogeler, secili, etiket }: { ogeler: MenuOgesi[]; secili: (o: MenuOgesi) => boolean; etiket?: string }) {
  if (ogeler.length === 0) return null;
  return (
    <div className="menu-grup">
      {etiket && <div className="menu-etiket">{etiket}</div>}
      <ul>
        {ogeler.map((o) => (
          <li key={o.adres}>
            <Bag href={o.adres} aria-current={secili(o) ? "page" : undefined}>{o.ad}</Bag>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Ad soyadın baş harfleri: "Deniz Uydurma" -> "DU" */
const basHarfler = (ad: string) => {
  const p = ad.split(/\s+/).filter((k) => /^\p{L}/u.test(k));   // "(deneme)" gibi ekler sayılmaz
  return ((p[0]?.[0] ?? "") + (p.length > 1 ? p[p.length - 1][0] : "")).toLocaleUpperCase("tr-TR");
};

/** Sayfa çerçevesi. kullanici yoksa menünün altında "Giriş yap" görünür.
 * bekleniyor: oturum bilgisi daha gelmedi; logo ve tema düğmesi çizilir, menü ve hesap alanı boş kalır. */
export function Cerceve({ kullanici, cikisYap, children, bekleniyor = false }: {
  kullanici: Kullanici | null; cikisYap: () => void; children: ReactNode; bekleniyor?: boolean;
}) {
  const adres = useAdres();
  const [tema, temaDegistir] = useTema();
  const [acik, setAcik] = useState(false);
  const menuDugmesi = useRef<HTMLButtonElement>(null);
  const yanMenu = useRef<HTMLElement>(null);

  const ogrenci = kullanici?.rol === "ogrenci" && !kullanici.profil_eksik;
  const hoca = !!kullanici && HOCA_ROLLERI.includes(kullanici.rol);
  const gorunen = MENU.filter((o) => o.hazir);
  // Hoca menüsü dolu olduğu için genel sayfalar görünmez; ana sayfaya logodan, ötekilere oradan gidilir.
  // Öğrencide ana sayfaya logodan, "Bize ulaşın"a ana sayfadan gidilir; menü 1280 pikselde sığsın diye ayrıca yazılmaz.
  const ogrencideYok: string[] = [ADRESLER.portal, ADRESLER.bizeUlasin];
  const genel = gorunen.filter((o) => o.kimin === "herkes" && !hoca && (!ogrenci || !ogrencideYok.includes(o.adres)));
  const ogrenciye = ogrenci ? gorunen.filter((o) => o.kimin === "ogrenci") : [];
  const hocaya = hoca
    ? gorunen.filter((o) => hocaOgesiAcik(o, kullanici!.rol))
    : [];
  // Inceleme ekranında (/hoca/basvurular/12) "Başvurular" seçili görünür.
  // Başka bir öğe adresle tam eşleşiyorsa (/basvurum/belgeler) üst öğe (/basvurum) seçili görünmez.
  const tam = (o: MenuOgesi) => o.adres === adres || !!o.altSayfalar?.includes(adres);
  const tamEslesen = gorunen.some(tam);
  const secili = (o: MenuOgesi) =>
    tam(o) || (!tamEslesen && o.kimin !== "herkes" && adres.startsWith(o.adres + "/"));

  // Hoca ekranları bilgi yoğun: akış silikleşir ve yavaşlar, kartlar opak olur (tema.css, data-ekran).
  const yogun = adres.startsWith("/hoca/");
  useLayoutEffect(() => {
    document.documentElement.dataset.ekran = yogun ? "yogun" : "sade";
  }, [yogun]);

  // Sayfa değişince telefondaki menü kapanır.
  useEffect(() => setAcik(false), [adres]);

  // Telefonda menü açılınca ilk bağlantıya geçilir; Esc ile kapanır ve odak ☰ düğmesine döner.
  useEffect(() => {
    if (!acik) return;
    yanMenu.current?.querySelector<HTMLElement>("a, button")?.focus();
    const tus = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setAcik(false);
        menuDugmesi.current?.focus();
      }
    };
    const genislik = window.matchMedia(TELEFON);
    const genisledi = () => { if (!genislik.matches) setAcik(false); };
    document.addEventListener("keydown", tus);
    genislik.addEventListener("change", genisledi);
    return () => {
      document.removeEventListener("keydown", tus);
      genislik.removeEventListener("change", genisledi);
    };
  }, [acik]);

  const okunmamis = useOkunmamis(!!kullanici && !kullanici.profil_eksik);
  const koyu = tema === "koyu";
  const gorunenAd = kullanici ? kullanici.ad_soyad ?? kullanici.eposta : "";
  const kimlikAltYazi = [kullanici?.ogrenci_no, kullanici?.rol_metni].filter(Boolean).join(" · ");

  return (
    <>
      <a className="atla" href="#icerik">İçeriğe geç</a>
      {acik && <div className="perde" onClick={() => setAcik(false)} />}
      <header className="ust">
        <button
          ref={menuDugmesi}
          type="button"
          className="yuvarlak menu-dugme"
          aria-label="Menü"
          aria-expanded={acik}
          aria-controls="yan-menu"
          disabled={bekleniyor}
          onClick={() => setAcik(!acik)}
        >
          <svg viewBox="0 0 20 20" aria-hidden="true">
            {acik ? <path d="M5 5l10 10M15 5L5 15" /> : <path d="M3 7h14M3 13h14" />}
          </svg>
        </button>
        <Bag className="marka" href={ADRESLER.portal} aria-label="Staj Yönetim Sistemi, ana sayfa">
          <img className="logo-yeri" src={logo} alt="" width={40} height={40} />
          <div className="marka-yazi">
            <b>Staj Yönetim Sistemi</b>
            <span className="marka-ust">Bilgisayar Mühendisliği</span>
          </div>
        </Bag>
        <nav ref={yanMenu} id="yan-menu" className={`yan${acik ? " acik" : ""}${bekleniyor ? " bekliyor" : ""}`} aria-label="Ana menü"
          aria-hidden={bekleniyor || undefined}>
          <MenuListesi ogeler={ogrenciye} secili={secili} etiket="Başvuru" />
          <MenuListesi ogeler={hocaya} secili={secili} etiket="Komisyon" />
          <MenuListesi ogeler={genel} secili={secili} />
          {/* Telefonda kimlik ve çıkış menünün altında; geniş ekranda çubuğun sağında. */}
          <div className="menu-alt">
            {kullanici ? (
              <>
                <div className="kimlik-yazi">
                  <span className="kimlik-ad" title={gorunenAd}>{gorunenAd}</span>
                  {kimlikAltYazi && <span className="soluk">{kimlikAltYazi}</span>}
                </div>
                <button type="button" className="ikincil kucuk" onClick={cikisYap}>Çıkış yap</button>
              </>
            ) : (
              <Bag className="dugme kucuk" href={ADRESLER.giris}>Giriş yap</Bag>
            )}
          </div>
        </nav>
        <div className="ust-sag">
          <button type="button" className="yuvarlak tema-dugme" aria-label="Koyu tema" title="Koyu tema" aria-pressed={koyu} onClick={temaDegistir}>
            <svg viewBox="0 0 20 20" aria-hidden="true">
              {koyu
                ? <path d="M16.5 11.8A7 7 0 0 1 8.2 3.5a7 7 0 1 0 8.3 8.3z" />
                : <><circle cx="10" cy="10" r="3.4" /><path d="M10 1.8v2M10 16.2v2M1.8 10h2M16.2 10h2M4.2 4.2l1.4 1.4M14.4 14.4l1.4 1.4M15.8 4.2l-1.4 1.4M5.6 14.4l-1.4 1.4" /></>}
            </svg>
          </button>
          {kullanici && !kullanici.profil_eksik && <Zil sayi={okunmamis} />}
          {bekleniyor ? null : kullanici ? (
            <div className="ust-kimlik">
              <span className="basharf" aria-hidden="true">{basHarfler(gorunenAd)}</span>
              <div className="kimlik-yazi">
                <span className="kimlik-ad" title={gorunenAd}>{gorunenAd}</span>
                {kimlikAltYazi && <span className="soluk">{kimlikAltYazi}</span>}
              </div>
              <button type="button" className="ikincil kucuk" onClick={cikisYap}>Çıkış yap</button>
            </div>
          ) : (
            <Bag className="dugme kucuk ust-giris" href={ADRESLER.giris}>Giriş yap</Bag>
          )}
        </div>
      </header>
      <main id="icerik" tabIndex={-1}>{children}</main>
      {!hoca && adres !== ADRESLER.rehber && adres !== ADRESLER.soruCevap && (
        <Bag className="asistan-dugme" href={`${ADRESLER.rehber}#asistan`} aria-label="Staj asistanına sor">
          <svg viewBox="0 0 24 24" aria-hidden="true" width="22" height="22"><path d="M4 5h16v11H9l-5 4z" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" /><path d="M8 9.5h8M8 12.5h5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" /></svg>
          <span>Asistana sor</span>
        </Bag>
      )}
    </>
  );
}

/** Sayfa başlığı. Adrese uygun bir sahne varsa başlığın yanında hareketli çizim görünür. */
export function SayfaBasi({ baslik, children, sahne }: { baslik: string; children?: ReactNode; sahne?: SahneAdi }) {
  const adresSahnesi = useAdresSahnesi();
  const ad = sahne ?? adresSahnesi;
  const bas = (
    <div className="sayfa-basi">
      <h1>{baslik}</h1>
      {children && <p>{children}</p>}
    </div>
  );
  return ad ? <div className="sayfa-basi-sarmal">{bas}<Sahne ad={ad} /></div> : bas;
}

/** Kendi başlığını çizen sayfalar için: başlık ve sahne yan yana. */
export function SahneliBas({ sahne, children }: { sahne: SahneAdi; children: ReactNode }) {
  return <div className="sayfa-basi-sarmal">{children}<Sahne ad={sahne} /></div>;
}

export const Rozet = ({ renk, children }: { renk: Renk; children: ReactNode }) => (
  <span className={`rozet ${renk}`}>{children}</span>
);

/** Renkli mesaj kutusu. Hata kutusu ekran okuyucuya hemen okunur. */
export function Kutu({ renk, baslik, children, sag }: { renk: Exclude<Renk, "sade">; baslik?: ReactNode; children?: ReactNode; sag?: ReactNode }) {
  return (
    <div className={`kutu ${renk}`} role={renk === "hata" ? "alert" : "status"}>
      <div className="govde">
        {baslik && <div className="baslik">{baslik}</div>}
        {/* Yazı ile bağlantı karışıksa tek parça kalsın; yoksa sütun düzeninde her parça ayrı satıra düşer. */}
        {Children.toArray(children).some((c) => typeof c === "string" || typeof c === "number") ? <div>{children}</div> : children}
      </div>
      {sag}
    </div>
  );
}

export function Yukleniyor() {
  return <p className="soluk" role="status">Yükleniyor…</p>;
}

/** Geç kalan öğrenciye gösterilir; başvuruyu durdurmaz. */
export function SureUyarisi({ metin, gonderildi = false }: { metin: string | null | undefined; gonderildi?: boolean }) {
  if (!metin) return null;
  return (
    <Kutu renk="uyari" baslik="Stajınız geçersiz sayılabilir">
      <p>{metin} {gonderildi ? "Kararı hocan verecek." : "Yine de başvurabilirsin."}</p>
    </Kutu>
  );
}

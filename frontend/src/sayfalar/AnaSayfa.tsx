// Öğrencinin ana sayfası: sıradaki iş ve ilerleme halkası, özet kutuları, başvurunun adımları ve hoca onayı, staj özeti, telefon.
import { useState, type CSSProperties, type FormEvent, type ReactNode } from "react";
import { formBaslat, telefonDegistir, type Basvuru, type BasvuruFormu, type Donem, type Kullanici } from "../api";
import { gunAyHafta, gunSaat, tamTarih, tamTarihGun } from "../bicim";
import {
  adimKilitli, basvuruAdimlari, belgeHali, belgeSorunlari, genelSorunlar, gerekliBelgeler, istenenKisimlar, kalinanAdim, OGRENCIDE,
  STAJ_ADI, STAJ_GUNLERI, type BasvuruAdimi,
} from "../durum";
import { useBasvuru } from "../kancalar";
import { Kutu, Rozet, SureUyarisi, Yukleniyor } from "../ortak";
import { ADRESLER, Bag, git } from "../yonlendirme";
import { Bildirimler } from "./Bildirimler";
import { Talepler } from "./Talepler";

/** Onaydan sonraki, tarih değişikliği ya da iptal istenebilen durumlar */
const ONAYLI = new Set(["onaylandi", "buroda", "stajda"]);
const STAJ_SONU = new Set(["belgeler_bekleniyor", "degerlendirmede", "tamamlandi", "basarisiz"]);

type Is = { baslik: string; metin: ReactNode; dugme?: { yazi: string; adres: string } };

function kapanisCumlesi(donem: Donem | null): string {
  if (!donem) return "";
  if (donem.acik && donem.kalan_gun !== null) {
    const kalan = donem.kalan_gun === 0 ? "bugün son gün" : `${donem.kalan_gun} günün var`;
    return ` Son başvuru günü ${gunAyHafta(donem.kapanis)}, ${kalan}.`;
  }
  return "";
}

/** Öğrencinin şimdi yapması gereken tek iş. */
function siradakiIs(form: BasvuruFormu | null, b: Basvuru | null, donem: Donem | null): Is {
  // Son başvuru günü yalnızca yaz stajında var.
  const kapanis = b?.staj_turu === "donem_ici" ? "" : kapanisCumlesi(donem);
  const kalinan = kalinanAdim(form, b);
  if (!b && form) {
    return {
      baslik: "Taslağın duruyor",
      metin: `Kaldığın yer: ${kalinan.ad}. Yazdıkların kayıtlı, istediğin adımdan devam edebilirsin.${kapanis}`,
      dugme: { yazi: "Devam et", adres: kalinan.adres },
    };
  }
  if (!b) {
    return {
      baslik: "Staj başvurunu başlat",
      metin: `Adım adım tamamlanır. Yazdıkların taslak olarak kaydedilir, sonra kaldığın yerden devam edersin.${kapanis}`,
      dugme: { yazi: "Başvuruya başla", adres: ADRESLER.bilgiler },
    };
  }
  if (STAJ_SONU.has(b.durum)) {
    const metin: Record<string, string> = {
      belgeler_bekleniyor: `Defterini${b.son_teslim ? ` ${tamTarihGun(b.son_teslim)} gününe kadar` : ""} teslim et.`,
      degerlendirmede: "Belgelerini gönderdin, komisyon değerlendiriyor.",
      tamamlandi: "Stajın kabul edildi. OBS'ye danışmanın işleyecek.",
      basarisiz: "Ayrıntısı Staj sonu sayfasında.",
    };
    return {
      baslik: b.durum === "belgeler_bekleniyor" ? "Stajın bitti, belgelerini teslim et" : `Stajın: ${b.durum_metni}`,
      metin: metin[b.durum],
      dugme: { yazi: "Staj sonu sayfası", adres: ADRESLER.stajSonu },
    };
  }
  if (!OGRENCIDE.has(b.durum)) {
    return {
      baslik: b.siradaki_adim ?? `Başvurun: ${b.durum_metni}`,
      metin: b.gonderim_zamani
        ? `Başvurunu ${gunSaat(b.gonderim_zamani)} tarihinde gönderdin. ${b.geri_cekilebilir
          ? "Hocan incelemeye alana kadar geri çekip değiştirebilirsin."
          : ONAYLI.has(b.durum) ? "Tarih değişikliği ya da iptal için bu sayfadan talep gönderebilirsin." : "Artık değişiklik yapamazsın."}`
        : "Başvurun hocanda. Artık değişiklik yapamazsın.",
      dugme: { yazi: "Başvurunun durumu", adres: ADRESLER.sonuc },
    };
  }
  const belgelere = { yazi: "İmzalı forma git", adres: ADRESLER.belgeler };
  if (b.durum === "duzeltme_istendi") {
    const istenen = istenenKisimlar(b);
    return {
      baslik: "Hocan düzeltme istedi",
      metin: `${b.hoca_notu ?? "Hocanın notuna bak."} ${istenen.length
        ? `Düzeltilecek: ${istenen.map((k) => k.ad).join(", ")}. ` : ""}Düzelttikten sonra başvurunu yeniden gönder.`,
      dugme: istenen.length ? { yazi: `${istenen[0].ad} adımına git`, adres: istenen[0].adres } : belgelere,
    };
  }
  // Yazılı adımlardan biri eksikse önce o tamamlanır; resmî form onlarla dolar.
  const yazili = form ? basvuruAdimlari(form, b).slice(0, 3).find((a) => a.hal !== "bitti") : undefined;
  if (yazili) {
    return {
      baslik: `${yazili.ad} adımını tamamla`,
      metin: `Bu adımda ${yazili.hal === "sorun" ? "düzeltilecek" : "eksik"} bilgi var. Tamamlayınca resmî form dolu olarak iner.${kapanis}`,
      dugme: { yazi: "Devam et", adres: yazili.adres },
    };
  }
  const okul = basvuruAdimlari(form, b).find((a) => a.adres === ADRESLER.okulBelgeleri && a.hal !== "bitti");
  if (okul) {
    return {
      baslik: "Okul belgelerini yükle",
      metin: `Dönem içi staj için gerekiyor: ${okul.aciklama}. Eksik belgeyle başvuru gönderilemez.`,
      dugme: { yazi: "Belgeleri yükle", adres: okul.adres },
    };
  }
  const belgeler = gerekliBelgeler(b);
  for (const tur of belgeler) {
    const hal = belgeHali(b, tur);
    if (hal.tur === "yok") {
      return {
        baslik: tur === "EK-2" ? "EK-2 formunu yükle" : "Formu indir, imzalat, yükle",
        metin: tur === "EK-2"
          ? `İşyeri ücretin bir kısmını devletten isteyeceği için EK-2 de gerekiyor.${kapanis}`
          : `${belgeler.join(" ve ")} bilgilerinle dolduruldu. İşyerine imzalatıp tek PDF olarak yükle.${kapanis}`,
        dugme: belgelere,
      };
    }
    if (hal.tur === "okunamadi") {
      return { baslik: `${tur} okunamadı`, metin: `Yeni ve daha net bir dosya yüklemen gerekiyor.${kapanis}`, dugme: { ...belgelere, yazi: "Yeni belge yükle" } };
    }
    if (hal.tur === "hatali") {
      const sorunlar = belgeSorunlari(b, tur);
      return {
        baslik: sorunlar.length === 1 ? `${tur} formunda bir sorun var` : `${tur} formunda ${sorunlar.length} sorun var`,
        metin: sorunlar.length === 1
          ? `${sorunlar[0].mesaj ?? sorunlar[0].aciklama}${kapanis}`
          : `Bakman gereken bilgiler: ${[...new Set(sorunlar.flatMap((k) => k.alanlar.length ? k.alanlar.map((x) => x.etiket) : [k.aciklama]))].join(", ")}.${kapanis}`,
        dugme: { ...belgelere, yazi: "Sorunu gör" },
      };
    }
  }
  for (const tur of belgeler) {
    const hal = belgeHali(b, tur);
    if (hal.tur === "okunuyor") return { baslik: `${tur} okunuyor`, metin: "Birkaç saniye içinde sonuç burada görünecek." };
    if (hal.tur === "bekliyor") return { baslik: `${tur} okunmayı bekliyor`, metin: hal.aciklama };
  }
  const genel = genelSorunlar(b);
  if (genel.length) {
    return {
      baslik: "Başvurun şu an gönderilemez",
      metin: genel[0].mesaj ?? genel[0].aciklama,
      dugme: genel[0].no === 15 || genel[0].no === 19 ? { yazi: "Staj tarihlerine git", adres: ADRESLER.gunler } : undefined,
    };
  }
  if (b.onay || !b.onay_gerekli) {
    return {
      baslik: "Başvurunu gönder",
      metin: `Bilgileri onayladın. Son adım başvurunu göndermek.${kapanis}`,
      dugme: { yazi: "Göndermeye git", adres: ADRESLER.ek3 },
    };
  }
  return {
    baslik: "Belgelerin tamam",
    metin: `Sıradaki adım bilgileri gözden geçirip onaylamak.${kapanis}`,
    dugme: { yazi: "Gözden geçir", adres: ADRESLER.ek3 },
  };
}

/** Öğrencinin adımlarından sonra hocanın kararı gelir. */
function hocaAdimi(b: Basvuru | null): Omit<BasvuruAdimi, "adres"> {
  const aciklama = "Gönderdikten sonra hocan inceler";
  switch (b?.durum) {
    case "komisyonda": return { ad: "Hoca onayı", aciklama, hal: "simdi", rozet: "Sırada", renk: "bilgi" };
    case "incelemede": return { ad: "Hoca onayı", aciklama, hal: "simdi", rozet: "İnceleniyor", renk: "bilgi" };
    case "duzeltme_istendi": return { ad: "Hoca onayı", aciklama, hal: "sorun", rozet: "Düzeltme istendi", renk: "hata" };
    case "reddedildi": return { ad: "Hoca onayı", aciklama, hal: "sorun", rozet: "Reddedildi", renk: "hata" };
  }
  if (b && !OGRENCIDE.has(b.durum)) return { ad: "Hoca onayı", aciklama, hal: "bitti", rozet: b.durum_metni, renk: "tamam" };
  return { ad: "Hoca onayı", aciklama, hal: "sirada", rozet: "Sırada", renk: "sade" };
}

function Surec({ form, basvuru }: { form: BasvuruFormu | null; basvuru: Basvuru | null }) {
  const liste: (Omit<BasvuruAdimi, "adres"> & { adres?: string })[] = [...basvuruAdimlari(form, basvuru), hocaAdimi(basvuru)];
  return (
    <section className="kart" aria-labelledby="adimlar-baslik">
      <h2 id="adimlar-baslik">Başvurunun adımları</h2>
      <ol className="surec" style={{ "--adim-sayisi": liste.length } as CSSProperties}>
        {liste.map((a, i) => (
          <li key={a.ad} className={a.hal}>
            <span className="nokta" aria-hidden="true">{a.hal === "bitti" ? "✓" : i + 1}</span>
            <div>
              <div className="ad">{a.adres ? <Bag href={a.adres}>{a.ad}</Bag> : a.ad}</div>
              <div className="ac">{a.aciklama}</div>
            </div>
            <Rozet renk={a.renk}>{a.rozet}</Rozet>
          </li>
        ))}
      </ol>
    </section>
  );
}

/** İlerleme halkası: adımların kaçı bitti. */
function Halka({ biten, toplam }: { biten: number; toplam: number }) {
  return (
    <div className="halka" role="img" aria-label={`${toplam} adımın ${biten} tanesi bitti`}>
      <svg viewBox="0 0 120 120" aria-hidden="true">
        {Array.from({ length: toplam }, (_, i) => (
          <circle
            key={i} cx="60" cy="60" r="52" pathLength={toplam * 10} className={i < biten ? "dolu" : undefined}
            strokeDasharray={`8.6 ${toplam * 10 - 8.6}`} strokeDashoffset={-i * 10 - 0.7}
          />
        ))}
      </svg>
      <div aria-hidden="true"><b>{biten}</b><span>/ {toplam} adım</span></div>
    </div>
  );
}

function OzetKartlari({ basvuru, donem }: { basvuru: Basvuru | null; donem: Donem | null }) {
  const gerekli = basvuru ? gerekliBelgeler(basvuru) : [];
  const tamamBelge = basvuru ? gerekli.filter((t) => belgeHali(basvuru, t).tur === "tamam").length : 0;
  const donemIci = basvuru?.staj_turu === "donem_ici";
  const kalan = donem?.acik ? donem.kalan_gun : null;
  // Dönem kapansa da bu başvuru gönderilebiliyorsa öğrenciye "Kapalı" yazılmaz
  const acik = !!donem && (donem.acik || (!!basvuru && OGRENCIDE.has(basvuru.durum) && !basvuru.donem_engeli));
  return (
    <div className="ozet-kartlar">
      <div className="kart ozet-kart">
        <span className="etiket">{donemIci ? "Son başvuru" : "Başvuru dönemi"}</span>
        <span className="deger">{donemIci ? "Staj başlamadan" : !donem ? "Bilinmiyor" : !acik ? "Kapalı" : kalan === 0 ? "Bugün son gün" : kalan === null ? "Açık" : `${kalan} gün kaldı`}</span>
        {donemIci ? <span className="alt">Staj {gunAyHafta(basvuru.baslangic)} başlıyor</span>
          : donem?.acik && <span className="alt">Son gün {gunAyHafta(donem.kapanis)}</span>}
      </div>
      {basvuru && (
        <div className="kart ozet-kart">
          <span className="etiket">Belgeler</span>
          <span className="deger">{tamamBelge} / {gerekli.length} tamam</span>
          <span className="alt">{gerekli.join(", ")}</span>
        </div>
      )}
      {basvuru && (
        <div className="kart ozet-kart">
          <span className="etiket">Defter ve vlog teslimi</span>
          <span className="deger">{basvuru.son_teslim ? tamTarih(basvuru.son_teslim) : "Staj bitince"}</span>
          <span className="alt">{basvuru.son_teslim ? "Son gün" : basvuru.teslim_kurali}</span>
        </div>
      )}
    </div>
  );
}

function Telefon({ kullanici, degisti }: { kullanici: Kullanici; degisti: (k: Kullanici) => void }) {
  const [acik, setAcik] = useState(false);
  const [telefon, setTelefon] = useState(kullanici.telefon ?? "");
  const [mesaj, setMesaj] = useState("");
  const [hata, setHata] = useState("");

  async function gonder(e: FormEvent) {
    e.preventDefault();
    setHata("");
    try {
      degisti(await telefonDegistir(telefon));
      setMesaj("Telefon numaran kaydedildi.");
      setAcik(false);
    } catch (err) {
      setHata((err as Error).message);
    }
  }

  return (
    <section className="kart" aria-labelledby="telefon-baslik">
      <h2 id="telefon-baslik">İletişim</h2>
      <dl className="ozet">
        <div><dt>Cep telefonu</dt><dd className="bolunmez">{kullanici.telefon}</dd></div>
        <div><dt>E-posta</dt><dd className="bolunmez">{kullanici.eposta}</dd></div>
        <div><dt>Öğrenci numarası</dt><dd>{kullanici.ogrenci_no}</dd></div>
      </dl>
      {mesaj && <Kutu renk="tamam">{mesaj}</Kutu>}
      {acik ? (
        <form onSubmit={gonder} className="dikey">
          <label>
            Yeni cep telefonu
            <input type="tel" value={telefon} onChange={(e) => setTelefon(e.target.value)} autoComplete="tel" required autoFocus />
          </label>
          {hata && <Kutu renk="hata">{hata}</Kutu>}
          <div className="dugmeler">
            <button type="submit" className="dugme kucuk">Kaydet</button>
            <button type="button" className="ikincil kucuk" onClick={() => { setAcik(false); setHata(""); setTelefon(kullanici.telefon ?? ""); }}>Vazgeç</button>
          </div>
        </form>
      ) : (
        <button type="button" className="baglanti" onClick={() => { setAcik(true); setMesaj(""); }}>Numarayı değiştir</button>
      )}
      <p className="ipucu">Ad soyad ve öğrenci numarası değiştirilemez; düzeltme için komisyon başkanına başvur.</p>
    </section>
  );
}

export function AnaSayfa({ kullanici, kullaniciDegisti }: { kullanici: Kullanici; kullaniciDegisti: (k: Kullanici) => void }) {
  const { donem, donemHatasi, form, basvuru, yeniBaslatabilir, yukleniyor, hata } = useBasvuru();
  const [baslatmaHatasi, setBaslatmaHatasi] = useState("");
  if (yukleniyor) return <Yukleniyor />;

  const is = siradakiIs(form, basvuru, donem);
  const ad = kullanici.ad_soyad?.split(" ")[0];
  const adimlar = basvuruAdimlari(form, basvuru);
  const biten = adimlar.filter((a) => a.hal === "bitti").length;
  const isyeri = form?.bilgiler.isyeri_adi ?? basvuru?.belgeler[basvuru.kabul_formu]?.alanlar?.isyeri_adi?.deger;
  const degisebilir = basvuru && OGRENCIDE.has(basvuru.durum);
  // Başvurusu olan öğrencide sunucunun o başvuru için söylediğine bakılır
  const donemKapali = !!donem && !donem.acik && (basvuru ? basvuru.staj_turu === "yaz" && basvuru.donem_engeli : true);

  async function yeniBasvuru() {
    setBaslatmaHatasi("");
    try {
      await formBaslat();
      git(ADRESLER.bilgiler);
    } catch (e) {
      setBaslatmaHatasi((e as Error).message);
    }
  }

  return (
    <>
      {hata && <Kutu renk="hata" baslik="Başvurun yüklenemedi">{hata}</Kutu>}
      {donemHatasi && <Kutu renk="uyari" baslik="Başvuru dönemi bilgisi alınamadı">{donemHatasi}</Kutu>}
      {donem && donemKapali && (
        <Kutu renk="uyari" baslik="Başvuru dönemi kapalı">
          <p>
            {donem.acilis
              ? `${donem.yil} yaz stajı başvuruları ${tamTarih(donem.acilis)} – ${tamTarih(donem.kapanis)} arasında alınır.`
              : `${donem.yil} yaz stajı başvurularının açılış tarihi henüz belli değil.`}{" "}
            Başvurunu hazırlayabilirsin ama dönem açık değilken gönderemezsin. Dönem içi stajda bu tarihler geçerli değildir.
          </p>
        </Kutu>
      )}
      <SureUyarisi metin={basvuru?.sure_uyarisi} gonderildi={!!basvuru && !OGRENCIDE.has(basvuru.durum)} />
      {!hata && (
        <div className="pano">
          <section className="kart siradaki" aria-labelledby="siradaki-baslik">
            <div className="siradaki-ust">
              <span className="selam">{ad ? `Merhaba ${ad}` : "Merhaba"}</span>
              <span className="durum-hap">
                {basvuru ? `${basvuru.kacinci_staj}. staj · ${basvuru.durum_metni}` : form ? "Taslak" : "Henüz başvuru yok"}
              </span>
            </div>
            <div className="siradaki-govde">
              <div className="siradaki-yazi">
                <h1 id="siradaki-baslik">{is.baslik}</h1>
                <p>{is.metin}</p>
                {is.dugme && <Bag className="dugme buyuk" href={is.dugme.adres}>{is.dugme.yazi}<span aria-hidden="true">→</span></Bag>}
              </div>
              <Halka biten={biten} toplam={adimlar.length} />
            </div>
          </section>
          <OzetKartlari basvuru={basvuru} donem={donem} />
        </div>
      )}
      <Bildirimler />
      <Talepler />
      {(form || basvuru) && <Surec form={form} basvuru={basvuru} />}
      {basvuru && (
        <div className="iki-sutun">
          <section className="kart esit" aria-labelledby="staj-baslik">
            <h2 id="staj-baslik">Stajın</h2>
            <dl className="ozet">
              <div><dt>Tür</dt><dd>{STAJ_ADI[basvuru.staj_turu]}, {basvuru.kacinci_staj}. staj</dd></div>
              {isyeri && <div><dt>İşyeri</dt><dd>{isyeri}</dd></div>}
              <div><dt>Başlama ve bitiş</dt><dd>{tamTarih(basvuru.baslangic)} – {tamTarih(basvuru.bitis)}</dd></div>
              {basvuru.isaretli_gunler
                ? <div><dt>Staj günleri</dt><dd>{basvuru.isaretli_gunler.map((g) => STAJ_GUNLERI[g]).join(", ")}</dd></div>
                : <div><dt>Cumartesi</dt><dd>{basvuru.cumartesi ? "Çalışılıyor" : "Çalışılmıyor"}</dd></div>}
              <div><dt>Durum</dt><dd>{basvuru.durum_metni}</dd></div>
              {!OGRENCIDE.has(basvuru.durum) && basvuru.durum !== "reddedildi" && (
                <div><dt>Defter ve vlog teslimi</dt><dd>{basvuru.son_teslim ? `Son gün ${tamTarihGun(basvuru.son_teslim)}` : basvuru.teslim_kurali}</dd></div>
              )}
            </dl>
            {degisebilir && !adimKilitli(basvuru, ADRESLER.gunler) && <Bag href={ADRESLER.gunler}>Staj günlerini değiştir</Bag>}
            {yeniBaslatabilir && (
              <button type="button" className="ikincil" onClick={yeniBasvuru}>Yeni staj başvurusu başlat</button>
            )}
            {baslatmaHatasi && <Kutu renk="hata">{baslatmaHatasi}</Kutu>}
          </section>
          <div className="esit"><Telefon kullanici={kullanici} degisti={kullaniciDegisti} /></div>
        </div>
      )}
      {!basvuru && !hata && <Telefon kullanici={kullanici} degisti={kullaniciDegisti} />}
    </>
  );
}

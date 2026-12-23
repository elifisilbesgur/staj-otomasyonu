// Başvurunun ilk üç adımı: öğrencinin bilgileri, işyeri, yetkili. Yazılanlar kendiliğinden taslağa kaydedilir;
// eksik ya da yanlış bilgi kaydı durdurmaz. Doğruluğa sunucu karar verir (backend/app/form_alanlari.py).
import { useEffect, useId, useRef, useState, type HTMLInputTypeAttribute, type ReactNode } from "react";
import type { FormDegeri, YaziliAdim } from "../api";
import { AdimBasi, AdimSayfasi, type AdimVerisi } from "../adimlar";
import { kalinanAdim } from "../durum";
import { useAdimKaydi, useBasvuru, type KayitHali } from "../kancalar";
import { Kutu, Yukleniyor } from "../ortak";
import { ADRESLER, Bag, git } from "../yonlendirme";

/** /basvurum/form: öğrencinin kaldığı adımı açar. */
export function KalinanAdim() {
  const { yukleniyor, hata, form, basvuru } = useBasvuru();
  useEffect(() => {
    if (!yukleniyor && !hata) git(kalinanAdim(form, basvuru).adres, true);
  }, [yukleniyor, hata, form, basvuru]);
  return hata ? <Kutu renk="hata" baslik="Başvurun yüklenemedi">{hata}</Kutu> : <Yukleniyor />;
}

type Alanlar = {
  deger: (alan: string) => FormDegeri;
  yaz: (alan: string, deger: FormDegeri) => void;
  /** Alanın altında yazacak sorun; yoksa undefined */
  sorun: (alan: string) => string | undefined;
};

function Girdi({ a, alan, etiket, ipucu, tur = "text", tamSatir = false, ...kalan }: {
  a: Alanlar; alan: string; etiket: string; ipucu?: string; tur?: HTMLInputTypeAttribute; tamSatir?: boolean;
  autoComplete?: string; inputMode?: "numeric" | "decimal"; placeholder?: string; max?: string;
}) {
  const id = useId();
  const [odakta, setOdakta] = useState(false);
  const deger = a.deger(alan);
  const sorun = odakta ? undefined : a.sorun(alan);          // yazarken uyarılmaz
  return (
    <div className={tamSatir ? "alan tam-satir" : "alan"}>
      <label htmlFor={id}>{etiket}</label>
      <input
        id={id} type={tur} maxLength={300} value={typeof deger === "string" ? deger : ""}
        aria-invalid={!!sorun || undefined} aria-describedby={sorun ? `${id}-sorun` : ipucu ? `${id}-ipucu` : undefined}
        onChange={(e) => a.yaz(alan, e.target.value || null)}
        onFocus={() => setOdakta(true)} onBlur={() => setOdakta(false)}
        {...kalan}
      />
      {sorun ? <span id={`${id}-sorun`} className="hata-yazi">{sorun}</span>
        : ipucu && <span id={`${id}-ipucu`} className="ipucu">{ipucu}</span>}
    </div>
  );
}

/** T.C. kimlik no ve IBAN: sunucudan gizlenmiş gelir. Kutuya girince boşalır, bir şey yazılmazsa eski hali kalır. */
function GizliGirdi({ a, alan, etiket, ipucu, ...kalan }: {
  a: Alanlar; alan: string; etiket: string; ipucu?: string; inputMode?: "numeric"; placeholder?: string;
}) {
  const id = useId();
  const [gizli] = useState(() => a.deger(alan) as string | null);
  const [yazilan, setYazilan] = useState<string | null>(null);
  const [odakta, setOdakta] = useState(false);
  const sorun = odakta ? undefined : a.sorun(alan);
  return (
    <div className="alan">
      <label htmlFor={id}>{etiket}</label>
      <input
        id={id} type="text" maxLength={60} autoComplete="off" value={yazilan ?? (odakta ? "" : gizli ?? "")}
        aria-invalid={!!sorun || undefined} aria-describedby={sorun ? `${id}-sorun` : `${id}-ipucu`}
        onChange={(e) => { setYazilan(e.target.value); a.yaz(alan, e.target.value || null); }}
        onFocus={() => setOdakta(true)} onBlur={() => setOdakta(false)}
        {...kalan}
      />
      {sorun ? <span id={`${id}-sorun`} className="hata-yazi">{sorun}</span>
        : <span id={`${id}-ipucu`} className="ipucu">{gizli && yazilan === null ? "Kayıtlı; değiştirmek için yeniden yaz." : ipucu}</span>}
    </div>
  );
}

function EvetHayir({ a, alan, soru, ipucu }: { a: Alanlar; alan: string; soru: string; ipucu?: string }) {
  const ad = useId();
  const sorun = a.sorun(alan);
  return (
    <fieldset className="tam-satir">
      <legend>{soru}</legend>
      <div className="evet-hayir">
        {([[true, "Evet"], [false, "Hayır"]] as const).map(([d, yazi]) => (
          <label key={yazi}>
            <input type="radio" name={ad} checked={a.deger(alan) === d} onChange={() => a.yaz(alan, d)} />
            {yazi}
          </label>
        ))}
      </div>
      {sorun && a.deger(alan) === null ? <span className="hata-yazi">{sorun}</span> : ipucu && <span className="ipucu">{ipucu}</span>}
    </fieldset>
  );
}

function Secenek({ a, alan, yazi, ipucu }: { a: Alanlar; alan: string; yazi: string; ipucu?: string }) {
  return (
    <label className="onay-kutusu tam-satir">
      <input type="checkbox" checked={a.deger(alan) === true} onChange={(e) => a.yaz(alan, e.target.checked)} />
      <span>{yazi}{ipucu && <small>{ipucu}</small>}</span>
    </label>
  );
}

const KAYIT_YAZISI: Record<KayitHali, string> = {
  bos: "Yazdıkların kendiliğinden taslağa kaydedilir.",
  kaydediliyor: "Kaydediliyor…",
  kaydedildi: "Taslak kaydedildi.",
  hata: "",
};

function AdimFormu({ veri, adim, baslik, aciklama, geri, ileri, children }: {
  veri: AdimVerisi; adim: YaziliAdim; baslik: string; aciklama: string; geri?: string; ileri: string;
  children: (a: Alanlar) => ReactNode;
}) {
  const { degerler, yaz, kaydet, hal, hata } = useAdimKaydi(veri.form, adim, veri.cevabiKoy);
  // Boş alanlar, öğrenci devam etmek isteyene kadar uyarılmaz.
  const [denendi, setDenendi] = useState(false);
  const ozet = useRef<HTMLDivElement>(null);
  const durum = veri.form.adimlar.find((x) => x.adim === adim)!;
  const eksik = new Set(durum.eksikler.map((e) => e.alan));
  const a: Alanlar = {
    deger: (alan) => degerler[alan] ?? null,
    yaz,
    sorun: (alan) => durum.hatalar[alan] ?? (denendi && eksik.has(alan) ? "Bu bilgi gerekiyor." : undefined),
  };
  const formYuklendi = Object.values(veri.basvuru?.belgeler ?? {}).some(Boolean);

  async function devam() {
    try {
      const cevap = await kaydet();
      const son = (cevap?.form ?? veri.form).adimlar.find((x) => x.adim === adim)!;
      if (son.tamam) { git(ileri); return; }
      setDenendi(true);
      requestAnimationFrame(() => ozet.current?.focus());
    } catch { /* kayıt hatası aşağıda yazar */ }
  }

  return (
    <>
      <AdimBasi veri={veri} baslik={baslik} kilitYazisi="bilgileri">{aciklama}</AdimBasi>
      {formYuklendi && !veri.kilitli && (
        <Kutu renk="bilgi" baslik="İmzalı formunu yükledin">
          <p>Burada bir bilgiyi değiştirirsen formda yazanla aynı olmaz. Formu yeniden indirip imzalatman gerekebilir.</p>
        </Kutu>
      )}
      <form className="kart" noValidate onSubmit={(e) => { e.preventDefault(); void devam(); }}>
        <fieldset disabled={veri.kilitli} className="alan-izgara">
          <legend className="gorunmez">{baslik}</legend>
          {children(a)}
        </fieldset>
        {denendi && !durum.tamam && (
          <div ref={ozet} tabIndex={-1}>
            <Kutu renk="hata" baslik="Bu adım tamamlanmadı"
              sag={<Bag className="ikincil" href={ileri}>Sonra tamamla, devam et</Bag>}>
              {durum.eksikler.length > 0 && <p>Boş kalanlar: {durum.eksikler.map((e) => e.etiket).join(", ")}.</p>}
              {Object.keys(durum.hatalar).length > 0 && <p>Kırmızı yazan yerleri düzelt.</p>}
            </Kutu>
          </div>
        )}
        {hal === "hata" && (
          <Kutu renk="hata" baslik="Kaydedilemedi"
            sag={<button type="button" className="ikincil" onClick={() => { kaydet().catch(() => undefined); }}>Yeniden dene</button>}>
            <p>{hata}</p>
          </Kutu>
        )}
        {!veri.kilitli && (
          <div className="alt-cubuk">
            <span className="ipucu" role="status">{KAYIT_YAZISI[hal]}</span>
            <div className="dugmeler">
              {geri && <Bag className="ikincil" href={geri}>Geri</Bag>}
              <button type="submit" className="dugme">Kaydet ve devam et</button>
            </div>
          </div>
        )}
      </form>
    </>
  );
}

export function Bilgilerin() {
  return (
    <AdimSayfasi>
      {(veri) => (
        <AdimFormu veri={veri} adim="bilgiler" baslik="Bilgilerin" ileri={ADRESLER.isyeri}
          aciklama="Adın, öğrenci numaran ve e-postan hesabından alınır. Burada yazdıkların resmî forma basılır.">
          {(a) => (
            <>
              <GizliGirdi a={a} alan="tc_kimlik_no" etiket="T.C. kimlik no" inputMode="numeric"
                ipucu="Bunu yalnızca sen ve komisyon görebilir." />
              <Girdi a={a} alan="dogum_tarihi" etiket="Doğum tarihi" tur="date" autoComplete="bday" max={veri.donem?.bugun} />
              {(a.deger("uyruk") || veri.form.adimlar[0].eksikler.some((e) => e.alan === "uyruk")) && (
                <Girdi a={a} alan="uyruk" etiket="Uyruğun" ipucu="Kimlik numarası 99 ile başlayanlar yazar." />
              )}
              <Girdi a={a} alan="telefon" etiket="Cep telefonu" tur="tel" autoComplete="tel" />
              <EvetHayir a={a} alan="onceki_staj_var" soru="Daha önce kabul edilen stajın var mı?"
                ipucu="Evet dersen bu başvuru 2. stajın sayılır." />
              {a.deger("onceki_staj_var") === true && (
                <Girdi a={a} alan="onceki_stajlar" etiket="Önceki stajın türü ve gün sayısı" tamSatir placeholder="Yaz stajı, 20 iş günü" />
              )}
            </>
          )}
        </AdimFormu>
      )}
    </AdimSayfasi>
  );
}

export function Isyeri() {
  return (
    <AdimSayfasi>
      {(veri) => (
        <AdimFormu veri={veri} adim="isyeri" baslik="İşyeri" geri={ADRESLER.bilgiler} ileri={ADRESLER.yetkili}
          aciklama="Staj yapacağın yerin bilgileri. Bilmediğin bir yeri boş bırakıp sonra dönebilirsin.">
          {(a) => {
            const muhendisYok = a.deger("sorumlu_muhendis_var") === false;
            const ucret = a.deger("ucret_alacak") === true;
            const yurtDisi = a.deger("yurt_disi") === true;
            const telefonIpucu = yurtDisi ? "Ülke koduyla: +49 30 123456" : undefined;
            return (
              <>
                <Secenek a={a} alan="yurt_disi" yazi="Staj yurt dışında" ipucu="Yurt dışı stajda SGK girişini kendi imkânınla yaptırırsın." />
                <Girdi a={a} alan="isyeri_adi" etiket="Firma adı" autoComplete="off" />
                <Girdi a={a} alan="faaliyet_alani" etiket="Faaliyet alanı" placeholder="Mobil uygulama" />
                <Girdi a={a} alan="isyeri_telefon" etiket="İşyeri telefonu" tur="tel" ipucu={telefonIpucu ?? "Alan koduyla"} />
                <Girdi a={a} alan="faks" etiket="Faks (isteğe bağlı)" tur="tel" />
                <Girdi a={a} alan="isyeri_eposta" etiket="İşyeri e-postası" tur="email" />
                <Girdi a={a} alan="calisan_sayisi" etiket="Çalışan sayısı" inputMode="numeric" />
                <Girdi a={a} alan="isyeri_adresi" etiket="İşyeri adresi" tamSatir />

                <EvetHayir a={a} alan="sorumlu_muhendis_var" soru="İşyerinde sorumlu mühendis var mı?"
                  ipucu="Sorumlu mühendis yoksa o işyerinde staj yapılamaz." />
                {muhendisYok ? (
                  <div className="tam-satir">
                    <Kutu renk="hata" baslik="Bu işyerinde staj yapamazsın"><p>{a.sorun("sorumlu_muhendis_var") ?? "Sorumlu mühendis olmayan işyerinde staj yapılamaz."}</p></Kutu>
                  </div>
                ) : (
                  <>
                    <Girdi a={a} alan="muhendis_sayisi" etiket="Mühendis sayısı" inputMode="numeric" />
                    <Girdi a={a} alan="muhendis_alanlari" etiket="Mühendislerin alanları" placeholder="Bilgisayar, Yazılım" />
                    <Girdi a={a} alan="sorumlu_muhendis_ad" etiket="Sorumlu mühendisin adı soyadı" />
                    <Girdi a={a} alan="sorumlu_muhendis_unvan" etiket="Sorumlu mühendisin unvanı" placeholder="Bilgisayar Mühendisi" />
                  </>
                )}

                <Secenek a={a} alan="ucret_alacak" yazi="İşyeri staj ücreti ödeyecek" />
                {ucret && <Secenek a={a} alan="devlet_katkisi" yazi="İşyeri ücretin bir kısmını devletten isteyecek (EK-2)" />}
                {ucret && a.deger("devlet_katkisi") === true && (
                  <>
                    <div className="tam-satir">
                      <Kutu renk="uyari" baslik="EK-2 için bilmen gerekenler">
                        <ul>
                          <li>Kamu kurumları bu katkıdan yararlanamaz. Stajın kamu kurumundaysa bu seçeneği kaldır.</li>
                          <li>Ücretin ödendiğini gösteren banka dekontlarını sakla; staj bitince istenir.</li>
                        </ul>
                      </Kutu>
                    </div>
                    <Girdi a={a} alan="ucret" etiket="Ödenecek ücret (TL)" inputMode="decimal" />
                    <Girdi a={a} alan="vergi_no" etiket="Vergi numarası" inputMode="numeric" ipucu="10 hane" />
                    <Girdi a={a} alan="vergi_dairesi" etiket="Vergi dairesi" />
                    <Girdi a={a} alan="sgk_no" etiket="İşyeri SGK sicil numarası" inputMode="numeric" ipucu="26 hane" />
                    <Girdi a={a} alan="banka_sube" etiket="Banka ve şube" />
                    <GizliGirdi a={a} alan="iban" etiket="İşyerinin IBAN'ı" ipucu="TR ile başlar, 26 karakter" />
                  </>
                )}
              </>
            );
          }}
        </AdimFormu>
      )}
    </AdimSayfasi>
  );
}

export function Yetkili() {
  return (
    <AdimSayfasi>
      {(veri) => (
        <AdimFormu veri={veri} adim="yetkili" baslik="Yetkili" geri={ADRESLER.isyeri} ileri={ADRESLER.gunler}
          aciklama="İşyerinde formu imzalayıp kaşeleyecek kişi.">
          {(a) => (
            <>
              <Girdi a={a} alan="yetkili_ad" etiket="Adı soyadı" />
              <Girdi a={a} alan="yetkili_unvan" etiket="Unvanı" placeholder="İnsan Kaynakları Müdürü" />
              <Girdi a={a} alan="yetkili_eposta" etiket="E-postası" tur="email" />
              <Girdi a={a} alan="yetkili_telefon" etiket="Telefonu" tur="tel" />
            </>
          )}
        </AdimFormu>
      )}
    </AdimSayfasi>
  );
}

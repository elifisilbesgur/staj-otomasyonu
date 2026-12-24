// Hoca: başvuru inceleme (taslak 6). Solda belge, sağda okunan bilgiler ve kontrol sonuçları.
// Telefonda belge ve bilgiler alt alta. Karar (onayla / düzeltme iste / reddet) yalnızca komisyon üyelerinde;
// düzeltme ve ret için gerekçe zorunlu. Her durum geçişi kim, ne zaman, neden bilgisiyle altta listelenir.
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import {
  basvuruIncele, belgeAdresi, donemAc, hocaGizliBilgiler, imzaKontroluYenile, incelemeyeAl, kararVer, type Kisim, type BelgeBilgisi, type DenetimMaddesi, type Inceleme as IncelemeVerisi, type Karar, type Kontrol,
} from "../../api";
import { gunAy, gunSaat, okunur, tamTarih } from "../../bicim";
import { BELGE_ADI, type BelgeTuru, type Renk } from "../../durum";
import { GizliDeger } from "../../gizli";
import { Kutu, Rozet, Yukleniyor } from "../../ortak";
import { ADRESLER, Bag } from "../../yonlendirme";
import { ImzaKontrolu } from "../ImzaKontrolu";
import { StajSonuBolumu } from "./StajSonuBolumu";
import { TalepBolumu } from "./TalepBolumu";

const SONUC: Record<Kontrol["sonuc"], [string, Renk]> = {
  gecti: ["Geçti", "tamam"],
  ogrenci_duzeltmeli: ["Öğrenci düzeltmeli", "hata"],
  hocaya_duser: ["Sana düşüyor", "uyari"],
  durur: ["Durdu", "hata"],
};

const DURUM_RENGI: Record<string, Renk> = {
  komisyonda: "bilgi", incelemede: "bilgi", onaylandi: "tamam", duzeltme_istendi: "uyari", reddedildi: "hata",
  belgeler_bekleniyor: "uyari", degerlendirmede: "bilgi", tamamlandi: "tamam", basarisiz: "hata",
};

function Belge({ tur, ad, belge, veri }: {
  tur: string; ad: string; belge: (BelgeBilgisi & { mime_turu?: string }) | null | undefined; veri: IncelemeVerisi;
}) {
  if (!belge) return null;
  const adres = belgeAdresi(belge.id);
  const id = `belge-${tur}`;
  return (
    <section className="kart belge-kart" aria-labelledby={id}>
      <div className="kart-basi">
        <h2 id={id}>{ad}</h2>
        {veri.belge_acabilir && <a href={adres} target="_blank" rel="noopener">Yeni sekmede aç</a>}
      </div>
      {veri.belge_acabilir ? (
        belge.mime_turu === "application/pdf" ? (
          <iframe className="belge-gorunum" src={adres} title={`Öğrencinin yüklediği ${ad}`} />
        ) : (
          <img className="belge-gorunum" src={adres} alt={`Öğrencinin yüklediği ${ad}`} />
        )
      ) : (
        <Kutu renk="bilgi">Belgeyi yalnızca komisyon açabilir.</Kutu>
      )}
      <div className="soluk">{belge.ad} · {gunSaat(belge.yukleme)} yüklendi</div>
      <ImzaKontroluKomisyon belge={belge} komisyon={veri.belge_acabilir} />
    </section>
  );
}

function ImzaKontroluKomisyon({ belge, komisyon }: { belge: BelgeBilgisi; komisyon: boolean }) {
  const [sonuc, setSonuc] = useState(belge.imza_kontrolu);
  const [bekle, setBekle] = useState(false);
  const [hata, setHata] = useState("");
  useEffect(() => setSonuc(belge.imza_kontrolu), [belge.imza_kontrolu]);

  async function yeniden() {
    setBekle(true);
    setHata("");
    try {
      setSonuc(await imzaKontroluYenile(belge.id));
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setBekle(false);
    }
  }

  const dugme = komisyon && sonuc && sonuc.durum !== "bekliyor"
    ? <button type="button" className="ikincil kucuk" disabled={bekle} onClick={yeniden}>{bekle ? "Kontrol ediliyor…" : "Yeniden kontrol et"}</button>
    : undefined;
  return (
    <>
      <ImzaKontrolu sonuc={sonuc} ogrenci={false} sag={dugme} />
      {hata && <Kutu renk="hata">{hata}</Kutu>}
    </>
  );
}

/** Gerekçe isteyen işlemler. "onayla" yalnızca geç başvuruda gerekçe ister (süre esnetme). */
type FormIslemi = Karar | "donem_ac";

const FORM: Record<FormIslemi, { etiket: string; bos: string; dugme: string; ipucu?: string }> = {
  onayla: { etiket: "Süreyi neden esnetiyorsun? (zorunlu)", bos: "Süreyi neden esnettiğini yaz.", dugme: "Süreyi esnet ve onayla",
    ipucu: "Öğrenci bu notu ve sürenin esnetildiğini görmez. Kayıtta adınla durur." },
  donem_ac: { etiket: "Dönemi neden açıyorsun? (zorunlu)", bos: "Dönemi neden açtığını yaz.", dugme: "Bu öğrenciye aç",
    ipucu: "Öğrenci bu notu ve dönemin açıldığını görmez. Kayıtta adınla durur." },
  duzeltme: { etiket: "Öğrenci neyi düzeltsin? (zorunlu)", bos: "Öğrencinin neyi düzelteceğini yaz.", dugme: "Öğrenciye gönder" },
  reddet: { etiket: "Ret nedeni (zorunlu)", bos: "Ret nedenini yaz; öğrenci bunu görecek.", dugme: "Öğrenciye gönder" },
};

function KararFormu({ veri, karar, vazgec, bitti }: {
  veri: IncelemeVerisi; karar: FormIslemi; vazgec: () => void; bitti: (v: IncelemeVerisi) => void;
}) {
  const degisen = karar === "duzeltme" && veri.duzeltme_degistirilebilir;      // öğrencideki istek değiştiriliyor
  const [metin, setMetin] = useState(degisen ? veri.hoca_notu ?? "" : "");
  const [kisimlar, setKisimlar] = useState<Kisim[]>(degisen ? veri.duzeltme_kisimlari ?? [] : []);
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);
  const kutu = useRef<HTMLTextAreaElement>(null);

  async function gonder(e: FormEvent) {
    e.preventDefault();
    if (karar === "duzeltme" && kisimlar.length === 0) {
      setHata("Öğrencinin hangi kısmı düzelteceğini seç.");
      return;
    }
    if (!metin.trim()) {
      setHata(FORM[karar].bos);
      kutu.current?.focus();
      return;
    }
    setBekle(true);
    setHata("");
    try {
      bitti(karar === "donem_ac" ? await donemAc(veri.id, metin.trim()) : await kararVer(veri.id, karar, metin.trim(), kisimlar));
    } catch (err) {
      setHata((err as Error).message);
      setBekle(false);
    }
  }

  return (
    <form className="dikey" onSubmit={gonder} noValidate>
      {karar === "duzeltme" && (
        <fieldset>
          <legend>Hangi kısım düzeltilsin? (zorunlu)</legend>
          <div className="evet-hayir">
            {veri.kisimlar.map(({ kisim, ad }) => (
              <label key={kisim}>
                <input type="checkbox" checked={kisimlar.includes(kisim)}
                  onChange={(e) => {
                    setHata("");
                    setKisimlar(e.target.checked ? [...kisimlar, kisim] : kisimlar.filter((k) => k !== kisim));
                  }} />
                {kisim === "bilgiler" ? "Öğrenci bilgileri" : ad}
              </label>
            ))}
          </div>
          <p className="ipucu">Öğrenci yalnızca seçtiklerini değiştirebilir. Formda yazan bir bilgiyi seçersen imzalı form da açılır.</p>
        </fieldset>
      )}
      <label>
        {FORM[karar].etiket}
        <textarea ref={kutu} rows={4} maxLength={1000} value={metin} onChange={(e) => setMetin(e.target.value)} autoFocus={karar !== "duzeltme"}
          aria-invalid={!!hata} aria-describedby={hata ? "karar-hata" : undefined} />
      </label>
      {FORM[karar].ipucu && <p className="ipucu">{FORM[karar].ipucu}</p>}
      {hata && <div id="karar-hata"><Kutu renk="hata">{hata}</Kutu></div>}
      <div className="dugmeler">
        <button type="submit" className="dugme" disabled={bekle}>{FORM[karar].dugme}</button>
        <button type="button" className="ikincil" onClick={vazgec}>Vazgeç</button>
      </div>
    </form>
  );
}

const SONUC_MESAJI: Record<FormIslemi, string> = {
  onayla: "Başvuru onaylandı.",
  donem_ac: "Dönem bu öğrenci için açıldı; başvurusunu gönderebilir.",
  duzeltme: "Düzeltme istendi; öğrenci gerekçeni görecek.",
  reddet: "Başvuru reddedildi.",
};

function KararBolumu({ veri, degisti }: { veri: IncelemeVerisi; degisti: (v: IncelemeVerisi) => void }) {
  const [form, setForm] = useState<FormIslemi | null>(null);
  const [hata, setHata] = useState("");
  const [sonuc, setSonuc] = useState("");
  const [bekle, setBekle] = useState(false);
  const baslik = useRef<HTMLHeadingElement>(null);

  function bitti(v: IncelemeVerisi, mesaj: string) {
    setForm(null);
    setSonuc(mesaj);
    degisti(v);
    baslik.current?.focus();
  }

  async function onayla() {
    setBekle(true);
    setHata("");
    try {
      bitti(await kararVer(veri.id, "onayla", null), "Başvuru onaylandı.");
    } catch (err) {
      setHata((err as Error).message);
    } finally {
      setBekle(false);
    }
  }

  async function al() {
    setBekle(true);
    setHata("");
    setSonuc("");
    try {
      bitti(await incelemeyeAl(veri.id), "Başvuru incelemeye alındı; öğrenciye bildirildi.");
    } catch (err) {
      setHata((err as Error).message);
      // Öğrenci bu arada geri çekmiş ya da diğer üye incelemeye almış olabilir.
      basvuruIncele(veri.id).then(degisti).catch(() => undefined);
    } finally {
      setBekle(false);
    }
  }

  return (
    <section className="kart" aria-labelledby="karar-baslik">
      <h2 id="karar-baslik" ref={baslik} tabIndex={-1}>Kararın</h2>
      {sonuc && <Kutu renk="tamam">{sonuc}</Kutu>}
      {hata && <Kutu renk="hata">{hata}</Kutu>}
      {veri.incelemeye_alabilir && (
        <>
          <p className="soluk">
            Karar vermek için önce incelemeye al. O ana kadar öğrenci başvurusunu geri çekip değiştirebilir, sonra kilitlenir.
          </p>
          <div className="dugmeler">
            <button type="button" className="dugme" disabled={bekle} onClick={al}>İncelemeye Al</button>
          </div>
        </>
      )}
      {veri.inceleyen && veri.inceleme_zamani && (
        <p className="soluk">{veri.inceleyen}, {gunSaat(veri.inceleme_zamani)} tarihinde incelemeye aldı.</p>
      )}
      {veri.karar_verebilir && !form && veri.sure_uyarisi && (
        <p className="ipucu">Bu başvuru geç yapılmış. Onaylarsan süreyi esnetmiş olursun; gerekçen istenir.</p>
      )}
      {veri.karar_verebilir && !form && (
        <div className="dugmeler">
          <button type="button" className="dugme" disabled={bekle}
            onClick={veri.sure_uyarisi ? () => setForm("onayla") : onayla}>Onayla</button>
          <button type="button" className="ikincil" onClick={() => setForm("duzeltme")}>Düzeltme İste</button>
          <button type="button" className="ikincil" onClick={() => setForm("reddet")}>Reddet</button>
        </div>
      )}
      {veri.donem_acilabilir && !form && (
        <>
          <p className="soluk">Başvuru dönemi kapandı; bu öğrenci başvurusunu gönderemiyor.</p>
          <div className="dugmeler">
            <button type="button" className="ikincil" onClick={() => setForm("donem_ac")}>Bu öğrenci için dönemi aç</button>
          </div>
        </>
      )}
      {veri.duzeltme_degistirilebilir && !form && (
        <>
          <p className="soluk">
            Öğrenciden istenen: {veri.kisimlar.filter((k) => !veri.duzeltme_kisimlari || veri.duzeltme_kisimlari.includes(k.kisim)).map((k) => k.ad).join(", ")}.
          </p>
          <div className="dugmeler">
            <button type="button" className="ikincil" onClick={() => setForm("duzeltme")}>Düzeltme isteğini değiştir</button>
          </div>
        </>
      )}
      {(veri.karar_verebilir || veri.duzeltme_degistirilebilir || veri.donem_acilabilir) && form && (
        <KararFormu veri={veri} karar={form} vazgec={() => setForm(null)}
          bitti={(v) => bitti(v, SONUC_MESAJI[form])} />
      )}
      {!veri.karar_verebilir && !veri.incelemeye_alabilir && !veri.duzeltme_degistirilebilir && !veri.donem_acilabilir && !sonuc && (
        <p className="soluk">
          {veri.belge_acabilir
            ? `Bu başvuru "${veri.durum_metni}" durumunda; yalnızca incelemeye alınmış başvuruya karar verilir.`
            : "Kararı komisyon üyeleri verir."}
        </p>
      )}
    </section>
  );
}

function Duzeltilenler({ veri }: { veri: IncelemeVerisi }) {
  if (veri.duzeltilen_bilgiler.length === 0) return null;
  const etiket = (tur: string, alan: string) => {
    const b = veri.belgeler[tur as BelgeTuru];
    return b?.alanlar?.[alan]?.etiket ?? b?.isaretler?.[alan]?.etiket ?? alan;
  };
  return (
    <section className="kart vurgulu" aria-labelledby="duzeltilen-baslik">
      <h2 id="duzeltilen-baslik">Öğrencinin düzelttiği bilgiler</h2>
      {veri.duzeltilen_bilgiler.map((d) => (
        <div key={`${d.belge}-${d.alan}`} className="karsilastir">
          <h3>{d.belge}: {etiket(d.belge, d.alan)}</h3>
          <dl>
            <div><dt>Formdan okunan</dt><dd>{d.okunan ? okunur(d.alan, d.okunan) : "Boş"}</dd></div>
            <div><dt>Öğrencinin yazdığı</dt><dd>{d.duzeltilen === "var" ? "Formumda var" : d.duzeltilen ? okunur(d.alan, d.duzeltilen) : "Boş"}</dd></div>
          </dl>
        </div>
      ))}
      <p className="ipucu">Formda ne yazdığına belgeden bak; form öğrencinin yazdığını tutmuyorsa düzeltme iste.</p>
    </section>
  );
}

function Maddeler({ baslik, kontroller, aciklama, renk }: { baslik: string; kontroller: Kontrol[]; aciklama?: string; renk?: Renk }) {
  if (kontroller.length === 0) return null;
  const id = `madde-${baslik.replace(/\s+/g, "-").toLowerCase()}`;
  return (
    <section className="kart" aria-labelledby={id}>
      <h2 id={id}>{baslik}</h2>
      {aciklama && <p className="ipucu">{aciklama}</p>}
      <ul className="maddeler">
        {kontroller.map((k) => (
          <li key={k.no}>
            <span className="madde-no">{k.no}.</span>
            <div>
              <div>{k.mesaj ?? k.aciklama}</div>
              {k.mesaj && <div className="soluk kucuk-yazi">{k.aciklama}</div>}
            </div>
            {renk && <Rozet renk={renk}>{SONUC[k.sonuc][0]}</Rozet>}
          </li>
        ))}
      </ul>
    </section>
  );
}

function Bilgiler({ veri }: { veri: IncelemeVerisi }) {
  const satirlar = [...veri.ek3.ogrenci_bilgileri, ...veri.ek3.isletme_bilgileri];
  return (
    <section className="kart tablo" aria-labelledby="ek3-baslik">
      <h2 id="ek3-baslik">EK-3 bilgileri</h2>
      {!veri.belge_acabilir && <p className="ipucu tablo-aciklama">Kişisel bilgileri yalnızca öğrenci ve komisyon görür.</p>}
      <table className="ek3">
        <tbody>
          {satirlar.map((h) => (
            <tr key={h.sutun} className={h.sari ? "sari" : undefined}>
              <th scope="row">{h.baslik}</th>
              <td className="deger">
                {h.gizli && h.deger && veri.belge_acabilir ? (
                  <GizliDeger alan={h.alan} etiket={h.baslik} gizli={h.deger} getir={() => hocaGizliBilgiler(veri.id)} />
                ) : h.deger ? okunur(h.alan, h.deger) : <span className="soluk">{h.sari ? "Okunamadı" : "Boş"}</span>}
                {h.duzeltildi && (
                  <span className="duzeltildi-not">Formdan okunan: {h.okunan ? okunur(h.alan, h.okunan) : "boş"}</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

/** Öğrencinin başvuru adımlarında yazdıkları. Sorumlu mühendis gibi formda yeri olmayan bilgiler yalnızca buradadır. */
function YazilanBilgiler({ veri }: { veri: IncelemeVerisi }) {
  return (
    <section className="kart tablo" aria-labelledby="yazilan-baslik">
      <details>
        <summary><h2 id="yazilan-baslik" className="satir-ici">Öğrencinin yazdığı bilgiler</h2></summary>
        <table className="ek3">
          <tbody>
            {veri.form_bilgileri.map((x) => (
              <tr key={x.alan}>
                <th scope="row">{x.etiket}</th>
                <td className="deger">{x.deger ?? <span className="soluk">Boş</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}

const RAPOR_RENGI: Record<DenetimMaddesi["karar"], Renk> = {
  "doğru": "tamam", "yanlış": "hata", "hocaya kaldı": "uyari", "değerlendirilemedi": "sade",
};

/** Hocanın EK-1 denetim kurallarındaki maddelere göre sistemin kararı ve gerekçesi. */
function DenetimRaporu({ rapor }: { rapor: DenetimMaddesi[] }) {
  const sayilar = (["doğru", "yanlış", "hocaya kaldı"] as const)
    .map((k) => `${rapor.filter((r) => r.karar === k).length} ${k}`).join(", ");
  return (
    <section className="kart" aria-labelledby="rapor-baslik">
      <details>
        <summary><h2 id="rapor-baslik" className="satir-ici">Denetim raporu ({sayilar})</h2></summary>
        <p className="ipucu">EK-1 denetim kurallarının madde numaralarıyla. Sistem karar veremediyse "hocaya kaldı" yazar.</p>
        <ul className="maddeler">
          {rapor.map((r) => (
            <li key={r.no}>
              <span className="madde-no">{r.no}.</span>
              <div>
                <div>{r.baslik} <span className="soluk kucuk-yazi">({r.yontem})</span></div>
                <div className="soluk kucuk-yazi">{r.gerekce}</div>
              </div>
              <Rozet renk={RAPOR_RENGI[r.karar]}>{r.karar.charAt(0).toLocaleUpperCase("tr") + r.karar.slice(1)}</Rozet>
            </li>
          ))}
        </ul>
      </details>
    </section>
  );
}

function Gecmis({ veri }: { veri: IncelemeVerisi }) {
  return (
    <section className="kart" aria-labelledby="gecmis-baslik">
      <h2 id="gecmis-baslik">Durum geçmişi</h2>
      <ol className="gecmis">
        {veri.gecmis.map((g, i) => (
          <li key={i}>
            <div className="soluk kucuk-yazi">{gunSaat(g.zaman)} · {g.kim}{g.rol ? ` (${g.rol})` : ""}</div>
            <div>{g.islem === "durum" ? <>{g.eski ? `${g.eski} → ` : ""}<b>{g.yeni}</b></> : <b>{g.baslik}</b>}</div>
            {g.neden && <div className="soluk">{g.neden}</div>}
          </li>
        ))}
      </ol>
    </section>
  );
}

export function Inceleme({ id }: { id: number }) {
  const [veri, setVeri] = useState<IncelemeVerisi | null>(null);
  const [hata, setHata] = useState("");

  const yukle = useCallback(async () => {
    try {
      setVeri(await basvuruIncele(id));
      setHata("");
    } catch (e) {
      setHata((e as Error).message);
    }
  }, [id]);

  useEffect(() => { void yukle(); }, [yukle]);

  if (hata) {
    return (
      <>
        <Bag href={ADRESLER.hocaBasvurular}>Başvurulara dön</Bag>
        <Kutu renk="hata" baslik="Başvuru açılamadı">{hata}</Kutu>
      </>
    );
  }
  if (!veri) return <Yukleniyor />;

  const dikkat = veri.kontroller.filter((k) => k.sonuc === "hocaya_duser" && k.dikkat);
  const rutin = veri.kontroller.filter((k) => k.sonuc === "hocaya_duser" && !k.dikkat);
  const ogrencide = veri.kontroller.filter((k) => k.sonuc === "ogrenci_duzeltmeli" || k.sonuc === "durur");
  const ucretCevabi = veri.form_bilgileri.find((x) => x.alan === "ucret_alacak")?.deger;
  const ucret = (ucretCevabi ? ucretCevabi === "Evet" : veri.ek3.ucretli) ? "ücretli" : "ücretsiz";

  return (
    <>
      <div className="sayfa-basi genis-bas">
        <Bag href={ADRESLER.hocaBasvurular}>Başvurulara dön</Bag>
        <h1>{veri.ogrenci.ad_soyad ?? "Öğrenci"}</h1>
        <p>
          {veri.ogrenci.ogrenci_no}, {veri.kacinci_staj}. {veri.staj_turu === "yaz" ? "yaz stajı" : "dönem içi staj"}, {ucret}.
          {" "}{gunAy(veri.baslangic)} – {tamTarih(veri.bitis)}.
          {" "}{veri.gun_sayisi} iş günü{veri.cumartesi && ", cumartesi dahil"}.
          {veri.gonderim_zamani && ` ${gunSaat(veri.gonderim_zamani)} tarihinde gönderdi.`}
        </p>
        <div><Rozet renk={DURUM_RENGI[veri.durum] ?? "sade"}>{veri.durum_metni}</Rozet></div>
      </div>

      <div className="inceleme">
        <div className="inceleme-belge">
          {([veri.kabul_formu, "EK-2"] as const).map((t) => <Belge key={t} tur={t} ad={BELGE_ADI[t]} belge={veri.belgeler[t]} veri={veri} />)}
          {veri.okul_belgeleri.map((x) => <Belge key={x.tur} tur={x.tur} ad={x.ad} belge={x.belge} veri={veri} />)}
        </div>
        <div className="inceleme-bilgi">
          {veri.staj_sonu && <StajSonuBolumu key={veri.staj_sonu.durum} veri={veri} degisti={setVeri} />}
          {veri.talepler.length > 0 && <TalepBolumu veri={veri} degisti={setVeri} />}
          <Duzeltilenler veri={veri} />
          <Maddeler baslik="Dikkat isteyenler" kontroller={dikkat} renk="uyari"
            aciklama="Bu başvuruya özgü; kararı sen verirsin." />
          <Maddeler baslik="Rutin bakılacaklar" kontroller={rutin}
            aciklama="Her başvuruda bakılan maddeler." />
          <Maddeler baslik="Öğrencide kalan sorunlar" kontroller={ogrencide} renk="hata" />
          <KararBolumu veri={veri} degisti={setVeri} />
          <Bilgiler veri={veri} />
          {veri.form_bilgileri.length > 0 && <YazilanBilgiler veri={veri} />}
          <section className="kart" aria-labelledby="kontrol-baslik">
            <details>
              <summary><h2 id="kontrol-baslik" className="satir-ici">Bütün kontroller ({veri.kontroller.length})</h2></summary>
              <ul className="maddeler">
                {veri.kontroller.map((k) => (
                  <li key={k.no}>
                    <span className="madde-no">{k.no}.</span>
                    <div>
                      <div>{k.aciklama}</div>
                      {k.mesaj && <div className="soluk kucuk-yazi">{k.mesaj}</div>}
                    </div>
                    <Rozet renk={SONUC[k.sonuc][1]}>{SONUC[k.sonuc][0]}</Rozet>
                  </li>
                ))}
              </ul>
            </details>
          </section>
          {veri.denetim_raporu.length > 0 && <DenetimRaporu rapor={veri.denetim_raporu} />}
          <Gecmis veri={veri} />
        </div>
      </div>
    </>
  );
}

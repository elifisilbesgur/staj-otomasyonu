// İnceleme ekranında onaylanmış stajın teslim ve sonuç bölümü. Komisyon elden teslimi işaretler, defterin kendisini
// ya da düzeltme ister, sicil fişinin notlarını yazar ve kabul edilen iş günü sayısıyla sonucu verir.
// Danışman ve büro sicil fişini, notları ve komisyonun öğrenciye yazdıklarını görmez.
import { useState, type ReactNode } from "react";
import {
  belgeAdresi, defterDuzeltme, defterIste, eldenTeslim, sicilFisiYukle, sicilNotlari, sonucuGeriAl, stajSonucu,
  type Inceleme, type KomisyonStajSonu,
} from "../../api";
import { gunSaat, tamTarih, tamTarihGun } from "../../bicim";
import { Kutu, Rozet } from "../../ortak";
import { DosyaSec } from "../Belgeler";

type Degisti = (v: Inceleme) => void;
const sayi = (x: number) => String(x).replace(".", ",");

/** Bir düğme, açılınca not kutusu ve gönder düğmesi. */
function NotluIslem({ dugme, etiket, zorunlu, gonderYazisi, ipucu, calistir }: {
  dugme: string; etiket: string; zorunlu: boolean; gonderYazisi: string; ipucu?: ReactNode;
  calistir: (notu: string) => Promise<void>;
}) {
  const [acik, setAcik] = useState(false);
  const [notu, setNotu] = useState("");
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);
  if (!acik) return <button type="button" className="ikincil kucuk" onClick={() => setAcik(true)}>{dugme}</button>;
  async function gonder() {
    if (zorunlu && !notu.trim()) return setHata("Bu alanı doldur.");
    setBekle(true);
    setHata("");
    try {
      await calistir(notu.trim());
      setAcik(false);
      setNotu("");
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setBekle(false);
    }
  }
  return (
    <div className="dikey tam-genis">
      <label>
        {etiket}
        <textarea rows={3} maxLength={2000} value={notu} onChange={(e) => setNotu(e.target.value)} autoFocus />
      </label>
      {ipucu && <p className="ipucu">{ipucu}</p>}
      {hata && <Kutu renk="hata">{hata}</Kutu>}
      <div className="dugmeler">
        <button type="button" className="dugme kucuk" disabled={bekle} onClick={gonder}>{gonderYazisi}</button>
        <button type="button" className="ikincil kucuk" onClick={() => { setAcik(false); setHata(""); }}>Vazgeç</button>
      </div>
    </div>
  );
}

function Sicil({ id, s, degisti }: { id: number; s: KomisyonStajSonu; degisti: Degisti }) {
  const basliklar = s.sicil_basliklari ?? [];
  const [notlar, setNotlar] = useState<Record<string, string>>(
    Object.fromEntries(basliklar.map((b) => [b.ad, b.deger ?? ""])));
  const [hata, setHata] = useState("");
  const [mesaj, setMesaj] = useState("");
  const [bekle, setBekle] = useState(false);
  const teslimAlindi = s.elden.some((e) => e.ne === "sicil_fisi" && e.gun);
  const degismis = basliklar.some((b) => (b.deger ?? "") !== notlar[b.ad]);

  async function kaydet() {
    setBekle(true);
    setHata("");
    setMesaj("");
    try {
      degisti(await sicilNotlari(id, Object.fromEntries(Object.entries(notlar).map(([k, v]) => [k, v || null]))));
      setMesaj("Notlar kaydedildi.");
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setBekle(false);
    }
  }
  async function tarama(dosya: File) {
    setHata("");
    try {
      degisti(await sicilFisiYukle(id, dosya));
    } catch (e) {
      setHata((e as Error).message);
    }
  }

  return (
    <div className="dikey">
      <h3>Sicil fişi</h3>
      <p className="ipucu">Gizlidir: öğrenci, danışman ve büro görmez. A Pekiyi (4), B İyi (3), C Orta (2), D Başarısız (1).</p>
      {!teslimAlindi ? <p className="soluk">Notları yazmak için önce sicil fişini teslim aldığını işaretle.</p> : (
        <>
          <div className="sicil-notlari">
            {basliklar.map((b) => (
              <label key={b.ad}>
                {b.metin}
                <select value={notlar[b.ad]} disabled={!s.notlar_yazilabilir}
                  onChange={(e) => { setNotlar({ ...notlar, [b.ad]: e.target.value }); setMesaj(""); }}>
                  <option value="">Seç</option>
                  {Object.entries(s.not_adlari ?? {}).map(([harf, ad]) => <option key={harf} value={harf}>{harf}, {ad}</option>)}
                </select>
              </label>
            ))}
          </div>
          <p>
            Ortalama: <b>{s.ortalama != null ? sayi(s.ortalama) : "henüz yok"}</b>
            {s.gecme_siniri != null && <span className="soluk"> (geçme sınırı {sayi(s.gecme_siniri)}, yönetim panelinden değişir)</span>}
          </p>
          {s.notlar_yazilabilir && (
            <div className="dugmeler">
              <button type="button" className="ikincil kucuk" disabled={bekle || !degismis} onClick={kaydet}>Notları kaydet</button>
              <DosyaSec yazi={s.sicil_belgesi ? "Taramayı değiştir" : "Taramasını yükle (isteğe bağlı)"} yukle={tarama} />
            </div>
          )}
          {s.sicil_belgesi && <a href={belgeAdresi(s.sicil_belgesi.id)} target="_blank" rel="noopener">Sicil fişinin taramasını aç</a>}
        </>
      )}
      {mesaj && <Kutu renk="tamam">{mesaj}</Kutu>}
      {hata && <Kutu renk="hata">{hata}</Kutu>}
    </div>
  );
}

function Sonuc({ id, s, degisti }: { id: number; s: KomisyonStajSonu; degisti: Degisti }) {
  const [kabul, setKabul] = useState(String(s.gun_sayisi));
  const [notu, setNotu] = useState("");
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);
  const gun = Number(kabul);
  const tam = gun === s.gun_sayisi;

  async function ver() {
    if (!Number.isInteger(gun) || gun < 0 || gun > s.gun_sayisi) return setHata(`0 ile ${s.gun_sayisi} arasında bir sayı yaz.`);
    if (!tam && !notu.trim()) return setHata("Günlerin neden kabul edilmediğini yaz; öğrenci bunu görecek.");
    setBekle(true);
    setHata("");
    try {
      degisti(await stajSonucu(id, gun, notu.trim() || null));
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setBekle(false);
    }
  }

  return (
    <div className="dikey">
      <h3>Sonuç</h3>
      {(s.engeller?.length ?? 0) > 0 && (
        <Kutu renk="uyari" baslik="Başarılı sayılmadan önce"><ul>{s.engeller!.map((e) => <li key={e}>{e}</li>)}</ul></Kutu>
      )}
      <label>
        Kabul edilen iş günü ({s.gun_sayisi} günün)
        <input type="number" min={0} max={s.gun_sayisi} value={kabul} onChange={(e) => setKabul(e.target.value)} />
      </label>
      <label>
        Öğrenciye not {tam ? "(isteğe bağlı)" : "(zorunlu)"}
        <textarea rows={3} maxLength={2000} value={notu} onChange={(e) => setNotu(e.target.value)} />
      </label>
      <p className="ipucu">
        {tam ? "Bütün günler kabul edilirse staj başarılı sayılır ve danışmana bildirilir; OBS'ye danışman işler."
          : `${s.gun_sayisi - gun} iş günü red edilir. Öğrenci bu günleri yeniden yapmak için yeni başvuru açar.`}
      </p>
      {hata && <Kutu renk="hata">{hata}</Kutu>}
      <div className="dugmeler">
        <button type="button" className="dugme" disabled={bekle} onClick={ver}>{tam ? "Stajı kabul et" : "Sonucu kaydet"}</button>
      </div>
    </div>
  );
}

export function StajSonuBolumu({ veri, degisti }: { veri: Inceleme; degisti: Degisti }) {
  const s = veri.staj_sonu!;
  const [hata, setHata] = useState("");
  const id = veri.id;
  const calis = async (is: () => Promise<Inceleme>) => {
    setHata("");
    try {
      degisti(await is());
    } catch (e) {
      setHata((e as Error).message);
      throw e;
    }
  };
  const suruyor = ["onaylandi", "buroda", "stajda"].includes(s.durum);

  return (
    <section className={`kart${s.durum === "degerlendirmede" ? " vurgulu" : ""}`} aria-labelledby="ss-baslik">
      <h2 id="ss-baslik">Staj sonu</h2>
      <p className="soluk">
        {s.son_teslim ? `Son teslim günü ${tamTarihGun(s.son_teslim)}. ` : ""}{s.teslim_kurali}
        {s.gonderim_zamani && ` Öğrenci ${gunSaat(s.gonderim_zamani)} tarihinde gönderdi.`}
        {suruyor && " Staj sürüyor; öğrenci belgelerini stajın son gününden itibaren yükler."}
      </p>
      {hata && <Kutu renk="hata">{hata}</Kutu>}
      {(s.uyarilar?.length ?? 0) > 0 && (
        <Kutu renk="uyari" baslik="Bakman gerekenler"><ul>{s.uyarilar!.map((u) => <li key={u}>{u}</li>)}</ul></Kutu>
      )}

      <ul className="adimlar">
        {s.belgeler.map((b) => (
          <li key={b.tur}>
            <div>
              <div className="ad">{b.ad}</div>
              <div className="ac">
                {b.belge ? <>{gunSaat(b.belge.yukleme)} yüklendi{b.tur === "DEFTER" && s.defter_sayfa !== null && `, ${s.defter_sayfa} sayfa`}</> : "Yüklenmedi"}
                {b.belge && veri.belge_acabilir && <> · <a href={belgeAdresi(b.belge.id)} target="_blank" rel="noopener">Aç</a></>}
              </div>
            </div>
            <Rozet renk={b.belge ? "tamam" : "sade"}>{b.belge ? "Yüklendi" : "Bekleniyor"}</Rozet>
          </li>
        ))}
        {s.vlog_isteniyor && s.gizli_gorur && (
          <li>
            <div>
              <div className="ad">Vlog</div>
              <div className="ac">{s.vlog_baglantisi
                ? <a href={s.vlog_baglantisi} target="_blank" rel="noopener noreferrer">{s.vlog_baglantisi}</a> : "Bağlantı yazılmadı"}</div>
            </div>
            <Rozet renk={s.vlog_baglantisi ? "tamam" : "sade"}>{s.vlog_baglantisi ? "Var" : "Bekleniyor"}</Rozet>
          </li>
        )}
        <li>
          <div><div className="ad">Danışman</div><div className="ac">{s.danisman?.ad ?? "Seçilmedi"}</div></div>
        </li>
      </ul>

      <h3>Elden teslim</h3>
      <ul className="adimlar">
        {s.elden.map((e) => (
          <li key={e.ne}>
            <div><div className="ad">{e.ad}</div>{e.gun && <div className="ac">{tamTarih(e.gun)} teslim alındı</div>}</div>
            {s.teslim_isaretlenebilir ? (
              <button type="button" className={e.gun ? "baglanti" : "ikincil kucuk"} aria-label={`${e.ad}: ${e.gun ? "teslim işaretini kaldır" : "teslim alındı"}`}
                onClick={() => calis(() => eldenTeslim(id, e.ne, !e.gun)).catch(() => undefined)}>
                {e.gun ? "İşareti kaldır" : "Teslim alındı"}
              </button>
            ) : <Rozet renk={e.gun ? "tamam" : "sade"}>{e.gun ? "Teslim alındı" : "Alınmadı"}</Rozet>}
          </li>
        ))}
      </ul>

      {s.gizli_gorur && (s.defter_istenebilir || s.durum === "degerlendirmede") && (
        <div className="dugmeler">
          {s.defter_istenebilir && (
            <NotluIslem dugme="Defterin kendisini iste" etiket="Öğrenciye not (isteğe bağlı)" zorunlu={false} gonderYazisi="Defteri iste"
              ipucu="İstemedikçe öğrenci yalnızca taramayı yükler." calistir={(n) => calis(() => defterIste(id, n))} />
          )}
          {s.durum === "degerlendirmede" && (
            <NotluIslem dugme="Defterde düzeltme iste" etiket="Öğrenci neyi düzeltsin? (zorunlu)" zorunlu gonderYazisi="Öğrenciye gönder"
              calistir={(n) => calis(() => defterDuzeltme(id, n))} />
          )}
        </div>
      )}

      {s.gizli_gorur && s.sicil_isteniyor && !suruyor && <Sicil key={JSON.stringify(s.sicil_basliklari)} id={id} s={s} degisti={degisti} />}

      {s.sonuc ? (
        <Kutu renk={s.sonuc.basarili ? "tamam" : "hata"} baslik={s.sonuc.basarili ? "Staj kabul edildi" : "Staj kabul edilmedi"}>
          <p>{s.sonuc.kabul_gun} iş günü kabul, {s.sonuc.red_gun} iş günü red. {s.sonuc_uyesi}, {gunSaat(s.sonuc.zaman)}.</p>
          {s.sonuc.notu && <p>Not: {s.sonuc.notu}</p>}
        </Kutu>
      ) : s.karar_verilebilir && <Sonuc id={id} s={s} degisti={degisti} />}
      {s.geri_alinabilir && (
        <NotluIslem dugme="Sonucu geri al" etiket="Neden geri alıyorsun? (zorunlu)" zorunlu gonderYazisi="Geri al"
          ipucu="Başvuru yeniden değerlendirmeye döner; öğrenciye ve gerekirse danışmana bildirilir."
          calistir={(n) => calis(() => sonucuGeriAl(id, n))} />
      )}
      {!s.gizli_gorur && <p className="ipucu">Sicil fişini ve notları yalnızca komisyon görür.</p>}
    </section>
  );
}

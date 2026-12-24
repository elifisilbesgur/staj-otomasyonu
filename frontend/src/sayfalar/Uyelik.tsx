// Öğrenci üyeliği. Öğrenci numarası kullanıcı adı olur; hesap, okul e-postasına gelen kod yazılınca açılır.
import { useState, type FormEvent } from "react";
import { ApiHatasi, ben, uyelikTamamla, uyeOl, type Kullanici, type Uyelik as UyelikBilgisi } from "../api";
import { OGRENCI_ALAN_ADI } from "../bilgiler";
import { Kutu } from "../ortak";
import { ADRESLER, Bag } from "../yonlendirme";
import { KodKutusu } from "./Giris";
import { Vitrin } from "./Vitrin";

const BOS: UyelikBilgisi = { ogrenci_no: "", ad_soyad: "", telefon: "", eposta: "" };

export function Uyelik({ girdi }: { girdi: (k: Kullanici) => void }) {
  const [bilgi, setBilgi] = useState(BOS);
  const [epostaElle, setEpostaElle] = useState(false);
  const [asama, setAsama] = useState<"bilgi" | "kod">("bilgi");
  const [kod, setKod] = useState("");
  const [mesaj, setMesaj] = useState("");
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);

  const degis = (alan: keyof UyelikBilgisi, deger: string) => setBilgi((b) => ({ ...b, [alan]: deger }));

  function numaraDegis(deger: string) {
    const no = deger.replace(/\D/g, "");
    // Okulun öğrenci adresi numara@… biçimindedir; öğrenci elle değiştirmediyse kendiliğinden yazılır.
    setBilgi((b) => ({ ...b, ogrenci_no: no, eposta: epostaElle ? b.eposta : no ? `${no}@${OGRENCI_ALAN_ADI}` : "" }));
  }

  async function gonder(e: FormEvent) {
    e.preventDefault();
    setHata("");
    setBekle(true);
    try {
      if (asama === "bilgi") {
        setMesaj((await uyeOl(bilgi)).mesaj);
        setAsama("kod");
      } else {
        await uyelikTamamla(bilgi, kod);
        girdi(await ben());
      }
    } catch (err) {
      setHata(err instanceof ApiHatasi || err instanceof Error ? err.message : "Bir hata oluştu.");
    } finally {
      setBekle(false);
    }
  }

  return (
    <div className="giris-sahne">
      <div className="giris-sol">
        <form className="giris-kart" onSubmit={gonder}>
          <div className="sayfa-basi">
            <h1>Üye ol</h1>
            <p>
              {asama === "bilgi"
                ? "Öğrenci numaran kullanıcı adın olur. Şifre yok, her girişte e-postana kod gelir."
                : "Son adım: e-postanı doğrula."}
            </p>
          </div>
          {asama === "bilgi" ? (
            <>
              <label>
                Öğrenci numarası
                <input type="text" inputMode="numeric" autoComplete="username" maxLength={12} value={bilgi.ogrenci_no}
                  onChange={(e) => numaraDegis(e.target.value)} required autoFocus />
              </label>
              <label>
                Okul e-postası
                <input type="email" autoComplete="email" maxLength={255} value={bilgi.eposta}
                  onChange={(e) => { setEpostaElle(e.target.value !== ""); degis("eposta", e.target.value); }} required />
              </label>
              <label>
                Ad soyad
                <input type="text" autoComplete="name" maxLength={200} value={bilgi.ad_soyad}
                  onChange={(e) => degis("ad_soyad", e.target.value)} required />
              </label>
              <label>
                Cep telefonu
                <input type="tel" autoComplete="tel" maxLength={20} placeholder="0555 000 00 00" value={bilgi.telefon}
                  onChange={(e) => degis("telefon", e.target.value)} required />
              </label>
              <p className="ipucu">Numaran ve adın sonradan değiştirilemez. Belgelerindeki gibi yaz.</p>
            </>
          ) : (
            <>
              <Kutu renk="bilgi">{mesaj}</Kutu>
              <KodKutusu kod={kod} setKod={setKod} />
            </>
          )}
          {hata && <Kutu renk="hata">{hata}</Kutu>}
          <button type="submit" className="dugme" disabled={bekle}>
            {asama === "bilgi" ? "Doğrulama kodu gönder" : "Doğrula ve üye ol"}
          </button>
          {asama === "kod" && (
            <button type="button" className="ikincil"
              onClick={() => { setAsama("bilgi"); setKod(""); setHata(""); }}>
              Bilgileri değiştir
            </button>
          )}
          <p className="giris-alt">Hesabın var mı? <Bag href={ADRESLER.giris}>Giriş yap</Bag></p>
        </form>
      </div>
      <Vitrin />
    </div>
  );
}

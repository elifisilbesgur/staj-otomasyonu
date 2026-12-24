// Giriş ekranının sağ paneli: çizgilerle çizilmiş bina, büyük "BAÜN" yazısı ve sistemin bölümleri.
// Yalnızca görünüştür; telefonda gizlenir.

import logo from "../resim/baun-logo.png";

type Nokta = [number, number];

// Binanın köşeleri (üst yüz ve tabanı). Çizim 720 x 800'lük alana göre.
const T1: Nokta = [250, 230], T2: Nokta = [420, 150], T3: Nokta = [560, 215], T4: Nokta = [390, 295];
const YUKSEKLIK = 380;
const asagi = ([x, y]: Nokta, d = YUKSEKLIK): Nokta => [x, y + d];
const ara = (a: Nokta, b: Nokta, t: number): Nokta => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
const yol = (...n: Nokta[]) => n.map((p, i) => `${i ? "L" : "M"}${p[0]} ${p[1]}`).join(" ");

const BOLUMLER = [
  { ad: "EK-1 denetimi", maddeler: ["25 denetim kuralı", "İmza ve kaşe incelemesi"] },
  { ad: "Başvuru takibi", maddeler: ["Staj günleri hesabı"] },
  { ad: "Komisyon onayı", maddeler: ["EK-3 Excel", "İmzalı EK-1 dağıtımı"] },
  { ad: "Yönetim paneli", maddeler: ["Dönem ve kural ayarları"] },
];

export function Vitrin() {
  const pencereler = [0.18, 0.34, 0.5, 0.66, 0.82].map((t) => ara(T4, T3, t));
  const katlar = [1, 2, 3, 4, 5].map((k) => [asagi(T1, k * 62), asagi(T4, k * 62)] as const);
  // Binanın ön yüzündeki pencere ışıkları: yüz 4 sütun, 6 kat; her biri sırayla yanıp söner.
  const isiklar: { d: string; g: number }[] = [];
  for (let k = 0; k < 6; k++) for (let s = 0; s < 4; s++) {
    const t0 = 0.08 + s * 0.23, t1 = t0 + 0.14, d0 = 14 + k * 62, d1 = d0 + 30;
    const a = asagi(ara(T1, T4, t0), d0), b = asagi(ara(T1, T4, t1), d0), c = asagi(ara(T1, T4, t1), d1), e = asagi(ara(T1, T4, t0), d1);
    isiklar.push({ d: yol(a, b, c, e, a), g: ((k * 7 + s * 3) % 11) * 0.55 });
  }
  const parcaciklar = [[120, 700], [210, 620], [330, 760], [470, 690], [560, 740], [650, 600], [80, 480], [690, 380]];
  const dugumler: Nokta[] = [T2, T3, asagi(T3), asagi(T1), [140, 352], [612, 470], [60, 640], [680, 650]];

  return (
    <aside className="vitrin" aria-label="Sistemin bölümleri">
      <svg className="vitrin-cizim" viewBox="0 0 720 800" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
        <g className="izgara">
          {[90, 210, 330, 450, 570, 690].map((x) => <line key={`d${x}`} x1={x} y1={0} x2={x} y2={800} />)}
          {[120, 260, 400, 540, 680].map((y) => <line key={`y${y}`} x1={0} y1={y} x2={720} y2={y} />)}
        </g>
        <g className="kilavuz">
          <line x1={0} y1={330} x2={720} y2={20} />
          <line x1={40} y1={800} x2={560} y2={215} />
          <line x1={720} y1={430} x2={250} y2={230} />
          <line x1={0} y1={560} x2={720} y2={760} />
          <path d={yol([60, 640], [360, 500], [680, 650], [380, 790], [60, 640])} strokeDasharray="4 6" />
        </g>
        <g className="bina">
          <path className="yuz" d={yol(T1, T4, asagi(T4), asagi(T1), T1)} />
          <path className="yuz koyu" d={yol(T4, T3, asagi(T3), asagi(T4), T4)} />
          <path d={yol(T1, T2, T3, T4, T1)} />
          {pencereler.map((p, i) => <line key={i} x1={p[0]} y1={p[1]} x2={p[0]} y2={p[1] + YUKSEKLIK} />)}
          {katlar.map(([a, b], i) => <line key={i} x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} />)}
          <path d={yol([140, 352], [250, 300])} />
          <path d={yol([612, 470], [560, 450])} />
        </g>
        <g className="isiklar">
          {isiklar.map((p, i) => <path key={i} d={p.d} style={{ animationDelay: `${p.g}s` }} />)}
        </g>
        <g className="parcaciklar">
          {parcaciklar.map(([x, y], i) => <circle key={i} cx={x} cy={y} r={i % 3 === 0 ? 3 : 2} style={{ animationDelay: `${i * 0.9}s` }} />)}
        </g>
        <g className="dugumler">
          {dugumler.map(([x, y], i) => <circle key={i} cx={x} cy={y} r={3.5} style={{ animationDelay: `${i * 0.45}s` }} />)}
        </g>
        <g className="satirlar">
          {[0, 1, 2, 3].map((i) => <line key={i} x1={600} y1={92 + i * 9} x2={600 + [70, 52, 64, 40][i]} y2={92 + i * 9} />)}
          {[0, 1, 2].map((i) => <line key={i} x1={96} y1={690 + i * 9} x2={96 + [56, 40, 48][i]} y2={690 + i * 9} />)}
        </g>
      </svg>

      <div className="vitrin-orta">
        <img className="vitrin-logo" src={logo} alt="" width={88} height={88} />
        <span className="vitrin-baun">BAÜN</span>
        <span className="vitrin-alt">Bilgisayar Mühendisliği<br />Staj Yönetim Sistemi</span>
      </div>

      <ul className="vitrin-bolumler">
        {BOLUMLER.map((b) => (
          <li key={b.ad} style={{ animationDelay: `${0.25 + BOLUMLER.indexOf(b) * 0.12}s` }}>
            <b>{b.ad}</b>
            {b.maddeler.map((m) => <span key={m} className="vitrin-madde">{m}</span>)}
          </li>
        ))}
      </ul>

    </aside>
  );
}

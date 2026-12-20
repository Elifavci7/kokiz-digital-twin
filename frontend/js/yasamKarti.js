/* Yaşam kartı ve hediye kartı şablonları.
   Hem uygulama içi modal (agacModal.js) hem QR sayfası (kart.js) kullanır. */
import { ayEtiketi, esc, koordinat, ndviEgrisi, sayi, tarih, yilEtiketi } from "/shared/format.js";

export const DURUM_ETIKETI = {
  "planlandı": { ad: "Planlandı · kurum dikimi bekleniyor", sinif: "status-warn" },
  "dikildi": { ad: "Dikildi", sinif: "status-good" },
  "yaşıyor": { ad: "Yaşıyor · sayımla doğrulandı", sinif: "status-resilient" },
  "yenilendi": { ad: "Yenilendi · ölen fidanın yerine dikildi", sinif: "status-warn" }
};

const DOGRULAMA_TIPI = { ndvi: "Uydu NDVI", sayim: "Yaşama sayımı", foto: "GPS'li fotoğraf", durum: "Durum kaydı", parsel_onay: "Parsel onayı", ndvi_seri: "Uydu NDVI serisi (CSV)" };

const kucuk = s => s.toLocaleLowerCase("tr-TR");

function durumRozeti(durum) {
  const d = DURUM_ETIKETI[durum] || { ad: durum, sinif: "status-good" };
  return `<span class="status-badge ${d.sinif}">${esc(d.ad)}</span>`;
}

function havaSatiri(hava, senaryo) {
  if (senaryo === "kurak") return "Kurak senaryo (+2°C): yağış ~%35 az, su stresi izleniyor";
  if (!hava) return "Hava verisi alınamadı";
  return `${esc(hava.durum_ad)}: son 30 günde ${sayi(hava.yagis_30g_mm)} mm yağış <span class="muted">(${esc(hava.kaynak)})</span>`;
}

function dogrulamaListesi(kayitlar) {
  if (!kayitlar?.length) return `<div class="muted">Henüz doğrulama kaydı yok.</div>`;
  return `<ul class="dogrulama-listesi">${kayitlar.map(d => `
    <li>
      <div><strong>${esc(DOGRULAMA_TIPI[d.tip] || d.tip)}</strong> · ${tarih(d.zaman)} · <span class="muted">${esc(d.kaynak)}</span></div>
      <div class="soft">${esc(d.not)}</div>
      <div class="mono ozet" title="Kayıt özeti (SHA-256) · önceki: ${esc(d.onceki_ozet)}">#${esc(d.ozet.slice(0, 12))}…</div>
    </li>`).join("")}</ul>`;
}

/**
 * @param {object} a agac görünümü (projeksiyon, parsel, tur, parsel_risk dahil)
 * @param {{yil:number, senaryo:string, hava?:object, ndviSeri?:array, dogrulamalar?:array}} s
 */
export function yasamKartiHTML(a, { yil, senaryo, hava, ndviSeri = [], dogrulamalar = null }) {
  const st = a.projeksiyon[senaryo][yil];
  const p = a.parsel;
  const risk = a.parsel_risk[senaryo][yil];
  const son = ndviSeri.length ? ndviSeri[ndviSeri.length - 1].ndvi : null;
  const ilk = ndviSeri.length ? ndviSeri[0].ndvi : null;
  const fark = son !== null ? son - ilk : 0;
  const t5 = a.projeksiyon[senaryo][5].toprak_kum;
  const t20 = a.projeksiyon[senaryo][20].toprak_kum;
  const senaryoAd = senaryo === "kurak" ? "kurak (+2°C)" : "normal";

  return `
    <div class="yk-ust">
      <h2 class="yk-baslik">${esc(a.isim)} adlı ${esc(kucuk(a.tur.ad))} fidanının dijital ikizi</h2>
      <p class="soft">${esc(p.ad)} · parsel ${senaryoAd} senaryoda ${kucuk(yilEtiketi(yil))}${yil ? "da" : ""} <strong>${esc(kucuk(risk.sinif_ad))}</strong> risk sınıfında (${sayi(risk.A, 1)} t/ha/yıl).</p>
    </div>

    <div class="yk-metrik">
      <div class="tel-box"><div class="tel-v">${sayi(st.boy, 1)} m</div><div class="tel-k">Tahmini boy</div></div>
      <div class="tel-box"><div class="tel-v" style="color:#6ee7b7">${sayi(st.toprak_kum)} kg</div><div class="tel-k">Tutulan toprak (kümülatif)</div></div>
      <div class="tel-box"><div class="tel-v">${sayi(st.golge, 1)} m²</div><div class="tel-k">Gölge alanı</div></div>
      <div class="tel-box"><div class="tel-v" style="color:${st.yasama >= 75 ? "#86efac" : "#fdba74"}">%${st.yasama}</div><div class="tel-k">Yaşama olasılığı</div></div>
    </div>

    <div class="yk-kart">
      <div class="yk-kart-ust">
        <span class="mono">Yaşam kartı · ${esc(a.kod)}</span>
        ${a.ornek ? `<span class="ornek-etiket">Örnek kayıt</span>` : ""}
        ${durumRozeti(a.durum)}
      </div>
      <h3 class="yk-isim">${esc(a.isim)}</h3>
      <dl class="kv">
        <dt>Tür</dt><dd>${esc(a.tur.ad)} <em class="muted">(${esc(a.tur.bilimsel_ad)})</em></dd>
        <dt>Parsel</dt><dd>${esc(p.ad)}, ${esc(p.il)} · ${esc(p.ilce)} <span class="muted">· ${esc(p.kurum_ad)}</span></dd>
        ${a.konum_adresi ? `<dt>Konum</dt><dd>${esc(a.konum_adresi)}</dd>` : ""}
        <dt>Koordinat</dt><dd class="mono">${koordinat(a.gps.lat, a.gps.lng)} · ${sayi(p.rakim)} m${a.konum_kaynagi === "harita" ? ` <span class="muted" style="font-family:inherit">· sahibinin haritada seçtiği nokta</span>` : ""}</dd>
        <dt>Dikim</dt><dd>${a.dikim_tarihi ? tarih(a.dikim_tarihi) : "Planlandı (kurum dikim kaydı bekleniyor)"}${a.yenileme_tarihi ? ` · yenilendi ${tarih(a.yenileme_tarihi)}` : ""}</dd>
        <dt>Toprak katkısı</dt><dd>5 yılda ${sayi(t5)} kg, 20 yılda ${sayi(t20)} kg (tahmini, ${senaryoAd})</dd>
        <dt>Durum</dt><dd>${havaSatiri(hava, senaryo)}</dd>
        <dt>NDVI</dt><dd>${son !== null
          ? `${ndviSeri.length} ay: ${sayi(ilk, 2)} → ${sayi(son, 2)} (${fark >= 0 ? "+" : ""}${sayi(fark, 2)})
             <div class="yk-ndvi">${ndviEgrisi(ndviSeri.map(n => n.ndvi), { kurak: senaryo === "kurak" })}
             <div class="yk-ndvi-ay muted"><span>${ayEtiketi(ndviSeri[0].ay)}</span><span>Sentinel-2 parsel medyanı</span><span>${ayEtiketi(ndviSeri[ndviSeri.length - 1].ay)}</span></div></div>`
          : "—"}</dd>
        ${a.not ? `<dt>Not</dt><dd class="yk-not">${esc(a.not)}</dd>` : ""}
      </dl>
      ${dogrulamalar !== null ? `<div class="yk-dogrulama"><h4>Kurum ve uydu doğrulamaları</h4>${dogrulamaListesi(dogrulamalar)}</div>` : ""}
    </div>`;
}

export function hediyeKartiHTML(a, { qrSrc, qrUrl }) {
  const p = a.parsel;
  const baslik = a.kime ? `${esc(a.kime)}, senin için bir ağaç: ${esc(a.isim)}` : `Senin için bir ağaç: ${esc(a.isim)}`;
  return `
    <div class="gift-card">
      <div>
        <div class="gift-ust">${esc(a.vesile)} · canlı dijital ikiz hediye kartı</div>
        <h3 class="gift-baslik">${baslik}</h3>
        <p class="gift-metin">${esc(p.il)} · ${esc(p.ilce)} yamacında bir ${esc(kucuk(a.tur.ad))}. QR’ı okut; büyüdükçe tuttuğu toprağı ve sağlığını canlı izle.</p>
        ${a.not ? `<p class="gift-not">“${esc(a.not)}”</p>` : ""}
        <div class="gift-imza">${a.kimden ? `Sevgiyle, ${esc(a.kimden)} · ` : ""}Kod ${esc(a.kod)}</div>
      </div>
      <div class="gift-qr-wrap">
        <img src="${esc(qrSrc)}" alt="${esc(a.isim)} yaşam kartı QR kodu" width="148" height="148" />
        <div class="gift-qr-code">${esc(a.kod)}</div>
      </div>
    </div>
    <p class="gift-aciklama muted">QR, bu uygulamada ağacın canlı kartını açar. Kayıt bağlantının içinde de taşındığı için veritabanına erişemeyen telefonda bile kart görünür; başkalarının açabilmesi için sayfanın paylaşılmış olması gerekir.</p>
    ${/^https?:\/\/(localhost|127\.0\.0\.1)/.test(qrUrl || "")
      ? `<p class="gift-uyari">Şu an uygulama yalnızca bu bilgisayarda açık (<code>localhost</code>); telefonun okutabilmesi için sunucuyu yerel ağ adresiyle başlatın ya da <code>KOKIZ_GENEL_ADRES</code> ayarlayın.</p>` : ""}`;
}

/* Harita ve sahiplen: üst şerit (hava, parsel çipleri, KPI, lejant),
   parsel kartı, tür seçimi + ekolojik veto ve sahiplenme formu. */
import { odemeOnayiIste } from "./odeme.js";
import { api, bildir } from "/shared/client.js";
import { esc, sayi, sinifRengi, yilEtiketi } from "/shared/format.js";
import {
  agacKonumunuTemizle, durumuYukle, hepsiniCiz, ilBul, parselBul, parselMetrigi, parselRiski, parselSec,
  sahneParselleri, store, turBul, turSec, ui
} from "../state.js";
import { renderCrossSection } from "./crossSection.js";
import { agacModaliniAc } from "./agacModal.js";
import { haritadaKonumSec, konumaUc } from "./konumHaritasi.js";

const LEJANTLAR = {
  erozyon: {
    baslik: "Toprak kaybı (t/ha/yıl)",
    renk: "linear-gradient(90deg, #22c55e 0%, #eab308 33%, #f97316 62%, #ef4444 100%)",
    etiket: ["Stabilize <8", "Orta 8–15", "Yüksek 15–30", "Kritik ≥30"]
  },
  egim: {
    baslik: "Arazi eğimi (%)",
    renk: "linear-gradient(90deg, #24606e 0%, #eab308 50%, #f05634 100%)",
    etiket: ["%0 düz", "%30", "%60+ dik"]
  },
  akis: {
    baslik: "Yüzey akış katsayısı",
    renk: "linear-gradient(90deg, #142d2a 0%, #38bdf8 55%, #ef5252 100%)",
    etiket: ["Emilim", "Akış", "Taşkın riski"]
  },
  ndvi: {
    baslik: "Sentinel-2 NDVI",
    renk: "linear-gradient(90deg, #8a6244 0%, #b5c452 45%, #16b35c 100%)",
    etiket: ["0,12 çıplak", "0,40", "0,75 yoğun"]
  },
  kontur: {
    baslik: "Eşyükselti (kontur)",
    renk: "linear-gradient(90deg, #1f342b 0%, #4d7a64 50%, #99d8b5 100%)",
    etiket: ["950 m", "1.200 m", "1.500 m"]
  }
};

export function renderMapHUD() {
  const p = parselBul(ui.seciliParselId);
  if (!p) return;
  const kurak = ui.senaryo === "kurak";

  // Hava tetikleyicisi (seçili parsel)
  const seritEl = document.getElementById("havaSeridi");
  const metinEl = document.getElementById("havaMetni");
  const hv = store.hava[p.id];
  seritEl.classList.toggle("drought", kurak || hv?.durum === "stres");
  if (kurak) {
    metinEl.innerHTML = `<strong>Kurak senaryo (+2°C)</strong> · yaz yağışı ~%35 az, sıcak dalgası · fidan su stresi uyarısı`;
  } else if (hv) {
    metinEl.innerHTML = `<strong>${esc(p.il)} · ${esc(p.ilce)}</strong> · son 30 günde ${sayi(hv.yagis_30g_mm)} mm yağış · ${esc(hv.durum_ad)} <span class="muted">(${esc(hv.kaynak)})</span>`;
  } else {
    metinEl.textContent = "Hava verisi yükleniyor…";
  }

  // Parsel çipleri
  const sahne = sahneParselleri();
  document.getElementById("parselCubugu").innerHTML = sahne.map(x => {
    const m = parselMetrigi(x);
    return `<button class="parcel-chip ${x.id === ui.seciliParselId ? "active" : ""}" data-parsel="${x.id}">
      <span class="dot-risk" style="background:${sinifRengi(m.sinif)}"></span>${x.id} · ${esc(x.ad)}
    </button>`;
  }).join("");

  // Lejant notu: pilot havza ya da seçili ilin ön tarama havzası
  const il = ilBul(p.il);
  document.getElementById("lejantNot").innerHTML = (p.havza || "pilot") === "pilot"
    ? `<strong>Pilot havza: Isparta–Burdur.</strong> Şematik havza görünümü, ölçeksiz; parseller elle kalibre edilmiş örnek veridir. Toprak kaybı RUSLE (A = R·K·LS·C·P) ile tahmin edilir. Davraz bozkırını ya da okaliptüsü dene.`
    : `<strong>${esc(p.il)} havzası${il ? ` · Türkiye öncelik sırası ${il.oncelik}/${store.iller.length}` : ""}.</strong> Şematik görünüm, ölçeksiz. Eğim SRTM 30 m'den, yağış ERA5'ten; K ve NDVI varsayılan/tahmini. Gerçek yeri “Gerçek konum” görünümünde.`;

  // Havza KPI'ları (seçili yıl)
  const agaclandirma = store.parseller.filter(x => !x.step);
  const kritik = agaclandirma.filter(x => parselRiski(x).sinif === "kritik").length;
  const onlenen = agaclandirma.reduce((s, x) => s + Math.max(0, x.bugun.A - parselRiski(x).A) * x.alan_ha, 0);
  const k = store.kpi;
  document.getElementById("haritaKpi").innerHTML = `
    <div class="mini-kpi"><div class="mini-kpi-label">Sahiplenilen fidan</div>
      <div class="mini-kpi-val">${sayi(k.sahiplenilen)}</div><div class="mini-kpi-sub">/ ${sayi(k.kota)} kota</div></div>
    <div class="mini-kpi"><div class="mini-kpi-label">Kritik sınıfta parsel</div>
      <div class="mini-kpi-val" style="color:${kritik ? "#fca5a5" : "#86efac"}">${kritik}</div><div class="mini-kpi-sub">${yilEtiketi(ui.yil)}</div></div>
    <div class="mini-kpi"><div class="mini-kpi-label">Önlenen kayıp</div>
      <div class="mini-kpi-val">${sayi(Math.round(onlenen))} t</div><div class="mini-kpi-sub">yılda, ${yilEtiketi(ui.yil).toLowerCase()}</div></div>
    <div class="mini-kpi"><div class="mini-kpi-label">İsimli ağaç</div>
      <div class="mini-kpi-val">${sayi(store.agaclar.length)}</div><div class="mini-kpi-sub">canlı yaşam kartı</div></div>
  `;

  // Lejant
  const l = LEJANTLAR[ui.katman];
  document.getElementById("lejantBaslik").textContent = l.baslik;
  document.getElementById("lejantCubuk").style.background = l.renk;
  document.getElementById("lejantEtiket").innerHTML = l.etiket.map(e => `<span>${e}</span>`).join("");
  document.getElementById("lejantYil").textContent = `${yilEtiketi(ui.yil)} · ${kurak ? "+2°C" : "normal"}`;
}

function sinifRozeti(sinif, ad) {
  return `<span class="sinif-badge sinif-${sinif}">${esc(ad)}</span>`;
}

export function renderInspector() {
  const p = parselBul(ui.seciliParselId);
  if (!p) return;
  const bugun = parselRiski(p, 0, ui.senaryo);
  const r = parselRiski(p);
  const kurak = ui.senaryo === "kurak";
  const doluluk = p.kota > 0 ? Math.round((p.sahiplenilen / p.kota) * 100) : 0;
  const c0 = parselRiski(p, 0, "normal").C;

  document.getElementById("parselKarti").innerHTML = `
    <div class="parsel-ust">${esc(p.il)} · ${esc(p.ilce)} · ${esc(p.kurum_ad)} onaylı · ${esc(p.tip)}</div>
    <h2 class="parsel-ad">${esc(p.ad)}</h2>
    ${p.step
      ? `<div class="parsel-gecis">${sinifRozeti("step", "Doğal bozkır · koruma alanı")}</div>`
      : `<div class="parsel-gecis">Bugün: ${sinifRozeti(bugun.sinif, bugun.sinif_ad)} → ${yilEtiketi(ui.yil)}: ${sinifRozeti(r.sinif, r.sinif_ad)}</div>`}
    <div class="parsel-risk">Erozyon risk skoru <strong>${r.skor}/100</strong> · <strong>${sayi(r.A, 1)} t/ha/yıl</strong> toprak kaybı (${kurak ? "kurak yıl, +2°C" : "normal yıl"})</div>
    <div class="telemetry-grid">
      <div class="tel-box"><div class="tel-v">%${sayi(p.egim)}</div><div class="tel-k">Eğim · LS ${sayi(p.LS, 1)}</div></div>
      <div class="tel-box"><div class="tel-v">${sayi(r.akis, 2)}</div><div class="tel-k">Yüzey akış katsayısı</div></div>
      <div class="tel-box"><div class="tel-v">${sayi(p.K, 3)}</div><div class="tel-k">Toprak K · ${esc(p.toprak)}</div></div>
      <div class="tel-box"><div class="tel-v">${sayi(p.rakim)} m</div><div class="tel-k">Rakım · ${sayi(p.lat, 3)}, ${sayi(p.lng, 3)}</div></div>
      <div class="tel-box"><div class="tel-v">${p.step ? "—" : sayi(p.kalan)}</div><div class="tel-k">${p.step ? "Ağaçlandırma yasak" : `Kalan fidan / ${sayi(p.kota)} kota`}</div></div>
      <div class="tel-box"><div class="tel-v">${sayi(p.ndvi, 2)}</div><div class="tel-k">Son NDVI · ${sayi(p.alan_ha, 1)} ha</div></div>
    </div>
    <div class="rusle-satiri mono" title="A = R · K · LS · C · P">
      A = R ${sayi(p.R)} · K ${sayi(p.K, 3)} · LS ${sayi(p.LS, 1)} · C ${sayi(c0, 3)}→${sayi(r.C, 3)} · P ${sayi(p.P, 2)} <span class="muted">(${esc(p.koruma)})</span>
    </div>
    ${p.step ? "" : `<div class="quota-wrap">
      <div class="quota-row"><span>Sahiplenilen</span><strong>${sayi(p.sahiplenilen)} / ${sayi(p.kota)} (%${doluluk})</strong></div>
      <div class="progress"><div class="progress-bar" style="width:${doluluk}%"></div></div>
    </div>`}
    <p class="parsel-aciklama">${esc(p.aciklama)}</p>
    ${p.veri_kaynagi === "on_tarama" ? `<div class="parsel-veri">Ön tarama verisi · eğim: SRTM 30 m · yağış: ERA5 2023–2024 · K: varsayılan 0,030 · NDVI: yağıştan tahmin. Kurum saha ölçümü ve Sentinel-2 serisi geldikçe güncellenir.</div>` : ""}
  `;

  // Tür listesi
  document.getElementById("turSecimi").innerHTML = store.turler.map(t => {
    const izinli = p.izinli_turler.includes(t.id);
    const etiket = !t.yerli ? (t.istilaci ? "istilacı" : "egzotik") : (izinli ? "kurum onaylı" : "bu parselde yok");
    return `<option value="${t.id}" ${t.id === ui.seciliTurId ? "selected" : ""}>${esc(t.ad)} — ${etiket}</option>`;
  }).join("");

  renderVeto(p);
  renderKonumSecimi(p);
  renderSecilenKonum();
  renderCrossSection();
}

/** Haritanın altındaki "Seçilen fidan yeri" kartı: mahalle/köy, ilçe, il ve eylemler. */
function renderSecilenKonum() {
  const el = document.getElementById("secilenKonum");
  const sahne = document.querySelector(".map-stage");
  const k = ui.agacKonumu;
  el.hidden = !k;
  sahne.classList.toggle("konum-secili", !!k);
  if (!k) return (el.innerHTML = "");
  const p = parselBul(k.parsel_id);
  const a = k.adres;
  const baslik = a === undefined
    ? `<span class="sk-yukleniyor">Adres aranıyor…</span>`
    : a ? `${esc(a.yerlesim || a.ilce || p.ilce)} <small>${esc([a.yerlesim ? a.ilce : null, a.il].filter(Boolean).join(", "))}</small>`
        : `${esc(p.ilce)} <small>${esc(p.il)} · ayrıntılı adres bulunamadı</small>`;
  const osm = `https://www.openstreetmap.org/?mlat=${k.lat}&mlon=${k.lng}#map=17/${k.lat}/${k.lng}`;
  el.innerHTML = `
    <div class="sk-ikon" aria-hidden="true">📍</div>
    <div><div class="sk-baslik">Seçilen fidan yeri</div><div class="sk-adres">${baslik}</div></div>
    <div class="sk-eylem">
      <button type="button" class="btn btn-secondary btn-sm" data-sk="uc">Buraya git</button>
      <button type="button" class="btn btn-primary btn-sm" data-sk="dik">Bu noktaya ağaç dik →</button>
      <a class="btn btn-secondary btn-sm" href="${osm}" target="_blank" rel="noopener">OSM'de aç ↗</a>
      <button type="button" class="icon-btn" data-sk="kaldir" aria-label="Seçimi kaldır" title="Seçimi kaldır">✕</button>
    </div>
    <div class="sk-detay">
      ${a?.yer ? `<span>${esc(a.yer)}</span>` : ""}
      <span>${esc(p.id)} · ${esc(p.ad)} <span class="sk-ok">✓ onaylı alan içinde</span></span>
      <span class="mono">${k.lat.toFixed(5)}, ${k.lng.toFixed(5)}</span>
      ${a ? `<span>Adres: ${esc(a.kaynak)}</span>` : ""}
    </div>`;
}

function renderKonumSecimi(p) {
  const el = document.getElementById("agacKonumBilgi");
  const k = ui.agacKonumu && ui.agacKonumu.parsel_id === p.id ? ui.agacKonumu : null;
  el.classList.toggle("secildi", !!k);
  el.innerHTML = k
    ? `<span>📍 Fidan yeri: <strong>${k.adres ? esc(k.adres.kisa) : k.adres === undefined ? "adres aranıyor…" : `${esc(p.ilce)}, ${esc(p.il)}`}</strong> · <span class="mono">${k.lat.toFixed(5)}, ${k.lng.toFixed(5)}</span></span>
       <button type="button" class="chip-mini" data-konum="temizle">Kaldır</button>`
    : `<span>📍 Fidan yeri seçilmedi. Gerçek konum haritasında alanın karesinin içine tıkla; seçmezsen kurum alan içinde bir yer belirler.</span>
       <button type="button" class="chip-mini" data-konum="sec">Haritada seç</button>`;
}

function renderVeto(p) {
  const tur = turBul(ui.seciliTurId);
  const kutu = document.getElementById("vetoKutusu");
  const form = document.getElementById("sahiplenFormu");
  const buton = document.getElementById("btnSahiplen");
  const onizEl = document.getElementById("etkiOnizleme");
  const v = ui.veto && ui.veto.parsel_id === p.id && ui.veto.tur_id === tur.id ? ui.veto : null;
  const fiyat = store.meta.fiyat;
  document.getElementById("fiyatNotu").textContent =
    `Fidan + 3 yıl bakım ${fiyat.fidan_bakim_tl} ₺ kuruma, ${fiyat.platform_tl} ₺ platform hizmeti (örnek fiyat; demo ödeme almaz).`;

  if (!v) {
    kutu.innerHTML = `<div class="veto-bekle">Veto motoru denetliyor…</div>`;
    buton.disabled = true;
    onizEl.innerHTML = "";
    return;
  }

  if (!v.izin) {
    const altTur = v.alternatifler.turler.map(t =>
      `<button type="button" class="chip-mini" data-alt-tur="${t.id}">${esc(t.ad)} · kurakta %${t.yasama5_kurak}</button>`).join("");
    const altParsel = v.alternatifler.parseller.map(x =>
      `<button type="button" class="chip-mini" data-alt-parsel="${x.id}">${esc(x.il || "")} · ${esc(x.ad)} (${esc(x.sinif_ad)}, ${sayi(x.A, 1)} t/ha${x.uzaklik_km ? `, ${sayi(x.uzaklik_km)} km` : ""})</button>`).join("");
    kutu.innerHTML = `
      <div class="veto-box">
        <div class="veto-title">⛔ Ekolojik veto: ${esc(tur.ad)} bu parsele dikilemez</div>
        <ul class="veto-liste">${v.gerekceler.map(g => `<li>${esc(g.mesaj)}</li>`).join("")}</ul>
        ${v.yerel_tohum_onerisi ? `<div class="veto-oneri">Bu bozkırı korumak istersen bağışını yerel tohum ve geven koruma projesine yönlendirebilir ya da gerçekten erozyonlu bir yamaç seçebilirsin.</div>` : ""}
        ${altTur ? `<div class="veto-alt"><span>Uygun türler:</span>${altTur}</div>` : ""}
        ${altParsel ? `<div class="veto-alt"><span>Uygun parseller:</span>${altParsel}</div>` : ""}
      </div>`;
    form.classList.add("pasif");
    buton.disabled = true;
    onizEl.innerHTML = "";
    return;
  }

  form.classList.remove("pasif");
  buton.disabled = false;
  const yil = Math.max(ui.yil, 1);
  const o = v.onizleme[ui.senaryo];
  const s = o[yil];
  kutu.innerHTML = `
    <div class="veto-ok">✓ <strong>${esc(tur.ad)}</strong> (<em>${esc(tur.bilimsel_ad)}</em>) bu parsel için uygun.
      ${yilEtiketi(5)}da yaşama olasılığı <strong>%${o[5].yasama}</strong> (${ui.senaryo === "kurak" ? "kurak +2°C" : "normal"}). ${esc(tur.not)}</div>`;
  onizEl.innerHTML = `
    <div><div class="imp-v">${sayi(s.boy, 1)} m</div><div class="imp-k">Tahmini boy (${yil}. yıl)</div></div>
    <div><div class="imp-v">${sayi(s.toprak_kum)} kg</div><div class="imp-k">Tutulan toprak (kümülatif)</div></div>
    <div><div class="imp-v">%${s.yasama}</div><div class="imp-k">Yaşama olasılığı</div></div>`;
}

export function haritaOlaylariniBagla() {
  document.getElementById("parselCubugu").addEventListener("click", e => {
    const b = e.target.closest("[data-parsel]");
    if (b) parselSec(b.dataset.parsel);
  });
  document.getElementById("turSecimi").addEventListener("change", e => turSec(e.target.value));
  document.getElementById("vetoKutusu").addEventListener("click", e => {
    const t = e.target.closest("[data-alt-tur]");
    if (t) return turSec(t.dataset.altTur);
    const p = e.target.closest("[data-alt-parsel]");
    if (p) parselSec(p.dataset.altParsel);
  });

  document.getElementById("secilenKonum").addEventListener("click", e => {
    const b = e.target.closest("[data-sk]");
    if (!b) return;
    if (b.dataset.sk === "kaldir") return agacKonumunuTemizle();
    if (b.dataset.sk === "uc") return konumaUc();
    // Formu göster ve ada odaklan
    const ad = document.getElementById("agacAdi");
    document.getElementById("sahiplenFormu").scrollIntoView({ behavior: "smooth", block: "center" });
    setTimeout(() => ad.focus({ preventScroll: true }), 450);
  });

  document.getElementById("agacKonumBilgi").addEventListener("click", e => {
    const b = e.target.closest("[data-konum]");
    if (!b) return;
    if (b.dataset.konum === "temizle") agacKonumunuTemizle();
    else haritadaKonumSec();
  });

  document.getElementById("sahiplenFormu").addEventListener("submit", async e => {
    e.preventDefault();
    const buton = document.getElementById("btnSahiplen");
    const govde = {
      parsel_id: ui.seciliParselId,
      tur_id: ui.seciliTurId,
      isim: document.getElementById("agacAdi").value.trim(),
      vesile: document.getElementById("vesile").value,
      kimden: document.getElementById("kimden").value.trim(),
      kime: document.getElementById("kime").value.trim(),
      not: document.getElementById("agacNotu").value.trim()
    };
    if (ui.agacKonumu && ui.agacKonumu.parsel_id === govde.parsel_id) {
      govde.konum = { lat: ui.agacKonumu.lat, lng: ui.agacKonumu.lng };
      if (ui.agacKonumu.adres) govde.adres = ui.agacKonumu.adres.tam.slice(0, 200);
    }
    if (!govde.isim) {
      bildir("Ağaca bir ad ver.", "hata");
      return document.getElementById("agacAdi").focus();
    }
    const parsel = parselBul(govde.parsel_id);
    const onay = await odemeOnayiIste({
      agacAdi: govde.isim, tur: turBul(govde.tur_id), parsel,
      kurumAd: parsel.kurum_ad, fiyat: store.meta.fiyat
    });
    if (!onay) return;
    buton.disabled = true;
    buton.textContent = "Kaydediliyor…";
    try {
      const sonuc = await api.post("/api/agaclar", govde);
      await durumuYukle();
      e.target.reset();
      ui.agacKonumu = null;
      ui.sonEklenenAgac = sonuc.kod;   // haritada sarı vurgulanır ve oraya uçulur
      hepsiniCiz();
      bildir(`"${govde.isim}" sahiplenildi · kod ${sonuc.kod}. ${govde.konum ? "Seçtiğin konum kaydedildi, ağaç haritada sarı ile işaretli." : "Kurum alan içinde bir dikim noktası belirledi."}`, "basari");
      agacModaliniAc(sonuc.kod, sonuc.siparis);
    } catch (hata) {
      bildir(hata.message, "hata");
    } finally {
      buton.textContent = "Ağacı sahiplen ve QR kartı oluştur";
      buton.disabled = false;
      renderInspector();
    }
  });
}

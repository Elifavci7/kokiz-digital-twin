/* Ağaçlarım / yaşam kartları listesi. */
import { esc, ndviEgrisi, sayi, yilEtiketi } from "/shared/format.js";
import { agacDurumu, parselBul, store, ui } from "../state.js";
import { DURUM_ETIKETI } from "../yasamKarti.js";
import { agacModaliniAc } from "./agacModal.js";

export function renderAgaclar() {
  document.getElementById("navAgacSayisi").textContent = store.agaclar.length;
  document.getElementById("agacSayaci").textContent = `${sayi(store.agaclar.length)} isimli ağaç · tüm cihazlarda ortak`;

  const filtreEl = document.getElementById("agacParselFiltresi");
  const secili = filtreEl.value || "hepsi";
  // Yalnız ağaç dikilmiş parseller, il başlıkları altında
  const dolu = new Set(store.agaclar.map(a => a.parsel_id));
  const gruplar = {};
  store.parseller.filter(p => dolu.has(p.id) || p.id === secili)
    .forEach(p => (gruplar[p.il] ||= []).push(p));
  filtreEl.innerHTML = `<option value="hepsi">Tüm parseller</option>` + Object.keys(gruplar)
    .sort((a, b) => a.localeCompare(b, "tr")).map(il => `<optgroup label="${esc(il)}">${gruplar[il]
      .map(p => `<option value="${p.id}" ${p.id === secili ? "selected" : ""}>${p.id} · ${esc(p.ad)}</option>`).join("")}</optgroup>`).join("");

  const q = document.getElementById("agacArama").value.trim().toLocaleLowerCase("tr-TR");
  const liste = store.agaclar.filter(a => {
    if (secili !== "hepsi" && a.parsel_id !== secili) return false;
    if (!q) return true;
    return `${a.isim} ${a.kod} ${a.parsel.ad} ${a.parsel_id} ${a.kimden} ${a.kime}`.toLocaleLowerCase("tr-TR").includes(q);
  });

  const kurak = ui.senaryo === "kurak";
  const durumlar = store.agaclar.map(a => agacDurumu(a));
  const toplamToprak = durumlar.reduce((s, d) => s + d.toprak_kum, 0);
  const toplamGolge = durumlar.reduce((s, d) => s + d.golge, 0);
  const ortYasama = durumlar.length ? Math.round(durumlar.reduce((s, d) => s + d.yasama, 0) / durumlar.length) : 0;

  document.getElementById("agacKpi").innerHTML = `
    <div class="kpi-card"><div class="kpi-card-label">İsimli ağaç</div><div class="kpi-card-val">${sayi(store.agaclar.length)}</div><div class="kpi-card-delta">QR'lı canlı yaşam kartı</div></div>
    <div class="kpi-card"><div class="kpi-card-label">Tutulan toprak (${yilEtiketi(ui.yil)})</div><div class="kpi-card-val" style="color:#6ee7b7">${sayi(toplamToprak)} kg</div><div class="kpi-card-delta">kümülatif, tahmini</div></div>
    <div class="kpi-card"><div class="kpi-card-label">Toplam gölge alanı</div><div class="kpi-card-val">${sayi(toplamGolge, 1)} m²</div><div class="kpi-card-delta">buharlaşmayı azaltan örtü</div></div>
    <div class="kpi-card"><div class="kpi-card-label">Ort. yaşama olasılığı</div><div class="kpi-card-val" style="color:${kurak ? "#fdba74" : "#86efac"}">%${ortYasama}</div><div class="kpi-card-delta">${kurak ? "kurak +2°C senaryosu" : "normal yağış rejimi"}</div></div>`;

  document.getElementById("agacSenaryoNotu").textContent = kurak
    ? "☀ Kurak +2°C: büyüme yavaşlar, yaşama olasılığı düşer"
    : `☁ ${yilEtiketi(ui.yil)} · normal yıl projeksiyonu`;

  document.getElementById("agacIzgarasi").innerHTML = liste.map(a => {
    const d = agacDurumu(a);
    const p = parselBul(a.parsel_id);
    const durum = DURUM_ETIKETI[a.durum] || { ad: a.durum, sinif: "status-good" };
    return `
      <article class="life-card">
        <div class="life-head">
          <div>
            <div class="life-name">${esc(a.isim)}</div>
            <div class="life-meta mono">${esc(a.kod)} · ${esc(a.tur.ad)}</div>
          </div>
          <span class="status-badge ${durum.sinif}">${esc(durum.ad.split(" · ")[0])}</span>
        </div>
        <div class="muted" style="font-size:11.5px;">
          <strong class="soft">${esc(p.ad)}</strong> · ${esc(p.il)} · ${esc(p.ilce)}<br/>
          ${a.konum_adresi ? `📍 ${esc(a.konum_adresi)}<br/>` : ""}
          ${esc(a.vesile)}${a.kimden ? ` · ${esc(a.kimden)}` : ""}${a.kime ? ` → ${esc(a.kime)}` : ""}
        </div>
        ${a.not ? `<div class="life-note">“${esc(a.not)}”</div>` : ""}
        <div class="life-metrics">
          <div class="tel-box"><div class="tel-k">Boy</div><div class="tel-v">${sayi(d.boy, 1)} m</div></div>
          <div class="tel-box"><div class="tel-k">Tutulan toprak</div><div class="tel-v" style="color:#6ee7b7">${sayi(d.toprak_kum)} kg</div></div>
          <div class="tel-box"><div class="tel-k">Yaşama</div><div class="tel-v">%${d.yasama}</div></div>
        </div>
        <div class="ndvi-box">
          <div class="ndvi-head"><span>Parsel NDVI (12 ay, Sentinel-2)</span><strong class="mono">${sayi(p.ndvi, 2)}</strong></div>
          ${ndviEgrisi(p.ndvi_seri.map(n => n.ndvi), { kurak })}
        </div>
        <div class="life-actions">
          <button class="btn btn-primary btn-sm" style="flex:1;" data-kart="${esc(a.kod)}">Yaşam kartı ve QR</button>
          <button class="btn btn-secondary btn-sm" data-haritada="${esc(a.parsel_id)}">Haritada</button>
        </div>
      </article>`;
  }).join("") || `<div class="card bos-durum" style="grid-column:1/-1;">Aramanla eşleşen ağaç yok.</div>`;
}

export function agaclarOlaylariniBagla(parselSec) {
  document.getElementById("agacArama").addEventListener("input", renderAgaclar);
  document.getElementById("agacParselFiltresi").addEventListener("change", renderAgaclar);
  document.getElementById("agacIzgarasi").addEventListener("click", e => {
    const k = e.target.closest("[data-kart]");
    if (k) return agacModaliniAc(k.dataset.kart);
    const h = e.target.closest("[data-haritada]");
    if (h) {
      location.hash = "#harita";
      parselSec(h.dataset.haritada);
    }
  });
}

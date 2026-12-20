/* QR'ın açtığı herkese açık yaşam kartı: /a/{kod}#k=<gömülü kayıt>
   Önce sunucudan canlı kayıt istenir; ulaşılamazsa bağlantıdaki gömülü
   kayıtla sınırlı kart gösterilir. */
import { api } from "/shared/client.js";
import { esc, koordinat, sayi, tarih, yilEtiketi } from "/shared/format.js";
import { yasamKartiHTML } from "./yasamKarti.js";

const kod = decodeURIComponent(location.pathname.split("/").filter(Boolean)[1] || "");
const durum = { yil: 0, senaryo: "normal", agac: null, hava: null };

function gomuluKayit() {
  const m = /[#&]k=([A-Za-z0-9_-]+)/.exec(location.hash);
  if (!m) return null;
  try {
    const b64 = m[1].replace(/-/g, "+").replace(/_/g, "/");
    const baytlar = Uint8Array.from(atob(b64 + "=".repeat((4 - b64.length % 4) % 4)), c => c.charCodeAt(0));
    return JSON.parse(new TextDecoder().decode(baytlar));
  } catch {
    return null;
  }
}

function ciz() {
  const el = document.getElementById("kartIcerik");
  document.getElementById("kartYilEt").textContent = yilEtiketi(durum.yil);
  document.querySelectorAll("[data-kart-yil]").forEach(b => b.classList.toggle("active", Number(b.dataset.kartYil) === durum.yil));
  document.querySelectorAll("[data-kart-senaryo]").forEach(b => b.classList.toggle("active", b.dataset.kartSenaryo === durum.senaryo));
  el.innerHTML = yasamKartiHTML(durum.agac, {
    yil: durum.yil, senaryo: durum.senaryo, hava: durum.hava,
    ndviSeri: durum.agac.ndvi_seri, dogrulamalar: durum.agac.dogrulamalar
  });
}

function gomuluCiz(k) {
  document.querySelector(".kart-kontrol").hidden = true;
  document.getElementById("kartIcerik").innerHTML = `
    <div class="yk-uyari">Canlı veriye ulaşılamadı; kart, QR bağlantısında taşınan kayıttan gösteriliyor.</div>
    <h2 class="yk-baslik">${esc(k.i || k.k)}${k.ta ? ` · ${esc(k.ta)}` : ""}</h2>
    <dl class="kv">
      <dt>Kod</dt><dd class="mono">${esc(k.k)}</dd>
      ${k.ta ? `<dt>Tür</dt><dd>${esc(k.ta)}${k.tb ? ` <em class="muted">(${esc(k.tb)})</em>` : ""}</dd>` : ""}
      ${k.pa ? `<dt>Parsel</dt><dd>${esc(k.pa)}${k.y ? `, ${esc(k.y)}` : ""}</dd>` : ""}
      ${Array.isArray(k.g) && k.g.length >= 2 ? `<dt>Koordinat</dt><dd class="mono">${koordinat(k.g[0], k.g[1])}${k.g[2] != null ? ` · ${sayi(k.g[2])} m` : ""}</dd>` : ""}
      <dt>Dikim</dt><dd>${k.d ? tarih(k.d) : "Planlandı"}</dd>
      ${k.v ? `<dt>Vesile</dt><dd>${esc(k.v)}${k.f ? ` · ${esc(k.f)}` : ""}${k.m ? ` → ${esc(k.m)}` : ""}</dd>` : ""}
      ${k.n ? `<dt>Not</dt><dd class="yk-not">${esc(k.n)}</dd>` : ""}
    </dl>`;
}

async function baslat() {
  const gomulu = gomuluKayit();
  try {
    durum.agac = await api.get(`/api/agaclar/${encodeURIComponent(kod)}`);
    document.title = `${durum.agac.isim} · Kökikiz yaşam kartı`;
    if (durum.agac.dikim_tarihi) {
      const gecen = (Date.now() - Date.parse(durum.agac.dikim_tarihi)) / (365.25 * 864e5);
      durum.yil = Math.max(0, Math.min(20, Math.round(gecen)));
      document.getElementById("kartYil").value = durum.yil;
    }
    // ?yil=5 ile kart belirli bir yılda açılır (sunum ve paylaşım bağlantıları için)
    const istenenYil = new URLSearchParams(location.search).get("yil");
    if (istenenYil !== null && !Number.isNaN(Number(istenenYil))) {
      durum.yil = Math.max(0, Math.min(20, Math.round(Number(istenenYil))));
      document.getElementById("kartYil").value = durum.yil;
    }
    ciz();
    api.get("/api/hava").then(liste => {
      durum.hava = liste.find(h => h.parsel_id === durum.agac.parsel_id) || null;
      ciz();
    }).catch(() => {});
  } catch (hata) {
    if (gomulu && gomulu.k === kod) return gomuluCiz(gomulu);
    document.getElementById("kartIcerik").innerHTML = `<div class="bos-durum">${esc(hata.message)}</div>`;
  }
}

document.getElementById("kartYil").addEventListener("input", e => { durum.yil = Number(e.target.value); if (durum.agac) ciz(); });
document.querySelectorAll("[data-kart-yil]").forEach(b => b.addEventListener("click", () => {
  durum.yil = Number(b.dataset.kartYil);
  document.getElementById("kartYil").value = durum.yil;
  if (durum.agac) ciz();
}));
document.querySelectorAll("[data-kart-senaryo]").forEach(b => b.addEventListener("click", () => {
  durum.senaryo = b.dataset.kartSenaryo;
  if (durum.agac) ciz();
}));

baslat();

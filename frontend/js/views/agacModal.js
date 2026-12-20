/* Uygulama içi yaşam kartı + QR hediye kartı modalı. */
import { api, bildir } from "/shared/client.js";
import { esc } from "/shared/format.js";
import { parselSec, store, ui } from "../state.js";
import { hediyeKartiHTML, yasamKartiHTML } from "../yasamKarti.js";
import { makbuzHTML } from "./odeme.js";

let aktif = null; // /api/agaclar/{kod} yanıtı
let makbuz = null; // yeni sahiplenmede sipariş makbuzu

export async function agacModaliniAc(kod, siparis = null) {
  makbuz = siparis;
  const modal = document.getElementById("agacModali");
  const icerik = document.getElementById("agacModalIcerik");
  icerik.innerHTML = `<div class="bos-durum">Yaşam kartı yükleniyor…</div>`;
  modal.classList.add("open");
  try {
    aktif = await api.get(`/api/agaclar/${encodeURIComponent(kod)}`);
    ciz();
  } catch (hata) {
    icerik.innerHTML = `<div class="bos-durum">${esc(hata.message)}</div>`;
  }
}

function ciz() {
  if (!aktif) return;
  const a = aktif;
  document.getElementById("agacModalBaslik").textContent = `${a.isim} · ${a.kod}`;
  document.getElementById("agacModalIcerik").innerHTML = `
    ${makbuzHTML(makbuz)}
    ${yasamKartiHTML(a, {
      yil: ui.yil, senaryo: ui.senaryo, hava: store.hava[a.parsel_id],
      ndviSeri: a.ndvi_seri, dogrulamalar: a.dogrulamalar
    })}
    <div class="no-print yk-not-satir muted">Üst bardaki zaman ve iklim kontrolleri bu kartı da günceller.</div>
    ${hediyeKartiHTML(a, { qrSrc: `/a/${encodeURIComponent(a.kod)}/qr.svg`, qrUrl: a.qr_url })}
    <div class="no-print modal-eylem">
      <a class="btn btn-primary btn-sm" href="${esc(a.qr_url)}" target="_blank" rel="noopener">QR'ın açtığı kartı aç ↗</a>
      <button class="btn btn-secondary btn-sm" data-eylem="kopyala">Bağlantıyı kopyala</button>
      <button class="btn btn-secondary btn-sm" data-eylem="harita">Haritada göster</button>
      <button class="btn btn-secondary btn-sm" data-eylem="yazdir">Yazdır / PDF</button>
    </div>`;
}

export function agacModaliniKapat() {
  document.getElementById("agacModali").classList.remove("open");
  aktif = null;
  makbuz = null;
}

export function agacModaliniYenile() {
  if (aktif && document.getElementById("agacModali").classList.contains("open")) ciz();
}

export function modalOlaylariniBagla() {
  const modal = document.getElementById("agacModali");
  document.getElementById("btnModalKapat").addEventListener("click", agacModaliniKapat);
  modal.addEventListener("click", e => {
    if (e.target === modal) return agacModaliniKapat();
    const b = e.target.closest("[data-eylem]");
    if (!b || !aktif) return;
    if (b.dataset.eylem === "kopyala") {
      navigator.clipboard?.writeText(aktif.qr_url)
        .then(() => bildir("Yaşam kartı bağlantısı kopyalandı.", "basari"))
        .catch(() => bildir("Kopyalanamadı; bağlantıyı karttan açın.", "hata"));
    } else if (b.dataset.eylem === "harita") {
      const pid = aktif.parsel_id;
      agacModaliniKapat();
      location.hash = "#harita";
      parselSec(pid);
    } else if (b.dataset.eylem === "yazdir") {
      window.print();
    }
  });
  document.addEventListener("keydown", e => { if (e.key === "Escape") agacModaliniKapat(); });
}

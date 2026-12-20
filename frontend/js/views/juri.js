/* Jüri dosyası: canlı KPI'lar, zincir durumu, gelir simülatörü, widget. */
import { api } from "/shared/client.js";
import { sayi, tl } from "/shared/format.js";
import { store } from "../state.js";

// MVP varsayımları (ekranda da yazılıdır)
const V = {
  b2cHizmet: 35, fidanBakim: 180,
  stkAltyapi: 60000, stkPay: 0.08, stkFidan: 5000,
  b2bSaas: 120000, b2bAgac: 3000, b2bAgacBasi: 10,
  b2gLisans: 180000, b2gFidan: 1500,
  agacBasi20yTon: 0.7
};

export function renderJuri() {
  const k = store.kpi;
  if (!k) return;
  siteQrBilgisi();
  document.getElementById("juriKpi").innerHTML = `
    <div class="kpi-card"><div class="kpi-card-label">Sahiplenilen fidan</div><div class="kpi-card-val">${sayi(k.sahiplenilen)}</div><div class="kpi-card-delta">/ ${sayi(k.kota)} kota</div></div>
    <div class="kpi-card"><div class="kpi-card-label">Kritik sınıfta parsel</div><div class="kpi-card-val" style="color:#fca5a5">${k.kritik_parsel}</div><div class="kpi-card-delta">bugün, ≥30 t/ha/yıl</div></div>
    <div class="kpi-card"><div class="kpi-card-label">Önlenen kayıp</div><div class="kpi-card-val" style="color:#6ee7b7">${sayi(k.onlenen_20y_t_yil)} t/yıl</div><div class="kpi-card-delta">20. yıl, tahmini</div></div>
    <div class="kpi-card"><div class="kpi-card-label">İsimli ağaç</div><div class="kpi-card-val">${sayi(k.isimli_agac)}</div><div class="kpi-card-delta">tüm cihazlarda ortak</div></div>`;
  simulasyon();
}

function simulasyon() {
  const deger = id => Number(document.getElementById(id).value);
  const b2c = deger("simB2c"), stk = deger("simStk"), b2b = deger("simB2b"), b2g = deger("simB2g");
  document.getElementById("simB2cEt").textContent = sayi(b2c);
  document.getElementById("simStkEt").textContent = stk;
  document.getElementById("simB2bEt").textContent = b2b;
  document.getElementById("simB2gEt").textContent = b2g;

  const stkFidan = stk * V.stkFidan;
  const b2bFidan = b2b * V.b2bAgac;
  const b2gFidan = b2g * V.b2gFidan;
  const fidan = b2c + stkFidan + b2bFidan + b2gFidan;
  const platform = b2c * V.b2cHizmet
    + stk * V.stkAltyapi + stkFidan * V.fidanBakim * V.stkPay
    + b2b * V.b2bSaas + b2bFidan * V.b2bAgacBasi
    + b2g * V.b2gLisans;
  const kurum = fidan * V.fidanBakim - stkFidan * V.fidanBakim * V.stkPay;

  document.getElementById("simGelir").textContent = tl(platform);
  document.getElementById("simKurum").textContent = tl(kurum);
  document.getElementById("simToprak").textContent = `${sayi(Math.round(fidan * V.agacBasi20yTon))} t`;
}

export async function zinciriDenetle() {
  const el = document.getElementById("zincirDurumu");
  try {
    const z = await api.get("/api/dogrulama/zincir");
    el.textContent = z.gecerli
      ? `Şu an: doğrulama zinciri sağlam ✓ (${z.kayit_sayisi} kayıt).`
      : `Uyarı: zincir ${z.bozuk_kayit} kaydında bozuk!`;
  } catch {
    el.textContent = "";
  }
}

export function juriOlaylariniBagla({ demoVeto, demoZaman, demoKart }) {
  ["simB2c", "simStk", "simB2b", "simB2g"].forEach(id =>
    document.getElementById(id).addEventListener("input", simulasyon));

  document.getElementById("widgetSecim").addEventListener("change", e => {
    const acik = e.target.checked;
    document.getElementById("widgetToplam").textContent = acik ? "2.065,00 ₺" : "1.850,00 ₺";
    const etki = document.getElementById("widgetEtki");
    etki.textContent = acik
      ? "✓ Bu sipariş 20 yılda yaklaşık 0,7 ton toprak kaybını önlemeye katkı sağlar (tahmini)."
      : "Eklenti seçilmedi. Siparişinde ağaçlandırma katkısı yok.";
    etki.classList.toggle("kapali", !acik);
  });

  document.querySelector(".juri").addEventListener("click", e => {
    const b = e.target.closest("[data-demo]");
    if (!b) return;
    ({ veto: demoVeto, zaman: demoZaman, kart: demoKart })[b.dataset.demo]?.();
  });
}

let qrBilgisiAlindi = false;
/** Jüri QR'ının hangi adresi açtığını ve telefondan açılıp açılmayacağını gösterir. */
async function siteQrBilgisi() {
  if (qrBilgisiAlindi) return;
  qrBilgisiAlindi = true;
  try {
    const s = await (await fetch("/api/saglik")).json();
    const a = document.getElementById("juriQrAdres");
    a.textContent = s.genel_adres;
    a.href = s.genel_adres + "/";
    document.getElementById("juriQrUyari").hidden = s.telefondan_acilir;
  } catch { qrBilgisiAlindi = false; }
}

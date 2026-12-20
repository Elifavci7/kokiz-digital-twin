/* Sahiplenme özeti (demo ödeme adımı) ve sipariş makbuzu. Kart bilgisi istenmez. */
import { esc, tarih, tl } from "/shared/format.js";

const $ = id => document.getElementById(id);

/** Özeti gösterir; kullanıcı onaylarsa true, vazgeçerse false döner. */
export function odemeOnayiIste({ agacAdi, tur, parsel, kurumAd, fiyat }) {
  const toplam = fiyat.fidan_bakim_tl + fiyat.platform_tl;
  $("odemeIcerik").innerHTML = `
    <div class="odeme-agac">
      <div class="odeme-isim">🌱 ${esc(agacAdi)}</div>
      <div class="muted">${esc(tur.ad)} · ${esc(parsel.id)} ${esc(parsel.ad)} · ${esc(parsel.il)}/${esc(parsel.ilce)}</div>
    </div>
    <table class="odeme-tablo">
      <tr><td>Fidan + 3 yıl bakım <span class="muted">→ ${esc(kurumAd)}</span></td><td>${tl(fiyat.fidan_bakim_tl)}</td></tr>
      <tr><td>Platform hizmeti <span class="muted">(dijital ikiz, QR kart, doğrulama)</span></td><td>${tl(fiyat.platform_tl)}</td></tr>
      <tr class="odeme-toplam"><td>Toplam</td><td>${tl(toplam)}</td></tr>
    </table>
    <div class="muted" style="font-size:11.5px;">Bedelin %${Math.round(fiyat.fidan_bakim_tl / toplam * 100)}'i doğrudan dikimi yapan kuruma gider. Örnek fiyatlardır.</div>`;
  const kutu = $("odemeOnayKutusu");
  kutu.checked = false;
  $("odemeUyari").textContent = "";
  kutu.closest("label").classList.remove("uyari");
  $("btnOdemeOnayla").textContent = `Onayla ve sahiplen · ${tl(toplam)} (demo)`;
  $("odemeModali").classList.add("open");
  $("btnOdemeVazgec").focus();

  return new Promise(coz => {
    const bitir = sonuc => {
      $("odemeModali").classList.remove("open");
      kutu.onchange = $("btnOdemeOnayla").onclick = $("btnOdemeVazgec").onclick =
        $("btnOdemeKapat").onclick = $("odemeModali").onclick = document.onkeydown = null;
      coz(sonuc);
    };
    kutu.onchange = () => {
      if (kutu.checked) { $("odemeUyari").textContent = ""; kutu.closest("label").classList.remove("uyari"); }
    };
    // Düğme pasif kalıp sessizce yutmak yerine ne eksik olduğunu söyler
    $("btnOdemeOnayla").onclick = () => {
      if (kutu.checked) return bitir(true);
      $("odemeUyari").textContent = "Devam etmek için yukarıdaki onay kutusunu işaretle.";
      kutu.closest("label").classList.add("uyari");
      kutu.focus();
    };
    $("btnOdemeVazgec").onclick = $("btnOdemeKapat").onclick = () => bitir(false);
    $("odemeModali").onclick = e => { if (e.target === $("odemeModali")) bitir(false); };
    document.onkeydown = e => { if (e.key === "Escape") bitir(false); };
  });
}

export function makbuzHTML(s) {
  if (!s) return "";
  return `
    <div class="makbuz no-print">
      <div class="makbuz-ust"><strong>Sipariş makbuzu ${esc(s.id)}</strong><span class="ornek-etiket">Demo · ödeme alınmadı</span></div>
      <div class="makbuz-satirlar">
        <span>Tarih</span><span>${tarih(s.zaman)}</span>
        <span>Ağaç kodu</span><span class="mono">${esc(s.agac_kodlari.join(", "))}</span>
        <span>Parsel</span><span>${esc(s.parsel_id)} · ${esc(s.parsel_ad)}</span>
        <span>Kuruma aktarılan</span><span>${tl(s.kurum_payi)} → ${esc(s.kurum_ad)}</span>
        <span>Platform hizmeti</span><span>${tl(s.platform_payi)}</span>
        <span><strong>Toplam</strong></span><span><strong>${tl(s.tutar)}</strong></span>
      </div>
    </div>`;
}

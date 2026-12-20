/* Kök ve eğim kesiti: seçili parselin eğimi üzerinde seçili türün kök ağı,
   taç örtüsü ve yüzey akışı. Değerler sunucunun veto önizlemesinden gelir. */
import { ui, parselBul, turBul, parselMetrigi } from "../state.js";
import { lerp, sayi, yilEtiketi } from "/shared/format.js";

export function renderCrossSection() {
  const cv = document.getElementById("crossCanvas");
  const ctx = cv.getContext("2d");
  const w = cv.width, h = cv.height;
  ctx.clearRect(0, 0, w, h);

  const parsel = parselBul(ui.seciliParselId);
  if (!parsel) return;
  const tur = turBul(ui.seciliTurId);
  const pm = parselMetrigi(parsel);
  const kurak = ui.senaryo === "kurak";
  const onizleme = ui.veto && ui.veto.parsel_id === parsel.id && ui.veto.tur_id === tur.id
    ? ui.veto.onizleme[ui.senaryo] : null;
  const simdi = onizleme ? onizleme[ui.yil] : null;
  const onceki = onizleme && ui.yil > 0 ? onizleme[ui.yil - 1] : null;

  // Gökyüzü
  const gok = ctx.createLinearGradient(0, 0, 0, h);
  gok.addColorStop(0, kurak ? "#3d1e0c" : "#0b2430");
  gok.addColorStop(1, kurak ? "#18130e" : "#0d1b15");
  ctx.fillStyle = gok;
  ctx.fillRect(0, 0, w, h);

  if (kurak) {
    ctx.fillStyle = "rgba(251, 146, 60, 0.9)";
    ctx.beginPath(); ctx.arc(w - 42, 28, 16, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "rgba(251, 146, 60, 0.16)";
    ctx.beginPath(); ctx.arc(w - 42, 28, 32, 0, Math.PI * 2); ctx.fill();
  } else {
    ctx.strokeStyle = "rgba(125, 211, 252, 0.45)";
    ctx.lineWidth = 1.1;
    for (let r = 0; r < 18; r++) {
      const rx = 20 + r * 20, ry = (r * 17) % 45;
      ctx.beginPath(); ctx.moveTo(rx, ry); ctx.lineTo(rx - 5, ry + 11); ctx.stroke();
    }
  }

  // Eğim geometrisi (% eğim)
  const yukselis = Math.min(48, Math.max(12, parsel.egim * 1.05));
  const ySol = 58 + (48 - yukselis) * 0.4;
  const ySag = ySol + yukselis;
  const egimY = x => lerp(ySol, ySag, x / w);

  // Ana kaya, alt toprak, üst toprak
  ctx.fillStyle = "#2b3033";
  ctx.beginPath(); ctx.moveTo(0, h); ctx.lineTo(0, ySol + 52); ctx.lineTo(w, ySag + 52); ctx.lineTo(w, h); ctx.closePath(); ctx.fill();
  ctx.fillStyle = "#4d3826";
  ctx.beginPath(); ctx.moveTo(0, ySol + 18); ctx.lineTo(w, ySag + 18); ctx.lineTo(w, ySag + 54); ctx.lineTo(0, ySol + 54); ctx.closePath(); ctx.fill();
  ctx.fillStyle = parsel.step ? "#5b6447" : (kurak ? "#7b5230" : "#5a422b");
  ctx.beginPath(); ctx.moveTo(0, ySol); ctx.lineTo(w, ySag); ctx.lineTo(w, ySag + 20); ctx.lineTo(0, ySol + 20); ctx.closePath(); ctx.fill();
  ctx.strokeStyle = parsel.step ? "#b9c48b" : (pm.ndvi > 0.4 ? "#34d399" : "#9c7a4c");
  ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(0, ySol); ctx.lineTo(w, ySag); ctx.stroke();

  const kokEt = document.getElementById("kesitKokEtiketi");
  const akisEt = document.getElementById("kesitAkis");
  const toprakEt = document.getElementById("kesitToprak");

  if (parsel.step) {
    for (let i = 0; i < 14; i++) {
      const gx = 24 + i * 25, gy = egimY(gx);
      ctx.strokeStyle = "#d4d998"; ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(gx, gy); ctx.lineTo(gx - 5, gy - 11);
      ctx.moveTo(gx, gy); ctx.lineTo(gx, gy - 14);
      ctx.moveTo(gx, gy); ctx.lineTo(gx + 5, gy - 10);
      ctx.stroke();
      ctx.strokeStyle = "rgba(214, 211, 165, 0.55)"; ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(gx, gy); ctx.lineTo(gx - 4, gy + 26);
      ctx.moveTo(gx, gy); ctx.lineTo(gx + 5, gy + 28);
      ctx.stroke();
    }
    ctx.fillStyle = "#e2e8f0"; ctx.font = "700 11px Inter, sans-serif";
    ctx.fillText("Doğal bozkır: ot ve geven kök ağı toprağı tutuyor", 16, h - 10);
    kokEt.textContent = "Doğal bozkır";
    akisEt.textContent = `Yüzey akışı: %${Math.round(pm.akis * 100)} (düşük)`;
    toprakEt.textContent = `Toprak kaybı: ${sayi(pm.A, 1)} t/ha/yıl`;
    return;
  }

  const kokM = simdi ? simdi.kok : 0.3;
  const tacR = simdi ? simdi.tac_r : 0.2;
  const derinPx = Math.min(72, 16 + kokM * 11.5);
  const tacPx = Math.min(40, 11 + tacR * 7) * (kurak ? 0.88 : 1.0);

  [95, 195, 295].forEach((tx, i) => {
    const ty = egimY(tx);
    const olcek = i === 1 ? 1.1 : 0.9;
    const dPx = derinPx * olcek, cPx = tacPx * olcek;

    ctx.strokeStyle = tur.yerli ? "rgba(245, 218, 170, 0.82)" : "rgba(251, 146, 60, 0.72)";
    ctx.lineWidth = 1.9;
    ctx.beginPath(); ctx.moveTo(tx, ty); ctx.quadraticCurveTo(tx - 4, ty + dPx * 0.5, tx - 2, ty + dPx); ctx.stroke();

    const dal = tur.yerli ? 5 : 2;
    ctx.lineWidth = 1.15;
    for (let b = 0; b < dal; b++) {
      const yon = b % 2 === 0 ? -1 : 1;
      const oran = 0.22 + (b / dal) * 0.65;
      const yayilim = (14 + dPx * 0.42) * yon * (0.7 + (b % 3) * 0.22);
      ctx.beginPath();
      ctx.moveTo(tx, ty + dPx * oran * 0.6);
      ctx.quadraticCurveTo(tx + yayilim * 0.55, ty + dPx * oran, tx + yayilim, ty + dPx * oran + 8);
      ctx.stroke();
    }
    if (tur.yerli && ui.yil >= 5) {
      ctx.fillStyle = "rgba(52, 211, 153, 0.14)";
      ctx.beginPath(); ctx.ellipse(tx, ty + dPx * 0.48, dPx * 0.65, dPx * 0.45, 0, 0, Math.PI * 2); ctx.fill();
    }

    ctx.strokeStyle = "#6e472d"; ctx.lineWidth = 3.2;
    ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(tx, ty - cPx * 0.75); ctx.stroke();

    ctx.fillStyle = tur.yerli ? (kurak ? "#2f855a" : tur.renk) : "#d97706";
    if (tur.sekil === "broadleaf") {
      ctx.beginPath(); ctx.arc(tx, ty - cPx, cPx * 0.65, 0, Math.PI * 2); ctx.fill();
    } else if (tur.sekil === "cypress") {
      ctx.beginPath(); ctx.ellipse(tx, ty - cPx * 1.15, cPx * 0.34, cPx * 0.92, 0, 0, Math.PI * 2); ctx.fill();
    } else {
      ctx.beginPath();
      ctx.moveTo(tx, ty - cPx * 1.9); ctx.lineTo(tx - cPx * 0.68, ty - cPx * 0.35); ctx.lineTo(tx + cPx * 0.68, ty - cPx * 0.35);
      ctx.closePath(); ctx.fill();
    }
  });

  // Yüzey akışı oku
  const okBoy = 28 + pm.akis * 68;
  ctx.strokeStyle = pm.akis > 0.55 ? "#ef4444" : (pm.akis > 0.35 ? "#f59e0b" : "#34d399");
  ctx.lineWidth = 2.2;
  const ax = 18, ay = egimY(ax) - 4, bx = ax + okBoy, by = egimY(bx) - 4;
  ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke();
  ctx.fillStyle = ctx.strokeStyle;
  ctx.beginPath(); ctx.arc(bx, by, 3, 0, Math.PI * 2); ctx.fill();

  ctx.fillStyle = "#e2f5ea";
  ctx.font = "700 10.5px monospace";
  ctx.fillText(`Eğim: %${sayi(parsel.egim)} · LS ${sayi(parsel.LS, 1)}`, 12, 18);
  ctx.fillText(`${yilEtiketi(ui.yil)} · ${kurak ? "Kurak +2°C" : "Normal yıl"}`, 12, 32);
  ctx.fillStyle = "rgba(255,255,255,0.75)";
  ctx.font = "600 9.5px Inter, sans-serif";
  ctx.fillText("Ana kaya", 12, h - 7);

  const yillik = simdi ? (onceki ? simdi.toprak_kum - onceki.toprak_kum : 0) : 0;
  kokEt.textContent = `${sayi(kokM, 1)} m kök`;
  akisEt.textContent = `Yüzey akışı: %${Math.round(pm.akis * 100)} (${pm.akis > 0.55 ? "yüksek" : pm.akis > 0.35 ? "orta" : "kontrollü"})`;
  toprakEt.textContent = ui.yil === 0 ? "Tutulan toprak: dikim yılı" : `Tutulan toprak: ${sayi(yillik)} kg/yıl/ağaç`;
}

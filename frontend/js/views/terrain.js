/* 3B izometrik dijital ikiz arazi motoru (HTML5 Canvas).
   Şematik Isparta–Burdur havzası; parsel renkleri sunucudaki RUSLE
   projeksiyonundan (seçili yıl + senaryo) gelir. */
import { store, ui, turBul, parselMetrigi, parselSec, sahneParselleri, agacKonumuSec, parselBul,
  konumdanUV, uvdenKonum } from "../state.js";
import { bildir } from "/shared/client.js";
import { lerp, skorRGB, sinifRengi, sayi, esc } from "/shared/format.js";
const GRID = 36;
let heightField = [];
let slopeField = [];

function terrainHeight(u, v) {
  // Modeled after Isparta–Burdur basin: Davraz ridge (NW), Sütçüler peak (NE),
  // central steppe saddle, Burdur basin slope (SW), Kovada valley (SE)
  const g = (cx, cy, sx, sy, amp) => {
    const dx = (u - cx) / sx, dy = (v - cy) / sy;
    return amp * Math.exp(-(dx * dx + dy * dy));
  };
  let h = 0.08
    + g(0.24, 0.24, 0.23, 0.22, 0.92)  // Davraz steep ridge
    + g(0.73, 0.26, 0.24, 0.21, 0.78)  // Sütçüler fire corridor ridge
    + g(0.24, 0.74, 0.26, 0.20, 0.42)  // Burdur north slope
    + g(0.68, 0.72, 0.22, 0.20, 0.30)  // Kovada reference valley edge
    + g(0.47, 0.50, 0.14, 0.13, 0.26); // Atabey steppe plateau
  // Fine ridge texture
  h += 0.032 * Math.sin(u * 19 + v * 7) * Math.cos(v * 17 - u * 5);
  h += 0.018 * Math.sin(u * 31 - v * 23);
  return Math.max(0.02, h);
}

export function buildTerrain() {
  heightField = [];
  slopeField = [];
  for (let i = 0; i <= GRID; i++) {
    const row = [];
    for (let j = 0; j <= GRID; j++) {
      row.push(terrainHeight(i / GRID, j / GRID));
    }
    heightField.push(row);
  }
  for (let i = 0; i <= GRID; i++) {
    const row = [];
    for (let j = 0; j <= GRID; j++) {
      const hL = heightField[Math.max(0, i - 1)][j];
      const hR = heightField[Math.min(GRID, i + 1)][j];
      const hD = heightField[i][Math.max(0, j - 1)];
      const hU = heightField[i][Math.min(GRID, j + 1)];
      const gx = (hR - hL) * GRID * 0.5;
      const gy = (hU - hD) * GRID * 0.5;
      const deg = Math.min(44, Math.atan(Math.sqrt(gx * gx + gy * gy) * 0.21) * (180 / Math.PI) * 2.1);
      row.push({ deg, gx, gy });
    }
    slopeField.push(row);
  }
}

function findParcelAtUV(u, v) {
  const sahne = sahneParselleri();
  for (let i = sahne.length - 1; i >= 0; i--) {
    const b = sahne[i].bounds;
    if (u >= b.u0 && u <= b.u1 && v >= b.v0 && v <= b.v1) return sahne[i];
  }
  return null;
}

// Animated runoff particles
const runoffParticles = Array.from({ length: 55 }, () => ({
  u: Math.random(),
  v: Math.random(),
  life: Math.random()
}));

const terrainCanvas = document.getElementById("terrainCanvas");
const tCtx = terrainCanvas.getContext("2d");
let parcelScreenPolys = []; // hit-testing boxes per render frame

function project3D(u, v, h, cw, ch) {
  const x = (u - 0.5) * 2.0;
  const y = (v - 0.5) * 2.0;
  const z = (h - 0.25) * 1.15;

  const cosY = Math.cos(ui.yaw), sinY = Math.sin(ui.yaw);
  const rx = x * cosY - y * sinY;
  const ry = x * sinY + y * cosY;

  const cosP = Math.cos(ui.pitch), sinP = Math.sin(ui.pitch);
  const py = ry * cosP - z * sinP;
  const pz = ry * sinP + z * cosP;

  const scale = Math.min(cw, ch) * 0.365 * ui.zoom;
  const persp = 4.6 / (4.6 + pz * 0.38);
  return {
    sx: cw * 0.5 + rx * scale * persp,
    sy: ch * 0.52 + py * scale * persp,
    depth: pz
  };
}

export function renderTerrainFrame(ts = 0) {
  if (ui.sekme !== "harita") {
    requestAnimationFrame(renderTerrainFrame);
    return;
  }

  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const rect = terrainCanvas.getBoundingClientRect();
  if (rect.width > 0 && rect.height > 0) {
    const tw = Math.round(rect.width * dpr);
    const th = Math.round(rect.height * dpr);
    if (terrainCanvas.width !== tw || terrainCanvas.height !== th) {
      terrainCanvas.width = tw;
      terrainCanvas.height = th;
    }
  }
  const cw = terrainCanvas.width / dpr;
  const ch = terrainCanvas.height / dpr;
  tCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
  tCtx.clearRect(0, 0, cw, ch);

  // Subtle ambient drought tint
  if (ui.senaryo === "kurak") {
    const grd = tCtx.createRadialGradient(cw * 0.5, ch * 0.38, 40, cw * 0.5, ch * 0.5, cw * 0.72);
    grd.addColorStop(0, "rgba(249, 115, 22, 0.11)");
    grd.addColorStop(1, "rgba(0,0,0,0)");
    tCtx.fillStyle = grd;
    tCtx.fillRect(0, 0, cw, ch);
  }

  // Light direction for hillshade
  const lx = -0.58, ly = -0.52, lz = 0.63;

  // Build quad list for painter's sort
  const quads = [];
  const parcelMetricCache = new Map();
  sahneParselleri().forEach(p => parcelMetricCache.set(p.id, parselMetrigi(p)));

  for (let i = 0; i < GRID; i++) {
    for (let j = 0; j < GRID; j++) {
      const u0 = i / GRID, u1 = (i + 1) / GRID;
      const v0 = j / GRID, v1 = (j + 1) / GRID;
      const h00 = heightField[i][j];
      const h10 = heightField[i + 1][j];
      const h11 = heightField[i + 1][j + 1];
      const h01 = heightField[i][j + 1];

      const p00 = project3D(u0, v0, h00, cw, ch);
      const p10 = project3D(u1, v0, h10, cw, ch);
      const p11 = project3D(u1, v1, h11, cw, ch);
      const p01 = project3D(u0, v1, h01, cw, ch);

      const midU = (u0 + u1) * 0.5;
      const midV = (v0 + v1) * 0.5;
      const midH = (h00 + h10 + h11 + h01) * 0.25;
      const sl = slopeField[i][j];

      // Normal vector for shading
      const nx = -sl.gx * 0.45, ny = -sl.gy * 0.45, nz = 1.0;
      const nLen = Math.hypot(nx, ny, nz);
      const shade = Math.max(0.42, Math.min(1.18, ((nx / nLen) * lx + (ny / nLen) * ly + (nz / nLen) * lz) * 0.72 + 0.54));

      const parcel = findParcelAtUV(midU, midV);
      let rgb = [48, 72, 60];

      if (ui.katman === "erozyon") {
        let score = Math.min(92, sl.deg * 1.9 + midH * 28);
        if (parcel) {
          const pm = parcelMetricCache.get(parcel.id);
          if (parcel.step) {
            rgb = [96, 134, 158];
          } else {
            score = lerp(score, pm.skor, 0.85);
            rgb = skorRGB(score);
          }
        } else {
          // Surrounding basin softly greens slightly over time
          const baseRGB = skorRGB(Math.max(8, score * 0.55 - ui.yil * 0.8));
          rgb = [lerp(28, baseRGB[0], 0.55), lerp(48, baseRGB[1], 0.55), lerp(39, baseRGB[2], 0.55)];
        }
      } else if (ui.katman === "egim") {
        const sNorm = Math.min(1, sl.deg / 36);
        rgb = [lerp(36, 240, sNorm), lerp(96, 86, sNorm), lerp(110, 52, sNorm)];
      } else if (ui.katman === "akis") {
        const run = parcel ? parcelMetricCache.get(parcel.id).akis : Math.min(0.85, sl.deg / 42);
        rgb = [lerp(20, 56, run), lerp(45, 189, run), lerp(42, 248, run)];
        if (run > 0.62) rgb = [lerp(56, 239, (run - 0.62) / 0.35), lerp(189, 82, (run - 0.62) / 0.35), lerp(248, 82, (run - 0.62) / 0.35)];
      } else if (ui.katman === "ndvi") {
        let ndvi = 0.24 + (1 - Math.min(1, sl.deg / 38)) * 0.22;
        if (parcel) ndvi = parcelMetricCache.get(parcel.id).ndvi;
        const nNorm = Math.max(0, Math.min(1, (ndvi - 0.12) / 0.62));
        rgb = [lerp(138, 22, nNorm), lerp(98, 179, nNorm), lerp(68, 92, nNorm)];
      } else if (ui.katman === "kontur") {
        const band = Math.floor(midH * 18) % 2;
        rgb = band ? [42, 68, 56] : [31, 52, 43];
      }

      const r = Math.min(255, Math.round(rgb[0] * shade));
      const g = Math.min(255, Math.round(rgb[1] * shade));
      const b = Math.min(255, Math.round(rgb[2] * shade));

      // Border highlight if selected or hovered parcel
      const isSel = parcel && parcel.id === ui.seciliParselId;
      const isHov = parcel && parcel.id === ui.uzerindekiParselId;
      quads.push({
        p00, p10, p11, p01,
        depth: (p00.depth + p10.depth + p11.depth + p01.depth) * 0.25,
        fill: `rgb(${r},${g},${b})`,
        isContour: ui.katman === "kontur" && Math.abs((midH * 14) % 1 - 0.5) < 0.08,
        parcel, isSel, isHov, midU, midV, h00, h10, h11, h01
      });
    }
  }

  // Painter's algorithm sort (back to front)
  quads.sort((a, b) => b.depth - a.depth);

  // Subtle base pedestal shadow
  tCtx.save();
  for (let k = 0; k < quads.length; k++) {
    const q = quads[k];
    tCtx.beginPath();
    tCtx.moveTo(q.p00.sx, q.p00.sy);
    tCtx.lineTo(q.p10.sx, q.p10.sy);
    tCtx.lineTo(q.p11.sx, q.p11.sy);
    tCtx.lineTo(q.p01.sx, q.p01.sy);
    tCtx.closePath();
    tCtx.fillStyle = q.fill;
    tCtx.fill();

    if (q.isContour) {
      tCtx.strokeStyle = "rgba(180, 238, 204, 0.34)";
      tCtx.lineWidth = 0.8;
      tCtx.stroke();
    } else if (q.isSel) {
      tCtx.strokeStyle = "rgba(236, 253, 245, 0.22)";
      tCtx.lineWidth = 0.6;
      tCtx.stroke();
    } else {
      tCtx.strokeStyle = "rgba(0,0,0,0.08)";
      tCtx.lineWidth = 0.4;
      tCtx.stroke();
    }
  }
  tCtx.restore();

  // Draw crisp parcel boundary perimeters & hit-test polygons
  parcelScreenPolys = [];
  sahneParselleri().forEach(p => {
    const { u0, v0, u1, v1 } = p.bounds;
    const steps = 6;
    const pts = [];
    for (let s = 0; s < steps; s++) pts.push([lerp(u0, u1, s / steps), v0]);
    for (let s = 0; s < steps; s++) pts.push([u1, lerp(v0, v1, s / steps)]);
    for (let s = 0; s < steps; s++) pts.push([lerp(u1, u0, s / steps), v1]);
    for (let s = 0; s < steps; s++) pts.push([u0, lerp(v1, v0, s / steps)]);

    const screenPts = pts.map(([u, v]) => project3D(u, v, terrainHeight(u, v) + 0.012, cw, ch));
    const isSel = p.id === ui.seciliParselId;
    const isHov = p.id === ui.uzerindekiParselId;

    tCtx.beginPath();
    screenPts.forEach((pt, idx) => idx === 0 ? tCtx.moveTo(pt.sx, pt.sy) : tCtx.lineTo(pt.sx, pt.sy));
    tCtx.closePath();
    tCtx.lineWidth = isSel ? 2.6 : (isHov ? 2.0 : 1.35);
    if (p.step) {
      tCtx.setLineDash([5, 4]);
      tCtx.strokeStyle = isSel ? "#e2e8f0" : "rgba(186, 214, 232, 0.8)";
    } else {
      tCtx.setLineDash([]);
      tCtx.strokeStyle = isSel ? "#ffffff" : (isHov ? "#a7f3d0" : "rgba(255,255,255,0.62)");
    }
    tCtx.stroke();
    tCtx.setLineDash([]);

    const centerU = (u0 + u1) * 0.5;
    const centerV = (v0 + v1) * 0.5;
    const centerP = project3D(centerU, centerV, terrainHeight(centerU, centerV) + 0.06, cw, ch);
    parcelScreenPolys.push({ parcel: p, pts: screenPts, center: centerP });
  });

  // Animated Hydrological Runoff Flow Vectors
  if (ui.katman === "akis" || ui.katman === "erozyon") {
    const showIntensity = ui.katman === "akis" ? 1.0 : 0.42;
    const vegSlow = 1 - (1 - Math.exp(-ui.yil / 7)) * (ui.senaryo === "kurak" ? 0.5 : 0.72);
    tCtx.save();
    for (let i = 0; i < runoffParticles.length; i++) {
      const rp = runoffParticles[i];
      const gi = Math.max(0, Math.min(GRID, Math.round(rp.u * GRID)));
      const gj = Math.max(0, Math.min(GRID, Math.round(rp.v * GRID)));
      const sl = slopeField[gi][gj];
      const mag = Math.hypot(sl.gx, sl.gy);

      if (mag > 0.15) {
        const speed = 0.0022 * (0.4 + mag * 0.28) * vegSlow;
        const du = -(sl.gx / mag) * speed;
        const dv = -(sl.gy / mag) * speed;
        const h1 = terrainHeight(rp.u, rp.v) + 0.015;
        const h2 = terrainHeight(Math.max(0, Math.min(1, rp.u + du * 6)), Math.max(0, Math.min(1, rp.v + dv * 6))) + 0.015;
        const a = project3D(rp.u, rp.v, h1, cw, ch);
        const b = project3D(rp.u + du * 6, rp.v + dv * 6, h2, cw, ch);

        tCtx.beginPath();
        tCtx.moveTo(a.sx, a.sy);
        tCtx.lineTo(b.sx, b.sy);
        tCtx.strokeStyle = ui.katman === "akis"
          ? `rgba(125, 211, 252, ${0.85 * vegSlow * showIntensity})`
          : `rgba(255, 255, 255, ${0.38 * vegSlow})`;
        tCtx.lineWidth = ui.katman === "akis" ? 1.8 : 1.0;
        tCtx.stroke();

        rp.u += du;
        rp.v += dv;
      }
      rp.life += 0.01;
      if (rp.life > 1 || rp.u < 0.03 || rp.u > 0.97 || rp.v < 0.03 || rp.v > 0.97) {
        rp.u = 0.1 + Math.random() * 0.8;
        rp.v = 0.1 + Math.random() * 0.8;
        rp.life = 0;
      }
    }
    tCtx.restore();
  }

  // Render subtle ambient parcel canopy trees scaling with year slider
  const treeScaleBase = 0.45 + (1 - Math.exp(-ui.yil / 6.5)) * (ui.senaryo === "kurak" ? 1.1 : 1.55);
  sahneParselleri().forEach(p => {
    if (p.step) return;
    const { u0, v0, u1, v1 } = p.bounds;
    const fillRatio = p.kota > 0 ? Math.min(1, (p.kota - p.kalan) / p.kota) : 0;
    const count = Math.max(4, Math.round(fillRatio * 14));
    for (let k = 0; k < count; k++) {
      // Deterministic pseudo-random scatter per parcel
      const s1 = Math.sin((k + 1) * 12.9898 + p.rakim) * 43758.5453;
      const s2 = Math.sin((k + 1) * 78.233 + p.egim) * 24634.6345;
      const fx = s1 - Math.floor(s1);
      const fy = s2 - Math.floor(s2);
      const tu = lerp(u0 + 0.025, u1 - 0.025, fx);
      const tv = lerp(v0 + 0.025, v1 - 0.025, fy);
      const th = terrainHeight(tu, tv);
      const pt = project3D(tu, tv, th, cw, ch);
      const sz = (3.4 + (k % 3) * 1.1) * treeScaleBase * ui.zoom;

      // Canopy shadow
      tCtx.fillStyle = "rgba(0,0,0,0.28)";
      tCtx.beginPath();
      tCtx.ellipse(pt.sx + 2, pt.sy + 1, sz * 0.9, sz * 0.42, 0, 0, Math.PI * 2);
      tCtx.fill();

      // Foliage cone
      tCtx.fillStyle = ui.senaryo === "kurak" ? "#2e7d53" : "#15803d";
      tCtx.beginPath();
      tCtx.moveTo(pt.sx, pt.sy - sz * 2.1);
      tCtx.lineTo(pt.sx - sz * 0.72, pt.sy - 1);
      tCtx.lineTo(pt.sx + sz * 0.72, pt.sy - 1);
      tCtx.closePath();
      tCtx.fill();
    }
  });

  // Haritada / ikizde seçilen fidan yeri: iğne
  if (ui.agacKonumu && sahneParselleri().some(p => p.id === ui.agacKonumu.parsel_id)) {
    const { u, v } = konumdanUV(parselBul(ui.agacKonumu.parsel_id), ui.agacKonumu.lat, ui.agacKonumu.lng);
    const pt = project3D(u, v, terrainHeight(u, v), cw, ch);
    tCtx.fillStyle = "#34d399";
    tCtx.strokeStyle = "#052e1c";
    tCtx.lineWidth = 2;
    tCtx.beginPath();
    tCtx.moveTo(pt.sx, pt.sy);
    tCtx.bezierCurveTo(pt.sx - 11, pt.sy - 14, pt.sx - 9, pt.sy - 27, pt.sx, pt.sy - 27);
    tCtx.bezierCurveTo(pt.sx + 9, pt.sy - 27, pt.sx + 11, pt.sy - 14, pt.sx, pt.sy);
    tCtx.fill();
    tCtx.stroke();
    tCtx.fillStyle = "#052e1c";
    tCtx.beginPath();
    tCtx.arc(pt.sx, pt.sy - 17, 3.2, 0, Math.PI * 2);
    tCtx.fill();
  }

  // Render Named / Adopted Trees with Glowing Living Pins
  const pulse = 0.5 + 0.5 * Math.sin(ts * 0.005);
  const sahneIdleri = new Set(sahneParselleri().map(p => p.id));
  store.agaclar.filter(tr => sahneIdleri.has(tr.parsel_id)).forEach(tr => {
    const sp = turBul(tr.tur_id);
    const th = terrainHeight(tr.u, tr.v);
    const pt = project3D(tr.u, tr.v, th, cw, ch);
    const sz = (6.2 + (1 - Math.exp(-ui.yil / 6)) * 5.2) * ui.zoom;

    // Halo ring
    tCtx.beginPath();
    tCtx.ellipse(pt.sx, pt.sy, sz * (1.2 + pulse * 0.35), sz * 0.55, 0, 0, Math.PI * 2);
    tCtx.strokeStyle = `rgba(110, 231, 183, ${0.45 + pulse * 0.45})`;
    tCtx.lineWidth = 1.6;
    tCtx.stroke();

    // Trunk
    tCtx.strokeStyle = "#5c3d2e";
    tCtx.lineWidth = 2;
    tCtx.beginPath();
    tCtx.moveTo(pt.sx, pt.sy);
    tCtx.lineTo(pt.sx, pt.sy - sz * 0.8);
    tCtx.stroke();

    // Crown by species shape
    tCtx.fillStyle = sp.renk;
    tCtx.strokeStyle = "#ecfdf5";
    tCtx.lineWidth = 0.8;
    if (sp.sekil === "broadleaf") {
      tCtx.beginPath();
      tCtx.arc(pt.sx, pt.sy - sz * 1.15, sz * 0.82, 0, Math.PI * 2);
      tCtx.fill(); tCtx.stroke();
    } else if (sp.sekil === "cypress") {
      tCtx.beginPath();
      tCtx.ellipse(pt.sx, pt.sy - sz * 1.35, sz * 0.42, sz * 1.15, 0, 0, Math.PI * 2);
      tCtx.fill(); tCtx.stroke();
    } else {
      tCtx.beginPath();
      tCtx.moveTo(pt.sx, pt.sy - sz * 2.55);
      tCtx.lineTo(pt.sx - sz * 0.88, pt.sy - sz * 0.55);
      tCtx.lineTo(pt.sx + sz * 0.88, pt.sy - sz * 0.55);
      tCtx.closePath();
      tCtx.fill(); tCtx.stroke();
    }
  });

  // Draw crisp Parcel Floating Badges
  tCtx.font = "700 11px Inter, Segoe UI, system-ui, sans-serif";
  tCtx.textAlign = "center";
  parcelScreenPolys.forEach(({ parcel, center }) => {
    const pm = parcelMetricCache.get(parcel.id);
    const label = parcel.step ? `${parcel.id} · Bozkır (veto)` : `${parcel.id} · ${sayi(pm.A, 1)} t/ha`;
    const w = tCtx.measureText(label).width + 16;
    const isSel = parcel.id === ui.seciliParselId;
    const bx = center.sx - w / 2, by = center.sy - 26;

    tCtx.fillStyle = isSel ? "rgba(6, 78, 59, 0.94)" : "rgba(8, 17, 13, 0.84)";
    tCtx.strokeStyle = isSel ? "#6ee7b7" : sinifRengi(pm.sinif);
    tCtx.lineWidth = isSel ? 1.8 : 1.2;
    roundRect(tCtx, bx, by, w, 21, 99);
    tCtx.fill();
    tCtx.stroke();

    tCtx.fillStyle = "#f0fdf4";
    tCtx.fillText(label, center.sx, by + 14.2);
  });

  requestAnimationFrame(renderTerrainFrame);
}

function roundRect(ctx, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

/** İkizde parsele tıklama: ekran noktasına en yakın (u, v) bulunur ve GPS'e çevrilir. */
function ikizdeKonumSec(p, mx, my) {
  if (p.step) {
    parselSec(p.id);
    return bildir(`${p.ad} doğal bozkırdır; ekolojik veto nedeniyle buraya ağaç dikilmez.`, "hata");
  }
  const dpr = Math.min(window.devicePixelRatio || 1, 2);  // çizimle aynı
  const cw = terrainCanvas.width / dpr, ch = terrainCanvas.height / dpr;
  const b = p.bounds, N = 36;
  let en = null;
  for (let i = 0; i <= N; i++) for (let j = 0; j <= N; j++) {
    const u = b.u0 + (b.u1 - b.u0) * i / N, v = b.v0 + (b.v1 - b.v0) * j / N;
    const pt = project3D(u, v, terrainHeight(u, v), cw, ch);
    const d = (pt.sx - mx) ** 2 + (pt.sy - my) ** 2;
    if (!en || d < en.d) en = { u, v, d };
  }
  const { lat, lng } = uvdenKonum(p, en.u, en.v);
  agacKonumuSec(p.id, lat, lng);
  bildir(`Fidan yeri seçildi: ${p.id} · ${p.ad}. Sağdaki formdan ağaca adını verip sahiplen.`, "basari");
}

function pointInPoly(x, y, pts) {
  let inside = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const xi = pts[i].sx, yi = pts[i].sy;
    const xj = pts[j].sx, yj = pts[j].sy;
    const intersect = ((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi);
    if (intersect) inside = !inside;
  }
  return inside;
}

// Camera drag + parcel click + hover tooltip
let dragging = false, movedDist = 0, lastX = 0, lastY = 0;
terrainCanvas.addEventListener("pointerdown", e => {
  dragging = true; movedDist = 0; lastX = e.clientX; lastY = e.clientY;
  terrainCanvas.setPointerCapture(e.pointerId);
});
terrainCanvas.addEventListener("pointermove", e => {
  const rect = terrainCanvas.getBoundingClientRect();
  const mx = e.clientX - rect.left, my = e.clientY - rect.top;

  if (dragging) {
    const dx = e.clientX - lastX, dy = e.clientY - lastY;
    movedDist += Math.hypot(dx, dy);
    ui.yaw += dx * 0.008;
    ui.pitch = Math.max(0.32, Math.min(1.22, ui.pitch + dy * 0.006));
    lastX = e.clientX; lastY = e.clientY;
    return;
  }

  let hit = null;
  for (let i = parcelScreenPolys.length - 1; i >= 0; i--) {
    if (pointInPoly(mx, my, parcelScreenPolys[i].pts)) { hit = parcelScreenPolys[i].parcel; break; }
  }
  ui.uzerindekiParselId = hit ? hit.id : null;
  const tip = document.getElementById("mapTooltip");
  if (hit) {
    const pm = parselMetrigi(hit);
    terrainCanvas.style.cursor = "pointer";
    tip.style.display = "block";
    tip.style.left = Math.min(window.innerWidth - 210, e.clientX + 14) + "px";
    tip.style.top = Math.min(window.innerHeight - 120, e.clientY + 14) + "px";
    tip.innerHTML = `
      <div style="font-weight:800;color:#ecfdf5;">${hit.id} · ${esc(hit.ad)}</div>
      <div style="font-size:10.5px;color:#93aa9b;margin-bottom:4px;">${esc(hit.il)} · ${esc(hit.ilce)} · ${esc(hit.tip)}</div>
      <div style="display:flex;justify-content:space-between;gap:10px;font-family:var(--mono);font-size:11px;">
        <span>Eğim: <strong>%${sayi(hit.egim)}</strong></span>
        <span style="color:${sinifRengi(pm.sinif)}">${sayi(pm.A, 1)} t/ha/yıl</span>
      </div>
      <div style="font-size:10px;color:#6ee7b7;margin-top:3px;">${hit.step ? "Doğal bozkır — ağaçlandırma yasak · incelemek için tıkla" : `${esc(hit.kurum_ad)} · tıkla: fidanı buraya dik`}</div>
    `;
  } else {
    terrainCanvas.style.cursor = "grab";
    tip.style.display = "none";
  }
});
terrainCanvas.addEventListener("pointerup", e => {
  dragging = false;
  if (movedDist < 6) {
    const rect = terrainCanvas.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    for (let i = parcelScreenPolys.length - 1; i >= 0; i--) {
      if (pointInPoly(mx, my, parcelScreenPolys[i].pts)) {
        ikizdeKonumSec(parcelScreenPolys[i].parcel, mx, my);
        break;
      }
    }
  }
});
terrainCanvas.addEventListener("pointerleave", () => {
  ui.uzerindekiParselId = null;
  document.getElementById("mapTooltip").style.display = "none";
});
terrainCanvas.addEventListener("wheel", e => {
  e.preventDefault();
  ui.zoom = Math.max(0.72, Math.min(1.65, ui.zoom + (e.deltaY < 0 ? 0.08 : -0.08)));
}, { passive: false });

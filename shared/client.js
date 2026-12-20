/* Kökikiz — tarayıcı tarafı ortak yardımcılar: API istemcisi ve bildirim. */

const BELIRTEC_ANAHTARI = "kokiz_kurum_belirteci";

export const oturum = {
  al: () => sessionStorage.getItem(BELIRTEC_ANAHTARI),
  kaydet: b => sessionStorage.setItem(BELIRTEC_ANAHTARI, b),
  sil: () => sessionStorage.removeItem(BELIRTEC_ANAHTARI)
};

export class ApiHatasi extends Error {
  constructor(mesaj, durum, veri) {
    super(mesaj);
    this.durum = durum;
    this.veri = veri;
  }
}

async function istek(yontem, yol, govde) {
  const basliklar = { Accept: "application/json" };
  if (govde !== undefined) basliklar["Content-Type"] = "application/json";
  const belirtec = oturum.al();
  if (belirtec && yol.startsWith("/api/kurum/")) basliklar.Authorization = `Bearer ${belirtec}`;

  let yanit;
  try {
    yanit = await fetch(yol, {
      method: yontem,
      headers: basliklar,
      body: govde !== undefined ? JSON.stringify(govde) : undefined
    });
  } catch {
    throw new ApiHatasi("Sunucuya ulaşılamadı. Bağlantınızı kontrol edin.", 0, null);
  }
  const veri = await yanit.json().catch(() => ({}));
  if (!yanit.ok) throw new ApiHatasi(veri.hata || `İstek başarısız (${yanit.status})`, yanit.status, veri);
  return veri;
}

export const api = {
  get: yol => istek("GET", yol),
  post: (yol, govde = {}) => istek("POST", yol, govde)
};

export function bildir(mesaj, tur = "bilgi") {
  const el = document.getElementById("toast");
  if (!el) return;
  el.textContent = mesaj;
  el.dataset.tur = tur;
  el.classList.add("show");
  clearTimeout(bildir._t);
  bildir._t = setTimeout(() => el.classList.remove("show"), tur === "hata" ? 5200 : 3600);
}

"""İl geneline yayılmış aday erozyon alanları (il başına en çok 5).

`turkiye_taramasi.py` il merkezlerini ve yağışı üretir; bu betik her ilin
geneline yayılan noktaları tarar ve ilçelere dağılmış en dik yamaçları seçer:

  * Örnekleme: il merkezinin 8, 20, 35, 55 ve 75 km çevresinde 8 yön (40 nokta).
  * Eğim: NASA SRTM 30 m (OpenTopoData), ~100 m ileri fark.
  * İl/ilçe doğrulaması: OpenStreetMap Nominatim ters kodlama. Nokta ancak
    ISO kodu ilin plakasına eşitse (ör. TR-07) kabul edilir; böylece komşu
    ile ya da ülke dışına düşen nokta seçilmez.
  * Seçim: ağaç sınırı altında (50–2.300 m) en dik noktalardan, mümkünse farklı
    ilçelerde ve birbirine en az 10 km uzak, eğimi en az %12 olan 5 alan.

Her iki servis de saniyede bir istekle sınırlıdır; betik buna uyar ve sonuçları
önbelleğe yazar (yarıda kalırsa kaldığı yerden sürer).
"""
import json
import math
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from turkiye_taramasi import ADIM_M, CIKTI, YONLER, _kaydir  # noqa: E402

ONBELLEK = Path(__file__).resolve().parent / ".alan_onbellek.json"
YARICAPLAR_KM = (8, 20, 35, 55, 75)
ALAN_SAYISI = 5
EN_AZ_ARALIK_KM = 10
EN_AZ_EGIM = 12  # bundan düz noktalar erozyon yamacı sayılmaz (hiçbiri yoksa en dik olan alınır)
PILOT = ("Isparta", "Burdur")
UA = {"User-Agent": "kokiz-tarama/1.0 (erozyon on taramasi)"}


def _getir(url):
    for i in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as y:
                return json.loads(y.read())
        except Exception as e:
            print(f"  ! {e} — yeniden", file=sys.stderr, flush=True)
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"İstek başarısız: {url[:100]}")


def yukseklikler(noktalar):
    sonuc = []
    for i in range(0, len(noktalar), 99):  # istek başına en çok 100 nokta
        konum = "|".join(f"{a:.5f},{b:.5f}" for a, b in noktalar[i:i + 99])
        veri = _getir(f"https://api.opentopodata.org/v1/srtm30m?locations={konum}")
        time.sleep(1.1)
        sonuc += [r["elevation"] for r in veri["results"]]
    return sonuc


def il_ilce(lat, lng):
    q = urllib.parse.urlencode({"lat": f"{lat:.5f}", "lon": f"{lng:.5f}", "format": "jsonv2", "zoom": 10,
                                "accept-language": "tr"})
    a = _getir(f"https://nominatim.openstreetmap.org/reverse?{q}").get("address", {})
    time.sleep(1.1)
    ilce = a.get("town") or a.get("county") or a.get("city_district") or a.get("municipality") or a.get("city") or "Merkez"
    return a.get("ISO3166-2-lvl4", ""), ilce


def _uzaklik(a, b):
    dy = (a["lat"] - b["lat"]) * 111.32
    dx = (a["lng"] - b["lng"]) * 111.32 * math.cos(math.radians(a["lat"]))
    return math.hypot(dx, dy)


def alanlar(il):
    lat, lng, plaka = il["lat"], il["lng"], il["plaka"]
    siteler = [(km, yon, *_kaydir(lat, lng, km, yon)) for km in YARICAPLAR_KM for yon in YONLER]
    dlat = ADIM_M / 111320
    noktalar = []
    for _, _, a, b in siteler:
        dlng = ADIM_M / (111320 * math.cos(math.radians(a)))
        noktalar += [(a, b), (a + dlat, b), (a, b + dlng)]
    z = yukseklikler(noktalar)
    adaylar = []
    for i, (km, yon, a, b) in enumerate(siteler):
        m, n, e = z[3 * i:3 * i + 3]
        if None in (m, n, e) or not (50 <= m <= 2300):
            continue
        egim = math.hypot((e - m) / ADIM_M, (n - m) / ADIM_M) * 100
        adaylar.append({"lat": round(a, 4), "lng": round(b, 4), "rakim": round(m), "egim": round(min(egim, 70), 1),
                        "uzaklik_km": km, "yon": yon})
    adaylar.sort(key=lambda x: x["egim"], reverse=True)
    adaylar = [x for x in adaylar if x["egim"] >= EN_AZ_EGIM] or adaylar

    secilen, denenen = [], 0
    for ayni_ilceye_izin in (False, True):
        for x in adaylar:
            if len(secilen) >= ALAN_SAYISI or denenen >= 20:
                break
            if x in secilen or any(_uzaklik(x, s) < EN_AZ_ARALIK_KM for s in secilen):
                continue
            if "ilce" not in x:
                denenen += 1
                iso, x["ilce"] = il_ilce(x["lat"], x["lng"])
                x["il_uygun"] = iso == f"TR-{plaka:02d}"
            if not x["il_uygun"]:
                continue
            if not ayni_ilceye_izin and any(s["ilce"] == x["ilce"] for s in secilen):
                continue
            secilen.append(x)
    for s in secilen:
        s.pop("il_uygun", None)
    return secilen


def main():
    veri = json.loads(CIKTI.read_text(encoding="utf-8"))
    onbellek = json.loads(ONBELLEK.read_text(encoding="utf-8")) if ONBELLEK.exists() else {}
    for il in veri["iller"]:
        if il["ad"] in PILOT:
            continue
        if il["ad"] not in onbellek:
            onbellek[il["ad"]] = alanlar(il)
            ONBELLEK.write_text(json.dumps(onbellek, ensure_ascii=False), encoding="utf-8")
        liste = onbellek[il["ad"]]
        print(f"{il['plaka']:02d} {il['ad']:15s} {len(liste)} alan: " +
              ", ".join(f"{a['ilce']} %{a['egim']:g}" for a in liste), flush=True)
    for il in veri["iller"]:
        il["alanlar"] = onbellek.get(il["ad"], [])
    veri["kaynak"]["alanlar"] = "NASA SRTM 30 m (OpenTopoData) · il/ilçe: OpenStreetMap Nominatim"
    veri["kaynak"]["uretim"] = time.strftime("%Y-%m-%d") + "-alanlar"
    CIKTI.write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Yazıldı: {CIKTI}")


if __name__ == "__main__":
    main()

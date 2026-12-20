"""Türkiye geneli erozyon ön taraması: 81 il için aday ağaçlandırma yamacı.

Her il merkezinin çevresinde (5 ve 9 km yarıçap, 8 yön) 16 nokta taranır.
Her noktada ~100 m aralıklı 3 yükseklik ölçüsünden (ileri fark) eğim hesaplanır
ve ağaç sınırının altındaki (50–2300 m) en dik nokta il için aday yamaç
seçilir. Ardından o noktanın 2023–2024 günlük yağışı alınır. Sonuçlar önbelleğe yazılır;
ücretsiz kullanım sınırına takılırsa betik bekler, yeniden çalıştırılınca kaldığı yerden sürer.

Veri kaynakları (anahtarsız, Open-Meteo üzerinden):
  * Yükseklik: Copernicus DEM GLO-90 — https://api.open-meteo.com/v1/elevation
  * Yağış ve sıcaklık: ERA5 yeniden analizi — https://archive-api.open-meteo.com/v1/archive
  * İl merkezleri: Open-Meteo / GeoNames — https://geocoding-api.open-meteo.com/v1/search

Çıktı: backend/app/data/turkiye.json (depoya girer; uygulama çalışırken ağa
gitmez). Yeniden üretmek için:  python backend/tools/turkiye_taramasi.py
"""
import json
import math
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CIKTI = Path(__file__).resolve().parents[1] / "app" / "data" / "turkiye.json"
ONBELLEK = Path(__file__).resolve().parent / ".tarama_onbellek.json"  # depoya girmez

ILLER = [
    (1, "Adana", "Akdeniz"), (2, "Adıyaman", "Güneydoğu Anadolu"), (3, "Afyonkarahisar", "Ege"),
    (4, "Ağrı", "Doğu Anadolu"), (5, "Amasya", "Karadeniz"), (6, "Ankara", "İç Anadolu"),
    (7, "Antalya", "Akdeniz"), (8, "Artvin", "Karadeniz"), (9, "Aydın", "Ege"),
    (10, "Balıkesir", "Marmara"), (11, "Bilecik", "Marmara"), (12, "Bingöl", "Doğu Anadolu"),
    (13, "Bitlis", "Doğu Anadolu"), (14, "Bolu", "Karadeniz"), (15, "Burdur", "Akdeniz"),
    (16, "Bursa", "Marmara"), (17, "Çanakkale", "Marmara"), (18, "Çankırı", "İç Anadolu"),
    (19, "Çorum", "Karadeniz"), (20, "Denizli", "Ege"), (21, "Diyarbakır", "Güneydoğu Anadolu"),
    (22, "Edirne", "Marmara"), (23, "Elazığ", "Doğu Anadolu"), (24, "Erzincan", "Doğu Anadolu"),
    (25, "Erzurum", "Doğu Anadolu"), (26, "Eskişehir", "İç Anadolu"), (27, "Gaziantep", "Güneydoğu Anadolu"),
    (28, "Giresun", "Karadeniz"), (29, "Gümüşhane", "Karadeniz"), (30, "Hakkari", "Doğu Anadolu"),
    (31, "Hatay", "Akdeniz"), (32, "Isparta", "Akdeniz"), (33, "Mersin", "Akdeniz"),
    (34, "İstanbul", "Marmara"), (35, "İzmir", "Ege"), (36, "Kars", "Doğu Anadolu"),
    (37, "Kastamonu", "Karadeniz"), (38, "Kayseri", "İç Anadolu"), (39, "Kırklareli", "Marmara"),
    (40, "Kırşehir", "İç Anadolu"), (41, "Kocaeli", "Marmara"), (42, "Konya", "İç Anadolu"),
    (43, "Kütahya", "Ege"), (44, "Malatya", "Doğu Anadolu"), (45, "Manisa", "Ege"),
    (46, "Kahramanmaraş", "Akdeniz"), (47, "Mardin", "Güneydoğu Anadolu"), (48, "Muğla", "Ege"),
    (49, "Muş", "Doğu Anadolu"), (50, "Nevşehir", "İç Anadolu"), (51, "Niğde", "İç Anadolu"),
    (52, "Ordu", "Karadeniz"), (53, "Rize", "Karadeniz"), (54, "Sakarya", "Marmara"),
    (55, "Samsun", "Karadeniz"), (56, "Siirt", "Güneydoğu Anadolu"), (57, "Sinop", "Karadeniz"),
    (58, "Sivas", "İç Anadolu"), (59, "Tekirdağ", "Marmara"), (60, "Tokat", "Karadeniz"),
    (61, "Trabzon", "Karadeniz"), (62, "Tunceli", "Doğu Anadolu"), (63, "Şanlıurfa", "Güneydoğu Anadolu"),
    (64, "Uşak", "Ege"), (65, "Van", "Doğu Anadolu"), (66, "Yozgat", "İç Anadolu"),
    (67, "Zonguldak", "Karadeniz"), (68, "Aksaray", "İç Anadolu"), (69, "Bayburt", "Karadeniz"),
    (70, "Karaman", "İç Anadolu"), (71, "Kırıkkale", "İç Anadolu"), (72, "Batman", "Güneydoğu Anadolu"),
    (73, "Şırnak", "Güneydoğu Anadolu"), (74, "Bartın", "Karadeniz"), (75, "Ardahan", "Doğu Anadolu"),
    (76, "Iğdır", "Doğu Anadolu"), (77, "Yalova", "Marmara"), (78, "Karabük", "Karadeniz"),
    (79, "Kilis", "Güneydoğu Anadolu"), (80, "Osmaniye", "Akdeniz"), (81, "Düzce", "Karadeniz"),
]

# İl merkezinin adı ilden farklı olanlar
MERKEZ_ADI = {"Kocaeli": "İzmit", "Sakarya": "Adapazarı", "Hatay": "Antakya"}

# Sınıra çok yakın merkezlerde komşu ülkeye düşmemek için izin verilen yönler (derece, kuzey=0)
IZINLI_YON = {"Kilis": (300, 60), "Edirne": (60, 200), "Iğdır": (120, 260)}

YARICAPLAR_KM = (5, 9)
YONLER = range(0, 360, 45)
ADIM_M = 100


def _getir(url: str, deneme: int = 12):
    """Open-Meteo ücretsiz sınırları: dakikada 600, saatte 5.000, günde 10.000 çağrı.
    Sınıra gelince bekler; günlük sınırda durur (önbellek korunur, yeniden çalıştırınca devam eder)."""
    for i in range(deneme):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "kokiz-tarama/1.0"}), timeout=90) as y:
                return json.loads(y.read())
        except urllib.error.HTTPError as e:
            neden = ""
            try:
                neden = json.loads(e.read()).get("reason", "")
            except Exception:
                pass
            if e.code != 429:
                raise
            if "Daily" in neden:
                raise RuntimeError("Günlük Open-Meteo sınırı doldu; yarın yeniden çalıştırın (önbellek korunuyor).")
            bekle = 600 if "Hourly" in neden else 65
            print(f"  ! 429 {neden or 'sınır'} — {bekle} sn bekleniyor", file=sys.stderr, flush=True)
            time.sleep(bekle)
        except Exception as e:  # ağ hatası
            print(f"  ! {e} — yeniden", file=sys.stderr, flush=True)
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"İstek başarısız: {url[:120]}")


def _sade(m: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", m.replace("ı", "i").replace("İ", "I")) if not unicodedata.combining(c)).lower()


def il_merkezi(il: str) -> tuple[float, float]:
    ad = MERKEZ_ADI.get(il, il)
    q = urllib.parse.urlencode({"name": ad, "count": 20, "language": "tr", "format": "json", "countryCode": "TR"})
    sonuc = _getir(f"https://geocoding-api.open-meteo.com/v1/search?{q}").get("results", [])
    def il_adi(r):  # "Bursa İli" / "Bursa Province" gibi ekleri at
        a = _sade(r.get("admin1", ""))
        for ek in (" ili", " province"):
            a = a.removesuffix(ek)
        return a
    adaylar = [r for r in sonuc if il_adi(r) == _sade(il)]
    for kod in ("PPLA", "PPLC", "PPLA2", "PPL"):
        for r in adaylar:
            if r.get("feature_code") == kod:
                return r["latitude"], r["longitude"]
    raise RuntimeError(f"{il} merkezi bulunamadı")


def _kaydir(lat, lng, km, yon):
    r = math.radians(yon)
    return lat + km / 111.32 * math.cos(r), lng + km / (111.32 * math.cos(math.radians(lat))) * math.sin(r)


def _yon_izinli(il, yon):
    if il not in IZINLI_YON:
        return True
    a, b = IZINLI_YON[il]
    return (a <= yon <= b) if a < b else (yon >= a or yon <= b)


def yukseklikler(noktalar):
    sonuc = []
    for i in range(0, len(noktalar), 95):
        parca = noktalar[i:i + 95]
        q = urllib.parse.urlencode({"latitude": ",".join(f"{a:.5f}" for a, _ in parca),
                                    "longitude": ",".join(f"{b:.5f}" for _, b in parca)})
        sonuc += _getir(f"https://api.open-meteo.com/v1/elevation?{q}")["elevation"]
        time.sleep(4)
    return sonuc


def aday_yamac(il, lat, lng, yaricaplar=YARICAPLAR_KM):
    siteler = [(km, yon, *_kaydir(lat, lng, km, yon)) for km in yaricaplar for yon in YONLER if _yon_izinli(il, yon)]
    dlat = ADIM_M / 111320
    noktalar = []
    for _, _, a, b in siteler:
        dlng = ADIM_M / (111320 * math.cos(math.radians(a)))
        noktalar += [(a, b), (a + dlat, b), (a, b + dlng)]
    z = yukseklikler(noktalar)
    en_iyi = None
    for i, (km, yon, a, b) in enumerate(siteler):
        m, n, e = z[3 * i:3 * i + 3]
        if not (50 <= m <= 2300) or min(n, e) <= 5:
            continue
        egim = math.hypot((e - m) / ADIM_M, (n - m) / ADIM_M) * 100
        if en_iyi is None or egim > en_iyi["egim"]:
            en_iyi = {"lat": round(a, 4), "lng": round(b, 4), "rakim": round(m), "egim": round(min(egim, 70), 1),
                      "uzaklik_km": km, "yon": yon}
    return en_iyi


def iklim(lat, lng):
    """ERA5 2023–2024 günlük yağış: yıllık ortalama ve Aralık ortalaması (mm)."""
    q = urllib.parse.urlencode({"latitude": f"{lat:.4f}", "longitude": f"{lng:.4f}",
                                "start_date": "2023-01-01", "end_date": "2024-12-31",
                                "daily": "precipitation_sum", "timezone": "Europe/Istanbul"})
    d = _getir(f"https://archive-api.open-meteo.com/v1/archive?{q}")["daily"]
    yagis = [x or 0 for x in d["precipitation_sum"]]
    aralik = [yagis[j] for j, t in enumerate(d["time"]) if t[5:7] == "12"]
    time.sleep(6)
    return {"yagis_yillik_mm": round(sum(yagis) / 2), "aralik_yagis_mm": round(sum(aralik) / 2, 1)}


def main():
    onbellek = json.loads(ONBELLEK.read_text(encoding="utf-8")) if ONBELLEK.exists() else {}

    def kaydet():
        ONBELLEK.write_text(json.dumps(onbellek, ensure_ascii=False), encoding="utf-8")

    for plaka, il, bolge in ILLER:
        kayit = onbellek.get(il)
        if not kayit:
            lat, lng = il_merkezi(il)
            yamac = aday_yamac(il, lat, lng)
            if yamac is None:  # kıyı/yarımada merkezleri: daha geniş halkada ara
                yamac = aday_yamac(il, lat, lng, (14, 20))
            if yamac is None:
                raise RuntimeError(f"{il}: uygun yamaç bulunamadı")
            kayit = onbellek[il] = {"plaka": plaka, "ad": il, "bolge": bolge, "lat": round(lat, 4),
                                    "lng": round(lng, 4), "yamac": yamac}
            kaydet()
        if "yagis_yillik_mm" not in kayit["yamac"]:
            kayit["yamac"].update(iklim(kayit["yamac"]["lat"], kayit["yamac"]["lng"]))
            kaydet()
        y = kayit["yamac"]
        print(f"{plaka:02d} {il:15s} yamaç %{y['egim']} {y['rakim']} m · {y['yagis_yillik_mm']} mm/yıl", flush=True)

    iller = []
    for plaka, il, _ in ILLER:
        k = onbellek[il]
        y = k["yamac"]
        # Aralık en yüksek sıcaklığı: yalnız çevrimdışı hava örneği için kaba tahmin
        y["aralik_tmax"] = round(max(-6.0, 20.5 - 0.0062 * y["rakim"] - 0.9 * (y["lat"] - 36)), 1)
        iller.append(k)
    CIKTI.write_text(json.dumps({
        "kaynak": {
            "yukseklik": "Copernicus DEM GLO-90 (Open-Meteo Elevation API)",
            "iklim": "ERA5 yeniden analizi 2023–2024 (Open-Meteo Archive API)",
            "merkez": "GeoNames (Open-Meteo Geocoding API)",
            "uretim": time.strftime("%Y-%m-%d"),
        },
        "iller": iller,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Yazıldı: {CIKTI}")


if __name__ == "__main__":
    main()

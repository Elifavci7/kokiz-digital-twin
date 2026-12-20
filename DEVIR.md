# ❗ Devir notu — Kökikiz yeniden yapılandırma

Son güncelleme: 2026-12-20
Şartname: "Kökikiz dijital ikiz MVP" belgesi (depoda değil)

**Durum: MVP tamamlandı.** Yapı, çalıştırma, API ve model ayrıntıları `README.md` dosyasında.

## Hedef
Tek dosyalık MVP'yi (`legacy/index.html`) şartnameye uygun olarak üç parçaya ayırmak: backend, frontend ve management. Uygulama, Isparta–Burdur pilot havzasının gerçekçi örnek verisiyle uçtan uca çalışmalı.

## Yapılanlar

### backend/ (FastAPI)
- Modeller: RUSLE toprak kaybı, büyüme, ekolojik veto ve SHA-256 doğrulama zinciri.
- QR kartları segno ile üretiliyor; kurum girişi HMAC belirteciyle yapılıyor; hava verisi Open-Meteo'dan geliyor.
- Veriler `backend/data/kokiz.json` dosyasında tutuluyor.
- `backend/tests/` altında 30 test var ve hepsi geçiyor. Çalıştırmak için: `.\.venv\Scripts\python -m pytest`.

### frontend/
- Sekmeler: Harita ve sahiplen, Ağaçlarım, Jüri dosyası.
- `kart.html`: herkese açık QR kartı. Sunucuya ulaşılamazsa kart, içine gömülü kayıttan açılıyor.
- Tarayıcıda uçtan uca denendi.

### management/
- Özellikler: giriş, KPI'lar, parsel ekleme, NDVI ve sayım doğrulaması, ağaç durumu, zincir, demo sıfırlama.
- Tarayıcıda denendi:
  - Yanlış kodla giriş 401 ile reddediliyor.
  - P7 parseli eklendi ve haritada hemen göründü.
  - P1 doğrulaması parselin riskini 49,5'e düşürdü; zincir geçerli kaldı.
  - Başka kurumun parselinde ya da yetki dışı ilde işlem 403 ile engelleniyor.
  - Demo sıfırlama çalışıyor.

### Diğer
- **shared/**: `format.js`, `client.js`, `styles/base.css`.
- Kökteki eski `index.html` silindi; kopyası `legacy/index.html` içinde duruyor.
- Eklenen dosyalar: `README.md`, `.gitignore`, `.claude/launch.json` (yapılandırma adı "kokiz", port 8000).

## Jüri hazırlığı turu (2026-12-20)
- Kuruma özel erişim kodları, üretim modu (`KOKIZ_DEMO=0`), giriş deneme sınırı (5 hata / 10 dk), üretimde sıfırlama kapalı.
- Sahiplenmede demo ödeme özeti (fiyat dökümü, onay kutusu) ve sipariş makbuzu; kart bilgisi istenmez.
- "Gerçek konum" görünümü: MapLibre + OpenStreetMap / OpenTopoMap, parseller gerçek koordinatlarda.
- Kurum paneline NDVI CSV içe aktarma (Copernicus, Earth Engine, `ay,ndvi`); dosya özeti zincire yazılır.
- Jüri dosyasına "Varsayımlar" bölümü (parametre, dayanak, sınır, bilinçli sapmalar).
- Dockerfile + `render.yaml` (README'de tek tık Render düğmesi), CI'da Docker derleme ve sağlık kontrolü, MIT lisansı, README görselleri (`docs/gorseller`).
- Statik dosyalara `Cache-Control: no-cache` (güncelleme sonrası eski JS kalmaz); URL parametreleri `?parsel=&yil=&gorunum=konum`, kartta `?yil=`.
- 38 test geçiyor.

## Türkiye geneli turu (2026-12-20)
- Platform 81 ile açıldı: açılış Türkiye haritası (il risk daireleri), sağda risk sırasına göre il listesi, şehir arama, bölge süzgeci.
- `backend/tools/turkiye_taramasi.py`: Open-Meteo üzerinden Copernicus DEM (eğim) + ERA5 2023–2024 (yağış) ile her il için aday yamaç → `backend/app/data/turkiye.json`. Ücretsiz sınır (dakika 600 / saat 5.000 / gün 10.000 çağrı) yüzünden önbellekli (`backend/tools/.tarama_onbellek.json`, depoya girmez) ve bekleyerek çalışır.
- `backend/tools/turkiye_alanlari.py`: il başına ilçelere yayılmış ≤5 alan (SRTM 30 m / OpenTopoData + Nominatim ilçe adı, saniyede 1 istek, önbellek `.alan_onbellek.json`). İl seçilince harita ile yaklaşır, il seçicide alan listesi açılır.
- `backend/app/turkiye.py`: R (Renard–Freimund, Isparta'ya kalibre), NDVI tahmini, model eğimi %55 tavan, bölge türleri, 7 bölge kurumu (K5–K11), il havzaları (`havza: il-NN`).
- 5 yeni yerli tür: sarıçam, doğu kayını, ahlat, alıç, palamut meşesi.
- 3B ikiz seçili parselin havzasını çizer (pilot ya da il); veto alternatifleri en yakın 3 parsel.
- Veri dosyası imzası (`imza`) tarama değişince veriyi yeniden kurar.

## Haritada fidan yeri (2026-12-20)
- Hata: harita tıklaması yalnız parsel seçiyordu, konum hiç gönderilmiyordu (sunucu rastgele nokta atıyordu); ödeme özetindeki onay düğmesi kutu işaretlenmeden sessizce pasifti.
- `POST /api/agaclar` isteğe bağlı `konum {lat,lng}` alır; `routers/genel.agac_yeri` noktanın parsel karesinde (`sunum.parsel_kutusu`) olduğunu denetler, değilse 422; GPS'i ve 3B (u,v) yerini kaydeder, `konum_kaynagi` = harita | kurum.
- Frontend: `state.agacKonumuSec`, `konumdanUV/uvdenKonum` (backend ile aynı eşleme); konum haritasında sürüklenebilir iğne, 3B ikizde tıklanan noktaya en yakın (u,v); yeni ağaç `ui.sonEklenenAgac` ile sarı vurgulanır.
- Testler: `backend/tests/test_agac_konumu.py`.
- Ters kodlama: `services/adres.py` (Nominatim, ~10 m ızgara önbelleği, saniyede ≤1 istek, yalnız koordinat gider; `KOKIZ_CANLI_ADRES=0` kapatır, testlerde kapalı) ve `GET /api/konum/adres`. Seçimden sonra harita noktaya uçar (`konumaUc`), haritanın altında `#secilenKonum` kartı (mahalle/köy, ilçe, il, Buraya git / Bu noktaya ağaç dik / OSM'de aç). Adres `konum_adresi` olarak ağaçla saklanır, yaşam kartında ve Ağaçlarım'da görünür.

## Vercel yayını ve jüri QR'ı (2026-12-20)
- `api/index.py` + `vercel.json` (tüm yollar → FastAPI) + kök `requirements.txt` + `.vercelignore`.
- `config._genel_adres`: KOKIZ_GENEL_ADRES > `https://VERCEL_PROJECT_PRODUCTION_URL` > RENDER_EXTERNAL_URL; Vercel'de veri `/tmp/kokiz/` (kalıcı değil).
- `auth._gizli_anahtar`: KOKIZ_GIZLI_ANAHTAR > (demo + Vercel) projeye bağlı ortak anahtar > dosya.
- `GET /qr/site.svg` siteyi açan QR; Jüri dosyası özetinde "📱 Telefonla aç" kartı; `/api/saglik` genel_adres ve telefondan_acilir döner.

## Şartnameden bilinçli sapmalar
- **Ağaç boyu ve gölgesi:** 5. yılda 1,6 m boy ve 0,9 m² gölge alındı. Şartnamedeki 4,3 m ve 5,0 m², 5 yaşındaki bir karaçam için gerçekçi değil.
- **Önlenen kayıp:** 2024 t/yıl çıkıyor, şartnamede 2018 t/yıl. Fark yuvarlamadan geliyor; testte %1 tolerans var.
- **Harita altyapısı:** MapLibre ile gerçek konum haritası eklendi; React, PostGIS ve terrain-RGB 3B arazi sonraki aşamaya bırakıldı.

## Açık konular
- GitHub: https://github.com/Elifavci7/kokiz-digital-twin (herkese açık, CI açık).
- İnternette yayın: README'deki Render düğmesiyle kullanıcının kendi hesabından yapılmalı.
- Compact öncesi uyarı için `PreCompact` hook'u yalnızca önerildi. Kullanıcı onay vermediği için eklenmedi.

## Çalıştırma
```powershell
cd backend; .\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

- Vatandaş arayüzü: http://localhost:8000/
- Kurum paneli: http://localhost:8000/kurum/ — kuruma özel demo kodları giriş ekranında görünür (ör. K1 `orman-isparta-26`)

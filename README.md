# 🌱 Kökikiz

[![Testler](https://github.com/Elifavci7/kokiz-digital-twin/actions/workflows/testler.yml/badge.svg)](https://github.com/Elifavci7/kokiz-digital-twin/actions/workflows/testler.yml)
[![Lisans: MIT](https://img.shields.io/badge/lisans-MIT-green.svg)](LICENSE)
[![Vercel'e dağıt](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/Elifavci7/kokiz-digital-twin) [![Render'a dağıt](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Elifavci7/kokiz-digital-twin)

**Adını sen koy, toprağı o tutsun.**

Türkiye'de her yıl hektar başına onlarca ton verimli toprak yamaçlardan akıp
gidiyor. Fidan bağışı ise çoğu zaman bir makbuzla bitiyor: ağaç nereye dikildi,
yaşıyor mu, gerçekten bir işe yaradı mı, bilinmiyor.

Kökikiz bu ikisini birleştiriyor. Platforma giren herkes Türkiye'nin 81 ilinden
istediğini seçebiliyor; iller erozyon riskine göre sıralı, toprağı en çok
kaybeden yamaçlar listenin başında. Kurumların onayladığı yamaçta vatandaş bir
fidan sahipleniyor ve ona bir isim veriyor.
Ağacın kökünün ne kadar toprak tuttuğu, yaşayıp yaşamadığı ve yamacın 20 yılda
nasıl değişeceği RUSLE tabanlı bir **dijital ikizde** izleniyor. Ağacın QR'lı
yaşam kartı herkese açık. Kurumların girdiği her saha ve uydu ölçümü,
değiştirilemeyen bir doğrulama zincirine yazılıyor.

> **Türkiye geneli:** 79 ilin aday yamacı açık veriden üretilmiş bir ön taramadır
> (SRTM 30 m eğimi, ERA5 yağışı; il başına ilçelere yayılmış 5'e kadar alan). **Pilot havza Isparta–Burdur** elle
> kalibre edilmiş ayrıntılı parsellerle gelir. Kurum adları ve sahiplenme
> sayıları **örnek veridir**; konumlar gerçek haritada, hava durumu canlıdır.
> Uygulama ödeme almaz.

![Açılış: 81 il erozyon riskine göre haritada ve öncelik listesinde](docs/gorseller/turkiye.png)

| 3B dijital ikiz: Isparta–Burdur pilot havzası | Seçilen ilin havzası: Antalya, 5 ilçede aday alan |
|---|---|
| ![Pilot havza, 5. yıl projeksiyonu](docs/gorseller/ikiz.png) | ![Antalya: Konyaaltı, Manavgat, Korkuteli, Döşemealtı, Finike alanları](docs/gorseller/il.png) |
| **QR'ın açtığı yaşam kartı** | **Kurum paneli** |
| ![Umut adlı karaçamın 5. yıl yaşam kartı](docs/gorseller/kart.png) | ![Kurum paneli girişi, kuruma özel demo kodu](docs/gorseller/kurum.png) |
| **Jüri dosyası** | |
| ![Jüri dosyası](docs/gorseller/juri.png) | |

## Öne çıkanlar

- **Fidanın yerini haritada seç:** gerçek konum haritasında ya da 3B ikizde
  alanın içine tıklayınca fidan iğnesi konur (sürüklenebilir); sunucu noktanın
  onaylı alanın içinde olduğunu denetleyip GPS'i kaydeder, yeni ağaç haritada
  hemen sarı ile görünür. Alan dışı tıklamada en yakın alan önerilir. Harita
  seçilen noktaya yaklaşır; altında o noktanın mahalle/köy, ilçe ve il adresi
  (OpenStreetMap ters kodlama) görünür ve adres yaşam kartına yazılır.
- **Türkiye geneli, risk öncelikli:** açılışta Türkiye haritası; 81 il
  bugünkü toprak kaybına göre renkli dairelerle ve sıralı listede. Şehir
  arama, bölge süzgeci; bir ile tıklayınca harita ilin tamamına yaklaşır,
  ilçelere yayılmış aday alanlar riske göre sıralı açılır ve 3B ikiz o ilin
  havzasını çizer. Bölgenin doğal türleri (ör. Karadeniz'de doğu kayını ve
  sarıçam, Güneydoğu'da palamut meşesi) rakıma göre süzülür.
- **Bilimsel çekirdek:** RUSLE toprak kaybı modeli (A = R·K·LS·C·P). Bitki
  örtüsü katsayısı C, uydudan ölçülen NDVI'dan hesaplanıyor. Her parsel için
  normal yıl ve kurak +2 °C senaryosunda 20 yıllık projeksiyon var.
- **Yanlış ağaç yanlış yere dikilmez:** ekolojik veto motoru dört kuralı
  denetler:
  - Doğal bozkır korunur; oraya ağaç dikilmez.
  - Yerli olmayan ya da istilacı türler kabul edilmez.
  - Tür, kurumun izin listesinde olmalıdır.
  - Tür, parselin rakım kuşağına uymalıdır.

  Reddedilen sahiplenmede uygun bir tür ya da parsel önerilir.
- **Güven zinciri:** kurum kayıtları SHA-256 ile birbirine bağlanır. Tek bir
  kayıt değiştirilirse zincir denetimi bunu yakalar.
- **Sunucusuz da açılan QR kartı:** ağacın özeti QR adresinin `#` kısmında
  taşınır. Sunucuya ulaşılamasa bile kart açılır.
- **Kurum yetkisi:** her kurum yalnızca kendi parsellerini ve yetki alanındaki
  illeri yönetir. Oturumlar imzalı ve süreli belirteçlerle açılır.
- **Gerçek konum:** parseller MapLibre ile OpenStreetMap ve topoğrafik
  altlıkta gerçek koordinatlarında; seçilen yamaca harita yakınlaşır.
- **Gerçek uydu verisine açık kapı:** kurum, Copernicus Browser / Sentinel Hub
  ya da Earth Engine'den indirdiği NDVI CSV'sini panelden yükler. Sahneler
  aylık medyana indirgenir, bulutlu sahneler atlanır, dosyanın SHA-256 özeti
  zincire yazılır. Örnek: [docs/ornek-ndvi-copernicus.csv](docs/ornek-ndvi-copernicus.csv)
- **Şeffaf bedel:** sahiplenmeden önce fiyat dökümü (bedelin %84'ü dikimi
  yapan kuruma) ve sonrasında sipariş makbuzu. Demo kart bilgisi istemez.
- **Hafif yapı:** derleme adımı yok. Python ve tarayıcı yeterli; tek Docker
  imajıyla yayına alınır.

## Nasıl çalışır

```mermaid
flowchart LR
    K[Kurum paneli] -- parsel onayı, izinli türler, kota --> B[(Dijital ikiz<br/>RUSLE + büyüme modeli)]
    K -- saha sayımı + uydu NDVI --> Z[[Doğrulama zinciri<br/>SHA-256]]
    Z --> B
    V[Vatandaş] -- tür + isim --> E{Ekolojik veto}
    E -- red + alternatif --> V
    E -- uygun --> B
    B --> QR[QR yaşam kartı<br/>/a/ISP-P1-05881]
    QR --> H[Hediye alan kişi]
```

## Yapı

| Klasör | İçerik |
|---|---|
| `backend/` | FastAPI uygulaması: RUSLE ve büyüme modeli, ekolojik veto, SHA-256 zincirli doğrulama günlüğü, QR kartları, kurum yetkilendirmesi, JSON veri deposu |
| `frontend/` | Vatandaş arayüzü: 3B havza haritası, parsel kartı, kök ve eğim kesiti, sahiplenme, Ağaçlarım, Jüri dosyası, herkese açık QR yaşam kartı (`kart.html`) |
| `management/` | Kurum paneli: giriş, KPI'lar, parsel ekleme, saha ve uydu (NDVI) doğrulaması, ağaç yaşam döngüsü, doğrulama zinciri |
| `shared/` | Ortak JS (API istemcisi, tr-TR biçimlendirme) ve temel CSS |
| `docs/` | README görselleri ve örnek Copernicus NDVI CSV'si |
| `backend/tools/` | `turkiye_taramasi.py`: 81 il ön taramasını açık veriden üretir (`backend/app/data/turkiye.json`) |
| `legacy/` | Eski tek dosyalık MVP (yalnız başvuru için) |

Frontend ve management derleme adımı olmayan ES modülleridir. İkisini de
backend sunar.

## Çalıştırma

Python 3.11 veya üstü gerekir.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

| Adres | Ne açılır |
|---|---|
| http://localhost:8000/ | Vatandaş arayüzü |
| http://localhost:8000/?parsel=P1&yil=20&gorunum=ikiz | Doğrudan bir parsel, yıl ve 3B ikizle açılış (sunum bağlantısı; varsayılan açılış Türkiye haritası) |
| http://localhost:8000/kurum/ | Kurum paneli |
| http://localhost:8000/a/ISP-P1-05881 | Örnek QR yaşam kartı ("Umut") |
| http://localhost:8000/api/belgeler | API belgeleri |

### Kurum girişi: demo ve üretim modu

| | Demo modu (`KOKIZ_DEMO=1`, varsayılan) | Üretim modu (`KOKIZ_DEMO=0`) |
|---|---|---|
| Erişim kodu | Her kurumun kendi demo kodu; giriş ekranı seçilen kurumun kodunu gösterir | `KOKIZ_ERISIM_KODLARI` ortam değişkeninden; tanımsız kurumlar için sunucuda rastgele kod üretilip `data/erisim_kodlari.json` dosyasına yazılır |
| Demo verisini sıfırlama | Açık | Kapalı (403) |
| Hatalı giriş | 5 hatalı denemede 10 dakika kilit | Aynı |

Demo kodları: pilot havzada Bölge orman idaresi `orman-isparta-26`, Gönüllü
vakıf `vakif-gonullu-26`, Belediye park ve bahçeler `belediye-park-26`,
Üniversite orman fakültesi `universite-orman-26`; Türkiye genelinde yedi bölge
ağaçlandırma birimi `marmara-agac-26`, `ege-agac-26`, `akdeniz-agac-26`,
`icanadolu-agac-26`, `karadeniz-agac-26`, `doguanadolu-agac-26`,
`guneydogu-agac-26`. Her kurum yalnız kendi bölgesindeki illere parsel ekler.

```powershell
$env:KOKIZ_DEMO = "0"
$env:KOKIZ_ERISIM_KODLARI = '{"K1": "uzun-ve-gizli-bir-kod"}'
```

## Yayına alma

**Vercel (önerilen, jüri için):** *Vercel'e dağıt* düğmesi depoyu içe aktarır;
ayar gerekmez. `api/index.py` FastAPI uygulamasını tek sunucusuz fonksiyon
olarak çalıştırır, `vercel.json` tüm yolları ona yönlendirir. QR'lar kendiliğinden
projenin kalıcı `https://<proje>.vercel.app` adresini gösterir; Jüri dosyasındaki
**📱 Telefonla aç** QR'ı siteyi açar. Sınırlar: Vercel'de yalnız `/tmp` yazılabilir,
demo verisi soğuk başlangıçta seed'den yeniden kurulur (yeni ağaçlar kalıcı
değildir; QR bağlantısı ağacın özetini taşıdığı için yaşam kartı yine açılır).
Kalıcı veri gerekiyorsa Render/Docker birimi kullanın. Üretimde
`KOKIZ_GIZLI_ANAHTAR` ortam değişkenini tanımlayın.

**Tek tık:** yukarıdaki *Deploy to Render* düğmesi depodaki `render.yaml`
dosyasıyla ücretsiz bir web servisi kurar. Kurulumdan sonra adres
`https://<servis-adı>.onrender.com` olur; QR kodları bu adresi kendiliğinden
kullanır. Ücretsiz planda disk kalıcı değildir: servis yeniden başlayınca
demo verisi başlangıç haline döner.

**Docker ile herhangi bir sunucuda:**

```powershell
docker build -t kokiz .
docker run -p 8000:8000 -v kokiz-veri:/data kokiz
```

İmaj GitHub Actions'ta her gönderimde derlenip sağlık kontrolünden geçirilir.

### QR'ı telefonla denemek

QR kodları sunucunun adresini taşır. `localhost` adresi telefonda açılmaz.
Sunucuyu yerel ağda açın ve QR'ların bu adresi kullanmasını sağlayın:

```powershell
$env:KOKIZ_GENEL_ADRES = "http://192.168.1.20:8000"
.\.venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Ortam değişkenleri

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `KOKIZ_VERI_DOSYASI` | `backend/data/kokiz.json` | Çalışma verisi. Dosya yoksa seed'den oluşturulur. |
| `KOKIZ_GENEL_ADRES` | (isteğin adresi) | QR bağlantılarının kök adresi |
| `KOKIZ_CANLI_HAVA` | `1` | `0` ise Open-Meteo'ya gidilmez; örnek hava verisi kullanılır |
| `KOKIZ_TOKEN_SURESI_SN` | `28800` | Kurum oturumunun süresi (saniye) |
| `KOKIZ_DEMO` | `1` | `0` ise üretim modu: demo kodları ve sıfırlama kapanır |
| `KOKIZ_ERISIM_KODLARI` | — | Üretim modunda kurum kodları, JSON: `{"K1": "...", "K2": "..."}` |

Kurum belirteçlerini imzalayan anahtar ilk çalıştırmada
`backend/data/.gizli_anahtar` dosyasına yazılır.

## Model

- **Toprak kaybı (RUSLE):** A = R · K · LS · C · P (t/ha/yıl).
  - LS: Wischmeier–Smith denklemi.
  - C: NDVI'dan türetilir (van der Knijff, α=2, β=1).
  - NDVI'nın hedefe yaklaşma süresi normal yılda τ=5 yıl, kurak +2 °C senaryosunda τ=8 yıldır.
- **Sınıflar:** Kritik ≥30, Yüksek 15–30, Orta 8–15, Stabilize <8. Risk skoru = min(100, A/46·100).
- **Ağaç başına tutulan toprak:** parselde önlenen kaybın %70'i ağaçlara yazılır, fidan yoğunluğuna bölünür ve yaşama oranıyla çarpılır.
- **Ekolojik veto:**
  - Doğal bozkıra dikim yapılmaz.
  - Yerli olmayan ve istilacı türler kabul edilmez.
  - Tür, kurumun izin listesinde olmalıdır.
  - Tür, parselin rakım kuşağına uymalıdır.
  - Veto durumunda alternatif tür ya da parsel önerilir.
- **Doğrulama günlüğü:** yalnız eklenebilir. Her kayıt bir önceki kaydın SHA-256 özetini taşır; `/api/dogrulama/zincir` zinciri baştan denetler.
- **Türkiye ön taraması:** her ilde il geneline yayılmış en çok 5 aday alan.
  İl merkezinin 8–75 km çevresinde 40 nokta NASA SRTM 30 m ile taranır;
  ağaç sınırı altındaki en dik yamaçlar, mümkünse farklı ilçelerde seçilir ve
  OpenStreetMap ters kodlamasıyla ilçe adı alınır (komşu ile düşen nokta
  elenir). R, ERA5 2023–2024 yağışından Renard & Freimund ilişkisiyle hesaplanıp
  Isparta pilotuna kalibre edilir; K ve NDVI varsayılan/tahminidir. Model
  eğimi %55 ile sınırlıdır. Yeniden üretmek için
  `backend\.venv\Scripts\python backend\tools\turkiye_taramasi.py` (il
  merkezleri, yağış) ve ardından `backend\tools\turkiye_alanlari.py` (ilçe alanları).
- **Varsayımlar ve kaynaklar:** her parametrenin dayanağı ve sınırı uygulamadaki *Jüri dosyası → Varsayımlar* bölümündedir.
- **QR yaşam kartı:** adres `/a/{kod}#k=<kayıt>` biçimindedir. Ağaç kaydı adresin `#` kısmında durur ve sunucuya gönderilmez. Veritabanına erişilemezse kart bu kayıttan gösterilir.

## API özeti

| Uç | Açıklama |
|---|---|
| `GET /api/durum` | Arayüzün ihtiyaç duyduğu tüm görünüm: KPI'lar, 81 ilin öncelik listesi, parseller, türler, ağaçlar, son doğrulamalar |
| `GET /api/parseller?bbox=` | GeoJSON |
| `GET /api/parseller/{id}/risk?yil=&senaryo=` | Tek parselin risk projeksiyonu |
| `POST /api/veto/kontrol` | Parsel ve tür uygunluğu |
| `GET /api/konum/adres?lat=&lng=&parsel_id=` | Seçilen noktanın mahalle/köy, ilçe, il adresi (OSM Nominatim, önbellekli, saniyede ≤1 istek) ve parselin içinde olup olmadığı |
| `POST /api/agaclar` | Sahiplenme. İsteğe bağlı `konum {lat,lng}` haritada seçilen fidan yeridir; alan dışındaysa ya da veto varsa 422 döner. |
| `GET /api/agaclar/{kod}`, `GET /a/{kod}/qr.svg` | Ağaç kaydı ve QR görseli |
| `GET /api/dogrulama/zincir` | Zincir denetimi |
| `POST /api/kurum/giris` | Kurum girişi; Bearer belirteci döner |
| `POST /api/kurum/parseller`, `POST /api/kurum/dogrulama`, `POST /api/kurum/agaclar/{kod}/durum` | Kurum işlemleri. Kurum yalnızca kendi parsellerini ve yetki alanındaki illeri yönetir. |
| `POST /api/kurum/ndvi-ice-aktar` | NDVI CSV'si (Copernicus, Earth Engine ya da `ay,ndvi`) → aylık seri, zincir kaydı |
| `GET /api/kurum/mod` | Demo/üretim modu ve demo kodları (yalnız demo modunda) |

## Testler

```powershell
cd backend
.\.venv\Scripts\python -m pytest
```

Testler geçici bir veri dosyasıyla ve çevrimdışı hava verisiyle çalışır.
Kapsam: şartnamedeki kalibrasyon değerleri (ör. P1'de bugün 64,6, 5. yılda
19,7 t/ha/yıl), veto kuralları, zincirin bozulduğunda yakalanması,
sahiplenme, makbuz ve QR akışı, kurum yetkileri (401, 403, 429), üretim modu,
NDVI CSV ayrıştırma, önbellek başlıkları ve Türkiye taraması (81 il, aday
parsellerin tür/rakım uyumu, öncelik sırası, R kalibrasyonu, bölge kurumu yetkisi).

## Sonraki adımlar (pilot sonrası)

- PostGIS ile kurumun yüklediği gerçek parsel sınırları (şu an alan kadar kare)
- Sentinel-2 NDVI'nın openEO ile zamanlanmış otomatik çekimi (şu an CSV içe aktarma)
- Copernicus DEM ile terrain-RGB gerçek 3B arazi
- Lisanslı ödeme kuruluşu entegrasyonu (şu an demo özet ve makbuz)
- e-Devlet / kurumsal SSO ile kurum girişi (şu an kuruma özel erişim kodu)

## Lisans

[MIT](LICENSE)

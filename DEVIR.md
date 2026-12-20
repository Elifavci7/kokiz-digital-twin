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

## Şartnameden bilinçli sapmalar
- **Ağaç boyu ve gölgesi:** 5. yılda 1,6 m boy ve 0,9 m² gölge alındı. Şartnamedeki 4,3 m ve 5,0 m², 5 yaşındaki bir karaçam için gerçekçi değil.
- **Önlenen kayıp:** 2024 t/yıl çıkıyor, şartnamede 2018 t/yıl. Fark yuvarlamadan geliyor; testte %1 tolerans var.
- **Harita altyapısı:** React, MapLibre ve PostGIS sonraki aşamaya bırakıldı. Harita canvas tabanlı 3B havza olarak kaldı.

## Açık konular
- Proje bir git deposu değil; `git init` önerilir.
- Compact öncesi uyarı için `PreCompact` hook'u yalnızca önerildi. Kullanıcı onay vermediği için eklenmedi.

## Çalıştırma
```powershell
cd backend; .\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

- Vatandaş arayüzü: http://localhost:8000/
- Kurum paneli: http://localhost:8000/kurum/ — demo erişim kodu: `kokiz-demo-2026`

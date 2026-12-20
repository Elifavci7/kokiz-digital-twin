"""Kökikiz API ve statik sunucu.

    /            → frontend (vatandaş uygulaması: harita, yaşam kartları, jüri dosyası)
    /kurum/      → management (kurum paneli)
    /a/{kod}     → QR'ın açtığı herkese açık yaşam kartı
    /api/...     → REST API (belgeler: /api/belgeler)
    /shared/...  → iki istemcinin ortak stil ve yardımcıları
"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from .config import ayarlar
from .deps import taban_adres
from .routers import genel, kurum, sayfalar

app = FastAPI(
    title="Kökikiz API",
    description="Erozyon ve restorasyon dijital ikizi — Isparta–Burdur pilot havzası (MVP, örnek veri).",
    version="0.2.0",
    docs_url="/api/belgeler",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)


@app.exception_handler(HTTPException)
async def http_hatasi(_: Request, exc: HTTPException):
    govde = exc.detail if isinstance(exc.detail, dict) else {"hata": str(exc.detail)}
    return JSONResponse(govde, status_code=exc.status_code, headers=getattr(exc, "headers", None))


_ALAN_ADLARI = {
    "isim": "ağacın adı", "parsel_id": "parsel", "tur_id": "tür", "kimden": "kimden", "kime": "kime",
    "not": "not", "ad": "parsel adı", "il": "il", "ilce": "ilçe", "egim": "eğim", "K": "K faktörü",
    "rakim": "rakım", "kota": "fidan kotası", "lat": "enlem", "lng": "boylam", "ndvi": "NDVI",
    "yasayan_oran": "yaşayan fidan oranı", "konum": "harita konumu", "erisim_kodu": "erişim kodu", "vesile": "vesile",
    "tip": "parsel tipi", "durum": "durum", "alan_ha": "alan", "csv": "CSV içeriği",
}


@app.exception_handler(RequestValidationError)
async def dogrulama_hatasi(_: Request, exc: RequestValidationError):
    alanlar = []
    for e in exc.errors():
        loc = [str(x) for x in e.get("loc", [])]
        alan = "konum" if "konum" in loc else (loc[-1] if loc else "")  # konum.lat → "harita konumu"
        alanlar.append(_ALAN_ADLARI.get(alan, alan))
    alanlar = list(dict.fromkeys(a for a in alanlar if a))
    mesaj = "Lütfen şu alanları kontrol edin: " + ", ".join(alanlar) if alanlar else "Geçersiz istek."
    return JSONResponse({"hata": mesaj, "alanlar": alanlar}, status_code=422)


app.add_middleware(GZipMiddleware, minimum_size=2048)


@app.middleware("http")
async def onbellek_basligi(request: Request, call_next):
    """Statik dosyalar her açılışta ETag ile yeniden doğrulanır: güncellemeden sonra
    tarayıcı eski JS/CSS'i kullanmaz. API yanıtları hiç önbelleğe alınmaz."""
    yanit = await call_next(request)
    if "cache-control" not in yanit.headers:
        yanit.headers["Cache-Control"] = "no-store" if request.url.path.startswith("/api/") else "no-cache"
    return yanit


app.include_router(genel.router)
app.include_router(kurum.router)
app.include_router(sayfalar.router)


@app.get("/api/saglik", tags=["genel"])
def saglik(request: Request):
    taban = taban_adres(request)
    yerel = any(h in taban for h in ("://localhost", "://127.0.0.1", "://[::1]", "://0.0.0.0"))
    return {"durum": "çalışıyor", "demo_modu": ayarlar.demo_modu, "genel_adres": taban,
            "telefondan_acilir": not yerel}


@app.get("/kurum", include_in_schema=False)
def kurum_yonlendir():
    return RedirectResponse("/kurum/")


app.mount("/shared", StaticFiles(directory=ayarlar.shared), name="shared")
app.mount("/kurum", StaticFiles(directory=ayarlar.management, html=True), name="kurum")
app.mount("/", StaticFiles(directory=ayarlar.frontend, html=True), name="frontend")

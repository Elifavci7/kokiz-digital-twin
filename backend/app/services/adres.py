"""Haritada seçilen noktanın adresi: mahalle/köy, ilçe, il (ters kodlama).

Kaynak: OpenStreetMap Nominatim. Kullanım kuralı gereği istekler saniyede
en çok bir kez gider, tanımlayıcı User-Agent taşır ve sonuçlar önbelleğe alınır
(~10 m'lik ızgara). Yalnız koordinat gönderilir; kullanıcı bilgisi gönderilmez.
Ağ yoksa ya da KOKIZ_CANLI_ADRES=0 ise None döner; arayüz parselin il/ilçesini
gösterir.
"""
import json
import os
import threading
import time
import urllib.parse
import urllib.request

_URL = "https://nominatim.openstreetmap.org/reverse"
_UA = {"User-Agent": "kokiz-dijital-ikiz/1.0 (erozyon agaclandirma MVP)"}
_ONBELLEK: dict[tuple[float, float], dict | None] = {}
_KILIT = threading.Lock()
_son_istek = 0.0


def canli_mi() -> bool:
    return os.getenv("KOKIZ_CANLI_ADRES", "1") != "0"


def _ham_getir(lat: float, lng: float) -> dict:
    """Nominatim'e tek istek (testlerde değiştirilir)."""
    global _son_istek
    q = urllib.parse.urlencode({"lat": f"{lat:.5f}", "lon": f"{lng:.5f}", "format": "jsonv2",
                                "zoom": 17, "addressdetails": 1, "accept-language": "tr"})
    bekle = 1.05 - (time.monotonic() - _son_istek)
    if bekle > 0:
        time.sleep(bekle)
    _son_istek = time.monotonic()
    with urllib.request.urlopen(urllib.request.Request(f"{_URL}?{q}", headers=_UA), timeout=6) as y:
        return json.loads(y.read())


def _sadele(ad: str | None, ekler: tuple[str, ...]) -> str | None:
    if not ad:
        return None
    for ek in ekler:
        if ad.endswith(ek):
            ad = ad[: -len(ek)]
    return ad.strip() or None


def cozumle(ham: dict) -> dict | None:
    """Nominatim yanıtından Türkiye idari kademeleri: mahalle/köy → ilçe → il."""
    a = ham.get("address") or {}
    if a.get("country_code") not in (None, "tr"):
        return None
    il = _sadele(a.get("province") or a.get("state"), (" İli",)) or a.get("city")
    sehir = a.get("city")
    ilce = _sadele(a.get("town") or a.get("county") or a.get("city_district") or a.get("municipality")
                   or (sehir if sehir and sehir != il else None), (" İlçe Merkezi", " İlçesi"))
    mahalle = a.get("suburb") or a.get("neighbourhood") or a.get("quarter")
    koy = a.get("village") or a.get("hamlet")
    yer = a.get("road") or a.get("isolated_dwelling") or a.get("locality")
    if mahalle:
        yerlesim, tip = mahalle, "mahalle"
    elif koy:
        yerlesim, tip = (koy if koy.lower().endswith(("köyü", "köy")) else f"{koy} köyü"), "köy"
    else:
        yerlesim, tip = None, None
    parcalar = [x for x in (yer, yerlesim, ilce, il) if x]
    if not parcalar:
        return None
    return {
        "yerlesim": yerlesim, "yerlesim_tipi": tip,
        "yer": yer, "ilce": ilce, "il": il,
        "kisa": ", ".join(x for x in (yerlesim, ilce, il) if x) or ", ".join(parcalar),
        "tam": ", ".join(parcalar),
        "kaynak": "OpenStreetMap Nominatim",
    }


def adres(lat: float, lng: float) -> dict | None:
    if not canli_mi():
        return None
    anahtar = (round(lat, 4), round(lng, 4))
    if anahtar in _ONBELLEK:
        return _ONBELLEK[anahtar]
    with _KILIT:
        if anahtar in _ONBELLEK:
            return _ONBELLEK[anahtar]
        try:
            sonuc = cozumle(_ham_getir(lat, lng))
        except Exception:
            return None  # geçici hata önbelleğe yazılmaz
        if len(_ONBELLEK) > 5000:
            _ONBELLEK.clear()
        _ONBELLEK[anahtar] = sonuc
        return sonuc

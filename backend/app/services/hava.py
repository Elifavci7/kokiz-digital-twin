"""Parsel başına son 30 gün yağış ve sıcaklık.

Kaynak: Open-Meteo (anahtarsız, ücretsiz). Tek istekte tüm parsellerin
koordinatları sorgulanır, sonuç 3 saat önbelleğe alınır. Ağ yoksa ya da
KOKIZ_CANLI_HAVA=0 ise parseldeki örnek değerler kullanılır.
"""
import json
import time
import urllib.parse
import urllib.request

from ..config import ayarlar

_ONBELLEK: dict = {"zaman": 0.0, "anahtar": None, "veri": None}
_SURE_SN = 3 * 60 * 60
_URL = "https://api.open-meteo.com/v1/forecast"


def durum_etiketi(yagis_30g: float, tmax_7g: float) -> tuple[str, str]:
    if yagis_30g < 10 and tmax_7g >= 30:
        return "stres", "Kuraklık stresi"
    if yagis_30g < 20:
        return "kuru", "Kuru dönem · izlemede"
    return "normal", "Normal"


def _ornek(parsel: dict) -> dict:
    o = parsel["hava_ornek"]
    anahtar, ad = durum_etiketi(o["yagis_30g_mm"], o["tmax_7g"])
    return {"parsel_id": parsel["id"], **o, "durum": anahtar, "durum_ad": ad, "kaynak": "Örnek veri"}


def _canli(parseller: list[dict]) -> list[dict]:
    q = urllib.parse.urlencode({
        "latitude": ",".join(f"{p['lat']:.4f}" for p in parseller),
        "longitude": ",".join(f"{p['lng']:.4f}" for p in parseller),
        "daily": "precipitation_sum,temperature_2m_max",
        "past_days": 30,
        "forecast_days": 1,
        "timezone": "Europe/Istanbul",
    })
    req = urllib.request.Request(f"{_URL}?{q}", headers={"User-Agent": "kokiz-mvp/0.1"})
    with urllib.request.urlopen(req, timeout=4) as yanit:
        veri = json.loads(yanit.read().decode("utf-8"))
    if isinstance(veri, dict):
        veri = [veri]
    sonuc = []
    for p, v in zip(parseller, veri):
        gunluk = v["daily"]
        yagis = [x or 0.0 for x in gunluk["precipitation_sum"][:-1]][-30:]
        tmax = [x for x in gunluk["temperature_2m_max"][:-1] if x is not None][-7:]
        y30 = round(sum(yagis), 1)
        t7 = round(max(tmax), 1) if tmax else p["hava_ornek"]["tmax_7g"]
        anahtar, ad = durum_etiketi(y30, t7)
        sonuc.append({
            "parsel_id": p["id"], "yagis_30g_mm": y30, "tmax_7g": t7,
            "durum": anahtar, "durum_ad": ad, "kaynak": "Open-Meteo (son 30 gün)",
        })
    return sonuc


def parsel_havasi(parseller: list[dict]) -> list[dict]:
    if not parseller:
        return []
    if not ayarlar.canli_hava:
        return [_ornek(p) for p in parseller]
    anahtar = tuple((p["id"], p["lat"], p["lng"]) for p in parseller)
    if _ONBELLEK["anahtar"] == anahtar and time.time() - _ONBELLEK["zaman"] < _SURE_SN:
        return _ONBELLEK["veri"]
    try:
        veri = []
        for i in range(0, len(parseller), 40):  # çok konumlu istekleri 40'lık parçalara böl
            veri += _canli(parseller[i:i + 40])
    except Exception:  # ağ hatası, zaman aşımı, beklenmeyen yanıt → örnek veri
        return [_ornek(p) for p in parseller]
    _ONBELLEK.update(zaman=time.time(), anahtar=anahtar, veri=veri)
    return veri

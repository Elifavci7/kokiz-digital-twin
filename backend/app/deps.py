"""Uygulama genelinde paylaşılan nesneler."""
from fastapi import Request

from .config import ayarlar
from .store import Depo

depo = Depo(ayarlar.veri_dosyasi)


def taban_adres(request: Request) -> str:
    """QR bağlantılarının kökü: KOKIZ_GENEL_ADRES ya da isteğin geldiği adres."""
    return ayarlar.genel_adres or str(request.base_url).rstrip("/")

"""Herkese açık sayfa uçları: QR'ın açtığı yaşam kartı ve QR görseli."""
import io

import segno
from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, Response

from ..config import ayarlar
from ..deps import depo, taban_adres
from ..sunum import bul, qr_url

router = APIRouter(tags=["sayfalar"])


def _svg(metin: str, olcek: int = 4) -> Response:
    tampon = io.BytesIO()
    segno.make(metin, error="m").save(tampon, kind="svg", scale=olcek, border=4,
                                      dark="#000000", light="#ffffff", xmldecl=False)
    return Response(tampon.getvalue(), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


@router.get("/qr/site.svg", include_in_schema=False)
def site_qr(request: Request):
    """Jüri/sunum QR'ı: sitenin kalıcı adresini (yayında https) açar."""
    return _svg(f"{taban_adres(request)}/", olcek=8)


@router.get("/a/{agac_kodu}", include_in_schema=False)
def yasam_karti_sayfasi(agac_kodu: str):
    # Sayfa kodu adresten okur; kayıt bulunamazsa bağlantının # kısmındaki
    # gömülü kayıtla çalışır (veritabanına erişemeyen telefon için).
    return FileResponse(ayarlar.frontend / "kart.html", media_type="text/html")


@router.get("/a/{agac_kodu}/qr.svg", include_in_schema=False)
def qr_gorseli(agac_kodu: str, request: Request):
    db = depo.oku()
    t = bul(db["agaclar"], agac_kodu, alan="kod", ad="Ağaç")
    p = bul(db["parseller"], t["parsel_id"], ad="Parsel")
    tur = bul(db["turler"], t["tur_id"], ad="Tür")
    return _svg(qr_url(t, p, tur, taban_adres(request)))

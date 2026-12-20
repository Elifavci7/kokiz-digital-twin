"""İstek gövdeleri (Pydantic)."""
from typing import Literal

from pydantic import BaseModel, Field

Vesile = Literal["Doğum günü", "Mezuniyet", "Anma", "Yeni doğan", "Doğa sözü", "Kurumsal (ESG)"]
ParselTipi = Literal[
    "Kritik erozyon yamacı",
    "Yangın sonrası rehabilitasyon",
    "Şehir kenarı yeşil koridor",
    "Kampüs mezuniyet korusu",
    "Doğal bozkır (step)",
]
AgacDurumu = Literal["planlandı", "dikildi", "yaşıyor", "yenilendi"]


class VetoIstegi(BaseModel):
    parsel_id: str
    tur_id: str


class Konum(BaseModel):
    """Haritada tıklanan nokta (WGS84). Türkiye'nin dış sınır kutusu ile sınırlı."""
    lat: float = Field(ge=35.5, le=42.5)
    lng: float = Field(ge=25.5, le=45.0)


class AgacIstegi(BaseModel):
    parsel_id: str
    tur_id: str
    isim: str = Field(min_length=1, max_length=36)
    vesile: Vesile = "Doğa sözü"
    kimden: str = Field(default="", max_length=60)
    kime: str = Field(default="", max_length=60)
    not_: str = Field(default="", max_length=160, alias="not")
    konum: Konum | None = None  # verilmezse kurum alan içinde bir nokta belirler
    adres: str = Field(default="", max_length=200)  # seçilen noktanın adresi (arayüz ters kodlamadan)

    model_config = {"populate_by_name": True}


class GirisIstegi(BaseModel):
    kurum_id: str
    erisim_kodu: str = Field(min_length=1, max_length=100)


class ParselIstegi(BaseModel):
    ad: str = Field(min_length=3, max_length=60)
    il: str = Field(min_length=2, max_length=30)
    ilce: str = Field(min_length=2, max_length=30)
    tip: ParselTipi
    egim: float = Field(ge=1, le=100, description="Eğim (%)")
    K: float = Field(ge=0.005, le=0.08, description="Toprak K faktörü")
    rakim: int = Field(ge=0, le=3500)
    kota: int = Field(ge=0, le=100_000)
    lat: float = Field(ge=35.8, le=42.2)   # Türkiye sınırları
    lng: float = Field(ge=25.6, le=44.9)
    izinli_turler: list[str] = Field(default_factory=list, max_length=12)
    alan_ha: float = Field(default=5.0, gt=0, le=5000)
    toprak: str = Field(default="Belirtilmedi", max_length=60)


class DogrulamaIstegi(BaseModel):
    parsel_id: str
    ndvi: float = Field(ge=0, le=1)
    yasayan_oran: int = Field(ge=0, le=100, description="Yaşayan fidan oranı (%)")
    not_: str = Field(min_length=3, max_length=240, alias="not")
    kaynak: str = Field(default="Saha ekibi + Sentinel-2 L2A", max_length=80)

    model_config = {"populate_by_name": True}


class AgacDurumIstegi(BaseModel):
    durum: AgacDurumu
    not_: str = Field(default="", max_length=240, alias="not")

    model_config = {"populate_by_name": True}


class NdviCsvIstegi(BaseModel):
    parsel_id: str
    csv: str = Field(min_length=5, max_length=300_000)
    kaynak: str = Field(default="Copernicus Sentinel-2 L2A (CSV)", max_length=80)

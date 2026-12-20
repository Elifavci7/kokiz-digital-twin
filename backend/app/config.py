"""Ortam değişkenleriyle ayarlanabilen uygulama ayarları."""
import os
from dataclasses import dataclass
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]  # depo kökü


@dataclass(frozen=True)
class Ayarlar:
    veri_dosyasi: Path = Path(os.getenv("KOKIZ_VERI_DOSYASI", KOK / "backend" / "data" / "kokiz.json"))
    # QR'ların açacağı herkese açık adres (ör. https://kokiz.example.org).
    # Boşsa isteğin geldiği adres kullanılır; telefonla test için sunucuyu
    # yerel ağ IP'siyle açın (uvicorn --host 0.0.0.0).
    genel_adres: str = os.getenv("KOKIZ_GENEL_ADRES", "").rstrip("/")
    canli_hava: bool = os.getenv("KOKIZ_CANLI_HAVA", "1") != "0"
    # Demo modu: kuruma özel herkesçe bilinen demo kodları, veri sıfırlama açık.
    demo_modu: bool = os.getenv("KOKIZ_DEMO", "1") != "0"
    token_suresi_sn: int = int(os.getenv("KOKIZ_TOKEN_SURESI_SN", str(8 * 60 * 60)))
    frontend: Path = KOK / "frontend"
    management: Path = KOK / "management"
    shared: Path = KOK / "shared"


ayarlar = Ayarlar()

# Örnek fiyatlar (demo ödeme almaz)
FIDAN_BAKIM_TL = 180   # fidan + 3 yıl bakım → kuruma
PLATFORM_TL = 35       # platform hizmet bedeli

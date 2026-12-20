"""Vercel giriş noktası: FastAPI uygulaması tek sunucusuz Python fonksiyonu olarak
çalışır; vercel.json tüm yolları buraya yönlendirir (API + üç arayüz + QR kartı).

Not: Vercel'de dosya sistemi yalnız /tmp'de yazılabilir ve örnekler arası kalıcı
değildir. Demo verisi her soğuk başlangıçta seed'den kurulur; QR bağlantısı ağacın
özetini taşıdığı (#k=…) için yaşam kartı kayıt sıfırlansa da açılır.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.main import app  # noqa: E402,F401

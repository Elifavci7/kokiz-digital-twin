"""Başlangıç verisi: Isparta–Burdur pilot havzası (ayrıntılı) + Türkiye geneli tür listesi.

Türkiye'nin diğer 79 ilinin aday parselleri `app/turkiye.py` ile açık veriden üretilir.

Parseller, kurum adları ve ölçümler MVP için ÖRNEK veridir. RUSLE
parametreleri (R, K, LS, P) bölge için gerçekçi aralıklardan seçilmiş ve
bugünkü toprak kayıpları (Akpınar 64,6 · Yarıkkaya 104,9 · Ağlasun 24,6 ·
Gülcü 5,4 · Davraz 3,1 · Kampüs 10,5 t/ha/yıl) verecek şekilde kalibre
edilmiştir.
"""
from math import pi, sin


KURUMLAR = [
    {"id": "K1", "ad": "Bölge orman idaresi", "tur": "OGM birimi", "yetki_alani": ["Isparta", "Burdur"]},
    {"id": "K2", "ad": "Gönüllü vakıf ortağı", "tur": "STK", "yetki_alani": ["Isparta", "Burdur"]},
    {"id": "K3", "ad": "Belediye park ve bahçeler", "tur": "Belediye", "yetki_alani": ["Isparta"]},
    {"id": "K4", "ad": "Üniversite orman fakültesi", "tur": "Üniversite", "yetki_alani": ["Isparta"]},
]

TURLER = [
    {
        "id": "karacam", "ad": "Karaçam", "bilimsel_ad": "Pinus nigra subsp. pallasiana",
        "yerli": True, "istilaci": False, "rakim_min": 800, "rakim_max": 2000,
        "kurak_dayanim": 4, "boy_max": 25, "buyume_k": 0.030, "kok_max": 3.5, "tac_max": 3.2,
        "yasama5": {"normal": 0.78, "kurak": 0.64}, "sekil": "conifer", "renk": "#1e8e5e",
        "not": "Taşlı, sığ topraklarda derin kazık kök yapar; Göller Yöresi erozyon kontrol "
               "sahalarının ana öncü türüdür.",
    },
    {
        "id": "sedir", "ad": "Toros sediri", "bilimsel_ad": "Cedrus libani",
        "yerli": True, "istilaci": False, "rakim_min": 900, "rakim_max": 2100,
        "kurak_dayanim": 3, "boy_max": 30, "buyume_k": 0.028, "kok_max": 4.0, "tac_max": 4.0,
        "yasama5": {"normal": 0.74, "kurak": 0.58}, "sekil": "conifer", "renk": "#22a06b",
        "not": "Kalkerli yamaçlarda güçlü kök ağı kurar; ilk yıllarda kuraklığa duyarlıdır.",
    },
    {
        "id": "kizilcam", "ad": "Kızılçam", "bilimsel_ad": "Pinus brutia",
        "yerli": True, "istilaci": False, "rakim_min": 0, "rakim_max": 1200,
        "kurak_dayanim": 4, "boy_max": 22, "buyume_k": 0.038, "kok_max": 3.0, "tac_max": 3.0,
        "yasama5": {"normal": 0.82, "kurak": 0.70}, "sekil": "conifer", "renk": "#2f9e5b",
        "not": "Hızlı örtü kapatır; yangın sonrası alanların doğal yenilenme türüdür.",
    },
    {
        "id": "boylu_ardic", "ad": "Boylu ardıç", "bilimsel_ad": "Juniperus excelsa",
        "yerli": True, "istilaci": False, "rakim_min": 500, "rakim_max": 2300,
        "kurak_dayanim": 5, "boy_max": 15, "buyume_k": 0.022, "kok_max": 4.5, "tac_max": 2.2,
        "yasama5": {"normal": 0.80, "kurak": 0.76}, "sekil": "cypress", "renk": "#3f8f6a",
        "not": "Yavaş büyür ama kuraklığa en dayanıklı yerli ağaçtır; kayalık sırtlara uygundur.",
    },
    {
        "id": "sacli_mese", "ad": "Saçlı meşe", "bilimsel_ad": "Quercus cerris",
        "yerli": True, "istilaci": False, "rakim_min": 100, "rakim_max": 1700,
        "kurak_dayanim": 3, "boy_max": 25, "buyume_k": 0.030, "kok_max": 3.0, "tac_max": 4.5,
        "yasama5": {"normal": 0.76, "kurak": 0.62}, "sekil": "broadleaf", "renk": "#5aa84f",
        "not": "Geniş taçlı yapraklı tür; ölü örtü bırakarak toprağın organik maddesini artırır.",
    },
    {
        "id": "kermes_mesesi", "ad": "Kermes meşesi", "bilimsel_ad": "Quercus coccifera",
        "yerli": True, "istilaci": False, "rakim_min": 0, "rakim_max": 1400,
        "kurak_dayanim": 5, "boy_max": 6, "buyume_k": 0.045, "kok_max": 3.5, "tac_max": 2.0,
        "yasama5": {"normal": 0.85, "kurak": 0.80}, "sekil": "broadleaf", "renk": "#6b9e3f",
        "not": "Sık çalı örtüsüyle yüzey akışını hızla keser; yangından sonra kökten sürer.",
    },
    {
        "id": "erguvan", "ad": "Erguvan", "bilimsel_ad": "Cercis siliquastrum",
        "yerli": True, "istilaci": False, "rakim_min": 0, "rakim_max": 1200,
        "kurak_dayanim": 4, "boy_max": 10, "buyume_k": 0.040, "kok_max": 2.0, "tac_max": 3.0,
        "yasama5": {"normal": 0.83, "kurak": 0.68}, "sekil": "broadleaf", "renk": "#b5528a",
        "not": "Şehir kenarı koridorlar için uygun, tozlayıcıları destekleyen yerli süs ağacı.",
    },
    {
        "id": "badem_yerel", "ad": "Badem (yerel)", "bilimsel_ad": "Amygdalus orientalis",
        "yerli": True, "istilaci": False, "rakim_min": 400, "rakim_max": 1600,
        "kurak_dayanim": 5, "boy_max": 6, "buyume_k": 0.045, "kok_max": 2.5, "tac_max": 2.5,
        "yasama5": {"normal": 0.80, "kurak": 0.72}, "sekil": "broadleaf", "renk": "#9fb85a",
        "not": "Kurak yamaçların yabani bademi; derin kök, düşük su ihtiyacı.",
    },
    {
        "id": "saricam", "ad": "Sarıçam", "bilimsel_ad": "Pinus sylvestris",
        "yerli": True, "istilaci": False, "rakim_min": 1000, "rakim_max": 2500,
        "kurak_dayanim": 3, "boy_max": 25, "buyume_k": 0.028, "kok_max": 3.0, "tac_max": 3.0,
        "yasama5": {"normal": 0.76, "kurak": 0.60}, "sekil": "conifer", "renk": "#2c7a55",
        "not": "Karadeniz ardı ve Doğu Anadolu'nun yüksek yamaçlarında soğuğa dayanıklı öncü çam.",
    },
    {
        "id": "dogu_kayini", "ad": "Doğu kayını", "bilimsel_ad": "Fagus orientalis",
        "yerli": True, "istilaci": False, "rakim_min": 50, "rakim_max": 1900,
        "kurak_dayanim": 1, "boy_max": 35, "buyume_k": 0.025, "kok_max": 2.5, "tac_max": 5.0,
        "yasama5": {"normal": 0.72, "kurak": 0.45}, "sekil": "broadleaf", "renk": "#4c9a45",
        "not": "Nemli Karadeniz yamaçlarının gölge ağacı; kalın ölü örtüsüyle toprağı korur, kuraklığa duyarlıdır.",
    },
    {
        "id": "ahlat", "ad": "Ahlat", "bilimsel_ad": "Pyrus elaeagnifolia",
        "yerli": True, "istilaci": False, "rakim_min": 300, "rakim_max": 2000,
        "kurak_dayanim": 5, "boy_max": 10, "buyume_k": 0.035, "kok_max": 3.0, "tac_max": 2.5,
        "yasama5": {"normal": 0.82, "kurak": 0.74}, "sekil": "broadleaf", "renk": "#8aa85a",
        "not": "Anadolu'nun yabani armudu; kurak, taşlı yamaçlarda yaşar, yaban hayatına besin sağlar.",
    },
    {
        "id": "alic", "ad": "Alıç", "bilimsel_ad": "Crataegus orientalis",
        "yerli": True, "istilaci": False, "rakim_min": 0, "rakim_max": 2200,
        "kurak_dayanim": 5, "boy_max": 7, "buyume_k": 0.040, "kok_max": 2.5, "tac_max": 2.5,
        "yasama5": {"normal": 0.84, "kurak": 0.76}, "sekil": "broadleaf", "renk": "#a3a84f",
        "not": "Türkiye'nin hemen her bölgesinde doğal; çalı-ağaç formuyla yüzey akışını erken keser.",
    },
    {
        "id": "palamut_mesesi", "ad": "Palamut meşesi", "bilimsel_ad": "Quercus brantii",
        "yerli": True, "istilaci": False, "rakim_min": 500, "rakim_max": 2000,
        "kurak_dayanim": 4, "boy_max": 15, "buyume_k": 0.030, "kok_max": 3.5, "tac_max": 4.0,
        "yasama5": {"normal": 0.78, "kurak": 0.66}, "sekil": "broadleaf", "renk": "#6f9a3a",
        "not": "Güneydoğu ve Doğu Anadolu meşeliklerinin ana türü; kurak yazlara dayanıklıdır.",
    },
    {
        "id": "okaliptus", "ad": "Okaliptüs", "bilimsel_ad": "Eucalyptus camaldulensis",
        "yerli": False, "istilaci": False, "rakim_min": 0, "rakim_max": 600,
        "kurak_dayanim": 2, "boy_max": 35, "buyume_k": 0.060, "kok_max": 2.5, "tac_max": 4.0,
        "yasama5": {"normal": 0.38, "kurak": 0.14}, "sekil": "exotic", "renk": "#d97706",
        "not": "Avustralya kökenli egzotik tür.",
        "veto_gerekce": "Okaliptüs yerli değil: yüksek su tüketimiyle taban suyunu düşürür, "
                        "yaprak salgısı alt örtüyü bastırarak yüzey erozyonunu artırır ve "
                        "Göller Yöresi kış donlarına dayanıksızdır.",
    },
    {
        "id": "akasya", "ad": "Yalancı akasya", "bilimsel_ad": "Robinia pseudoacacia",
        "yerli": False, "istilaci": True, "rakim_min": 0, "rakim_max": 1500,
        "kurak_dayanim": 3, "boy_max": 20, "buyume_k": 0.055, "kok_max": 2.5, "tac_max": 3.5,
        "yasama5": {"normal": 0.70, "kurak": 0.55}, "sekil": "exotic", "renk": "#ea580c",
        "not": "Kuzey Amerika kökenli.",
        "veto_gerekce": "Yalancı akasya istilacıdır: kök sürgünleriyle yayılır, yerli türleri "
                        "bastırır ve doğal yenilenmeyi engeller.",
    },
]


def ndvi_serisi(bas: float, son: float, genlik: float = 0.035) -> list[dict]:
    """12 aylık Sentinel-2 NDVI medyan serisi (bahar zirvesiyle)."""
    aylar = ["2025-12"] + [f"2026-{a:02d}" for a in range(1, 12)]
    seri = []
    for i, ay in enumerate(aylar):
        deger = bas + (son - bas) * i / 11 + genlik * sin(pi * i / 11) * (1 if i < 8 else 0.4)
        seri.append({"ay": ay, "ndvi": round(deger, 3)})
    seri[-1]["ndvi"] = son
    return seri


PARSELLER = [
    {
        "id": "P1", "ad": "Akpınar kritik erozyon yamacı", "il": "Isparta", "ilce": "Eğirdir",
        "kurum_id": "K1", "tip": "Kritik erozyon yamacı",
        "egim": 38, "egim_uzunlugu_m": 75.8, "K": 0.038, "toprak": "Sığ, taşlı killi-tın",
        "R": 621, "P": 0.28, "koruma": "Makineli teras", "c_sabit": None,
        "rakim": 1350, "lat": 37.861, "lng": 30.874, "alan_ha": 12.4,
        "kota": 9000, "kalan": 3119, "ndvi": 0.24, "ndvi_hedef": 0.614, "akis": 0.62, "step": False,
        "izinli_turler": ["karacam", "sedir", "boylu_ardic", "sacli_mese"],
        "aciklama": "Eğirdir Gölü'ne bakan, sağanaklarda oyuntu erozyonu yaşanan dik kireçtaşı yamacı.",
        "bounds": {"u0": 0.14, "v0": 0.14, "u1": 0.36, "v1": 0.38},
        "ndvi_seri": ndvi_serisi(0.17, 0.24),
        "hava_ornek": {"yagis_30g_mm": 38.0, "tmax_7g": 11.4},
    },
    {
        "id": "P2", "ad": "Yarıkkaya sırtı", "il": "Burdur", "ilce": "Merkez",
        "kurum_id": "K2", "tip": "Kritik erozyon yamacı",
        "egim": 44, "egim_uzunlugu_m": 58, "K": 0.041, "toprak": "Kireçtaşı üstü sığ, çakıllı tın",
        "R": 560, "P": 0.33, "koruma": "Kontur seki", "c_sabit": None,
        "rakim": 1080, "lat": 37.758, "lng": 30.318, "alan_ha": 8.2,
        "kota": 6000, "kalan": 2480, "ndvi": 0.16, "ndvi_hedef": 0.58, "akis": 0.71, "step": False,
        "izinli_turler": ["kizilcam", "boylu_ardic", "kermes_mesesi", "karacam"],
        "aciklama": "Burdur Gölü havzasına sediment taşıyan, bitki örtüsü neredeyse yok olmuş sırt.",
        "bounds": {"u0": 0.14, "v0": 0.60, "u1": 0.36, "v1": 0.84},
        "ndvi_seri": ndvi_serisi(0.13, 0.16, 0.025),
        "hava_ornek": {"yagis_30g_mm": 31.0, "tmax_7g": 13.2},
    },
    {
        "id": "P3", "ad": "Ağlasun yangın sonrası saha", "il": "Burdur", "ilce": "Ağlasun",
        "kurum_id": "K1", "tip": "Yangın sonrası rehabilitasyon",
        "egim": 26, "egim_uzunlugu_m": 50, "K": 0.030, "toprak": "Kolüvyal, taşlı tın",
        "R": 652, "P": 0.25, "koruma": "Kontur dal çit", "c_sabit": None,
        "rakim": 1180, "lat": 37.641, "lng": 30.534, "alan_ha": 21.5,
        "kota": 15000, "kalan": 7900, "ndvi": 0.19, "ndvi_hedef": 0.60, "akis": 0.48, "step": False,
        "izinli_turler": ["kizilcam", "kermes_mesesi", "boylu_ardic", "sacli_mese"],
        "aciklama": "Yangın izi üzerinde kurulan, yangına dirençli tür karışımlı rehabilitasyon sahası.",
        "bounds": {"u0": 0.58, "v0": 0.58, "u1": 0.84, "v1": 0.84},
        "ndvi_seri": ndvi_serisi(0.12, 0.19, 0.04),
        "hava_ornek": {"yagis_30g_mm": 44.0, "tmax_7g": 12.1},
    },
    {
        "id": "P4", "ad": "Gülcü yeşil koridor", "il": "Isparta", "ilce": "Merkez",
        "kurum_id": "K3", "tip": "Şehir kenarı yeşil koridor",
        "egim": 14, "egim_uzunlugu_m": 45, "K": 0.029, "toprak": "Derin, killi-tın (dolgu)",
        "R": 608, "P": 0.27, "koruma": "Basamaklı seki", "c_sabit": None,
        "rakim": 1065, "lat": 37.789, "lng": 30.548, "alan_ha": 3.1,
        "kota": 1800, "kalan": 640, "ndvi": 0.31, "ndvi_hedef": 0.55, "akis": 0.34, "step": False,
        "izinli_turler": ["erguvan", "badem_yerel", "sacli_mese"],
        "aciklama": "Kent kenarında sel taşkınını azaltan, gölge ve tozlayıcı koridoru.",
        "bounds": {"u0": 0.62, "v0": 0.16, "u1": 0.80, "v1": 0.32},
        "ndvi_seri": ndvi_serisi(0.27, 0.31),
        "hava_ornek": {"yagis_30g_mm": 36.0, "tmax_7g": 12.4},
    },
    {
        "id": "P5", "ad": "Davraz eteği doğal bozkır", "il": "Isparta", "ilce": "Davraz",
        "kurum_id": "K1", "tip": "Doğal bozkır (step)",
        "egim": 12, "egim_uzunlugu_m": 80, "K": 0.027, "toprak": "Kireçli, kırıntılı bozkır toprağı",
        "R": 655, "P": 1.0, "koruma": "Yok (doğal örtü)", "c_sabit": 0.06,
        "rakim": 1480, "lat": 37.770, "lng": 30.755, "alan_ha": 46.0,
        "kota": 0, "kalan": 0, "ndvi": 0.29, "ndvi_hedef": 0.29, "akis": 0.22, "step": True,
        "izinli_turler": [],
        "aciklama": "Geven ve endemik otlarla kaplı doğal bozkır. Ağaçlandırma yasak; koruma alanı.",
        "bounds": {"u0": 0.40, "v0": 0.40, "u1": 0.56, "v1": 0.58},
        "ndvi_seri": ndvi_serisi(0.27, 0.29, 0.06),
        "hava_ornek": {"yagis_30g_mm": 29.0, "tmax_7g": 8.9},
    },
    {
        "id": "P6", "ad": "Kampüs mezuniyet korusu", "il": "Isparta", "ilce": "Çünür",
        "kurum_id": "K4", "tip": "Kampüs mezuniyet korusu",
        "egim": 18, "egim_uzunlugu_m": 55, "K": 0.031, "toprak": "Orta derin, killi-tın",
        "R": 592, "P": 0.26, "koruma": "Teras + malç", "c_sabit": None,
        "rakim": 1120, "lat": 37.835, "lng": 30.533, "alan_ha": 2.4,
        "kota": 1200, "kalan": 410, "ndvi": 0.27, "ndvi_hedef": 0.60, "akis": 0.39, "step": False,
        "izinli_turler": ["sacli_mese", "erguvan", "sedir", "boylu_ardic"],
        "aciklama": "Her mezuniyet döneminin bir sıra fidan diktiği, öğrencilerin izlediği koru.",
        "bounds": {"u0": 0.64, "v0": 0.38, "u1": 0.82, "v1": 0.52},
        "ndvi_seri": ndvi_serisi(0.22, 0.27),
        "hava_ornek": {"yagis_30g_mm": 35.0, "tmax_7g": 12.0},
    },
]

AGACLAR = [
    {
        "kod": "ISP-P1-05881", "parsel_id": "P1", "tur_id": "karacam", "isim": "Umut",
        "vesile": "Doğum günü", "kimden": "Deniz", "kime": "Annem",
        "not": "Annemin 60. yaş günü için, Eğirdir’e bakan yamaçta.",
        "dikim_tarihi": "2026-11-11", "olusturma": "2026-11-08T14:20:00+03:00",
        "durum": "dikildi", "gps": {"lat": 37.8612, "lng": 30.8743}, "u": 0.24, "v": 0.25,
        "ornek": True,
    },
    {
        "kod": "ISP-P6-00790", "parsel_id": "P6", "tur_id": "sacli_mese", "isim": "Defne",
        "vesile": "Mezuniyet", "kimden": "Orman mühendisliği 2026 mezunları", "kime": "Gelecek dönemler",
        "not": "Kampüsteki ilk sıramız; her mezuniyette bir halka daha.",
        "dikim_tarihi": "2026-11-19", "olusturma": "2026-11-15T10:05:00+03:00",
        "durum": "dikildi", "gps": {"lat": 37.8353, "lng": 30.5334}, "u": 0.72, "v": 0.45,
        "ornek": True,
    },
]

FIRMALAR = [{"id": "F1", "ad": "Örnek Outdoor E-Ticaret A.Ş."}]

SIPARISLER = [
    {"id": "S-00001", "kanal": "B2C", "zaman": "2026-11-08T14:20:00+03:00", "tutar": 215,
     "kurum_payi": 180, "platform_payi": 35, "agac_kodlari": ["ISP-P1-05881"], "adet": 1,
     "parsel_id": "P1", "odeme": "Demo — ödeme alınmadı"},
    {"id": "S-00002", "kanal": "B2G", "zaman": "2026-11-15T10:05:00+03:00", "tutar": 215,
     "kurum_payi": 180, "platform_payi": 35, "agac_kodlari": ["ISP-P6-00790"], "adet": 1,
     "parsel_id": "P6", "odeme": "Kampüs lisansı kapsamında"},
    {"id": "S-00003", "kanal": "B2B", "zaman": "2026-06-30T09:00:00+03:00", "tutar": 2400 * 215,
     "kurum_payi": 2400 * 180, "platform_payi": 2400 * 35, "agac_kodlari": [], "adet": 2400,
     "parsel_id": "P3", "firma_id": "F1", "odeme": "Demo — ödeme alınmadı"},
]

# Zincire eklenecek ilk doğrulama kayıtları (zaman sırasıyla)
DOGRULAMALAR = [
    {"zaman": "2026-10-21T11:30:00+03:00", "kurum_id": "K2", "hedef_tip": "parsel", "hedef_id": "P2",
     "tip": "sayim", "deger": 84, "kaynak": "3. yıl yaşama sayımı",
     "not": "Kuzey sekilerde ölen 212 fidan yenileme listesine alındı."},
    {"zaman": "2026-11-04T09:10:00+03:00", "kurum_id": "K1", "hedef_tip": "parsel", "hedef_id": "P3",
     "tip": "ndvi", "deger": 0.19, "kaynak": "Sentinel-2 L2A aylık medyan",
     "not": "Yangın izindeki kızılçam ve kermes meşesi sürgünleri NDVI'da görünür hale geldi."},
    {"zaman": "2026-11-12T16:45:00+03:00", "kurum_id": "K1", "hedef_tip": "agac", "hedef_id": "ISP-P1-05881",
     "tip": "foto", "deger": "GPS'li dikim fotoğrafı", "kaynak": "Saha ekibi",
     "not": "Umut, 3. teras sırasına dikildi; fidan koruma kafesi takıldı."},
    {"zaman": "2026-11-20T15:00:00+03:00", "kurum_id": "K4", "hedef_tip": "agac", "hedef_id": "ISP-P6-00790",
     "tip": "foto", "deger": "GPS'li dikim fotoğrafı", "kaynak": "Fakülte saha ekibi",
     "not": "Mezuniyet töreni sonrası dikim tamamlandı, malçlandı."},
    {"zaman": "2026-11-28T10:20:00+03:00", "kurum_id": "K1", "hedef_tip": "parsel", "hedef_id": "P1",
     "tip": "ndvi", "deger": 0.24, "kaynak": "Sentinel-2 L2A aylık medyan",
     "not": "12 ayda NDVI 0,17'den 0,24'e çıktı; teraslarda örtü kapanıyor."},
]

# Kurum paneli yeni parselleri şematik haritada bu boş alanlara yerleştirir
YENI_PARSEL_ALANLARI = [
    {"u0": 0.42, "v0": 0.14, "u1": 0.56, "v1": 0.30},
    {"u0": 0.42, "v0": 0.68, "u1": 0.56, "v1": 0.86},
    {"u0": 0.03, "v0": 0.42, "u1": 0.15, "v1": 0.56},
    {"u0": 0.86, "v0": 0.40, "u1": 0.97, "v1": 0.54},
]

# Yeni parsel eklenirken il bazlı varsayılan R (MJ·mm/ha·h·yıl)
IL_R_DEGERI = {"Isparta": 620, "Burdur": 580, "Antalya": 1100, "Afyonkarahisar": 480, "Denizli": 650}

# Yeni parsel tipine göre başlangıç NDVI, hedef NDVI ve koruma faktörü
TIP_VARSAYILAN = {
    "Kritik erozyon yamacı": {"ndvi": 0.18, "ndvi_hedef": 0.60, "P": 0.30, "akis": 0.65, "koruma": "Makineli teras"},
    "Yangın sonrası rehabilitasyon": {"ndvi": 0.15, "ndvi_hedef": 0.60, "P": 0.30, "akis": 0.55, "koruma": "Kontur dal çit"},
    "Şehir kenarı yeşil koridor": {"ndvi": 0.30, "ndvi_hedef": 0.55, "P": 0.50, "akis": 0.35, "koruma": "Basamaklı seki"},
    "Kampüs mezuniyet korusu": {"ndvi": 0.26, "ndvi_hedef": 0.58, "P": 0.40, "akis": 0.38, "koruma": "Teras + malç"},
    "Doğal bozkır (step)": {"ndvi": 0.28, "ndvi_hedef": 0.28, "P": 1.0, "akis": 0.22, "koruma": "Yok (doğal örtü)"},
}

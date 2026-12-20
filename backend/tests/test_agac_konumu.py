"""Haritada tıklanan noktaya ağaç sahiplenme: konum kaydı, doğrulama, listede görünme."""
from app.sunum import parsel_kutusu
from app.deps import depo


def _parsel(istemci, pid):
    return istemci.get(f"/api/parseller/{pid}").json()


def _kutu(pid):
    p = next(x for x in depo.oku()["parseller"] if x["id"] == pid)
    return p, parsel_kutusu(p)


def test_tiklanan_konum_kaydedilir_ve_hemen_listelenir(istemci):
    p, (la0, la1, lo0, lo1) = _kutu("P1")
    konum = {"lat": round(la0 + (la1 - la0) * 0.25, 6), "lng": round(lo0 + (lo1 - lo0) * 0.75, 6)}
    once = istemci.get("/api/durum").json()
    r = istemci.post("/api/agaclar", json={"parsel_id": "P1", "tur_id": "karacam", "isim": "Konumlu",
                                           "konum": konum})
    assert r.status_code == 201, r.text
    agac = r.json()["agac"]
    assert agac["gps"] == konum and agac["konum_kaynagi"] == "harita"
    # 3B ikizdeki yer: doğu yarısı (u büyük) ve güney yarısı (v büyük) — parsel sınırları içinde
    b = p["bounds"]
    orta_u, orta_v = (b["u0"] + b["u1"]) / 2, (b["v0"] + b["v1"]) / 2
    assert orta_u < agac["u"] < b["u1"] and orta_v < agac["v"] < b["v1"]
    # Aynı anda durum yanıtında (harita katmanı buradan çizilir) ve kalan kotada görünür
    sonra = istemci.get("/api/durum").json()
    assert len(sonra["agaclar"]) == len(once["agaclar"]) + 1
    assert sonra["agaclar"][0]["kod"] == agac["kod"] and sonra["agaclar"][0]["gps"] == konum
    assert _parsel(istemci, "P1")["kalan"] == next(x for x in once["parseller"] if x["id"] == "P1")["kalan"] - 1
    # Yaşam kartı da aynı konumu taşır
    assert istemci.get(f"/api/agaclar/{agac['kod']}").json()["gps"] == konum


def test_alan_disindaki_konum_reddedilir_ve_kayit_olusmaz(istemci):
    _, (la0, la1, lo0, lo1) = _kutu("P1")
    sayi = len(istemci.get("/api/agaclar").json())
    r = istemci.post("/api/agaclar", json={"parsel_id": "P1", "tur_id": "karacam", "isim": "Dışarıda",
                                           "konum": {"lat": la1 + 0.01, "lng": lo0}})
    assert r.status_code == 422
    govde = r.json()
    assert "alanının dışında" in govde["hata"] and govde["alanlar"] == ["konum"]
    assert len(istemci.get("/api/agaclar").json()) == sayi  # kota ve kayıt değişmedi


def test_turkiye_disi_konum_dogrulama_hatasi(istemci):
    r = istemci.post("/api/agaclar", json={"parsel_id": "P1", "tur_id": "karacam", "isim": "Uzak",
                                           "konum": {"lat": 51.5, "lng": -0.1}})
    assert r.status_code == 422 and "harita konumu" in r.json()["hata"]


def test_konumsuz_istek_parsel_icine_yerlesir(istemci):
    _, (la0, la1, lo0, lo1) = _kutu("P2")
    agac = istemci.post("/api/agaclar", json={"parsel_id": "P2", "tur_id": "karacam", "isim": "Kurum seçsin"}).json()["agac"]
    assert la0 <= agac["gps"]["lat"] <= la1 and lo0 <= agac["gps"]["lng"] <= lo1
    assert agac["konum_kaynagi"] == "kurum"


def test_il_geneli_aday_alanda_konumlu_sahiplenme(istemci):
    p = next(x for x in depo.oku()["parseller"] if x["il"] == "Antalya")
    la0, la1, lo0, lo1 = parsel_kutusu(p)
    konum = {"lat": (la0 + la1) / 2, "lng": (lo0 + lo1) / 2}
    r = istemci.post("/api/agaclar", json={"parsel_id": p["id"], "tur_id": p["izinli_turler"][0],
                                           "isim": "Akdeniz", "konum": konum})
    assert r.status_code == 201, r.text
    assert r.json()["agac"]["gps"] == {"lat": round(konum["lat"], 6), "lng": round(konum["lng"], 6)}


# --- Seçilen noktanın adresi (ters kodlama) ---
from app.services import adres as adres_servisi

_NOMINATIM_ORNEK = {"address": {"village": "Göktaş", "county": "Eğirdir", "province": "Isparta",
                                "country": "Türkiye", "country_code": "tr"}}


def test_adres_cozumleme_mahalle_koy_ilce_il():
    a = adres_servisi.cozumle(_NOMINATIM_ORNEK)
    assert a["yerlesim"] == "Göktaş köyü" and a["yerlesim_tipi"] == "köy"
    assert a["kisa"] == "Göktaş köyü, Eğirdir, Isparta"
    b = adres_servisi.cozumle({"address": {"road": "Alemdar Caddesi", "suburb": "Cankurtaran Mahallesi",
                                           "city": "İstanbul", "town": "Fatih", "province": "İstanbul",
                                           "country_code": "tr"}})
    assert b["kisa"] == "Cankurtaran Mahallesi, Fatih, İstanbul" and b["yer"] == "Alemdar Caddesi"
    # İlçe yalnız "city" olarak gelirse (il merkezleri) yine ilçe sayılır
    c = adres_servisi.cozumle({"address": {"suburb": "Menderes Mahallesi", "city": "Burdur Merkez",
                                           "province": "Burdur", "country_code": "tr"}})
    assert c["ilce"] == "Burdur Merkez" and c["il"] == "Burdur"
    assert adres_servisi.cozumle({"address": {"country_code": "gr", "village": "X"}}) is None


def test_adres_ucu_parsel_icinde_bilgisi(istemci, monkeypatch):
    monkeypatch.setenv("KOKIZ_CANLI_ADRES", "1")
    cagri = []
    monkeypatch.setattr(adres_servisi, "_ham_getir", lambda lat, lng: cagri.append((lat, lng)) or _NOMINATIM_ORNEK)
    adres_servisi._ONBELLEK.clear()
    _, (la0, la1, lo0, lo1) = _kutu("P1")
    q = {"lat": (la0 + la1) / 2, "lng": (lo0 + lo1) / 2, "parsel_id": "P1"}
    r = istemci.get("/api/konum/adres", params=q).json()
    assert r["adres"]["kisa"] == "Göktaş köyü, Eğirdir, Isparta" and r["parsel"]["icinde"] is True
    istemci.get("/api/konum/adres", params=q)
    assert len(cagri) == 1  # aynı nokta önbellekten
    disarida = istemci.get("/api/konum/adres", params={**q, "lat": la1 + 0.01}).json()
    assert disarida["parsel"]["icinde"] is False
    assert istemci.get("/api/konum/adres", params={"lat": 51.5, "lng": -0.1}).status_code == 422


def test_adres_servisi_kapaliyken_bos_doner(istemci):
    r = istemci.get("/api/konum/adres", params={"lat": 37.86, "lng": 30.87}).json()
    assert r["adres"] is None  # testlerde canlı ters kodlama kapalı; arayüz parselin il/ilçesini gösterir


def test_secilen_adres_agacla_kaydedilir(istemci):
    _, (la0, la1, lo0, lo1) = _kutu("P1")
    govde = {"parsel_id": "P1", "tur_id": "karacam", "isim": "Adresli",
             "konum": {"lat": (la0 + la1) / 2, "lng": (lo0 + lo1) / 2}, "adres": "Göktaş köyü,  Eğirdir, Isparta"}
    agac = istemci.post("/api/agaclar", json=govde).json()["agac"]
    assert agac["konum_adresi"] == "Göktaş köyü, Eğirdir, Isparta"
    assert istemci.get(f"/api/agaclar/{agac['kod']}").json()["konum_adresi"] == "Göktaş köyü, Eğirdir, Isparta"
    # Konum seçilmeden gelen adres yok sayılır (kurumun belirlediği noktaya ait değildir)
    konumsuz = istemci.post("/api/agaclar", json={**govde, "konum": None, "isim": "Adressiz"}).json()["agac"]
    assert konumsuz["konum_adresi"] is None

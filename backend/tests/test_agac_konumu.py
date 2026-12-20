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

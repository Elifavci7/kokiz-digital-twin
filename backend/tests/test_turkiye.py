"""Türkiye geneli ön tarama verisinin bütünlüğü."""
from app import turkiye
from app.services import rusle
from app.sunum import il_ozetleri


def test_81_il_tam_ve_turkiye_icinde():
    iller = turkiye.iller()
    assert sorted(i["plaka"] for i in iller) == list(range(1, 82))
    assert {i["bolge"] for i in iller} == set(turkiye.BOLGELER)
    for i in iller:
        y = i["yamac"]
        assert 35.8 <= y["lat"] <= 42.2 and 25.6 <= y["lng"] <= 44.9, i["ad"]
        assert 50 <= y["rakim"] <= 2300 and 0 < y["egim"] <= 70
        assert 100 < y["yagis_yillik_mm"] < 3500, i["ad"]


def test_aday_parseller_gecerli(db):
    turler = {t["id"]: t for t in db["turler"]}
    adaylar = [p for p in db["parseller"] if p.get("veri_kaynagi") == "on_tarama"]
    assert len({p["il"] for p in adaylar}) == 79  # Isparta ve Burdur dışındaki her ilde en az bir aday
    assert all(sum(p["il"] == il for p in adaylar) <= 5 for il in {p["il"] for p in adaylar})
    adlar = [(p["il"], p["ad"]) for p in adaylar]
    assert len(adlar) == len(set(adlar)), "aynı ilde iki alan aynı adı taşımamalı"
    for p in adaylar:
        assert 250 <= p["R"] <= 4500
        assert len(p["izinli_turler"]) >= 2, p["il"]
        for t in p["izinli_turler"]:
            assert turler[t]["yerli"] and turler[t]["rakim_min"] <= p["rakim"] <= turler[t]["rakim_max"], (p["il"], t)
        assert p["kalan"] <= p["kota"]


def test_il_oncelik_listesi(db):
    liste = il_ozetleri(db)
    assert [x["oncelik"] for x in liste] == list(range(1, 82))
    assert all(a["A"] >= b["A"] for a, b in zip(liste, liste[1:]))
    burdur = next(x for x in liste if x["ad"] == "Burdur")
    assert burdur["pilot"] and burdur["oncelikli_parsel"] == "P2"
    for x in liste:
        p = next(q for q in db["parseller"] if q["id"] == x["oncelikli_parsel"])
        assert rusle.toprak_kaybi(p, 0)["A"] == x["A"]


def test_r_kalibrasyonu():
    isparta = turkiye.il_bilgisi("Isparta")
    assert abs(turkiye.r_faktoru(isparta["yamac"]["yagis_yillik_mm"]) - 620) <= 10

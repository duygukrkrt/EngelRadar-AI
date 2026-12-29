from urllib.parse import parse_qs, urlsplit

import pytest

from engelradar import gonder
from engelradar.dilekce import dilekce_yaz, dilekceyi_doldur

DILEKCE = dilekce_yaz("ENG-1", "29.12.2026", "Test & Sok. #5", "Çukur", "Ad Soyad:\nAdres:\nyok", 4)


def test_dilekce_doldurulur():
    metin = dilekceyi_doldur(DILEKCE, "Ayşe Işık", "Ev 1", "Kastamonu Belediyesi", (41.4, 33.8))
    assert "KASTAMONU BELEDİYE BAŞKANLIĞI" in metin
    assert "Ad Soyad: Ayşe Işık\nAdres: Ev 1\n" in metin and "İmza:" not in metin
    assert "AÇIKLAMA: Ad Soyad:\nAdres:\nyok" in metin  # Kullanıcının kendi metni değişmez.
    assert metin.endswith("?q=41.40000,33.80000")
    assert dilekceyi_doldur(DILEKCE) == DILEKCE
    assert "Adres: Ev 1\nİmza:\n" in dilekceyi_doldur(DILEKCE, "Ayşe", "Ev 1", imza_yeri=True)


def test_linkler_metni_eksiksiz_tasir():
    wa = urlsplit(gonder.whatsapp_linki("903661530000", DILEKCE))
    assert (wa.netloc, wa.path) == ("wa.me", "/903661530000")
    assert parse_qs(wa.query)["text"] == [DILEKCE]
    gmail = parse_qs(urlsplit(gonder.gmail_linki("a@b.bel.tr", "Konu & 1", DILEKCE)).query)
    assert (gmail["to"], gmail["su"], gmail["body"]) == (["a@b.bel.tr"], ["Konu & 1"], [DILEKCE])
    mailto = urlsplit(gonder.mailto_linki("a@b.bel.tr", "Konu", "bir\niki"))
    assert mailto.path == "a@b.bel.tr" and parse_qs(mailto.query)["body"] == ["bir\r\niki"]
    assert gonder.mailto_linki("a@b.bel.tr", "Konu", "ş" * 1000) is None


@pytest.mark.parametrize("adres, sonuc", [
    ("bilgi@ornek.bel.tr", True), ("", False), ("a@b", False), ("a@b.tr?cc=x@y.tr", False), ("a b@c.tr", False)])
def test_eposta(adres, sonuc):
    assert gonder.eposta_gecerli(adres) is sonuc


def test_yakin_belediye():
    assert gonder.yakin_belediye((41.42847, 33.77055)).ad == "Kastamonu Belediyesi"
    assert gonder.yakin_belediye((41.0153, 34.0401)) is None  # Tosya'nın kendi belediyesi var.
    assert gonder.yakin_belediye(None) is None

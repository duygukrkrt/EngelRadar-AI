from urllib.parse import parse_qs, urlsplit

import pytest

from engelradar import gonder
from engelradar.dilekce import dilekce_yaz, dilekceyi_doldur

DILEKCE = dilekce_yaz("ENG-1", "29.12.2026", "Test & Sok. #5", "Çukur", "Ad Soyad:\nAdres:\nyok", 4)


@pytest.mark.parametrize("dilekce", [DILEKCE, DILEKCE.replace("İletişim:", "Adres:")])
def test_dilekce_doldurulur(dilekce):
    metin = dilekceyi_doldur(dilekce, "Ayşe Işık", "a@b.co", "Kastamonu Belediyesi", (41.4, 33.8))
    assert "KASTAMONU BELEDİYE BAŞKANLIĞI" in metin
    assert "Ad Soyad: Ayşe Işık\nİletişim: a@b.co\n" in metin and "İmza:" not in metin
    assert "AÇIKLAMA: Ad Soyad:\nAdres:\nyok" in metin  # Kullanıcının kendi metni değişmez.
    assert metin.endswith("?q=41.40000,33.80000")
    assert "İletişim: a@b.co\nİmza:\n" in dilekceyi_doldur(dilekce, "Ayşe", "a@b.co", imza_yeri=True)


def test_linkler_metni_eksiksiz_tasir():
    wa = urlsplit(gonder.whatsapp_linki("903661530000", DILEKCE))
    assert (wa.netloc, wa.path) == ("wa.me", "/903661530000")
    assert parse_qs(wa.query)["text"] == [DILEKCE]


@pytest.mark.parametrize("adres, sonuc", [
    ("bilgi@ornek.bel.tr", True), ("", False), ("a@b", False), ("a@b.tr?cc=x@y.tr", False), ("a b@c.tr", False)])
def test_eposta(adres, sonuc):
    assert gonder.eposta_gecerli(adres) is sonuc


def test_yakin_belediye():
    assert gonder.yakin_belediye((41.42847, 33.77055)).ad == "Kastamonu Belediyesi"
    assert gonder.yakin_belediye((41.0153, 34.0401)) is None  # Tosya'nın kendi belediyesi var.
    assert gonder.yakin_belediye(None) is None

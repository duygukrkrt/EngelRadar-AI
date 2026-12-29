"""Uygulamayı kullanıcı gibi baştan sona dener."""

from pathlib import Path

import pytest
from conftest import resim
from streamlit.testing.v1 import AppTest

import engelradar.analiz
from engelradar.analiz import Analiz
from engelradar.kayit import Kayitlar
from engelradar.uyelik import Uyeler, UyelikHatasi

UYGULAMA = str(Path(__file__).parent.parent / "app04.py")


def ac(sayfa=None):
    at = AppTest.from_file(UYGULAMA, default_timeout=30).run()
    if sayfa:
        at.sidebar.radio[0].set_value(next(s for s in at.sidebar.radio[0].options if sayfa in s)).run()
    assert not at.exception
    return at


def dugme(at, ad):
    return next(b for b in at.button if ad in b.label)


def alan(at, etiket):
    return next(a for a in at.text_input if etiket in a.label)


def uye_ac():
    uyeler = Uyeler(Kayitlar())
    try:
        return uyeler.uye_ol("Ayşe", "Işık", "ayse@ornek.com", "", "uzun-sifre-1")
    except UyelikHatasi:
        return uyeler.giris("ayse@ornek.com", "uzun-sifre-1")


def analize_gonder(konum="Test Sok.", foto=None, nokta=None, at=None, uye=None):
    if at is None:
        at = ac()
        at.session_state["kullanici_id"] = uye or uye_ac()
        at.run()
    if nokta:
        at.session_state["nokta"] = nokta
    at.file_uploader[0].upload("a.png", foto or resim(), "image/png")
    alan(at, "Konum").set_value(konum)
    dugme(at, "Analiz Et").click().run()
    assert not at.exception
    return at


def test_bildirim_onaylanir_kaydedilir_ve_panelde_gorunur(monkeypatch):
    monkeypatch.setattr(engelradar.analiz, "analiz_et", lambda foto: Analiz(
        sorun_var=True, sorun="<b>Çukur</b>", aciklama="Yol çökmüş", risk=2))
    at = analize_gonder()
    assert len(Kayitlar().listele()) == 3  # Onaydan önce kayıt oluşmaz.
    at.slider[0].set_value(5)
    dugme(at, "Bildirimi Kaydet").click().run()
    kayit = Kayitlar().listele()[0]
    assert (kayit["sorun"], kayit["risk"]) == ("<b>Çukur</b>", 5)
    assert kayit["no"] in at.success[0].value
    assert "gönderen e-posta hesabı henüz tanımlı değil" in at.info[0].value or "adresi henüz" in at.info[0].value

    panel = ac("Belediye")
    tablo = " ".join(h.proto.body for h in panel.get("html"))
    assert "&lt;b&gt;Çukur" in tablo and "<b>Çukur</b>" not in tablo.replace("<b>&lt;", "")
    dugme(panel, "Çözüldü").click().run()
    assert not panel.exception

    takip = ac("Takibi")
    takip.text_input[0].set_value(kayit["no"].lower()).run()
    assert "Çözüldü" in " ".join(h.proto.body for h in takip.get("html"))


def test_analiz_yoksa_kullanici_kendisi_yazar():
    at = analize_gonder()
    assert "kendiniz yazabilirsiniz" in at.warning[0].value
    dugme(at, "Bildirimi Kaydet").click().run()
    assert len(Kayitlar().listele()) == 3  # Boş sorun kaydedilmez.
    alan(at, "Sorun").set_value("Kapalı rampa")
    dugme(at, "Bildirimi Kaydet").click().run()
    assert Kayitlar().listele()[0]["sorun"] == "Kapalı rampa"


def test_haritada_secilen_nokta_adres_yerine_gecer():
    at = analize_gonder(konum="", nokta=(41.42847, 33.77055))
    alan(at, "Sorun").set_value("Çöp birikmesi")
    dugme(at, "Bildirimi Kaydet").click().run()
    kayit = Kayitlar().listele()[0]
    assert (kayit["enlem"], kayit["boylam"]) == (41.42847, 33.77055)
    assert "(41.42847, 33.77055)" in kayit["konum"] and kayit["konum"] in kayit["dilekce"]


@pytest.mark.parametrize("konum, foto, uyari", [
    ("   ", None, "Lütfen adresi yazın veya haritada bir nokta seçin."),
    ("Test", b"bozuk", "Lütfen bir fotoğraf yükleyin."),
    ("", b"bozuk", "Lütfen bir fotoğraf yükleyin ve adresi yazın veya haritada bir nokta seçin."),
])
def test_uyari_yalnizca_eksik_olani_soyler(konum, foto, uyari):
    at = analize_gonder(konum, foto)
    assert at.warning[0].value == uyari
    assert not at.slider


def test_panel_sifresi(monkeypatch):
    assert "şifresi tanımlı değil" in ac("Belediye").warning[0].value
    monkeypatch.setenv("ENGELRADAR_PANEL_SIFRESI", "gizli-ş")
    at = ac("Belediye")
    assert not at.selectbox
    at.text_input[0].set_value("yanlış")
    dugme(at, "Giriş").click().run()
    assert at.error and not at.selectbox
    at.text_input[0].set_value("gizli-ş")
    dugme(at, "Giriş").click().run()
    assert at.selectbox


def test_ornekler_silinince_panel_bos_acilir():
    at = ac("Belediye")
    dugme(at, "Örnek").click().run()
    assert not at.exception and "Henüz bildirim yok" in at.info[0].value


def test_giris_yapmadan_bildirim_yapilamaz():
    at = ac()
    assert not at.file_uploader
    alan(at, "E-posta veya telefon").set_value("ayse@ornek.com")
    uye_ac()
    next(a for a in at.text_input if a.label == "Şifre").set_value("uzun-sifre-1")
    dugme(at, "Giriş Yap").click().run()
    assert at.file_uploader and not at.exception

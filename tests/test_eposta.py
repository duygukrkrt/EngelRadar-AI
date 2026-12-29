import dataclasses
import smtplib

import pytest
from test_uygulama import alan, analize_gonder, dugme

from engelradar import ayar, eposta, gonder
from engelradar.kayit import Kayitlar
from engelradar.uyelik import Uyeler

NOKTA = (41.4, 33.78)
BELEDIYE_ADRESI = "belediye@ornek.bel.tr"


class Sunucu:
    """Sahte e-posta sunucusu. İletileri toplar, istenirse hata verir."""
    iletiler, gonderim_hatasi, giris_hatasi = [], None, None

    def __init__(self, *_, **__):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def login(self, *_):
        if self.giris_hatasi:
            raise self.giris_hatasi

    def send_message(self, ileti):
        if self.gonderim_hatasi:
            raise self.gonderim_hatasi
        self.iletiler.append(ileti)


@pytest.fixture
def kutu(monkeypatch):
    monkeypatch.setattr(Sunucu, "iletiler", [])
    monkeypatch.setattr(smtplib, "SMTP_SSL", Sunucu)
    monkeypatch.setenv("ENGELRADAR_EPOSTA", "gonderen@ornek.com")
    monkeypatch.setenv("ENGELRADAR_EPOSTA_SIFRESI", "x" * 16)
    monkeypatch.setenv("ENGELRADAR_TEST_ALICI", "test@ornek.com")
    return Sunucu.iletiler


@pytest.fixture
def gercek(monkeypatch):
    monkeypatch.setenv("ENGELRADAR_GERCEK_GONDERIM", "evet")
    monkeypatch.setattr(gonder, "BELEDIYELER", tuple(
        dataclasses.replace(b, eposta=BELEDIYE_ADRESI) for b in gonder.BELEDIYELER))


def bildir(nokta=NOKTA, **bilgi):
    at = analize_gonder(nokta=nokta)
    alan(at, "Sorun").set_value("Çukur")
    for etiket, deger in bilgi.items():
        alan(at, etiket).set_value(deger)
    dugme(at, "Kaydet").click().run()
    assert not at.exception
    return at


KISI = {"Adınız": "Ayşe Işık", "Kendi": "Ev Sok. 1", "Cevap": "ayse@ornek.com"}


def test_test_modunda_belediyeye_gitmez(kutu, gercek, monkeypatch):
    monkeypatch.setenv("ENGELRADAR_GERCEK_GONDERIM", "")
    at = bildir(**KISI)
    assert [i["To"] for i in kutu] == ["test@ornek.com"]
    assert kutu[0]["Subject"].startswith("[TEST]")
    assert any("Belediyeye bir şey gitmedi" in i.value for i in at.info)
    assert not any("gönderildi" in s.value for s in at.success)


def test_gercek_modda_tek_dokunusla_belediyeye_gider(kutu, gercek):
    at = bildir(**KISI)
    ileti, = kutu
    assert (ileti["To"], ileti["Reply-To"]) == (BELEDIYE_ADRESI, "ayse@ornek.com")
    metin = ileti.get_body().get_content()
    assert "KASTAMONU BELEDİYE BAŞKANLIĞI" in metin and "Ad Soyad: Ayşe Işık" in metin
    ek, = ileti.iter_attachments()
    kayit = Kayitlar().listele()[0]
    assert ek.get_content() == Kayitlar().foto(kayit["no"])
    assert any("e-postayla gönderildi" in s.value for s in at.success)
    assert not any("Gönder" in b.label for b in at.button)
    assert Kayitlar().gonderim_ayir(kayit["no"], "x", True) is None  # Aynı dilekçe ikinci kez gitmez.
    assert "Ayşe" not in str(kayit)


def test_uyenin_adresi_bir_kez_sorulur(kutu, gercek):
    uyeler = Uyeler(Kayitlar())
    uye = uyeler.uye_ol("Ali", "Can", "", "05321234567", "uzun-sifre-1")
    for ilk in (True, False):
        at = analize_gonder(nokta=NOKTA, uye=uye)
        alan(at, "Sorun").set_value("Çukur")
        etiketler = [a.label for a in at.text_input]
        assert not any("Adınız" in e for e in etiketler)
        assert any("Kendi" in e for e in etiketler) == ilk
        if ilk:
            alan(at, "Kendi").set_value("Ev 5")
        dugme(at, "Kaydet").click().run()
    assert uyeler.bul(uye)["adres"] == "Ev 5"
    assert "Ad Soyad: Ali Can\nAdres: Ev 5\nİletişim: +905321234567" in (
        kutu[1].get_body().get_content().replace("\r", ""))


def test_gonderilemezse_bildirim_kalir_ve_yeniden_denenir(kutu, gercek, monkeypatch):
    monkeypatch.setattr(Sunucu, "gonderim_hatasi", smtplib.SMTPServerDisconnected("x"))
    at = bildir(**KISI)
    assert len(Kayitlar().listele()) == 4
    assert any("gönderilemedi" in w.value for w in at.warning) and not kutu
    monkeypatch.setattr(Sunucu, "gonderim_hatasi", None)
    dugme(at, "Gönder").click().run()
    assert len(kutu) == 1 and not at.warning


def test_adsiz_gonderilmez(kutu):
    at = bildir()
    assert any("adınızı ve adresinizi" in w.value for w in at.warning)
    assert not kutu and len(Kayitlar().listele()) == 3


def test_adresi_bilinmeyen_belediyeye_gonderilmez(kutu, monkeypatch):
    at = bildir(nokta=(39.9, 32.8))
    assert any("henüz uygulamada yok" in i.value for i in at.info) and not kutu
    monkeypatch.setenv("ENGELRADAR_GERCEK_GONDERIM", "evet")
    belediye = gonder.BELEDIYELER[0]
    with pytest.raises(eposta.GonderimHatasi, match="doğrulanmış"):
        eposta.dilekce_gonder(dataclasses.replace(belediye, eposta=""), "k", "m")


def test_gunluk_sinir(monkeypatch):
    monkeypatch.setattr("engelradar.kayit.GUNLUK_GONDERIM", 1)
    k = Kayitlar()
    assert k.gonderim_ayir("ENG-482910", "x", False)
    assert k.gonderim_ayir("ENG-829102", "x", False) is None


@pytest.mark.parametrize("hata, beklenen", [
    (None, "Hesap çalışıyor"),
    (smtplib.SMTPAuthenticationError(535, b"x"), "uygulama şifresi kabul edilmedi")])
def test_kurulum(kutu, monkeypatch, capsys, hata, beklenen):
    monkeypatch.setattr(Sunucu, "giris_hatasi", hata)
    cevaplar = iter(["gonderen@ornek.com", ""])
    monkeypatch.setattr("builtins.input", lambda _: next(cevaplar))
    monkeypatch.setattr(eposta.getpass, "getpass", lambda _: "abcd efgh\u00a0ijkl mnop")
    eposta.main()
    cikti = capsys.readouterr().out
    assert beklenen in cikti and "abcdefgh" not in cikti
    assert "ENGELRADAR_EPOSTA_SIFRESI=abcdefghijklmnop" in ayar.DOSYA.read_text(encoding="utf-8")

import pytest

from engelradar import analiz, ayar

ANAHTAR = "AQ.deneme-anahtari-1234567890"


def test_env_dosyasi_okunur_ve_ortam_degiskeni_once_gelir(monkeypatch):
    ayar.DOSYA.write_text('GEMINI_API_KEY = "dosyadan"\n', encoding="utf-8-sig")
    assert ayar.ayar_oku("GEMINI_API_KEY") == "dosyadan"
    monkeypatch.setenv("GEMINI_API_KEY", " 'ortamdan' ")
    assert ayar.ayar_oku("GEMINI_API_KEY") == "ortamdan"
    assert ayar.ayar_oku("OLMAYAN") == ""


def test_yazmak_diger_ayarlari_korur():
    ayar.ayar_yaz("ENGELRADAR_PANEL_SIFRESI", "şifre")
    ayar.ayar_yaz("GEMINI_API_KEY", "eski")
    ayar.ayar_yaz("GEMINI_API_KEY", "yeni")
    assert ayar.DOSYA.read_text(encoding="utf-8").splitlines() == [
        "ENGELRADAR_PANEL_SIFRESI=şifre", "GEMINI_API_KEY=yeni"]


@pytest.mark.parametrize("hata, beklenen", [
    (None, "Anahtar çalışıyor"), (analiz.AnalizHatasi("Neden bu."), "Neden bu.")])
def test_kurulum_anahtari_kaydeder_dener_ve_gostermez(monkeypatch, capsys, hata, beklenen):
    def dene(anahtar):
        assert anahtar == ANAHTAR
        if hata:
            raise hata
    monkeypatch.setattr(ayar.getpass, "getpass", lambda _: f"\x16{ANAHTAR}\r")
    monkeypatch.setattr(analiz, "baglantiyi_dene", dene)
    monkeypatch.setattr(ayar, "dogrudan_dene", lambda _: (401, "NEDEN_KODU"))
    ayar.main()
    cikti = capsys.readouterr().out
    assert beklenen in cikti and ANAHTAR not in cikti
    assert ("NEDEN_KODU" in cikti) == bool(hata)
    assert ayar.ayar_oku("GEMINI_API_KEY") == ANAHTAR


@pytest.mark.parametrize("girilen", ["", "anahtarın", "kısa", ANAHTAR * 2])
def test_anahtara_benzemeyen_kaydedilmez(monkeypatch, girilen):
    monkeypatch.setattr(ayar.getpass, "getpass", lambda _: girilen)
    assert ayar.main() == 1
    assert not ayar.DOSYA.exists()

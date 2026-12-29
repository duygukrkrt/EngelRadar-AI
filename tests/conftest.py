import io

import pytest
from PIL import ExifTags, Image


def resim(bicim="PNG", boyut=(60, 40), gps=None):
    exif = Image.Exif()
    if gps:
        exif[ExifTags.IFD.GPSInfo] = gps
    cikti = io.BytesIO()
    Image.new("RGB", boyut, "gray").save(cikti, bicim, exif=exif)
    return cikti.getvalue()


def _ag_yok(*_, **__):
    raise AssertionError("Test gerçek e-posta sunucusuna bağlanmaya çalıştı")


@pytest.fixture(autouse=True)
def yalitilmis_ortam(tmp_path, monkeypatch):
    """Testler gerçek veritabanına, anahtara, şifreye veya adres servisine dokunmaz."""
    monkeypatch.setenv("ENGELRADAR_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr("engelradar.ayar.DOSYA", tmp_path / ".env")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    for ad in ("PANEL_SIFRESI", "EPOSTA", "EPOSTA_SIFRESI", "TEST_ALICI", "GERCEK_GONDERIM", "SMTP_SUNUCU"):
        monkeypatch.delenv(f"ENGELRADAR_{ad}", raising=False)
    monkeypatch.setattr("smtplib.SMTP_SSL", _ag_yok)
    monkeypatch.setenv("ENGELRADAR_ADRES_URL", "")


@pytest.fixture(autouse=True)
def cerezsiz(monkeypatch):
    """Test ortamında tarayıcı yoktur, çerezler boş başlar."""
    monkeypatch.setattr("streamlit.runtime.context.ContextProxy.cookies", {})

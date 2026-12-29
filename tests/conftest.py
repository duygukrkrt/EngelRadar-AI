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


@pytest.fixture(autouse=True)
def yalitilmis_ortam(tmp_path, monkeypatch):
    """Testler gerçek veritabanına, anahtara, şifreye veya adres servisine dokunmaz."""
    monkeypatch.setenv("ENGELRADAR_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr("engelradar.ayar.DOSYA", tmp_path / ".env")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("ENGELRADAR_PANEL_SIFRESI", raising=False)
    monkeypatch.setenv("ENGELRADAR_ADRES_URL", "")

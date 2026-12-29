"""Yüklenen fotoğrafı doğrular, küçültür ve varsa içindeki konumu okur."""

import io
import math

from PIL import ExifTags, Image, ImageOps

EN_UZUN_KENAR = 1600


def fotograf_hazirla(veri):
    """(JPEG baytları, (enlem, boylam) veya None) döndürür. Okunamayan dosyada ValueError verir.

    Yeniden kaydedilen JPEG, telefonun eklediği gizli bilgileri (konum, cihaz) taşımaz.
    """
    try:
        with Image.open(io.BytesIO(veri)) as resim:
            nokta = _gps_oku(resim)
            resim = ImageOps.exif_transpose(resim).convert("RGB")
            resim.thumbnail((EN_UZUN_KENAR, EN_UZUN_KENAR))
            cikti = io.BytesIO()
            resim.save(cikti, "JPEG", quality=85)
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as hata:
        raise ValueError("Fotoğraf okunamadı") from hata
    return cikti.getvalue(), nokta


def _gps_oku(resim):
    try:
        gps = resim.getexif().get_ifd(ExifTags.IFD.GPSInfo)
        enlem = _dereceye_cevir(gps[ExifTags.GPS.GPSLatitude])
        boylam = _dereceye_cevir(gps[ExifTags.GPS.GPSLongitude])
        if gps.get(ExifTags.GPS.GPSLatitudeRef) == "S":
            enlem = -enlem
        if gps.get(ExifTags.GPS.GPSLongitudeRef) == "W":
            boylam = -boylam
    except (KeyError, TypeError, ValueError, ArithmeticError, OSError, SyntaxError):
        # Bozuk konum bilgisi fotoğrafı reddetmek için sebep değil.
        return None
    if not (math.isfinite(enlem) and math.isfinite(boylam)):
        return None
    if (enlem, boylam) == (0, 0) or abs(enlem) > 90 or abs(boylam) > 180:
        return None
    return enlem, boylam


def _dereceye_cevir(deger):
    derece, dakika, saniye = (float(d) for d in deger)
    return derece + dakika / 60 + saniye / 3600

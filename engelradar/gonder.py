"""Konumdan belediyeyi bulur ve belediyelerin iletişim bilgilerini tutar."""

import math
import re
from dataclasses import dataclass
from urllib.parse import quote


@dataclass(frozen=True)
class Belediye:
    ad: str
    merkez: tuple
    whatsapp: str
    iletisim: str
    eposta: str = ""  # Resmi siteden doğrulanmadan yazma. Boşken gerçek gönderim yapılmaz.


# Yeni belediye eklerken bilgiyi belediyenin kendi duyurusundan al, tahmin etme.
BELEDIYELER = (
    # Belediyenin Şubat 2025 açıklaması: "WhatsApp hattımız (0 366 153 00 00)"
    # https://www.kastamonugundemgazetesi.com/kastamonu-belediyesi-cozum-merkezini-guclendirdi/80396
    # https://kentportal.com.tr/kastamonu-belediyesinden-cozum-odakli-hizmet/2778/
    Belediye("Kastamonu Belediyesi", (41.3887, 33.7827), "903661530000",
             "https://www.kastamonu.bel.tr/iletisim/"),
)


def yakin_belediye(nokta, en_cok_km=10):
    """Noktaya yakın kayıtlı belediyeyi döndürür. İlçelerin belediyesi ayrı olduğu için sınır dardır."""
    if not nokta:
        return None

    def km(b):
        boylam = (nokta[1] - b.merkez[1]) * math.cos(math.radians(nokta[0]))
        return 111 * math.hypot(nokta[0] - b.merkez[0], boylam)
    en_yakin = min(BELEDIYELER, key=km)
    return en_yakin if km(en_yakin) <= en_cok_km else None


def eposta_gecerli(adres):
    return bool(re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", adres, re.ASCII))


def whatsapp_linki(numara, metin):
    return f"https://wa.me/{numara}?text={quote(metin, safe='')}"


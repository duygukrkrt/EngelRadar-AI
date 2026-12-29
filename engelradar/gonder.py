"""Dilekçeyi kullanıcının kendi WhatsApp veya e-posta hesabında hazır açan bağlantılar.

Uygulama hiçbir şey göndermez. Son düğmeye kullanıcı basar.
"""

import math
import re
from dataclasses import dataclass
from urllib.parse import quote

# Windows, bundan uzun mailto bağlantılarını kesebiliyor.
EN_UZUN_MAILTO = 1900


@dataclass(frozen=True)
class Belediye:
    ad: str
    merkez: tuple
    whatsapp: str
    iletisim: str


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


def gmail_linki(alici, konu, metin):
    return ("https://mail.google.com/mail/?view=cm&fs=1"
            f"&to={quote(alici, safe='')}&su={quote(konu, safe='')}&body={quote(metin, safe='')}")


def mailto_linki(alici, konu, metin):
    """Çok uzun olursa None döner, çünkü dilekçenin sonu kesilebilir."""
    metin = metin.replace("\n", "\r\n")
    link = f"mailto:{quote(alici, safe='@')}?subject={quote(konu, safe='')}&body={quote(metin, safe='')}"
    return link if len(link) <= EN_UZUN_MAILTO else None

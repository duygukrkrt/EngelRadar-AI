"""Bildirimden dilekçe metni üretir."""

import re


def dilekce_yaz(takip_no, tarih, konum, sorun, aciklama, risk):
    ayrinti = f"\nAÇIKLAMA: {aciklama}" if aciklama else ""
    return f"""T.C.
BELEDİYE BAŞKANLIĞI
Fen İşleri ve Zabıta Müdürlüğü'ne,

Konu: Kamusal Alan / Altyapı Arıza ve Risk Bildirimi hk.
Tarih: {tarih}

Aşağıda konumu belirtilen bölgede yaya güvenliğini ve erişilebilirliği olumsuz etkileyen bir aksaklık tespit edilmiştir.

BÖLGE / KONUM: {konum}
TESPİT EDİLEN SORUN: {sorun} (Risk Skoru: {risk}/5){ayrinti}

İlgili lokasyonda gerekli teknik incelemenin aciliyetle yapılarak saha ekiplerinizce çalışmaların başlatılmasını arz ederim.

Saygılarımla,

Ad Soyad:
İletişim:
İmza:

Bildirim Takip Numarası: {takip_no}"""


# İlk sürümlerde kaydedilen dilekçelerde "İletişim" yerine "Adres" satırı vardır.
IMZA_ALANI = re.compile(r"\n\nAd Soyad:\n(?:Adres|İletişim):\nİmza:\n")


def dilekceyi_doldur(dilekce, ad, iletisim, belediye="", nokta=None, imza_yeri=False):
    """Kayıtlı metne gönderenin bilgilerini, belediye adını ve harita bağlantısını ekler."""
    if belediye:
        makam = belediye.removesuffix(" Belediyesi").replace("i", "İ").upper()
        dilekce = dilekce.replace("BELEDİYE BAŞKANLIĞI", f"{makam} BELEDİYE BAŞKANLIĞI", 1)
    if alanlar := list(IMZA_ALANI.finditer(dilekce)):
        son = alanlar[-1]
        imza = "İmza:\n" if imza_yeri else ""
        dilekce = (f"{dilekce[:son.start()]}\n\nAd Soyad: {ad}\nİletişim: {iletisim}\n{imza}"
                   f"{dilekce[son.end():]}")
    if nokta:
        dilekce += f"\nHarita: https://www.google.com/maps?q={nokta[0]:.5f},{nokta[1]:.5f}"
    return dilekce

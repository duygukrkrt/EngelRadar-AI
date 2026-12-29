"""Bildirimden dilekçe metni üretir."""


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
Adres:
İmza:

Bildirim Takip Numarası: {takip_no}"""


IMZA_ALANI = "\n\nAd Soyad:\nAdres:\nİmza:\n"


def dilekceyi_doldur(dilekce, ad="", adres="", belediye="", nokta=None, imza_yeri=False, iletisim=""):
    """Kayıtlı metne gönderenin bilgilerini, belediye adını ve harita bağlantısını ekler."""
    if belediye:
        makam = belediye.removesuffix(" Belediyesi").replace("i", "İ").upper()
        dilekce = dilekce.replace("BELEDİYE BAŞKANLIĞI", f"{makam} BELEDİYE BAŞKANLIĞI", 1)
    if ad and adres:
        imza = "İmza:\n" if imza_yeri else ""
        cevap = f"İletişim: {iletisim}\n" if iletisim else ""
        bas, _, son = dilekce.rpartition(IMZA_ALANI)
        dilekce = f"{bas}\n\nAd Soyad: {ad}\nAdres: {adres}\n{cevap}{imza}{son}"
    if nokta:
        dilekce += f"\nHarita: https://www.google.com/maps?q={nokta[0]:.5f},{nokta[1]:.5f}"
    return dilekce

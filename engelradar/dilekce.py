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

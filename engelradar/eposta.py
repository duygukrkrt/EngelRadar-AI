"""Dilekçeyi uygulamanın kendi e-posta hesabından gönderir.

Hesabı bir kez kaydetmek için: python -m engelradar.eposta

Güvenlik için varsayılan durum testtir: e-postalar belediyeye değil test adresine gider.
Gerçek gönderim ancak .env dosyasına ENGELRADAR_GERCEK_GONDERIM=evet yazılınca başlar.
"""

import getpass
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from .ayar import ayar_oku, ayar_yaz
from .gonder import eposta_gecerli

ZAMAN_ASIMI = 30


class GonderimHatasi(Exception):
    """Kullanıcıya gösterilebilecek açıklamayı taşır."""


def hesap_hazir():
    return bool(ayar_oku("ENGELRADAR_EPOSTA") and ayar_oku("ENGELRADAR_EPOSTA_SIFRESI"))


def gercek_mi():
    return ayar_oku("ENGELRADAR_GERCEK_GONDERIM").lower() == "evet"


def engel(belediye):
    """Gönderim yapılamıyorsa nedenini, yapılabiliyorsa None döndürür."""
    if not belediye:
        return "Bu konumdaki belediyenin doğrulanmış e-posta adresi henüz uygulamada yok."
    if not hesap_hazir():
        return "Uygulamanın gönderen e-posta hesabı henüz tanımlı değil."
    if gercek_mi() and not belediye.eposta:
        return f"{belediye.ad} için doğrulanmış e-posta adresi henüz uygulamada yok."
    return None


def dilekce_gonder(belediye, konu, metin, foto=None, dosya_adi="foto.jpg", yanit=""):
    """E-postayı gönderir. Test modunda alıcı her zaman test adresidir."""
    if neden := engel(belediye):
        raise GonderimHatasi(neden)
    hesap = ayar_oku("ENGELRADAR_EPOSTA")
    if gercek_mi():
        alici = belediye.eposta
    else:
        alici = ayar_oku("ENGELRADAR_TEST_ALICI") or hesap
        konu = f"[TEST] {konu}"
        metin = f"TEST: Bu e-posta {belediye.ad} yerine test adresine gönderildi.\n\n{metin}"
    ileti = EmailMessage()
    ileti["From"] = formataddr(("EngelRadar AI", hesap))
    ileti["To"] = alici
    ileti["Subject"] = " ".join(konu.split())
    ileti["Message-ID"] = make_msgid(domain=hesap.rpartition("@")[2])
    if eposta_gecerli(yanit):
        ileti["Reply-To"] = yanit
    ileti.set_content(metin)
    if foto:
        ileti.add_attachment(foto, maintype="image", subtype="jpeg", filename=dosya_adi)
    try:
        with smtplib.SMTP_SSL(ayar_oku("ENGELRADAR_SMTP_SUNUCU") or "smtp.gmail.com", 465,
                              timeout=ZAMAN_ASIMI, context=ssl.create_default_context()) as sunucu:
            sunucu.login(hesap, ayar_oku("ENGELRADAR_EPOSTA_SIFRESI"))
            sunucu.send_message(ileti)
    except (smtplib.SMTPException, OSError) as hata:
        print(f"E-posta gönderilemedi: {type(hata).__name__} {getattr(hata, 'smtp_code', '')}", flush=True)
        raise GonderimHatasi(_neden(hata)) from hata


def _neden(hata):
    if isinstance(hata, smtplib.SMTPAuthenticationError):
        return "Gönderen e-posta hesabının uygulama şifresi kabul edilmedi."
    if isinstance(hata, smtplib.SMTPRecipientsRefused):
        return "Alıcı e-posta adresi kabul edilmedi."
    if isinstance(hata, smtplib.SMTPException):
        return "E-posta sunucusu iletiyi kabul etmedi. Daha sonra yeniden deneyin."
    return "E-posta sunucusuna bağlanılamadı. İnternet bağlantınızı kontrol edin."


def main():
    print("Dilekçeleri gönderecek Gmail hesabı. Kişisel hesabınız yerine ayrı bir hesap açın.")
    hesap = input("Gmail adresi: ").strip()
    if not eposta_gecerli(hesap):
        print("Bu bir e-posta adresine benzemiyor, hiçbir şey kaydedilmedi.")
        return 1
    print("Uygulama şifresi: https://myaccount.google.com/apppasswords")
    print("Gmail şifrenizi değil, oradaki 16 harfli şifreyi yapıştırın. Ekranda görünmez.")
    sifre = "".join(h for h in getpass.getpass("Uygulama şifresi: ") if h.isalnum())
    if len(sifre) != 16 or not sifre.isascii():
        print("Uygulama şifresi 16 harf olmalı, hiçbir şey kaydedilmedi. Komutu yeniden çalıştırın.")
        return 1
    alici = input("Test e-postaları hangi adrese gelsin? (boş bırakırsanız aynı adrese): ").strip() or hesap
    if not eposta_gecerli(alici):
        print("Test adresi geçerli görünmüyor, hiçbir şey kaydedilmedi.")
        return 1
    for ad, deger in [("ENGELRADAR_EPOSTA", hesap), ("ENGELRADAR_EPOSTA_SIFRESI", sifre),
                      ("ENGELRADAR_TEST_ALICI", alici)]:
        ayar_yaz(ad, deger)
    print("Kaydedildi. Hesap deneniyor...")
    try:
        with smtplib.SMTP_SSL(ayar_oku("ENGELRADAR_SMTP_SUNUCU") or "smtp.gmail.com", 465,
                              timeout=ZAMAN_ASIMI, context=ssl.create_default_context()) as sunucu:
            sunucu.login(hesap, sifre)
    except (smtplib.SMTPException, OSError) as hata:
        print(f"SONUÇ: Çalışmadı. {_neden(hata)}")
        return 1
    print("SONUÇ: Hesap çalışıyor. Gönderimler "
          + ("GERÇEK, belediyeye gider." if gercek_mi() else "test modunda, yalnızca test adresine gider."))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

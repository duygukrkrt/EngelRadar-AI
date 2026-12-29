"""Ayarları ortam değişkeninden veya git'in görmediği .env dosyasından okur.

Anahtarı bir kez kaydetmek için: python -m engelradar.ayar
"""

import getpass
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

DOSYA = Path(__file__).resolve().parent.parent / ".env"
MODELLER_URL = "https://generativelanguage.googleapis.com/v1beta/models"


def _satirlar():
    # utf-8-sig, Not Defteri'nin dosya başına eklediği işareti yok sayar.
    return DOSYA.read_text(encoding="utf-8-sig").splitlines() if DOSYA.is_file() else []


def _temizle(deger):
    return "".join(h for h in deger if h.isprintable()).strip(" \"'“”")


def ayar_oku(ad):
    """Ortam değişkeni tanımlıysa onu, değilse .env dosyasındaki değeri döndürür."""
    if os.environ.get(ad, "").strip():
        return _temizle(os.environ[ad])
    for satir in _satirlar():
        anahtar, _, deger = satir.partition("=")
        if anahtar.strip() == ad:
            return _temizle(deger)
    return ""


def ayar_yaz(ad, deger):
    """Değeri .env dosyasına yazar, dosyadaki diğer satırları korur."""
    kalan = [s for s in _satirlar() if s.partition("=")[0].strip() != ad]
    if not DOSYA.exists():
        DOSYA.touch(mode=0o600)
    DOSYA.write_text("\n".join([*kalan, f"{ad}={_temizle(deger)}"]) + "\n", encoding="utf-8")


def dogrudan_dene(anahtar):
    """Anahtarı Google kütüphanesi olmadan dener. (HTTP kodu, Google'ın neden kodu) döndürür."""
    istek = urllib.request.Request(MODELLER_URL, headers={"x-goog-api-key": anahtar})
    try:
        with urllib.request.urlopen(istek, timeout=20) as cevap:
            return cevap.status, ""
    except urllib.error.HTTPError as hata:
        try:
            ayrintilar = json.load(hata)["error"].get("details", [])
            neden = next((a["reason"] for a in ayrintilar if "reason" in a), "")
        except (ValueError, KeyError, TypeError, AttributeError):
            neden = ""
        return hata.code, neden
    except OSError:
        return None, ""


def main():
    from .analiz import AnalizHatasi, baglantiyi_dene

    print("Gemini anahtarını yapıştırıp Enter'a basın. Güvenlik için ekranda görünmez.")
    print("Yapıştırmak için pencereye sağ tıklayın.")
    anahtar = _temizle(getpass.getpass("Anahtar: "))
    if len(anahtar) < 20 or not anahtar.isascii() or " " in anahtar:
        print("Bu bir API anahtarına benzemiyor, hiçbir şey kaydedilmedi. Komutu yeniden çalıştırın.")
        return 1
    if anahtar.count("AQ.") > 1 or anahtar.count("AIza") > 1:
        print("Anahtar birden fazla kez yapıştırılmış, hiçbir şey kaydedilmedi. Komutu yeniden çalıştırın.")
        return 1
    print(f"{len(anahtar)} karakter alındı.")
    ayar_yaz("GEMINI_API_KEY", anahtar)
    print("Anahtar bu bilgisayardaki .env dosyasına kaydedildi. Bu dosya GitHub'a gönderilmez.")
    if ayar_oku("GEMINI_API_KEY") != anahtar:
        print("Bu pencerede eski bir anahtar tanımlı. Uygulamayı yeni bir PowerShell penceresinde açın.")
    print("Anahtar deneniyor...")
    try:
        baglantiyi_dene(anahtar)
    except AnalizHatasi as hata:
        print(f"SONUÇ: Çalışmadı. {hata}")
        kod, neden = dogrudan_dene(anahtar)
        print(f"Doğrudan deneme: {kod or 'bağlantı yok'} {neden}".rstrip())
        if kod in (400, 401, 403):
            print("Google anahtarı uygulama dışında da reddetti, sorun anahtarda veya Google hesabında.")
        return 1
    print("SONUÇ: Anahtar çalışıyor. Şimdi şunu yazın: streamlit run app04.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Vatandaş hesapları. Şifrenin kendisi değil, scrypt özeti saklanır."""

import hashlib
import hmac
import re
import secrets
import sqlite3
from datetime import datetime, timedelta

from .gonder import eposta_gecerli
from .kayit import TURKIYE

EN_KISA_SIFRE = 8
EN_UZUN_SIFRE = 128
DENEME_SINIRI = 5
BEKLEME = timedelta(minutes=15)
OTURUM_GUNU = 30


class UyelikHatasi(Exception):
    """Kullanıcıya gösterilebilecek açıklamayı taşır."""


def telefon_duzelt(telefon):
    """Türkiye numarasını +90XXXXXXXXXX biçimine çevirir. Geçersizse None."""
    rakamlar = re.sub(r"[\s().-]", "", telefon)
    eslesme = re.fullmatch(r"(?:\+90|0090|90|0)?([2-5][0-9]{9})", rakamlar)
    return f"+90{eslesme[1]}" if eslesme else None


def eposta_duzelt(eposta):
    eposta = eposta.strip().lower()
    return eposta if eposta_gecerli(eposta) else None


def _ozet(sifre, tuz):
    return hashlib.scrypt(sifre.encode(), salt=tuz, n=2**14, r=8, p=1)


def _anahtar_ozeti(anahtar):
    return hashlib.sha256(anahtar.encode()).hexdigest()


class Uyeler:
    def __init__(self, kayitlar):
        self._baglan = kayitlar.baglan

    def uye_ol(self, ad, soyad, eposta, telefon, sifre):
        """Hesabı açar ve kullanıcı numarasını döndürür."""
        ad, soyad = " ".join(ad.split()), " ".join(soyad.split())
        if not ad or not soyad:
            raise UyelikHatasi("Adınızı ve soyadınızı yazın.")
        if not eposta.strip() and not telefon.strip():
            raise UyelikHatasi("E-posta veya telefon numarasından en az birini yazın.")
        temiz_eposta = eposta_duzelt(eposta)
        if eposta.strip() and not temiz_eposta:
            raise UyelikHatasi("E-posta adresi geçerli görünmüyor.")
        temiz_telefon = telefon_duzelt(telefon)
        if telefon.strip() and not temiz_telefon:
            raise UyelikHatasi("Telefon numarasını 05XX XXX XX XX biçiminde yazın.")
        if not EN_KISA_SIFRE <= len(sifre) <= EN_UZUN_SIFRE:
            raise UyelikHatasi(f"Şifre en az {EN_KISA_SIFRE}, en çok {EN_UZUN_SIFRE} karakter olmalı.")
        tuz = secrets.token_bytes(16)
        ozet = _ozet(sifre, tuz)
        try:
            with self._baglan() as bag:
                return bag.execute(
                    "INSERT INTO kullanici (ad, soyad, eposta, telefon, tuz, ozet, zaman)"
                    " VALUES (?,?,?,?,?,?,?)",
                    (ad, soyad, temiz_eposta, temiz_telefon, tuz, ozet, _simdi().isoformat()),
                ).lastrowid
        except sqlite3.IntegrityError as hata:
            raise UyelikHatasi("Bu e-posta veya telefonla bir hesap var. Giriş yapmayı deneyin.") from hata

    def giris(self, kimlik, sifre):
        """E-posta veya telefonla giriş yapar ve kullanıcı numarasını döndürür."""
        temiz = eposta_duzelt(kimlik) or telefon_duzelt(kimlik)
        if not temiz:
            raise UyelikHatasi("Geçerli bir e-posta adresi veya telefon numarası yazın.")
        simdi = _simdi()
        # Deneme, şifre kontrolünden önce sayılır. Aynı anda gelen istekler sınırı aşamaz.
        with self._baglan() as bag:
            bag.execute("DELETE FROM giris_denemesi WHERE zaman < ?", ((simdi - BEKLEME).timestamp(),))
            sayi = bag.execute("SELECT COUNT(*) FROM giris_denemesi WHERE kimlik = ?", (temiz,)).fetchone()[0]
            if sayi < DENEME_SINIRI:
                bag.execute("INSERT INTO giris_denemesi VALUES (?,?)", (temiz, simdi.timestamp()))
            uye = bag.execute("SELECT id, tuz, ozet FROM kullanici WHERE eposta = ? OR telefon = ?",
                              (temiz, temiz)).fetchone()
        if sayi >= DENEME_SINIRI:
            raise UyelikHatasi("Çok fazla deneme yapıldı. 15 dakika sonra yeniden deneyin.")
        # Hesap yoksa da özet hesaplanır, cevap süresi hesabın varlığını belli etmez.
        ozet = _ozet(sifre[:EN_UZUN_SIFRE + 1], uye["tuz"] if uye else b"0" * 16)
        if not hmac.compare_digest(ozet, uye["ozet"] if uye else b"") or not uye:
            raise UyelikHatasi("Bilgiler eşleşmedi. E-posta/telefonu ve şifreyi kontrol edin.")
        with self._baglan() as bag:
            bag.execute("DELETE FROM giris_denemesi WHERE kimlik = ?", (temiz,))
        return uye["id"]

    def oturum_baslat(self, kullanici_id):
        """Girişi bu cihazda hatırlatacak anahtarı döndürür."""
        anahtar, simdi = secrets.token_urlsafe(32), _simdi()
        with self._baglan() as bag:
            bag.execute("DELETE FROM oturum WHERE bitis < ?", (simdi.timestamp(),))
            bag.execute("INSERT INTO oturum VALUES (?,?,?)",
                        (_anahtar_ozeti(anahtar), kullanici_id,
                         (simdi + timedelta(days=OTURUM_GUNU)).timestamp()))
        return anahtar

    def oturum_uyesi(self, anahtar):
        """Anahtar geçerliyse kullanıcı numarası, değilse None."""
        with self._baglan() as bag:
            satir = bag.execute("SELECT kullanici_id FROM oturum WHERE ozet = ? AND bitis >= ?",
                                (_anahtar_ozeti(anahtar), _simdi().timestamp())).fetchone()
        return satir["kullanici_id"] if satir else None

    def oturum_bitir(self, anahtar):
        with self._baglan() as bag:
            bag.execute("DELETE FROM oturum WHERE ozet = ?", (_anahtar_ozeti(anahtar),))

    def bul(self, kullanici_id):
        with self._baglan() as bag:
            uye = bag.execute("SELECT id, ad, soyad, eposta, telefon FROM kullanici WHERE id = ?",
                              (kullanici_id,)).fetchone()
        return dict(uye) if uye else None

    def sil(self, kullanici_id):
        """Hesabı siler. Bildirimler kalır ama kimseye bağlı olmaz."""
        with self._baglan() as bag:
            bag.execute("DELETE FROM kullanici WHERE id = ?", (kullanici_id,))


def _simdi():
    return datetime.now(TURKIYE)

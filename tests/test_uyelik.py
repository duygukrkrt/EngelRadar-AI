import sqlite3
from contextlib import closing
from datetime import timedelta

import pytest
from test_uygulama import ac, alan, analize_gonder, dugme

from engelradar import uyelik
from engelradar.kayit import SEMA, Kayitlar
from engelradar.uyelik import DENEME_SINIRI, Uyeler, UyelikHatasi, telefon_duzelt

SIFRE = "uzun-şifre-1"


@pytest.fixture
def uyeler():
    return Uyeler(Kayitlar())


@pytest.mark.parametrize("girilen, sonuc", [
    ("0532 123 45 67", "+905321234567"), ("+90 (532) 123-45-67", "+905321234567"),
    ("5321234567", "+905321234567"), ("123", None), ("0532123456a", None), ("", None)])
def test_telefon(girilen, sonuc):
    assert telefon_duzelt(girilen) == sonuc


def test_eposta_veya_telefonla_giris(uyeler):
    iki = uyeler.uye_ol("Ayşe", "Işık", "Ayse@Ornek.com", "05321234567", SIFRE)
    tel = uyeler.uye_ol("Ali", "Can", "", "0533 123 45 67", SIFRE)
    assert uyeler.giris(" ayse@ornek.com ", SIFRE) == uyeler.giris("+90 532 123 45 67", SIFRE) == iki
    assert uyeler.giris("05331234567", SIFRE) == tel
    uyeler.uye_ol("Can", "Er", "can@ornek.com", "", SIFRE)  # Telefonsuz ikinci hesap çakışmaz.


@pytest.mark.parametrize("bilgi, mesaj", [
    (("", "B", "a@b.co", "", SIFRE), "soyadınızı"),
    (("A", "B", " ", "", SIFRE), "en az birini"),
    (("A", "B", "bozuk", "05321234567", SIFRE), "E-posta"),
    (("A", "B", "a@b.co", "12", SIFRE), "Telefon"),
    (("A", "B", "a@b.co", "", "kısa"), "Şifre"),
])
def test_eksik_bilgiyle_uye_olunmaz(uyeler, bilgi, mesaj):
    with pytest.raises(UyelikHatasi, match=mesaj):
        uyeler.uye_ol(*bilgi)


def test_ayni_bilgiyle_ikinci_hesap_acilmaz(uyeler):
    uyeler.uye_ol("A", "B", "a@b.co", "", SIFRE)
    with pytest.raises(UyelikHatasi, match="hesap var"):
        uyeler.uye_ol("C", "D", "A@B.CO", "05321234567", SIFRE)


def test_sifre_acik_saklanmaz_ve_deneme_sinirlidir(uyeler, tmp_path):
    uyeler.uye_ol("A", "B", "a@b.co", "", SIFRE)
    assert SIFRE.encode() not in (tmp_path / "test.db").read_bytes()
    for _ in range(DENEME_SINIRI):
        with pytest.raises(UyelikHatasi, match="eşleşmedi"):
            uyeler.giris("a@b.co", "yanlış")
    with pytest.raises(UyelikHatasi, match="Çok fazla"):
        uyeler.giris("a@b.co", SIFRE)
    with pytest.raises(UyelikHatasi, match="eşleşmedi"):
        uyeler.giris("yok@b.co", SIFRE)


def test_eski_veritabani_kayitlari_korunur(tmp_path):
    yol = tmp_path / "eski.db"
    with closing(sqlite3.connect(yol)) as bag:
        bag.executescript(SEMA)
        bag.execute("INSERT INTO bildirim VALUES ('ENG-1','2026-12-29T10:00:00+03:00','Çöp','','X',41,33,3,"
                    "'Yeni İhbar','d',x'01',0)")
        bag.execute("PRAGMA user_version = 1")
        bag.commit()
    for _ in range(2):
        k = Kayitlar(yol)
    assert [(x["no"], x["kullanici_id"]) for x in k.listele()] == [("ENG-1", None)]
    assert k.foto("ENG-1") == b"\x01"


def bolum_sec(at, ad):
    at.button_group[0].set_value(ad).run()
    assert not at.exception


def test_uye_yalnizca_kendi_bildirimlerini_gorur():
    Kayitlar().ekle("Başkasının", "", "Test", None, 1, None)
    at = ac()
    for etiket, deger in [("Ad", "Ayşe"), ("Soyad", "Işık"), ("Telefon", "05321234567")]:
        next(a for a in at.text_input if a.label == etiket).set_value(deger)
    alan(at, "Şifre belirleyin").set_value(SIFRE)
    alan(at, "Şifre tekrar").set_value("başka")
    dugme(at, "Üye Ol").click().run()
    assert "aynı değil" in at.error[0].value
    alan(at, "Şifre tekrar").set_value(SIFRE)
    dugme(at, "Üye Ol").click().run()
    bolum_sec(at, "📋 Bildirimlerim")
    assert "Henüz bildiriminiz yok" in at.info[0].value

    bolum_sec(at, "📝 Bildirim Yap")
    analize_gonder(at=at)
    alan(at, "Sorun").set_value("Benim bildirimim")
    dugme(at, "Bildirimi Kaydet").click().run()
    bolum_sec(at, "📋 Bildirimlerim")
    assert len(at.selectbox[0].options) == 1

    dugme(at, "Çıkış").click().run()
    assert not at.exception and "kullanici_id" not in at.session_state


def test_hesap_silinince_bildirim_sahipsiz_kalir(uyeler):
    no_ = uyeler.uye_ol("A", "B", "a@b.co", "", SIFRE)
    k = Kayitlar()
    bildirim = k.ekle("Çukur", "", "Test", None, 1, None, no_)
    uyeler.sil(no_)
    assert uyeler.bul(no_) is None and k.bul(bildirim)["kullanici_id"] is None


def test_giris_hatirlanir_ve_cikista_biter(uyeler, monkeypatch):
    anahtar = uyeler.oturum_baslat(uyeler.uye_ol("Ayşe", "Işık", "a@b.co", "", SIFRE))
    monkeypatch.setattr("streamlit.runtime.context.ContextProxy.cookies", {"engelradar_oturum": anahtar})
    at, ikinci_sekme = ac(), ac()
    assert at.file_uploader
    dugme(at, "Çıkış").click().run()
    assert not at.exception and uyeler.oturum_uyesi(anahtar) is None
    for sayfa in (at.run(), ikinci_sekme.run(), ac()):
        assert dugme(sayfa, "Giriş Yap") and "kullanici_id" not in sayfa.session_state


def test_hatirlanan_giris_suresi_ve_silinen_hesap(uyeler, monkeypatch):
    no = uyeler.uye_ol("A", "B", "a@b.co", "", SIFRE)
    eski, yeni = uyeler.oturum_baslat(no), uyeler.oturum_baslat(no)
    assert uyeler.oturum_uyesi(eski) == no and uyeler.oturum_uyesi("uydurma") is None
    simdi = uyelik._simdi()
    with monkeypatch.context() as m:
        m.setattr(uyelik, "_simdi", lambda: simdi + timedelta(days=31))
        assert uyeler.oturum_uyesi(eski) is None
    uyeler.sil(no)
    assert uyeler.oturum_uyesi(yeni) is None

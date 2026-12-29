import io
import json
import socket
from types import SimpleNamespace

import pytest
from conftest import resim
from google.genai import errors
from PIL import Image

from engelradar import adres
from engelradar.analiz import MODELLER, AnalizHatasi, analiz_et
from engelradar.fotograf import fotograf_hazirla
from engelradar.kayit import COZULDU, YENI, Kayitlar


def istemci(cevap):
    def uret(**_):
        if isinstance(cevap, Exception):
            raise cevap
        return SimpleNamespace(text=cevap)
    return SimpleNamespace(models=SimpleNamespace(generate_content=uret))


def test_analiz_sabit_bicimli_cevabi_okur():
    cevap = json.dumps({"sorun_var": True, "sorun": "Bozuk\nkaldırım", "aciklama": "Çökmüş.", "risk": 2})
    sonuc = analiz_et(b"", istemci(cevap))
    assert (sonuc.sorun, sonuc.risk) == ("Bozuk kaldırım", 2)


@pytest.mark.parametrize("cevap", [
    None, "Bu fotoğrafta sorun yok.", RuntimeError("ağ"),
    json.dumps({"sorun_var": True, "sorun": "x", "aciklama": "", "risk": 9}),
])
def test_bozuk_cevap_uydurma_sonuca_donusmez(cevap):
    with pytest.raises(AnalizHatasi):
        analiz_et(b"", istemci(cevap))


def test_anahtar_yoksa_analiz_hatasi():
    with pytest.raises(AnalizHatasi, match="anahtar"):
        analiz_et(b"")


def test_fotograf_kuculur_ve_gizli_bilgisi_silinir():
    gps = {1: "N", 2: (41.0, 30.0, 0.0), 3: "W", 4: (33.0, 0.0, 36.0)}
    jpeg, nokta = fotograf_hazirla(resim("JPEG", (3200, 1000), gps))
    assert nokta == pytest.approx((41.5, -33.01))
    with Image.open(io.BytesIO(jpeg)) as sonuc:
        assert sonuc.size == (1600, 500)
        assert not sonuc.getexif()


@pytest.mark.parametrize("veri", [b"", b"resim degil", resim("PNG", (300, 300))[:80]])
def test_okunamayan_fotograf(veri):
    with pytest.raises(ValueError):
        fotograf_hazirla(veri)


def test_kayit_uygulama_yeniden_acilinca_durur(tmp_path):
    yol = tmp_path / "a.db"
    no = Kayitlar(yol).ekle("Çukur", "Derin", " Test Sok. ", (41.0, 33.0), 4, b"foto")
    ikinci = Kayitlar(yol)
    kayit = ikinci.bul(no.removeprefix("ENG-"))
    assert (kayit["konum"], kayit["enlem"], kayit["durum"]) == ("Test Sok.", 41.0, YENI)
    assert no in kayit["dilekce"] and ikinci.foto(no) == b"foto"
    assert len(ikinci.listele()) == 4  # Örnekler ikinci açılışta tekrar eklenmez.


def test_durum_gecmisi_ve_ornekleri_silme(tmp_path):
    k = Kayitlar(tmp_path / "a.db")
    no = k.ekle("Çukur", "", "Test", None, 1, None)
    assert k.durum_degistir(no, COZULDU)
    assert not k.durum_degistir(no, COZULDU)
    assert [g["durum"] for g in k.gecmis(no)] == [YENI, COZULDU]
    k.ornekleri_sil()
    assert [x["no"] for x in Kayitlar(k.yol).listele()] == [no]


@pytest.mark.parametrize("sorun, konum", [("", "Test"), ("Çukur", "   ")])
def test_bos_alan_kaydedilmez(tmp_path, sorun, konum):
    with pytest.raises(ValueError):
        Kayitlar(tmp_path / "a.db").ekle(sorun, "", konum, None, 1, None)


def test_adres_metni():
    assert adres.adres_yaz({"suburb": "Kuzeykent Mahallesi", "road": "Orgeneral Caddesi", "house_number": "5",
                            "town": "Kastamonu", "province": "Kastamonu"}
                           ) == "Kuzeykent Mahallesi, Orgeneral Caddesi No:5, Kastamonu"
    assert adres.adres_yaz({"road": "A Sokak", "town": "Tosya", "province": "Kastamonu"}
                           ) == "A Sokak, Tosya/Kastamonu"
    assert adres.adres_yaz({}) is None


def test_adres_servisi_seyrek_ve_bir_kez_sorulur(monkeypatch):
    istekler, beklemeler = [], []

    def ac(istek, timeout):
        istekler.append(istek)
        return io.BytesIO(b'{"address": {"road": "A Sokak"}}')
    monkeypatch.setenv("ENGELRADAR_ADRES_URL", "https://ornek.test/reverse")
    monkeypatch.setattr(adres, "_sakli", {})
    monkeypatch.setattr(adres, "_son_istek", float("-inf"))
    monkeypatch.setattr(adres.urllib.request, "urlopen", ac)
    monkeypatch.setattr(adres.time, "sleep", beklemeler.append)
    assert [adres.adres_bul(n) for n in [(41, 33), (41, 33), (42, 33)]] == ["A Sokak"] * 3
    assert len(istekler) == 2 and beklemeler[1] > 1
    assert "EngelRadar" in istekler[0].get_header("User-agent")


def test_adres_servisi_calismazsa_none(monkeypatch):
    def ac(*_, **__):
        raise OSError("ağ")
    monkeypatch.setenv("ENGELRADAR_ADRES_URL", "https://ornek.test/reverse")
    monkeypatch.setattr(adres, "_sakli", {})
    monkeypatch.setattr(adres.urllib.request, "urlopen", ac)
    assert adres.adres_bul((41, 33)) is None


@pytest.mark.parametrize("hata, beklenen", [
    (errors.ClientError(401, {"error": {"message": "x", "status": "UNAUTHENTICATED"}}), "anahtarını kabul etmedi"),
    (errors.ClientError(400, {"error": {"message": "x", "details": [{"reason": "API_KEY_INVALID"}]}}),
     "anahtarını kabul etmedi"),
    (errors.ClientError(429, {"error": {"message": "x"}}), "sınırı doldu"),
    (errors.ServerError(503, {"error": {"message": "x"}}), "yoğun"),
])
def test_analiz_hatasi_nedenini_soyler(hata, beklenen):
    with pytest.raises(AnalizHatasi, match=beklenen):
        analiz_et(b"", istemci(hata))


def test_anahtar_gunluge_yazilmaz(monkeypatch, capsys):
    monkeypatch.setenv("GEMINI_API_KEY", ' "AQ.gizli" ')
    with pytest.raises(AnalizHatasi) as hata:
        analiz_et(b"", istemci(RuntimeError("istek AQ.gizli ile gitti")))
    assert "gizli" not in capsys.readouterr().out + str(hata.value)


@pytest.mark.parametrize("dinle, beklenen", [(False, "bağlanılamadı"), (True, "zamanında")])
def test_baglanti_hatasi_nedenini_soyler(monkeypatch, dinle, beklenen):
    """Gerçek Gemini istemcisini kapalı ve cevap vermeyen bir adresle dener."""
    monkeypatch.setenv("GEMINI_API_KEY", "deneme")
    monkeypatch.setattr("engelradar.analiz.ZAMAN_ASIMI_MS", 500)
    with socket.socket() as soket:
        soket.bind(("127.0.0.1", 0))
        if dinle:
            soket.listen()
        monkeypatch.setenv("GOOGLE_GEMINI_BASE_URL", f"http://127.0.0.1:{soket.getsockname()[1]}")
        with pytest.raises(AnalizHatasi, match=beklenen):
            analiz_et(b"foto")


@pytest.mark.parametrize("kod, denenen", [(504, 2), (429, 2), (401, 1)])
def test_yogun_model_yerine_digeri_denenir(kod, denenen):
    modeller = []

    def uret(model, **_):
        modeller.append(model)
        if len(modeller) == 1:
            raise errors.APIError(kod, {"error": {"message": "x"}})
        return SimpleNamespace(text=json.dumps(
            {"sorun_var": True, "sorun": "Çukur", "aciklama": "", "risk": 3}))
    sahte = SimpleNamespace(models=SimpleNamespace(generate_content=uret))
    if denenen == 1:
        with pytest.raises(AnalizHatasi):
            analiz_et(b"", sahte)
    else:
        assert analiz_et(b"", sahte).sorun == "Çukur"
    assert modeller == list(MODELLER[:denenen])

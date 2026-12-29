import io
import json
from types import SimpleNamespace

import pytest
from conftest import resim
from PIL import Image

from engelradar.analiz import AnalizHatasi, analiz_et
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

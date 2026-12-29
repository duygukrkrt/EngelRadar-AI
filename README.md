# ♿ EngelRadar AI

> **Şehri gör, engeli bildir, değişime ortak ol.**

Şehirdeki erişim engellerini (bozuk kaldırım, tıkalı yağmur gideri, kapalı rampa gibi) fotoğraftan raporlayan bir uygulama prototipi. Vatandaş fotoğraf yükler, yapay zekâ sorunu ve risk puanını çıkarır, uygulama dilekçe metnini hazırlar ve bildirimi belediye panelinde listeler.

Hacktoberfest Hackathon'unda (MLH x GDG) 6 saatte takım olarak geliştirildi.

![Vatandaş portalı](docs/vatandas-portali.png)

## Özellikler

**Vatandaş portalı**

- Fotoğraf yükleme ve konumu adres yazarak, haritadan veya telefonun konumundan verme
- Fotoğrafta konum bilgisi varsa haritada otomatik işaretleme
- Seçilen noktanın adresini otomatik yazma, gerekirse elle düzeltme
- Gemini ile sorun adı, açıklama ve 1-5 arası risk puanı önerisi
- Kaydetmeden önce öneriyi düzeltme
- Dilekçeyi kullanıcının kendi WhatsApp, Gmail veya e-posta uygulamasında hazır açma
- Dilekçeyi ve fotoğrafı indirme, `ENG-XXXXXX` biçiminde takip numarası

**Vatandaş hesabı (isteğe bağlı)**

- Ad, soyad, şifre ve e-posta veya telefondan en az biriyle üyelik
- Kendi bildirimlerini ve durumlarını tek sayfada görme
- Hesabı silme

**Bildirim takibi**

- Takip numarasıyla güncel durumu ve durum geçmişini görme

**Belediye paneli**

- Toplam, kritik ve çözülen bildirim sayıları
- Bütün bildirimlerin haritası, tablosu, fotoğrafı ve dilekçesi
- "İncelemeye Al", "Saha Ekibi Yönlendir" ve "Çözüldü Olarak İşaretle" düğmeleri
- İsteğe bağlı şifre

**Yapay zekâ çalışmazsa** uygulama durmaz, sonuç uydurmaz ve nedenini ekranda söyler. Kullanıcı sorunu ve risk puanını kendisi yazar.

![Belediye paneli](docs/belediye-paneli.png)

## Kurulum

Python 3.11 veya üstü gerekir.

```bash
git clone https://github.com/duygukrkrt/EngelRadar-AI.git
cd EngelRadar-AI
pip install -r requirements.txt
```

Gerçek analiz için [Google AI Studio](https://aistudio.google.com/apikey)'dan bir anahtar al ve bir kez kaydet:

```bash
python -m engelradar.ayar
```

Komut anahtarı ekranda göstermeden sorar, proje klasöründeki `.env` dosyasına yazar ve çalışıp çalışmadığını dener. `.env` GitHub'a gönderilmez. Anahtarı koda yazma ve ekran görüntüsünde paylaşma.

Diğer ayarlar aynı dosyaya `AD=değer` biçiminde eklenir. Hepsi isteğe bağlıdır. Aynı adlı ortam değişkeni varsa o kullanılır.

| Ayar | Ne işe yarar |
| --- | --- |
| `GEMINI_API_KEY` | Fotoğraf analizi. [Google AI Studio](https://aistudio.google.com/apikey)'dan alınır. |
| `ENGELRADAR_PANEL_SIFRESI` | Belediye panelinin şifresi. Tanımlı değilse paneli herkes açabilir. |
| `ENGELRADAR_ADRES_URL` | Yalnızca ortam değişkeni olarak okunur. Adres servisinin adresi. Boş bırakılırsa adres otomatik yazılmaz. Tanımlı değilse OpenStreetMap Nominatim kullanılır. |

## Kullanım

```bash
streamlit run app04.py
```

Kayıtlar ve fotoğraflar `data/engelradar.db` dosyasında saklanır. Bu dosya GitHub'a gönderilmez. İlk açılışta üç örnek kayıt eklenir, bunlar panelden silinebilir.

## Proje yapısı

```text
app04.py            Sayfalar ve ekran akışı
engelradar/
  analiz.py         Gemini ile fotoğraf analizi
  fotograf.py       Fotoğrafı doğrulama, küçültme, konumunu okuma
  kayit.py          SQLite kayıtları ve durum geçmişi
  adres.py          Harita noktasından adres bulma
  dilekce.py        Dilekçe metni
  gonder.py         WhatsApp ve e-posta bağlantıları
  harita.py         Haritalar ve konum düğmesi
  ayar.py           Ayarları okuma ve anahtarı kaydetme
  uyelik.py         Vatandaş hesapları ve şifre kontrolü
  arayuz.py         Ortak stil ve rozetler
tests/              Otomatik testler
```

## Geliştirme

```bash
pip install -r requirements-dev.txt
pytest
ruff check .
```

## Prototipin sınırları

- Uygulama kullanıcı adına bir şey göndermez. Dilekçe kullanıcının kendi hesabında açılır, fotoğrafı ekleyip göndermek kullanıcıya kalır.
- Hazır iletişim bilgisi yalnızca Kastamonu Belediyesi için vardır (WhatsApp). Diğer belediyelerde e-posta adresini kullanıcı yazar.
- E-posta ve telefon doğrulanmaz, unutulan şifre sıfırlanamaz. İkisi için de mesaj gönderen bir servis gerekir.
- Sayfa yenilenince yeniden giriş yapmak gerekir.
- Panelde tek ortak şifre vardır, kişiye özel hesap yoktur.
- Risk puanı bir öneridir, uzman değerlendirmesi yerine geçmez.
- Fotoğraflar analiz için Google Gemini'ye gönderilir. Gerçek kullanıcı verisi toplamadan önce KVKK açısından değerlendirme gerekir.
- Adresler OpenStreetMap'in ücretsiz [Nominatim](https://operations.osmfoundation.org/policies/nominatim/) servisinden gelir. Seçilen nokta bu servise gönderilir. Servis, uygulamanın bütün kullanıcıları için toplam saniyede en fazla bir istek kabul eder, toplu sorgu ve yazarken adres tamamlama yasaktır. Çok kullanıcılı yayında kendi sunucun veya ücretli bir servis gerekir.
- Haritalar internet bağlantısı ister.

## Teknolojiler

Python, Streamlit, Google Gemini API (`gemini-3.8-flash`, yoğunsa `gemini-3.5-flash-lite`), SQLite, Folium / OpenStreetMap, Pillow

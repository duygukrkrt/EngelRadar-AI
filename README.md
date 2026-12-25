# ♿ EngelRadar AI

> **Şehri gör, engeli bildir, değişime ortak ol.**

Şehirdeki erişim engellerini (bozuk kaldırım, tıkalı yağmur gideri, kapalı rampa gibi) fotoğraftan raporlayan bir uygulama prototipi. Vatandaş fotoğraf yükler, yapay zekâ sorunu ve risk puanını çıkarır, uygulama dilekçe metnini hazırlar ve bildirimi belediye panelinde listeler.

Hacktoberfest Hackathon'unda (MLH x GDG) 6 saatte takım olarak geliştirildi.

## Özellikler

**Vatandaş portalı**

- Fotoğraf ve konum ile sorun bildirme
- Gemini ile sorun adını ve 1-5 arası risk puanını çıkarma
- Bildirime göre dilekçe metni ve `ENG-XXXXXX` biçiminde takip numarası oluşturma

**Belediye paneli**

- Toplam, kritik ve çözülen bildirim sayıları
- Bildirim tablosu ve seçilen bildirimin dilekçe metni
- "Saha Ekibi Yönlendir" ve "Çözüldü Olarak İşaretle" düğmeleri
- Örnek noktalarla risk haritası

**Simülasyon modu:** API anahtarı yoksa veya Gemini cevap vermezse uygulama durmaz. Kayıt hazır bir örnek sonuçla oluşturulur ve ekranda bunu söyleyen bir uyarı çıkar.

## Kurulum

Python 3.10 veya üstü gerekir.

```bash
git clone https://github.com/duygukrkrt/EngelRadar-AI.git
cd EngelRadar-AI
pip install -r requirements.txt
```

Gerçek analiz için [Google AI Studio](https://aistudio.google.com/apikey)'dan bir anahtar al ve ortam değişkeni olarak tanımla. Anahtarı koda yazma.

```bash
# Windows (PowerShell)
$env:GEMINI_API_KEY="anahtarın"

# macOS / Linux
export GEMINI_API_KEY="anahtarın"
```

## Kullanım

```bash
streamlit run app04.py
```

Sol menüden "Vatandaş Portalı" veya "Belediye Paneli" seçilir.

## Prototipin sınırları

- Bildirimler gerçek bir belediyeye gönderilmez.
- Kayıtlar yalnızca açık olan tarayıcı oturumunda durur, sayfa yenilenince örnek kayıtlara döner.
- Haritadaki noktalar sabit örneklerdir, yeni bildirimler haritaya eklenmez.
- Belediye panelinde giriş kontrolü yoktur.
- E-posta alanı henüz kullanılmıyor.

## Teknolojiler

Python, Streamlit, Google Gemini API (`gemini-3.8-flash`), Pandas, Pillow

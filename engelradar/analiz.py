"""Fotoğrafı Gemini'ye gönderir ve sabit biçimli bir sonuç alır."""

from google import genai
from google.genai import errors
from pydantic import BaseModel, Field, ValidationError

from .ayar import ayar_oku

# İlki yoğunsa, geç cevap verirse veya kotası dolduysa sıradaki denenir.
MODELLER = ("gemini-3.8-flash", "gemini-3.5-flash-lite")
# Google bu süreyi kendi tarafında da uygular ve dolunca 504 hatası verir.
ZAMAN_ASIMI_MS = 60_000

ISTEK = """Bu fotoğrafı kamusal alandaki bir engel veya altyapı sorunu açısından incele.
Türkçe cevap ver. Yalnızca fotoğrafta gördüğünü yaz, tahmin ekleme.
Fotoğrafta böyle bir sorun yoksa sorun_var alanını false yap.

Risk puanı ölçütleri:
1: Görsel kusur, geçişi etkilemiyor.
2: Hafif rahatsızlık, herkes geçebiliyor.
3: Tekerlekli sandalye, bebek arabası veya görme engelliler için geçiş zorlaşıyor.
4: Bu kişiler için geçiş kapalı ya da düşme riski yüksek.
5: Herkes için yakın yaralanma tehlikesi var."""


class AnalizHatasi(Exception):
    """Analiz yapılamadığında kullanıcıya gösterilebilecek açıklamayı taşır."""


class Analiz(BaseModel):
    sorun_var: bool = Field(description="Fotoğrafta kamusal alan sorunu görünüyor mu")
    sorun: str = Field(description="En fazla beş kelimelik sorun adı, sorun yoksa boş")
    aciklama: str = Field(description="Görülen sorunun bir iki cümlelik açıklaması")
    risk: int = Field(ge=1, le=5, description="Ölçütlere göre risk puanı")


def api_anahtari():
    return ayar_oku("GEMINI_API_KEY")


def hata_nedeni(hata):
    """Hatayı kullanıcının ne yapacağını anlayacağı bir cümleye çevirir."""
    if isinstance(hata, errors.APIError):
        kod, ayrinti = hata.code, f"{hata.message} {hata.details}"
        if kod == 401 or "API_KEY_INVALID" in ayrinti:
            neden = "Google, API anahtarını kabul etmedi. Anahtarın tamamını kopyaladığınızı kontrol edin."
        elif kod == 403:
            neden = "Bu API anahtarının Gemini'yi kullanma izni yok."
        elif kod == 404:
            neden = "Gemini modeli bu anahtarla kullanılamıyor."
        elif kod == 429:
            neden = "Gemini kullanım sınırı doldu. Biraz bekleyin veya hesabınızın kotasına bakın."
        elif kod >= 500:
            neden = "Gemini şu anda yoğun veya kapalı. Birkaç dakika sonra yeniden deneyin."
        else:
            neden = "Gemini isteği kabul etmedi."
        return f"{neden} (Hata {kod})"
    # google-genai sürüme göre httpx veya httpx2 kullanır, bu yüzden sınıf adına bakılır.
    adlar = {sinif.__name__ for sinif in type(hata).__mro__}
    if adlar & {"TimeoutException", "TimeoutError"}:
        return "Gemini zamanında cevap vermedi. Yeniden deneyin."
    if "TransportError" in adlar:
        return "Gemini'ye bağlanılamadı. İnternet bağlantınızı kontrol edin."
    if isinstance(hata, ValidationError):
        return "Gemini beklenen biçimde cevap vermedi. Yeniden deneyin."
    return f"Yapay zekâ analizi yapılamadı. ({type(hata).__name__})"


def _istemci(anahtar):
    if not anahtar:
        raise AnalizHatasi("Yapay zekâ anahtarı tanımlı değil.")
    if not anahtar.isascii():
        raise AnalizHatasi("GEMINI_API_KEY gerçek bir anahtar değil, Türkçe harf içeriyor.")
    return genai.Client(
        vertexai=False,
        api_key=anahtar,
        http_options=genai.types.HttpOptions(timeout=ZAMAN_ASIMI_MS),
    )


def _baska_model_denensin(hata):
    if isinstance(hata, errors.APIError):
        return hata.code in (404, 429) or hata.code >= 500
    return any(sinif.__name__ == "TimeoutException" for sinif in type(hata).__mro__)


def _uret(istemci, icerik, ayar=None):
    """Modelleri sırayla dener ve ilk cevabın metnini döndürür."""
    for model in MODELLER:
        try:
            cevap = istemci.models.generate_content(
                model=model, contents=icerik,
                config={"thinking_config": {"thinking_level": "low"}, **(ayar or {})})
            return cevap.text or ""
        except Exception as hata:
            _gunluge_yaz(model, hata)
            if model == MODELLER[-1] or not _baska_model_denensin(hata):
                raise


def _gunluge_yaz(model, hata):
    ayrinti = f"{type(hata).__name__}: {hata}"
    if api_anahtari():
        ayrinti = ayrinti.replace(api_anahtari(), "***")
    print(f"Gemini ({model}) cevap vermedi: {ayrinti}", flush=True)


def baglantiyi_dene(anahtar):
    """Anahtarla kısa bir istek gönderir. Çalışmazsa nedenini AnalizHatasi ile söyler."""
    istemci = _istemci(anahtar)
    try:
        _uret(istemci, "Yalnızca tamam yaz.")
    except Exception as hata:
        raise AnalizHatasi(hata_nedeni(hata)) from hata


def analiz_et(foto_jpeg, istemci=None):
    """JPEG baytlarını analiz eder. Sonuç alınamazsa AnalizHatasi verir."""
    istemci = istemci or _istemci(api_anahtari())
    try:
        metin = _uret(
            istemci,
            [ISTEK, genai.types.Part.from_bytes(data=foto_jpeg, mime_type="image/jpeg")],
            {"response_mime_type": "application/json",
             "response_json_schema": Analiz.model_json_schema()},
        )
        sonuc = Analiz.model_validate_json(metin)
    except Exception as hata:
        if isinstance(hata, ValidationError):
            _gunluge_yaz("cevap biçimi", hata)
        raise AnalizHatasi(hata_nedeni(hata)) from hata
    sonuc.sorun = " ".join(sonuc.sorun.split())[:80]
    sonuc.aciklama = " ".join(sonuc.aciklama.split())[:500]
    return sonuc

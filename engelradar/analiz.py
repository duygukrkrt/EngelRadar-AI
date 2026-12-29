"""Fotoğrafı Gemini'ye gönderir ve sabit biçimli bir sonuç alır."""

import os

from google import genai
from pydantic import BaseModel, Field

MODEL = "gemini-3.8-flash"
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
    return os.environ.get("GEMINI_API_KEY", "").strip()


def analiz_et(foto_jpeg, istemci=None):
    """JPEG baytlarını analiz eder. Sonuç alınamazsa AnalizHatasi verir."""
    if istemci is None:
        if not api_anahtari():
            raise AnalizHatasi("Yapay zekâ anahtarı tanımlı değil.")
        istemci = genai.Client(
            api_key=api_anahtari(),
            http_options=genai.types.HttpOptions(timeout=ZAMAN_ASIMI_MS),
        )
    try:
        cevap = istemci.models.generate_content(
            model=MODEL,
            contents=[
                ISTEK,
                genai.types.Part.from_bytes(data=foto_jpeg, mime_type="image/jpeg"),
            ],
            config={
                "response_mime_type": "application/json",
                "response_json_schema": Analiz.model_json_schema(),
            },
        )
        sonuc = Analiz.model_validate_json(cevap.text or "")
    except Exception as hata:
        print(f"Gemini analizi yapılamadı: {hata}")
        raise AnalizHatasi("Yapay zekâ şu anda sonuç veremedi.") from hata
    sonuc.sorun = " ".join(sonuc.sorun.split())[:80]
    sonuc.aciklama = " ".join(sonuc.aciklama.split())[:500]
    return sonuc

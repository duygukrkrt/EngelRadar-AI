"""Harita noktasının adresini OpenStreetMap Nominatim'den sorar.

Kullanım kuralları: https://operations.osmfoundation.org/policies/nominatim/
Bütün kullanıcılar için toplam saniyede en fazla bir istek gönderilir ve sonuçlar saklanır.
"""

import json
import os
import threading
import time
import urllib.parse
import urllib.request

VARSAYILAN_URL = "https://nominatim.openstreetmap.org/reverse"
ISTEK_ARALIGI = 1.1
ZAMAN_ASIMI = 5
EN_COK_SAKLANAN = 1000

_kilit = threading.Lock()
_sakli = {}
_son_istek = float("-inf")


def adres_bul(nokta):
    """Noktanın adresini döndürür. Bulunamazsa veya servis kapalıysa None."""
    global _son_istek
    url = os.environ.get("ENGELRADAR_ADRES_URL", VARSAYILAN_URL).strip()
    if not url:
        return None
    anahtar = (round(nokta[0], 5), round(nokta[1], 5))
    with _kilit:
        if anahtar in _sakli:
            return _sakli[anahtar]
        time.sleep(max(0, _son_istek + ISTEK_ARALIGI - time.monotonic()))
        try:
            adres = _sor(url, anahtar)
        except (OSError, ValueError, AttributeError) as hata:
            print(f"Adres bulunamadı: {hata}")
            return None
        finally:
            _son_istek = time.monotonic()
        if len(_sakli) >= EN_COK_SAKLANAN:
            _sakli.pop(next(iter(_sakli)))
        _sakli[anahtar] = adres
        return adres


def _sor(url, nokta):
    sorgu = urllib.parse.urlencode({
        "lat": nokta[0], "lon": nokta[1], "format": "jsonv2", "layer": "address",
        "accept-language": "tr"})
    istek = urllib.request.Request(f"{url}?{sorgu}", headers={"User-Agent": "EngelRadar-AI/1.0"})
    with urllib.request.urlopen(istek, timeout=ZAMAN_ASIMI) as cevap:
        return adres_yaz(json.load(cevap).get("address") or {})


def adres_yaz(a):
    """Nominatim adres alanlarını "Mahalle, Cadde No:12, İlçe/İl" biçimine çevirir."""
    def ilk(*adlar):
        return next((a[ad] for ad in adlar if a.get(ad)), "")

    yol = ilk("road", "pedestrian", "footway")
    if yol and a.get("house_number"):
        yol += f" No:{a['house_number']}"
    ilce = ilk("town", "city_district", "county", "municipality", "city")
    il = ilk("province", "state", "city")
    bolge = "/".join(dict.fromkeys(p for p in (ilce, il) if p))
    parcalar = (ilk("neighbourhood", "quarter", "suburb", "village"), yol, bolge)
    return ", ".join(p for p in parcalar if p)[:200] or None

"""Konum seçme haritası, panel haritası ve tarayıcıdan konum alma düğmesi."""

import html

import folium
import streamlit as st
from streamlit_folium import st_folium

from .kayit import COZULDU, tarih_yaz

VARSAYILAN_MERKEZ = (41.3887, 33.7827)  # Kastamonu, örnek kayıtların bulunduğu yer.

_konum_dugmesi = st.components.v2.component(
    "engelradar_konum",
    html='<button type="button">📍 Bulunduğum konumu kullan</button><p role="status"></p>',
    css="""
    button { font: inherit; font-weight: 600; width: 100%; padding: .7rem 1rem; cursor: pointer;
             border-radius: 12px; border: 2px solid #0F766E; background: #fff; color: #0F766E; }
    button:focus-visible { outline: 3px solid #0B1F3A; outline-offset: 2px; }
    p { margin: .4rem 0 0; font-size: .9rem; color: #B91C1C; }
    p:empty { display: none; }
    """,
    js="""
    export default function ({ parentElement, setTriggerValue }) {
        const dugme = parentElement.querySelector("button");
        const mesaj = parentElement.querySelector("p");
        dugme.onclick = () => {
            if (!navigator.geolocation) {
                mesaj.textContent = "Tarayıcınız konum vermiyor. Haritadan seçebilirsiniz.";
                return;
            }
            dugme.disabled = true;
            mesaj.textContent = "";
            navigator.geolocation.getCurrentPosition(
                (k) => {
                    dugme.disabled = false;
                    setTriggerValue("nokta", [k.coords.latitude, k.coords.longitude]);
                },
                () => {
                    dugme.disabled = false;
                    mesaj.textContent = "Konum alınamadı. Haritadan seçebilirsiniz.";
                },
                { enableHighAccuracy: true, timeout: 15000 }
            );
        };
    }
    """,
)


def konum_dugmesi():
    """Kullanıcı düğmeye basıp izin verdiğinde (enlem, boylam), diğer zamanlarda None."""
    nokta = _konum_dugmesi(key="konum_dugmesi", on_nokta_change=lambda: None).nokta
    return tuple(nokta) if nokta else None


def konum_secici(nokta, anahtar):
    """Tıklanan noktayı (enlem, boylam) olarak döndürür, tıklanmadıysa None."""
    harita = folium.Map(location=VARSAYILAN_MERKEZ, zoom_start=14)
    isaret = folium.FeatureGroup(name="secim")
    if nokta:
        folium.Marker(nokta, tooltip="Seçilen konum").add_to(isaret)
    sonuc = st_folium(harita, key=anahtar, height=320, use_container_width=True,
                      center=nokta or VARSAYILAN_MERKEZ, feature_group_to_add=isaret,
                      returned_objects=["last_clicked"])
    tik = (sonuc or {}).get("last_clicked")
    return (tik["lat"], tik["lng"]) if tik else None


def renk(kayit):
    if kayit["durum"] == COZULDU:
        return "#64748B"
    return "#DC2626" if kayit["risk"] >= 4 else "#F59E0B" if kayit["risk"] == 3 else "#16A34A"


def panel_haritasi(kayitlar):
    harita = folium.Map(location=VARSAYILAN_MERKEZ, zoom_start=14)
    noktalar = [(k["enlem"], k["boylam"]) for k in kayitlar]
    for k, nokta in zip(kayitlar, noktalar):
        bilgi = (f"<b>{html.escape(k['sorun'])}</b><br>{html.escape(k['konum'])}<br>"
                 f"Risk {k['risk']}/5, {html.escape(k['durum'])}<br>"
                 f"{k['no']}, {tarih_yaz(k['zaman'])}")
        folium.CircleMarker(nokta, radius=7 + 2 * k["risk"], color="#FFFFFF", weight=2,
                            fill=True, fill_color=renk(k), fill_opacity=.9,
                            popup=folium.Popup(bilgi, max_width=260)).add_to(harita)
    if noktalar:
        harita.fit_bounds([[min(n[i] for n in noktalar) for i in (0, 1)],
                           [max(n[i] for n in noktalar) for i in (0, 1)]],
                          max_zoom=16, padding=(40, 40))
    st_folium(harita, key="panel_haritasi", height=420, use_container_width=True,
              returned_objects=[])

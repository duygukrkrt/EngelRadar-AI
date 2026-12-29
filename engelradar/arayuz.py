"""Sayfaların ortak görünümü: stil, başlık, kart ve rozetler."""

import html

import streamlit as st

from .kayit import COZULDU, INCELEMEDE

STIL = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --navy: #0B1F3A;
    --navy-2: #12305A;
    --teal: #0F766E;
    --teal-light: #2DD4BF;
    --orange: #C2410C;
    --red: #EF4444;
    --yellow: #F59E0B;
    --green: #22C55E;
    --bg: #F4F7FB;
    --card: #FFFFFF;
    --text: #0F172A;
    --muted: #64748B;
}

html, body, [class*="css"], .stApp { font-family: 'Inter', sans-serif; }
.stApp { background: var(--bg); }
header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }

.block-container { max-width: 1150px; padding-top: 4rem; padding-bottom: 4rem; }

[data-testid="stSidebar"] { background: var(--navy); }
[data-testid="stSidebar"] * { color: #E2E8F0 !important; }
[data-testid="stSidebar"] .brand { font-size: 1.5rem; font-weight: 800; color: #fff !important; }
[data-testid="stSidebar"] .brand span { font-size: inherit; color: var(--teal-light) !important; }
[data-testid="stSidebar"] .tag { font-size: .85rem; color: #94A3B8 !important; margin-bottom: 1.5rem; }

.hero {
    background: linear-gradient(135deg, var(--navy) 0%, var(--navy-2) 60%, #0E7490 100%);
    border-radius: 24px; padding: 2.6rem 2.6rem; color: #fff; margin-bottom: 1.6rem;
    position: relative; overflow: hidden;
    box-shadow: 0 20px 40px -20px rgba(11,31,58,.6);
}
.hero::after {
    content: "♿"; position: absolute; right: 2rem; top: -1rem; font-size: 11rem;
    opacity: .08; line-height: 1;
}
.hero .pill {
    display: inline-block; background: rgba(20,184,166,.18); color: #5EEAD4;
    border: 1px solid rgba(94,234,212,.4); padding: .3rem .9rem; border-radius: 999px;
    font-size: .8rem; font-weight: 600; letter-spacing: .04em; margin-bottom: 1rem;
}
.hero h1 { color: #fff; font-size: 2.6rem; font-weight: 800; margin: 0 0 .5rem 0; line-height: 1.15; }
.hero h1 em { font-style: normal; color: var(--teal-light); }
.hero p { color: #CBD5E1; font-size: 1.15rem; margin: 0; max-width: 640px; }

.card {
    background: var(--card); border-radius: 18px; padding: 1.5rem 1.6rem;
    box-shadow: 0 1px 2px rgba(15,23,42,.05), 0 8px 24px -12px rgba(15,23,42,.12);
    border: 1px solid #E8EEF5; margin-bottom: 1rem;
}
.card h3 { margin: 0 0 .8rem 0; font-size: 1.25rem; font-weight: 700; color: var(--text); }

.kpi { border-left: 6px solid var(--teal); padding: 1.2rem 1.4rem; }
.kpi .label { font-size: .8rem; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); font-weight: 600; }
.kpi .value { font-size: 2.6rem; font-weight: 800; color: var(--text); line-height: 1.1; margin: .25rem 0; }
.kpi .delta { font-size: .85rem; font-weight: 600; color: #0F766E; }
.kpi.red    { border-left-color: var(--red); }    .kpi.red .delta { color: var(--red); }
.kpi.green  { border-left-color: var(--green); }  .kpi.green .delta { color: #15803D; }

.step { display: flex; gap: .9rem; align-items: flex-start; margin-bottom: 1rem; }
.step .num {
    min-width: 36px; height: 36px; border-radius: 50%; background: var(--teal);
    color: #fff; font-weight: 700; display: flex; align-items: center; justify-content: center;
}
.step b { display: block; color: var(--text); }
.step small { color: var(--muted); font-size: .9rem; }

.badge { padding: .25rem .75rem; border-radius: 999px; font-size: .82rem; font-weight: 600; white-space: nowrap; }
.b-red { background: #FEE2E2; color: #B91C1C; }
.b-yel { background: #FEF3C7; color: #B45309; }
.b-grn { background: #DCFCE7; color: #15803D; }
.b-blu { background: #DBEAFE; color: #1D4ED8; }
.b-gri { background: #E2E8F0; color: #475569; }

table.tbl { width: 100%; border-collapse: collapse; }
table.tbl th { text-align: left; font-size: .78rem; text-transform: uppercase; letter-spacing: .06em;
               color: var(--muted); padding: .7rem .8rem; border-bottom: 2px solid #E8EEF5; }
table.tbl td { padding: .95rem .8rem; border-bottom: 1px solid #EEF2F7; font-size: 1rem; }
table.tbl tr:hover td { background: #F8FAFC; }
.mono { font-family: ui-monospace, Menlo, monospace; font-weight: 600; color: var(--navy-2); }

.stTextArea textarea:disabled { -webkit-text-fill-color: var(--text); color: var(--text); }
.stTextInput input { border-radius: 12px; padding: .8rem 1rem; font-size: 1rem; }
[data-testid="stFileUploaderDropzone"] {
    border: 2px dashed var(--teal); background: #F0FDFA; border-radius: 16px; padding: 1.6rem;
}
/* Streamlit bu düğmenin yazısını değiştirmeye izin vermiyor. */
[data-testid="stFileUploaderDropzone"] button p { font-size: 0; }
[data-testid="stFileUploaderDropzone"] button p::after { content: "Fotoğraf Seç"; font-size: 1rem; }

.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button,
.stLinkButton > a {
    background: var(--orange); color: #fff; border: none; border-radius: 12px;
    padding: .75rem 1.6rem; font-weight: 700; font-size: 1.05rem;
}
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover, .stLinkButton > a:hover,
.stButton > button:active, .stButton > button:focus { background: #9A3412; color: #fff; }
.stButton > button:disabled, .stLinkButton > a[disabled], .stLinkButton > a[aria-disabled="true"],
.stLinkButton > button:disabled { background: #E2E8F0; color: #475569; }

.tbl-kap { overflow-x: auto; }
.gecmis { list-style: none; margin: 0; padding: 0; }
.gecmis li { padding: .5rem 0 .5rem 1rem; border-left: 3px solid var(--teal); }
.gecmis small { color: var(--muted); margin-left: .5rem; }
.ornek { font-size: .75rem; color: var(--muted); font-weight: 500; }
@media (max-width: 640px) {
    .hero { padding: 1.6rem 1.4rem; }
    .hero h1 { font-size: 1.8rem; }
}
</style>
"""


def stil_uygula():
    st.html(STIL)


def ust_baslik(etiket, baslik_html, aciklama):
    st.html(f'<div class="hero"><div class="pill">{etiket}</div>'
            f"<h1>{baslik_html}</h1><p>{aciklama}</p></div>")


def risk_rozet(p):
    if p >= 4:
        return f'<span class="badge b-red">● {p}/5 Kritik</span>'
    if p == 3:
        return f'<span class="badge b-yel">● {p}/5 Orta</span>'
    return f'<span class="badge b-grn">● {p}/5 Düşük</span>'


def durum_rozet(d):
    sinif = {COZULDU: "b-grn", INCELEMEDE: "b-yel"}.get(d, "b-blu")
    return f'<span class="badge {sinif}">{html.escape(d)}</span>'

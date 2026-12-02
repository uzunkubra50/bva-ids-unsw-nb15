"""Ortak sunum ve analiz arayuzu (4 sekmeli Streamlit dashboard).

Calistirma (proje kokunden):
    streamlit run app/dashboard.py
"""
from pathlib import Path
import sys
import streamlit as st

PROJE = Path(__file__).resolve().parent.parent
if str(PROJE) not in sys.path:
    sys.path.insert(0, str(PROJE))

from app.sections import (
    sec1_veri_kubra,
    sec2_spark_fetih,
    sec3_model_ali,
    sec4_mimari_burhan,
)

st.set_page_config(
    page_title="Proje 6 · Siber Güvenlik Loglarında Saldırı Tespiti (UNSW-NB15)",
    page_icon="🛡️",
    layout="wide",
)

# Hocanin sunum kurali: beyaz arka plan, siyah yazi, sade tipografi
st.markdown(
    """
    <style>
    .stApp { background-color: #FFFFFF; color: #111111; }
    .footer-bar {
        margin-top: 2.5rem;
        padding-top: 0.75rem;
        border-top: 1px solid #D9DFE7;
        font-size: 0.88rem;
        color: #333333;
        display: flex;
        justify-content: space-between;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Proje 6: Siber Güvenlik Loglarında Saldırı Tespiti (UNSW-NB15)")
st.caption(
    "Selçuk Üniversitesi · Teknoloji Fakültesi · Bilgisayar Mühendisliği · "
    "Büyük Veri Analitiği (2026–2027 Güz) · Doç. Dr. Ahmet Cevahir Çınar"
)

with st.sidebar:
    st.header("Proje Bilgisi")
    st.markdown("**Araştırma Sorusu:**\n> *Güvenlik analitiğinde hız mı, doğruluk mu daha kritik?*")
    st.divider()
    st.markdown(
        "**Ekip ve Bölümler**\n"
        "1. **Kübra Uzun** (233311053) — Veri & Özellik\n"
        "2. **Fetih Çakmak** (233311050) — Spark Analizi\n"
        "3. **Ali Hüseyinoğlu** (233311068) — Makine Öğrenmesi\n"
        "4. **Burhan Taş** (223311046) — Mimari & Performans"
    )
    st.divider()
    st.caption("Her üye kendi bölümünü `app/sections/` altındaki ilgili dosyada geliştirir.")

tab1, tab2, tab3, tab4 = st.tabs([
    "1 · Veri & Özellik (Kübra)",
    "2 · Spark Analizi (Fetih)",
    "3 · Makine Öğrenmesi (Ali)",
    "4 · Mimari & Performans (Burhan)",
])

with tab1:
    sec1_veri_kubra.render(PROJE)

with tab2:
    sec2_spark_fetih.render(PROJE)

with tab3:
    sec3_model_ali.render(PROJE)

with tab4:
    sec4_mimari_burhan.render(PROJE)

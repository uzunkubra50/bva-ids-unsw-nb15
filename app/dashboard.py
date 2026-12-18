"""Ortak sunum ve analiz arayuzu (4 sekmeli acik tema SOC tarzi Streamlit dashboard).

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
    page_title="BVA Proje 6 · Siber Güvenlik Loglarında Saldırı Tespiti",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Tahtada/projeksiyonda yuksek kontrastli acik tema (beyaz kartlar, siyah yazi)
st.markdown(
    """
    <style>
    .stApp { background-color: #F8FAFC; color: #111827; }
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #E5E7EB;
    }
    .bva-topbar {
        background: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 12px;
        padding: 14px 20px;
        margin-bottom: 14px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px;
    }
    .bva-card {
        background: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 12px;
        padding: 16px 18px;
        margin-bottom: 12px;
    }
    .bva-kpi {
        background: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 12px;
        padding: 14px 16px;
    }
    .bva-kpi-head {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 4px;
        font-size: 0.78rem;
        color: #4B5563;
        font-weight: 600;
    }
    .bva-kpi-val {
        font-size: clamp(1.1rem, 1.45vw, 1.45rem);
        font-weight: 700;
        color: #111827;
        margin: 6px 0 2px 0;
        white-space: nowrap;
    }
    .bva-kpi-sub { font-size: 0.78rem; color: #6B7280; }
    .pill {
        display: inline-block;
        padding: 2px 9px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 600;
    }
    .pill-green { background: #E8F5E9; color: #1B5E20; }
    .pill-amber { background: #FEF3C7; color: #92400E; }
    .pill-red   { background: #FEE2E2; color: #991B1B; }
    .pill-gray  { background: #F3F4F6; color: #374151; }
    .pill-purple{ background: #F3E8FF; color: #581C87; }
    .topo-wrap {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 6px;
        flex-wrap: wrap;
        padding: 10px 4px;
    }
    .topo-node {
        flex: 1;
        min-width: 115px;
        background: #F9FAFB;
        border: 1.5px solid #D1D5DB;
        border-radius: 10px;
        padding: 10px 10px;
        text-align: center;
    }
    .topo-node.ok { border-color: #2E6F40; background: #F0FDF4; }
    .topo-arrow { color: #9CA3AF; font-weight: 700; font-size: 1.1rem; }
    .timeline-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 6px;
        padding: 8px 10px;
        border-radius: 8px;
        background: #F9FAFB;
        border: 1px solid #F3F4F6;
        margin-bottom: 6px;
        font-size: 0.82rem;
    }
    .footer-bar {
        margin-top: 2rem;
        padding: 12px 16px;
        background: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 10px;
        font-size: 0.86rem;
        color: #111827;
        display: flex;
        justify-content: space-between;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- Sol Kenar Cubugu (1. tasarim tarzi) ---
with st.sidebar:
    st.markdown("### 🛡️ BVA · Proje 6")
    st.caption("Siber Güvenlik Loglarında Saldırı Tespiti")
    st.divider()

    bolum = st.radio(
        "Sunum Bölümleri",
        [
            "1 · Veri & Özellik (Kübra)",
            "2 · Spark Analizi (Fetih)",
            "3 · Makine Öğrenmesi (Ali)",
            "4 · Mimari & Performans (Burhan)",
        ],
    )

    # Projeksiyon icin tum sekmelerin ana icerigini birlikte buyutur (grafikler dahil)
    YAZI_OLCEK = {"Normal": 1.0, "Büyük": 1.15, "Projeksiyon": 1.3}
    yazi = st.segmented_control(
        "Yazı boyutu", list(YAZI_OLCEK), default="Normal", key="yazi_boyutu"
    ) or "Normal"
    st.markdown(
        f"<style>[data-testid='stMainBlockContainer'] {{ zoom: {YAZI_OLCEK[yazi]}; }}"
        "[data-testid='stMain'] { overflow-x: hidden; }</style>",
        unsafe_allow_html=True,
    )

    st.divider()
    st.markdown("**Araştırma Sorusu**")
    st.caption("*Güvenlik analitiğinde hız mı, doğruluk mu daha kritik?*")

    # Sol alt hazirlik karti (gercek dosya kontrolu)
    res_dir = PROJE / "docs" / "results"
    beklenen = [
        res_dir / "kalite_once_sonra.csv",
        res_dir / "sinif_dagilimi.csv",
        res_dir / "csv_vs_parquet.csv",
        res_dir / "veri_boyutlari.csv",
        res_dir / "ozellik_tablosu.csv",
        PROJE / "docs" / "veri_sozlugu.md",
    ]
    hazir = sum(p.exists() for p in beklenen)
    yuzde = int(round(100 * hazir / len(beklenen)))
    st.markdown(
        f"""
        <div class="bva-card" style="margin-top:14px;">
            <div style="font-size:0.78rem;font-weight:600;color:#4B5563;">Bölüm 1 Hazırlık</div>
            <div style="font-size:1.6rem;font-weight:700;color:#111827;margin:4px 0;">%{yuzde}</div>
            <div style="font-size:0.78rem;color:#2E6F40;font-weight:600;">{hazir}/{len(beklenen)} çıktı hazır</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.progress(hazir / len(beklenen))
    st.caption("Selçuk Üniv. · Bilgisayar Müh. · 2026–2027 Güz")

# --- Ust Bar ---
aktif_sahip = {
    "1 · Veri & Özellik (Kübra)": ("Kübra Uzun · 233311053", "Veri & Özellik Mühendisliği"),
    "2 · Spark Analizi (Fetih)": ("Fetih Çakmak · 233311050", "Spark Analizi"),
    "3 · Makine Öğrenmesi (Ali)": ("Ali Hüseyinoğlu · 233311068", "Makine Öğrenmesi"),
    "4 · Mimari & Performans (Burhan)": ("Burhan Taş · 223311046", "Mimari & Performans"),
}[bolum]

st.markdown(
    f"""
    <div class="bva-topbar">
        <div>
            <span style="font-weight:700;font-size:1.05rem;color:#111827;">UNSW-NB15 Saldırı Tespiti</span>
            <span class="pill pill-gray" style="margin-left:8px;">{aktif_sahip[1]}</span>
        </div>
        <div style="display:flex;align-items:center;gap:10px;font-size:0.84rem;">
            <span class="pill pill-green">● UNSW-NB15</span>
            <span style="color:#374151;font-weight:600;">{aktif_sahip[0]}</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Aktif Bolumu Yukle ---
if bolum.startswith("1"):
    sec1_veri_kubra.render(PROJE)
elif bolum.startswith("2"):
    sec2_spark_fetih.render(PROJE)
elif bolum.startswith("3"):
    sec3_model_ali.render(PROJE)
else:
    sec4_mimari_burhan.render(PROJE)

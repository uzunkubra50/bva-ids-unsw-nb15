"""Bolum 2: Spark Analizi — Fetih Cakmak (233311050).

Bu dosya Fetih tarafindan `fetih-spark` dalinda doldurulacaktir.
"""
from pathlib import Path
import streamlit as st


def render(proje: Path):
    st.header("2. Spark Analizi")
    st.info(
        "Bu bölüm **Fetih Çakmak (233311050)** tarafından `fetih-spark` dalında "
        "`notebooks/02_spark_analiz.ipynb` çıktılarıyla doldurulacaktır."
    )
    st.markdown(
        "**Planlanan içerik:**\n"
        "- En çok bağlantı kuran ilk 10 IP\n"
        "- Saatlik trafik yoğunluğu ve protokol dağılımı\n"
        "- Saldırı türüne göre ortalama bayt/paket ve port tarama / DoS örüntüleri"
    )
    st.markdown(
        '<div class="footer-bar">'
        '<span>Bölüm 2 · Spark Analizi</span>'
        '<span><b>233311050 — Fetih Çakmak</b></span>'
        "</div>",
        unsafe_allow_html=True,
    )

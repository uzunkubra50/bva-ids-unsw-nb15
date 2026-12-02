"""Bolum 4: Mimari ve Performans — Burhan Tas (223311046).

Bu dosya Burhan tarafindan `burhan-mimari` dalinda doldurulacaktir.
"""
from pathlib import Path
import streamlit as st


def render(proje: Path):
    st.header("4. Mimari ve Performans")
    st.info(
        "Bu bölüm **Burhan Taş (223311046)** tarafından `burhan-mimari` dalında "
        "`notebooks/04_mimari_performans.ipynb` ve `docs/` çıktılarıyla doldurulacaktır."
    )
    st.markdown(
        "**Planlanan içerik:**\n"
        "- Uçtan uca sistem mimarisi (Batch vs. Kafka + Spark Structured Streaming)\n"
        "- Throughput, gecikme (latency) ve CSV vs. Parquet performans özeti\n"
        "- Araştırma sorusu değerlendirmesi: *Güvenlik analitiğinde hız mı, doğruluk mu daha kritik?*"
    )
    st.markdown(
        '<div class="footer-bar">'
        '<span>Bölüm 4 · Mimari ve Performans</span>'
        '<span><b>223311046 — Burhan Taş</b></span>'
        "</div>",
        unsafe_allow_html=True,
    )

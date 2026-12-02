"""Bolum 3: Makine Ogrenmesi — Ali Huseyinoglu (233311068).

Bu dosya Ali tarafindan `ali-model` dalinda doldurulacaktir.
"""
from pathlib import Path
import streamlit as st


def render(proje: Path):
    st.header("3. Makine Öğrenmesi")
    st.info(
        "Bu bölüm **Ali Hüseyinoğlu (233311068)** tarafından `ali-model` dalında "
        "`notebooks/03_model.ipynb` çıktılarıyla doldurulacaktır."
    )
    st.markdown(
        "**Planlanan içerik:**\n"
        "- Precision, Recall, F1-Score ve Confusion Matrix\n"
        "- Eğitim süresi vs. veri boyutu (100k / 1M / 5M)\n"
        "- Spark ML vs. scikit-learn karşılaştırması ve özellik önemlilikleri"
    )
    st.markdown(
        '<div class="footer-bar">'
        '<span>Bölüm 3 · Makine Öğrenmesi</span>'
        '<span><b>233311068 — Ali Hüseyinoğlu</b></span>'
        "</div>",
        unsafe_allow_html=True,
    )

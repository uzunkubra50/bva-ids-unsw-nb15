"""Bolum 1: Veri ve Ozellik Muhendisligi — Kubra Uzun (233311053).

1. tasarimin (acik tema, 2 sutunlu kart duzeni, 4 KPI karti) ve
2. tasarimin (veri hatti topolojisi + adim zaman cizelgesi) birlesimi.
Tum veriler notebooks/01_veri_hazirlama.ipynb gercek ciktilarindan okunur.
"""
from pathlib import Path
import pandas as pd
import streamlit as st


def _csv_oku(path: Path, **kwargs):
    return pd.read_csv(path, **kwargs) if path.exists() else None


def _kpi_kart(baslik: str, deger: str, alt: str, rozet: str, rozet_sinif: str = "pill-gray"):
    st.markdown(
        f"""
        <div class="bva-kpi">
            <div class="bva-kpi-head">
                <span>{baslik}</span>
                <span class="pill {rozet_sinif}">{rozet}</span>
            </div>
            <div class="bva-kpi-val">{deger}</div>
            <div class="bva-kpi-sub">{alt}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _eksik_uyarisi(dosya_adi: str):
    st.info(
        f"`{dosya_adi}` henüz üretilmedi. "
        "Önce `notebooks/01_veri_hazirlama.ipynb` çalıştırıldığında bu alan otomatik dolacaktır."
    )


def render(proje: Path):
    res = proje / "docs" / "results"
    fig = proje / "docs" / "figures"
    raw = proje / "data" / "raw"

    kalite = _csv_oku(res / "kalite_once_sonra.csv", index_col=0)
    dag = _csv_oku(res / "sinif_dagilimi.csv")
    fmt = _csv_oku(res / "csv_vs_parquet.csv", index_col=0)
    boyut = _csv_oku(res / "veri_boyutlari.csv")
    oz_tablo = _csv_oku(res / "ozellik_tablosu.csv")
    olcum = _csv_oku(res / "kubra_olcumler.csv")

    ham_var = len(list(raw.glob("UNSW-NB15_[0-9].csv"))) == 4
    feat_path = next(
        (p for p in [raw / "NUSW-NB15_features.csv", raw / "UNSW-NB15_features.csv"] if p.exists()),
        None,
    )

    st.markdown("## Veri Hazırlama ve Özellik Mühendisliği")
    st.caption(
        "Ham UNSW-NB15 ağ loglarının explicit şema ile okunması, temizlenmesi, Parquet'e dönüştürülmesi, "
        "100k / 1M / 5M ölçeklenmesi ve güvenlik odaklı özelliklerin çıkarılması."
    )

    # --- 2 Sutunlu Asimetrik Govde (1. tasarim gibi: Sol ~2.3, Sag ~1) ---
    sol, sag = st.columns([2.3, 1], gap="large")

    with sol:
        # 1) Veri Hatti Topolojisi (2. tasarimdan acik tema uyarlamasi)
        adimlar_topo = [
            ("Ham CSV", "4 dosya", ham_var),
            ("Explicit Şema", "49 sütun", feat_path is not None),
            ("Temizlik", "NaN / Tekrar", kalite is not None),
            ("Özellikler", "1 dk pencere", oz_tablo is not None),
            ("Parquet & 5M", "100k / 1M / 5M", boyut is not None),
        ]
        node_html = []
        for idx, (ad, alt, ok) in enumerate(adimlar_topo):
            cls = "ok" if ok else ""
            rozet = '<span class="pill pill-green">Hazır</span>' if ok else '<span class="pill pill-gray">Bekliyor</span>'
            node_html.append(
                f'<div class="topo-node {cls}">'
                f'<div style="font-weight:700;font-size:0.86rem;color:#111827;">{ad}</div>'
                f'<div style="font-size:0.74rem;color:#6B7280;margin:2px 0 6px 0;">{alt}</div>'
                f"{rozet}</div>"
            )
            if idx < len(adimlar_topo) - 1:
                node_html.append('<div class="topo-arrow">→</div>')

        st.markdown(
            f'<div class="bva-card">'
            f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">'
            f'<span style="font-weight:700;font-size:0.95rem;">Veri İşleme Hattı (Pipeline Topology)</span>'
            f'<span style="font-size:0.78rem;color:#6B7280;">SEED = 42 · PySpark</span></div>'
            f'<div class="topo-wrap">{"".join(node_html)}</div></div>',
            unsafe_allow_html=True,
        )

        # 2) 4 KPI Karti (1. tasarimdaki Security / Availability / Integrity / Confid. kartlari gibi)
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            if kalite is not None and "satir" in kalite.index:
                ham_n = int(kalite.loc["satir", "once"])
                _kpi_kart("Ham Kayıt", f"{ham_n:,}", "4 ham CSV toplamı", "Doğrulandı", "pill-green")
            else:
                _kpi_kart("Ham Kayıt", "—", "UNSW-NB15_1..4.csv", "Bekliyor", "pill-gray")
        with k2:
            if kalite is not None and "satir" in kalite.index:
                temiz_n = int(kalite.loc["satir", "sonra"])
                silinen = int(kalite.loc["satir", "once"]) - temiz_n
                _kpi_kart("Temiz Kayıt", f"{temiz_n:,}", f"{silinen:,} satır temizlendi", "Temiz", "pill-green")
            else:
                _kpi_kart("Temiz Kayıt", "—", "kalite_once_sonra.csv", "Bekliyor", "pill-gray")
        with k3:
            if dag is not None and {"attack_cat", "count"}.issubset(dag.columns):
                tot = dag["count"].sum()
                att = dag.loc[dag["attack_cat"] != "Normal", "count"].sum()
                _kpi_kart("Saldırı Oranı", f"%{100 * att / tot:.2f}", "10 sınıf (dengesiz)", "Dengesiz", "pill-amber")
            else:
                _kpi_kart("Saldırı Oranı", "—", "sinif_dagilimi.csv", "Bekliyor", "pill-gray")
        with k4:
            if fmt is not None and "disk_mb" in fmt.columns and {"CSV", "Parquet"}.issubset(fmt.index):
                oran = fmt.loc["CSV", "disk_mb"] / fmt.loc["Parquet", "disk_mb"]
                _kpi_kart("Parquet Kazancı", f"{oran:.2f}x", "CSV'ye göre daha küçük", "Optimal", "pill-purple")
            else:
                _kpi_kart("Parquet Kazancı", "—", "csv_vs_parquet.csv", "Bekliyor", "pill-gray")

        st.write("")

        # 3) Detay Alt Sekmeleri
        t1, t2, t3, t4, t5, t6 = st.tabs([
            "Şema (49 Sütun)",
            "Veri Kalitesi",
            "Sınıf Dağılımı",
            "CSV vs. Parquet",
            "100k / 1M / 5M",
            "Özellikler & Süre",
        ])

        with t1:
            if feat_path is not None:
                feat = pd.read_csv(feat_path, encoding="cp1252")
                feat.columns = [c.strip() for c in feat.columns]
                ara = st.text_input("Sütun veya açıklama ara", placeholder="ör. port, ttl, byte...", key="kubra_ara")
                if ara.strip():
                    mask = feat.astype(str).apply(lambda r: ara.lower() in " ".join(r).lower(), axis=1)
                    feat = feat[mask]
                st.dataframe(feat, use_container_width=True, hide_index=True)
            else:
                sozluk = proje / "docs" / "veri_sozlugu.md"
                st.markdown(sozluk.read_text(encoding="utf-8")) if sozluk.exists() else _eksik_uyarisi("docs/veri_sozlugu.md")

        with t2:
            if kalite is not None:
                st.dataframe(kalite, use_container_width=True)
            else:
                _eksik_uyarisi("docs/results/kalite_once_sonra.csv")

        with t3:
            img = fig / "sinif_dagilimi.png"
            st.image(str(img), use_container_width=True) if img.exists() else _eksik_uyarisi("docs/figures/sinif_dagilimi.png")
            if dag is not None:
                st.dataframe(dag, use_container_width=True, hide_index=True)

        with t4:
            img = fig / "csv_vs_parquet.png"
            st.image(str(img), use_container_width=True) if img.exists() else _eksik_uyarisi("docs/figures/csv_vs_parquet.png")
            if fmt is not None:
                st.dataframe(fmt, use_container_width=True)

        with t5:
            img = fig / "veri_boyutlari.png"
            st.image(str(img), use_container_width=True) if img.exists() else _eksik_uyarisi("docs/figures/veri_boyutlari.png")
            if boyut is not None:
                st.dataframe(boyut, use_container_width=True, hide_index=True)

        with t6:
            if oz_tablo is not None:
                st.dataframe(oz_tablo, use_container_width=True, hide_index=True)
            else:
                _eksik_uyarisi("docs/results/ozellik_tablosu.csv")
            img = fig / "port_tarama_gostergesi.png"
            if img.exists():
                st.image(str(img), use_container_width=True)
            if olcum is not None:
                st.subheader("Adım Bazlı Süre & JVM Bellek")
                st.dataframe(olcum, use_container_width=True, hide_index=True)

    # --- Sag Yan Panel (1. ve 2. tasarimdaki Kritik Bulgular + Zaman Cizelgesi + Kaynaklar) ---
    with sag:
        # Kritik Notlar
        st.markdown(
            """
            <div class="bva-card">
                <div style="font-size:0.78rem;font-weight:700;color:#4B5563;letter-spacing:0.04em;margin-bottom:10px;">
                    KRİTİK VERİ BULGULARI
                </div>
                <div class="timeline-row">
                    <span>Sınıf dengesizliği (Ali'ye not)</span>
                    <span class="pill pill-amber">F1 / Recall</span>
                </div>
                <div class="timeline-row">
                    <span>5M ölçek seti yöntemi</span>
                    <span class="pill pill-purple">Sentetik</span>
                </div>
                <div class="timeline-row">
                    <span>Ham şema stratejisi</span>
                    <span class="pill pill-green">Explicit</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Adim Zaman Cizelgesi (2. tasarimdaki sag panel gibi)
        adim_durum = [
            ("1. Veri Sözlüğü", (proje / "docs" / "veri_sozlugu.md").exists()),
            ("2. Kalite Temizliği", kalite is not None),
            ("3. Sınıf Dağılımı", dag is not None),
            ("4. CSV vs. Parquet", fmt is not None),
            ("5. 100k / 1M / 5M", boyut is not None),
            ("6. Özellik Çıkarımı", oz_tablo is not None),
        ]
        rows_html = "".join(
            f'<div class="timeline-row"><span>{ad}</span>'
            f'<span class="pill {"pill-green" if ok else "pill-gray"}">{"Hazır" if ok else "Bekliyor"}</span></div>'
            for ad, ok in adim_durum
        )
        st.markdown(
            f'<div class="bva-card">'
            f'<div style="font-size:0.78rem;font-weight:700;color:#4B5563;letter-spacing:0.04em;margin-bottom:10px;">'
            f'İŞLEM ZAMAN ÇİZELGESİ</div>{rows_html}</div>',
            unsafe_allow_html=True,
        )

        # Ekibe Teslim Baglantilari (1. tasarimdaki Evidence Connectors karti gibi)
        st.markdown(
            """
            <div class="bva-card">
                <div style="font-size:0.78rem;font-weight:700;color:#4B5563;letter-spacing:0.04em;margin-bottom:10px;">
                    EKİBE TESLİM ÇIKTILARI
                </div>
                <div class="timeline-row"><span>Fetih (Spark)</span><span class="pill pill-gray">unsw_nb15_features</span></div>
                <div class="timeline-row"><span>Ali (ML)</span><span class="pill pill-gray">100k / 1M / 5M</span></div>
                <div class="timeline-row"><span>Burhan (Mimari)</span><span class="pill pill-gray">csv_vs_parquet</span></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Alt bilgi (hocanin sunum kurali)
    st.markdown(
        '<div class="footer-bar">'
        '<span>Bölüm 1 · Veri ve Özellik Mühendisliği · UNSW-NB15</span>'
        '<span><b>233311053 — Kübra Uzun</b></span>'
        "</div>",
        unsafe_allow_html=True,
    )

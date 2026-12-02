"""Bolum 1: Veri ve Ozellik Muhendisligi — Kubra Uzun (233311053).

Bu sekme notebooks/01_veri_hazirlama.ipynb tarafindan uretilen gercek
docs/results/*.csv ve docs/figures/*.png ciktilarini okur. Sahte veri icermez.
"""
from pathlib import Path
import pandas as pd
import streamlit as st


def _csv_oku(path: Path, **kwargs):
    if not path.exists():
        return None
    return pd.read_csv(path, **kwargs)


def _eksik_uyarisi(dosya_adi: str):
    st.info(
        f"`{dosya_adi}` henüz üretilmedi. "
        "Önce `notebooks/01_veri_hazirlama.ipynb` defterini çalıştırın; "
        "çıktı oluştuğunda bu alan otomatik dolacaktır."
    )


def _alt_bilgi():
    st.markdown(
        '<div class="footer-bar">'
        '<span>Bölüm 1 · Veri ve Özellik Mühendisliği</span>'
        '<span><b>233311053 — Kübra Uzun</b></span>'
        "</div>",
        unsafe_allow_html=True,
    )


def render(proje: Path):
    res = proje / "docs" / "results"
    fig = proje / "docs" / "figures"
    raw = proje / "data" / "raw"

    st.header("1. Veri Hazırlama ve Özellik Mühendisliği")
    st.markdown(
        "UNSW-NB15 ham CSV loglarının şema doğrulaması, temizliği, sınıf dengesizliği analizi, "
        "**CSV vs. Parquet** karşılaştırması, **100k / 1M / 5M** ölçekleme ve güvenlik odaklı özellik çıkarımı."
    )

    # --- Ust ozet metrikleri (gercek sonuclardan otomatik) ---
    kalite = _csv_oku(res / "kalite_once_sonra.csv", index_col=0)
    dag = _csv_oku(res / "sinif_dagilimi.csv")
    fmt = _csv_oku(res / "csv_vs_parquet.csv", index_col=0)

    c1, c2, c3, c4 = st.columns(4)
    if kalite is not None and "satir" in kalite.index:
        ham_n = int(kalite.loc["satir", "once"])
        temiz_n = int(kalite.loc["satir", "sonra"])
        c1.metric("Ham Kayıt", f"{ham_n:,}")
        c2.metric("Temiz Kayıt", f"{temiz_n:,}", delta=f"{temiz_n - ham_n:,}")
    else:
        c1.metric("Ham Kayıt", "—")
        c2.metric("Temiz Kayıt", "—")

    if dag is not None and {"attack_cat", "count"}.issubset(dag.columns):
        toplam = dag["count"].sum()
        saldiri = dag.loc[dag["attack_cat"] != "Normal", "count"].sum()
        c3.metric("Saldırı Oranı", f"%{100 * saldiri / toplam:.2f}" if toplam else "—")
    else:
        c3.metric("Saldırı Oranı", "—")

    if fmt is not None and "disk_mb" in fmt.columns and {"CSV", "Parquet"}.issubset(fmt.index):
        oran = fmt.loc["CSV", "disk_mb"] / fmt.loc["Parquet", "disk_mb"]
        c4.metric("Parquet Sıkıştırma", f"{oran:.2f}x küçük")
    else:
        c4.metric("Parquet Sıkıştırma", "—")

    st.divider()

    # --- Alt sekmeler (sunum akisina uygun) ---
    s1, s2, s3, s4, s5, s6 = st.tabs([
        "Şema & Veri Sözlüğü",
        "Veri Kalitesi",
        "Sınıf Dağılımı",
        "CSV vs. Parquet",
        "100k / 1M / 5M Ölçek",
        "Özellikler & Ölçümler",
    ])

    # 1) Sema ve veri sozlugu
    with s1:
        st.subheader("Explicit Schema ve Veri Sözlüğü (49 Sütun)")
        feat_path = next(
            (p for p in [raw / "NUSW-NB15_features.csv", raw / "UNSW-NB15_features.csv"] if p.exists()),
            None,
        )
        if feat_path is not None:
            feat = pd.read_csv(feat_path, encoding="cp1252")
            feat.columns = [c.strip() for c in feat.columns]
            st.caption(f"Kaynak: `{feat_path.name}` (cp1252) · `inferSchema` yerine explicit schema kullanılır.")
            st.dataframe(feat, use_container_width=True, hide_index=True)
        else:
            sozluk = proje / "docs" / "veri_sozlugu.md"
            if sozluk.exists():
                st.markdown(sozluk.read_text(encoding="utf-8"))
            else:
                _eksik_uyarisi("docs/veri_sozlugu.md")

    # 2) Veri kalitesi (once / sonra)
    with s2:
        st.subheader("Veri Kalitesi: Temizlik Öncesi ve Sonrası")
        if kalite is not None:
            st.dataframe(kalite, use_container_width=True)
            st.markdown(
                "**Temizlik kararları:** `attack_cat` boş + `label=0` → `Normal`; "
                "sayısal olmayan port (`-`) → `-1`; `NaN/Infinity` → `0`; "
                "birebir tekrar eden satırlar silinir (`DROP_DUPLICATES=True`)."
            )
        else:
            _eksik_uyarisi("docs/results/kalite_once_sonra.csv")

    # 3) Sinif dagilimi
    with s3:
        st.subheader("Normal / Saldırı Sınıf Dağılımı (Sınıf Dengesizliği)")
        img = fig / "sinif_dagilimi.png"
        if img.exists():
            st.image(str(img), use_container_width=True)
        else:
            _eksik_uyarisi("docs/figures/sinif_dagilimi.png")

        if dag is not None:
            st.dataframe(dag, use_container_width=True, hide_index=True)
            st.warning(
                "**Ali'ye (ML) Not:** Sınıflar arası ciddi dengesizlik nedeniyle yalnızca *accuracy* yanıltıcıdır; "
                "değerlendirmede **Precision, Recall, F1-Score** ve **Confusion Matrix** kullanılmalıdır."
            )

    # 4) CSV vs Parquet
    with s4:
        st.subheader("CSV vs. Parquet Performans Karşılaştırması (Burhan ile Ortak)")
        img = fig / "csv_vs_parquet.png"
        if img.exists():
            st.image(str(img), use_container_width=True)
        else:
            _eksik_uyarisi("docs/figures/csv_vs_parquet.png")

        if fmt is not None:
            st.dataframe(fmt, use_container_width=True)
            st.markdown(
                "**Neden Parquet kazanır?** Sütun bazlı depolama (*column pruning*), "
                "sütun içi dictionary/Snappy sıkıştırma ve gömülü şema/istatistikler (*predicate pushdown*)."
            )
        else:
            _eksik_uyarisi("docs/results/csv_vs_parquet.csv")

    # 5) 100k / 1M / 5M olcekler
    with s5:
        st.subheader("3 Ölçekli Deney Setleri: 100 bin / 1 milyon / 5 milyon")
        img = fig / "veri_boyutlari.png"
        if img.exists():
            st.image(str(img), use_container_width=True)
        else:
            _eksik_uyarisi("docs/figures/veri_boyutlari.png")

        boyut = _csv_oku(res / "veri_boyutlari.csv")
        if boyut is not None:
            st.dataframe(boyut, use_container_width=True, hide_index=True)
            st.caption(
                "100k ve 1M setleri tamamen gerçektir (`SEED=42`). 5M seti gerçek veri + zaman kaydırma ve ±%1 gürültüyle "
                "üretilmiş sentetik kopyalardan oluşur (`is_synthetic` sütunu ile ayrılır)."
            )
        else:
            _eksik_uyarisi("docs/results/veri_boyutlari.csv")

    # 6) Ozellik muhendisligi ve adim olcumleri
    with s6:
        st.subheader("Güvenlik Odaklı Özellik Çıkarımı")
        oz_tablo = _csv_oku(res / "ozellik_tablosu.csv")
        if oz_tablo is not None:
            st.dataframe(oz_tablo, use_container_width=True, hide_index=True)
        else:
            _eksik_uyarisi("docs/results/ozellik_tablosu.csv")

        img = fig / "port_tarama_gostergesi.png"
        if img.exists():
            st.image(str(img), use_container_width=True)

        st.subheader("Adım Bazlı Süre ve JVM Bellek Ölçümleri")
        olcum = _csv_oku(res / "kubra_olcumler.csv")
        if olcum is not None:
            st.dataframe(olcum, use_container_width=True, hide_index=True)
        else:
            _eksik_uyarisi("docs/results/kubra_olcumler.csv")

    _alt_bilgi()

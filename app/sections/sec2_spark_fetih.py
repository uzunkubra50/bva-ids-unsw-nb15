"""Bolum 2: Spark Analizi — Fetih Cakmak (233311050).

Kim? Ne zaman? Nasil? Ne kadar? sorulari + saldiri oruntuleri + olcek.
Tum veriler notebooks/02_spark_analiz.ipynb gercek ciktilarindan okunur
(docs/results/fetih_*.csv, docs/figures/fetih_*.png).
"""
from pathlib import Path
import pandas as pd
import streamlit as st


def _csv_oku(path: Path):
    return pd.read_csv(path) if path.exists() else None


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
        "`notebooks/02_spark_analiz.ipynb` çalıştırıldığında bu alan otomatik dolacaktır."
    )


def _gorsel(fig: Path, ad: str):
    img = fig / f"fetih_{ad}.png"
    if img.exists():
        st.image(str(img), use_container_width=True)
    else:
        _eksik_uyarisi(f"docs/figures/fetih_{ad}.png")


def _yorum(metin: str):
    st.markdown(
        f'<div class="bva-card" style="font-size:0.9rem;"><b>Yorum.</b> {metin}</div>',
        unsafe_allow_html=True,
    )


def render(proje: Path):
    res = proje / "docs" / "results"
    fig = proje / "docs" / "figures"

    ozet = _csv_oku(res / "fetih_ozet.csv")
    top10 = _csv_oku(res / "fetih_top10_ip.csv")
    saldirgan = _csv_oku(res / "fetih_top_saldirgan_ip.csv")
    alt_ag = _csv_oku(res / "fetih_alt_ag.csv")
    saatlik = _csv_oku(res / "fetih_saatlik_trafik.csv")
    oturum = _csv_oku(res / "fetih_kayit_oturumlari.csv")
    protokol = _csv_oku(res / "fetih_protokol.csv")
    bayt = _csv_oku(res / "fetih_saldiri_bayt_paket.csv")
    port_dag = _csv_oku(res / "fetih_port_tarama_dagilim.csv")
    port_top = _csv_oku(res / "fetih_port_tarama_top.csv")
    hedef_port = _csv_oku(res / "fetih_saldiri_hedef_port.csv")
    olcek = _csv_oku(res / "fetih_olcek_sureleri.csv")
    olcum = _csv_oku(res / "fetih_olcumler.csv")

    oz = dict(zip(ozet["metrik"], zip(ozet["deger"], ozet["aciklama"]))) if ozet is not None else {}

    st.markdown("## Spark Analizi: Kim? Ne zaman? Nasıl? Ne kadar?")
    st.caption(
        "Kübra'nın özellikli Parquet verisi (2 milyon+ ağ akışı) üzerinde PySpark ile IP, zaman, protokol ve "
        "saldırı türü bazlı toplama (aggregation) sorguları, pencere fonksiyonları ve ölçek ölçümleri."
    )

    sol, sag = st.columns([2.5, 1], gap="medium")

    with sol:
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            if "toplam_kayit" in oz:
                _kpi_kart("Analiz Edilen Kayıt", f"{int(oz['toplam_kayit'][0]):,}", "temiz + özellikli veri", "Spark", "pill-green")
            else:
                _kpi_kart("Analiz Edilen Kayıt", "—", "fetih_ozet.csv", "Bekliyor")
        with k2:
            if "saldirgan_ag" in oz:
                _kpi_kart("Saldırgan Ağ", str(oz["saldirgan_ag"][0]), oz["saldirgan_ag"][1], "Tespit", "pill-red")
            else:
                _kpi_kart("Saldırgan Ağ", "—", "fetih_ozet.csv", "Bekliyor")
        with k3:
            if "protokol_sayisi" in oz:
                _kpi_kart("Farklı Protokol", str(oz["protokol_sayisi"][0]), oz["protokol_sayisi"][1], "Tarama", "pill-amber")
            else:
                _kpi_kart("Farklı Protokol", "—", "fetih_ozet.csv", "Bekliyor")
        with k4:
            if "en_yuksek_port_tarama" in oz:
                _kpi_kart("Tepe Port Tarama", f"{oz['en_yuksek_port_tarama'][0]} port/dk",
                          oz["en_yuksek_port_tarama"][1], "Örüntü", "pill-purple")
            else:
                _kpi_kart("Tepe Port Tarama", "—", "fetih_ozet.csv", "Bekliyor")

        st.write("")

        t1, t2, t3, t4, t5, t6 = st.tabs([
            "Kim? (Top 10 IP)",
            "Ne zaman? (Saatlik)",
            "Nasıl? (Protokol)",
            "Ne kadar? (Bayt/Paket)",
            "Saldırı Örüntüleri",
            "Ölçek (100k/1M/5M)",
        ])

        with t1:
            _gorsel(fig, "top10_ip")
            _yorum("En çok bağlantı kuran 10 IP'nin hepsi normal kullanıcı ağından (<code>59.166.0.0/24</code>). "
                   "Saldırı trafiği hacim sıralamasında görünmeyen küçük bir ağdan geliyor: <b>hacim ≠ tehdit</b>.")
            c1, c2 = st.columns(2)
            with c1:
                if top10 is not None:
                    st.dataframe(top10, use_container_width=True, hide_index=True)
            with c2:
                if saldirgan is not None:
                    st.dataframe(saldirgan, use_container_width=True, hide_index=True)
            if alt_ag is not None:
                st.subheader("Alt ağ görünümü")
                st.dataframe(alt_ag, use_container_width=True, hide_index=True)

        with t2:
            _gorsel(fig, "saatlik_trafik")
            _yorum("Veri iki kayıt oturumundan oluşuyor (22 Ocak ve 18 Şubat 2015). 14–23 saatlerinde saldırı "
                   "görülmemesi saldırganın saatinden değil <b>kayıt düzeninden</b> kaynaklanıyor (örnekleme yanlılığı).")
            if oturum is not None:
                st.dataframe(oturum, use_container_width=True, hide_index=True)
            if saatlik is not None:
                with st.expander("Saatlik tablo"):
                    st.dataframe(saatlik, use_container_width=True, hide_index=True)

        with t3:
            _gorsel(fig, "protokol")
            _yorum("Normal trafik neredeyse tamamen TCP/UDP. Nadir protokollerin çoğunda trafiğin tamamı saldırı: "
                   "saldırgan açık protokolleri yokluyor (protokol taraması).")
            if protokol is not None:
                st.dataframe(protokol, use_container_width=True, hide_index=True, height=320)

        with t4:
            _gorsel(fig, "saldiri_bayt_paket")
            _yorum("DoS ve Exploits hedefe en çok veri gönderen saldırılar. Normal trafikte tersine istemci az gönderip "
                   "çok alıyor (indirme). Keşif ve shellcode akışları birkaç paketlik küçük yoklamalar.")
            if bayt is not None:
                st.dataframe(bayt, use_container_width=True, hide_index=True)

        with t5:
            st.markdown("**Port tarama:** IP başına 1 dakikada farklı hedef port sayısı")
            _gorsel(fig, "port_tarama")
            _yorum("Tipik dakikada normal IP'ler daha çok porta bağlanıyor, ama <b>uç değerler</b> saldırgana ait. "
                   "Ortalama port taramayı gizler; eşik / yüzdelik dilim kullanılmalı.")
            c1, c2 = st.columns(2)
            with c1:
                if port_dag is not None:
                    st.dataframe(port_dag, use_container_width=True, hide_index=True)
            with c2:
                if port_top is not None:
                    st.dataframe(port_top, use_container_width=True, hide_index=True)
            st.markdown("**Saldırı türü başına en çok hedeflenen 3 port** (`Window` + `row_number`)")
            if hedef_port is not None:
                st.dataframe(hedef_port, use_container_width=True, hide_index=True)
            st.markdown("**DoS / Exploits / Generic: 5 dakikalık pencereler** (`F.window`)")
            _gorsel(fig, "dos_generic_5dk")
            _yorum("DoS normalde 5 dakikada ~25 bağlantıyken <b>~120 dakikada bir</b> tek pencerede ~10 kat sıçrıyor; "
                   "Exploits ve Generic de aynı anda yükseliyor (saldırı aracının döngüsü). Aynı pencere hesabı "
                   "streaming'de çalıştırılırsa patlama oluştuğu anda alarm üretilebilir (Burhan'ın bölümü).")
            dos_p = _csv_oku(res / "fetih_dos_patlamalari.csv")
            if dos_p is not None:
                st.dataframe(dos_p, use_container_width=True, hide_index=True)

        with t6:
            _gorsel(fig, "olcek_sureleri")
            if olcek is not None:
                pv = olcek.pivot_table(index=["set", "satir"], columns="sorgu", values="medyan_sn").reset_index()
                st.dataframe(pv.sort_values("satir"), use_container_width=True, hide_index=True)
            else:
                _eksik_uyarisi("docs/results/fetih_olcek_sureleri.csv")
            _yorum("Veri 50 kat büyürken sorgu süresi çok daha az artıyor: küçük veride sürenin çoğu Spark'ın "
                   "sabit planlama/görev maliyeti. Throughput veri büyüdükçe artıyor.")
            if olcum is not None:
                with st.expander("Sorgu süreleri (tam veri, 2M kayıt)"):
                    st.dataframe(olcum, use_container_width=True, hide_index=True)

    with sag:
        st.markdown(
            """
            <div class="bva-card">
                <div style="font-size:0.78rem;font-weight:700;color:#4B5563;letter-spacing:0.04em;margin-bottom:10px;">
                    ANA BULGULAR
                </div>
                <div class="timeline-row"><span>Hacim ≠ tehdit</span><span class="pill pill-red">Kim?</span></div>
                <div class="timeline-row"><span>Saatlik örüntü = kayıt düzeni</span><span class="pill pill-amber">Ne zaman?</span></div>
                <div class="timeline-row"><span>Nadir protokol = tarama</span><span class="pill pill-amber">Nasıl?</span></div>
                <div class="timeline-row"><span>DoS/Exploits çok veri gönderir</span><span class="pill pill-purple">Ne kadar?</span></div>
                <div class="timeline-row"><span>Saldırı patlamalar hâlinde</span><span class="pill pill-red">Örüntü</span></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        adim_durum = [
            ("1. Top 10 IP", top10 is not None),
            ("2. Saatlik trafik", saatlik is not None),
            ("3. Protokol dağılımı", protokol is not None),
            ("4. Bayt / paket", bayt is not None),
            ("5. Port tarama", port_dag is not None),
            ("6. Window / F.window", hedef_port is not None),
            ("7. Ölçek ölçümü", olcek is not None),
        ]
        rows_html = "".join(
            f'<div class="timeline-row"><span>{ad}</span>'
            f'<span class="pill {"pill-green" if ok else "pill-gray"}">{"Hazır" if ok else "Bekliyor"}</span></div>'
            for ad, ok in adim_durum
        )
        st.markdown(
            f'<div class="bva-card">'
            f'<div style="font-size:0.78rem;font-weight:700;color:#4B5563;letter-spacing:0.04em;margin-bottom:10px;">'
            f'ANALİZ ADIMLARI</div>{rows_html}</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="bva-card">
                <div style="font-size:0.78rem;font-weight:700;color:#4B5563;letter-spacing:0.04em;margin-bottom:10px;">
                    EKİPLE BAĞLANTI
                </div>
                <div class="timeline-row"><span>Kübra (Veri)</span><span class="pill pill-gray">girdi: features.parquet</span></div>
                <div class="timeline-row"><span>Ali (ML)</span><span class="pill pill-gray">nadir proto, byte_orani</span></div>
                <div class="timeline-row"><span>Burhan (Mimari)</span><span class="pill pill-gray">5 dk pencere → streaming</span></div>
                <div class="timeline-row"><span>Kurulum notu</span><span class="pill pill-gray">docs/kurulum_sorunlari.md</span></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown(
        '<div class="footer-bar">'
        '<span>Bölüm 2 · Spark Analizi · UNSW-NB15</span>'
        '<span><b>233311050 — Fetih Çakmak</b></span>'
        "</div>",
        unsafe_allow_html=True,
    )

"""Bolum 4: Mimari ve Performans — Burhan Tas (223311046).

Batch vs streaming mimarisi, throughput / gecikme olcumleri ve arastirma sorusu.
Tum degerler notebooks/04_mimari_performans.ipynb gercek ciktilarindan (docs/results/burhan_*.csv) okunur.
"""
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

# Renkler (renk korlugu dogrulamasindan gecti): format ve mimari kimligi
RENK_CSV, RENK_PARQUET = "#D97706", "#2563EB"
RENK_STREAM, RENK_BATCH = "#2E6F40", "#D97706"
RENK_TEK = "#2563EB"          # tek seri grafikler
YAZI_GRI = "#6B7280"


def _csv_oku(path: Path, **kwargs):
    return pd.read_csv(path, **kwargs) if path.exists() else None


def _kpi_kart(baslik: str, deger: str, alt_yazi: str, rozet: str, rozet_sinif: str = "pill-gray"):
    st.markdown(
        f"""
        <div class="bva-kpi">
            <div class="bva-kpi-head">
                <span>{baslik}</span>
                <span class="pill {rozet_sinif}">{rozet}</span>
            </div>
            <div class="bva-kpi-val">{deger}</div>
            <div class="bva-kpi-sub">{alt_yazi}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _kart_baslik(metin: str) -> str:
    return (f'<div style="font-size:0.78rem;font-weight:700;color:#4B5563;'
            f'letter-spacing:0.04em;margin-bottom:10px;">{metin}</div>')


def _satir(sol: str, sag: str, sinif: str = "pill-gray") -> str:
    return f'<div class="timeline-row"><span>{sol}</span><span class="pill {sinif}">{sag}</span></div>'


def _eksik_uyarisi(dosya_adi: str):
    st.info(
        f"`{dosya_adi}` henüz üretilmedi. "
        "`notebooks/04_mimari_performans.ipynb` çalıştırıldığında bu alan otomatik dolacaktır."
    )


def _gorsel(fig: Path, ad: str, baslik: str = ""):
    img = fig / ad
    if img.exists():
        with st.expander(baslik or f"Notebook grafiği: {ad}"):
            st.image(str(img), use_container_width=True)


def _sure_okunur(sn: float) -> str:
    if sn < 60:
        return f"{sn:.1f} sn"
    if sn < 3600:
        return f"{sn / 60:.1f} dk"
    return f"{sn / 3600:.1f} saat"


def _grafik_ayar(c: alt.Chart, yukseklik: int = 280) -> alt.Chart:
    return (c.properties(height=yukseklik)
             .configure_axis(gridColor="#F3F4F6", domainColor="#D1D5DB", tickColor="#D1D5DB",
                             labelColor="#374151", titleColor="#374151", labelFontSize=11, titleFontSize=12)
             .configure_legend(labelColor="#374151", titleColor="#374151", orient="top")
             .configure_view(strokeWidth=0))


MIMARI_DOT = """
digraph {
  rankdir=LR; bgcolor="transparent";
  node [shape=box, style="rounded,filled", fillcolor="#FFFFFF", color="#9CA3AF",
        fontname="Helvetica", fontsize=11];
  edge [color="#6B7280"];
  ham   [label="Ağ logları\\nUNSW-NB15 CSV\\n2,54M akış"];
  hazir [label="Temizlik + Parquet\\n(Kübra)"];
  set   [label="100k · 1M · 5M\\ndeney setleri", shape=cylinder];
  batch [label="Spark batch işi\\nperiyodik", fillcolor="#FEF3C7"];
  analiz[label="Aggregation\\n(Fetih)", fillcolor="#FEF3C7"];
  ml    [label="ML modeli\\n(Ali)", fillcolor="#FEF3C7"];
  kafka [label="Log dosyaları\\n(gerçekte Kafka)", fillcolor="#E8F5E9"];
  ss    [label="Structured Streaming\\nmicro-batch 1 sn", fillcolor="#E8F5E9"];
  kural [label="1 dk pencere\\n+ watermark + kural", fillcolor="#E8F5E9"];
  rapor [label="Rapor /\\ndashboard"];
  alarm [label="Anlık alarm", fillcolor="#FEE2E2"];
  soc   [label="SOC analisti", shape=ellipse];
  ham -> hazir -> set;
  set -> batch -> analiz -> rapor;
  batch -> ml -> rapor;
  set -> kafka -> ss -> kural -> alarm;
  rapor -> soc; alarm -> soc;
}
"""


def render(proje: Path):
    res = proje / "docs" / "results"
    fig = proje / "docs" / "figures"

    batch = _csv_oku(res / "burhan_batch_olcumleri.csv")
    stream_a = _csv_oku(res / "burhan_stream_mikrobatch.csv")
    gecikme = _csv_oku(res / "burhan_stream_canli_gecikme.csv")
    asamalar = _csv_oku(res / "burhan_stream_asamalar.csv")
    karsi = _csv_oku(res / "burhan_batch_vs_stream.csv")
    kural = _csv_oku(res / "burhan_kural_dogrulugu.csv")
    sinif = _csv_oku(res / "burhan_kural_sinif_recall.csv")
    esik = _csv_oku(res / "burhan_kural_esikleri.csv")
    karar = _csv_oku(res / "burhan_hiz_dogruluk.csv")
    ali_dosyalar = sorted(res.glob("*model*.csv")) + sorted(res.glob("ali_*.csv"))

    # --- Turetilen degerler (hepsi olcumlerden) ---
    def _batch_deger(s, f, kolon):
        if batch is None:
            return None
        r = batch[(batch["set"] == s) & (batch["format"] == f)]
        return float(r[kolon].iloc[0]) if len(r) else None

    p5m, c5m = _batch_deger("5M", "Parquet", "medyan_sn"), _batch_deger("5M", "CSV", "medyan_sn")
    p100k = _batch_deger("100k", "Parquet", "medyan_sn")
    islem_1m = _batch_deger("1M", "Parquet", "medyan_sn")
    stream_med = gecikme["uctan_uca_ms"].median() / 1000 if gecikme is not None else None
    stream_p95 = gecikme["uctan_uca_ms"].quantile(.95) / 1000 if gecikme is not None else None

    st.markdown("## Mimari ve Performans: Batch vs Streaming")
    st.caption(
        "Aynı saldırı tespit işi iki mimaride: periyodik Spark batch işi ve Spark Structured Streaming. "
        "Ölçülen: süre, throughput, uçtan uca tespit gecikmesi ve kuralın doğruluğu."
    )

    # --- Deney hatti topolojisi ---
    adimlar_topo = [
        ("Deney Setleri", "100k · 1M · 5M", batch is not None),
        ("Kural Kalibrasyonu", "normal trafiğin %99,9'u", esik is not None),
        ("Batch Deneyi", "3 boyut × CSV / Parquet", batch is not None),
        ("Stream A", "micro-batch boyutu", stream_a is not None),
        ("Stream B", "canlı gecikme × 3", gecikme is not None),
        ("Karşılaştırma", "hız vs doğruluk", karsi is not None),
    ]
    node_html = []
    for idx, (ad, alt_yazi, ok) in enumerate(adimlar_topo):
        rozet = '<span class="pill pill-green">Hazır</span>' if ok else '<span class="pill pill-gray">Bekliyor</span>'
        node_html.append(
            f'<div class="topo-node {"ok" if ok else ""}">'
            f'<div style="font-weight:700;font-size:0.86rem;color:#111827;">{ad}</div>'
            f'<div style="font-size:0.74rem;color:#6B7280;margin:2px 0 6px 0;">{alt_yazi}</div>{rozet}</div>'
        )
        if idx < len(adimlar_topo) - 1:
            node_html.append('<div class="topo-arrow">→</div>')
    st.markdown(
        f'<div class="bva-card">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">'
        f'<span style="font-weight:700;font-size:0.95rem;">Deney Hattı (Experiment Pipeline)</span>'
        f'<span style="font-size:0.78rem;color:#6B7280;">Spark 4.2.1 · local[*] · Docker</span></div>'
        f'<div class="topo-wrap">{"".join(node_html)}</div></div>',
        unsafe_allow_html=True,
    )

    # --- KPI satiri 1: arastirma sorusunun ozeti ---
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        if stream_med is not None:
            _kpi_kart("Streaming Gecikmesi", f"{stream_med:.1f} sn", f"log → alarm (medyan) · p95 {stream_p95:.1f} sn",
                      "Hız", "pill-green")
        else:
            _kpi_kart("Streaming Gecikmesi", "—", "burhan_stream_canli_gecikme.csv", "Bekliyor")
    with k2:
        if karsi is not None and (karsi["mimari"] == "Batch (1 saat periyot)").any():
            r = karsi[karsi["mimari"] == "Batch (1 saat periyot)"].iloc[0]
            _kpi_kart("Batch Gecikmesi", r["okunur"], f"1 saatlik periyot · streaming'in {int(r['streaminge_gore_kat'])} katı",
                      "Yavaş", "pill-amber")
        else:
            _kpi_kart("Batch Gecikmesi", "—", "burhan_batch_vs_stream.csv", "Bekliyor")
    with k3:
        tp = _batch_deger("5M", "Parquet", "throughput_kayit_sn")
        if tp is not None:
            _kpi_kart("Batch Throughput", f"{tp / 1e6:.2f}M/sn", f"5M kayıt, Parquet · {p5m:.2f} sn", "Hacim", "pill-purple")
        else:
            _kpi_kart("Batch Throughput", "—", "burhan_batch_olcumleri.csv", "Bekliyor")
    with k4:
        if kural is not None:
            r = kural.iloc[0]
            _kpi_kart("Kural F1", f"{r['f1']:.3f}", f"precision {r['precision']:.2f} · recall {r['recall']:.2f}",
                      "Doğruluk", "pill-red")
        else:
            _kpi_kart("Kural F1", "—", "burhan_kural_dogrulugu.csv", "Bekliyor")

    st.write("")

    # --- KPI satiri 2: performans dersleri ---
    k5, k6, k7, k8 = st.columns(4)
    with k5:
        if p5m and c5m:
            _kpi_kart("Parquet Hızlanması", f"{c5m / p5m:.2f}x", f"5M tespit işi · CSV {c5m:.2f} sn → {p5m:.2f} sn",
                      "Format", "pill-purple")
        else:
            _kpi_kart("Parquet Hızlanması", "—", "burhan_batch_olcumleri.csv", "Bekliyor")
    with k6:
        dc, dp = _batch_deger("5M", "CSV", "disk_mb"), _batch_deger("5M", "Parquet", "disk_mb")
        if dc and dp:
            _kpi_kart("Disk Kazancı", f"{dc / dp:.2f}x", f"5M · {dc:.0f} MB → {dp:.0f} MB", "Sıkıştırma", "pill-purple")
        else:
            _kpi_kart("Disk Kazancı", "—", "burhan_batch_olcumleri.csv", "Bekliyor")
    with k7:
        if stream_a is not None:
            v = stream_a[stream_a["dosya_per_batch"] == 5].set_index("shuffle_partition")["medyan_batch_ms"]
            if len(v) == 2:
                buyuk, kucuk = v.loc[v.index.max()], v.loc[v.index.min()]
                _kpi_kart("Shuffle Partition Ayarı", f"{buyuk / kucuk:.1f}x",
                          f"micro-batch {buyuk:,} ms → {kucuk:,} ms ({v.index.max()} → {v.index.min()})",
                          "Ayar", "pill-green")
        else:
            _kpi_kart("Shuffle Partition Ayarı", "—", "burhan_stream_mikrobatch.csv", "Bekliyor")
    with k8:
        if p5m and p100k:
            _kpi_kart("Ölçeklenme", f"50x → {p5m / p100k:.1f}x",
                      "veri 50 kat büyüdü, süre bu kadar arttı", "Verim", "pill-green")
        else:
            _kpi_kart("Ölçeklenme", "—", "burhan_batch_olcumleri.csv", "Bekliyor")

    st.write("")
    sol, sag = st.columns([2.3, 1], gap="large")

    with sol:
        t1, t2, t3, t4, t5, t6, t7 = st.tabs([
            "Mimari",
            "Batch: 100k / 1M / 5M",
            "Streaming: Micro-batch",
            "Streaming: Canlı Gecikme",
            "Batch vs Streaming",
            "Kuralın Doğruluğu",
            "Ham Ölçümler",
        ])

        # ---------------- 1. Mimari ----------------
        with t1:
            st.graphviz_chart(MIMARI_DOT, use_container_width=True)
            st.markdown("**İki hat, aynı tespit işi.** Fark sadece mimariden gelsin diye iki hatta da aynı kural çalışır.")
            st.dataframe(pd.DataFrame({
                "": ["Veri", "Çalışma", "Güçlü yanı", "Zayıf yanı"],
                "Batch": ["Sınırlı (bounded)", "Başlar, tüm veriyi işler, biter",
                          "Yüksek throughput, tüm geçmiş, karmaşık model", "Gecikme = periyot / 2 + işlem süresi"],
                "Streaming": ["Sınırsız (unbounded)", "Sürekli açık, her micro-batch'te sadece yeni veri",
                              "Düşük gecikme: saniyeler", "Az veri görür, state ve checkpoint yönetimi"],
            }), use_container_width=True, hide_index=True)
            if esik is not None:
                e = esik.iloc[0]
                st.markdown("**Tespit kuralı** (her kaynak IP için 1 dakikalık pencere):")
                c1, c2, c3 = st.columns(3)
                for kol, ad, deger, anlam in [
                    (c1, "Farklı hedef port", e["farkli_port"], "Port tarama"),
                    (c2, "Farklı hedef IP", e["farkli_hedef"], "Ağ tarama / solucan"),
                    (c3, "Bağlantı sayısı", e["baglanti"], "Flood / DoS"),
                ]:
                    with kol:
                        _kpi_kart(ad, f"> {int(deger)}", anlam, "Eşik", "pill-gray")
                st.caption("Eşikler uydurma değil: 1M gerçek örneklemde yalnızca normal trafikten oluşan "
                           "(IP, dakika) gruplarının %99,9'luk dilimi.")
            st.markdown(
                "- **Neden Kafka değil dosya kaynağı?** Structured Streaming'de kaynak değişse de sorgu kodu aynı "
                "kalır (`readStream.format(\"kafka\")`). Kafka taşıma/tampon katmanıdır, işlem motoru değildir.\n"
                "- **Neden Docker?** Windows'ta Spark'ın dosya yazması `winutils.exe` ister; Linux container bunu "
                "ortadan kaldırır ve herkes aynı ortamda ölçer."
            )

        # ---------------- 2. Batch ----------------
        with t2:
            if batch is not None:
                b = batch.copy()
                b["satir_okunur"] = b["set"]
                renk = alt.Color("format:N", title="Format",
                                 scale=alt.Scale(domain=["CSV", "Parquet"], range=[RENK_CSV, RENK_PARQUET]))
                taban = alt.Chart(b).encode(
                    x=alt.X("satir:Q", scale=alt.Scale(type="log"), title="kayıt sayısı (log ölçek)",
                            axis=alt.Axis(values=[100_000, 1_000_000, 5_000_000], format="~s")),
                    color=renk,
                    tooltip=[alt.Tooltip("set:N", title="Set"), alt.Tooltip("format:N", title="Format"),
                             alt.Tooltip("medyan_sn:Q", title="Medyan süre (sn)"),
                             alt.Tooltip("throughput_kayit_sn:Q", title="Kayıt / sn", format=","),
                             alt.Tooltip("disk_mb:Q", title="Disk (MB)")],
                )
                g1, g2 = st.columns(2)
                with g1:
                    st.markdown("**Tespit işinin süresi** (medyan, sn)")
                    c = (taban.mark_line(strokeWidth=2).encode(y=alt.Y("medyan_sn:Q", title="saniye"))
                         + taban.mark_point(size=70, filled=True).encode(y="medyan_sn:Q"))
                    st.altair_chart(_grafik_ayar(c), use_container_width=True)
                with g2:
                    st.markdown("**Throughput** (kayıt / sn)")
                    c = (taban.mark_line(strokeWidth=2).encode(
                            y=alt.Y("throughput_kayit_sn:Q", title="kayıt / sn", axis=alt.Axis(format="~s")))
                         + taban.mark_point(size=70, filled=True).encode(y="throughput_kayit_sn:Q"))
                    st.altair_chart(_grafik_ayar(c), use_container_width=True)

                st.markdown("**Diskte kapladığı yer** (aynı 16 sütun, aynı dosya sayısı)")
                c = alt.Chart(b).mark_bar(cornerRadiusEnd=4, size=18).encode(
                    y=alt.Y("format:N", title=None), x=alt.X("disk_mb:Q", title="MB"),
                    color=alt.Color("format:N", scale=alt.Scale(domain=["CSV", "Parquet"],
                                                                range=[RENK_CSV, RENK_PARQUET]), legend=None),
                    row=alt.Row("set:N", title=None, sort=["100k", "1M", "5M"],
                                header=alt.Header(labelAngle=0, labelAlign="left", labelColor="#374151")),
                    tooltip=["set", "format", "disk_mb"],
                ).properties(height=48)
                st.altair_chart(c.configure_view(strokeWidth=0).configure_axis(gridColor="#F3F4F6"),
                                use_container_width=True)

                if p5m and p100k and c5m:
                    st.markdown(
                        f"- **Ölçeklenme:** veri 50 kat büyüdü (100k → 5M), süre sadece **{p5m / p100k:.1f} kat** arttı. "
                        "Sabit maliyetler (iş planlama, task başlatma, shuffle kurulumu) büyük veride daha çok kayda bölünüyor.\n"
                        f"- **Parquet:** 5M'de **{c5m / p5m:.2f} kat hızlı**. Kural 16 sütunun sadece 4'ünü kullanıyor; "
                        "Parquet yalnızca bu sütunları okur (column pruning). Gruplama ve shuffle formattan bağımsız olduğu "
                        "için hızlanma disk kazancından küçük."
                    )
                _gorsel(fig, "burhan_batch_olcekleme.png", "Notebook grafiği (PNG)")
            else:
                _eksik_uyarisi("docs/results/burhan_batch_olcumleri.csv")

        # ---------------- 3. Micro-batch ----------------
        with t3:
            if stream_a is not None:
                a = stream_a.copy()
                g1, g2 = st.columns(2)
                with g1:
                    st.markdown("**Shuffle partition sayısı** (aynı iş: 100k kayıt / batch)")
                    d = a[a["dosya_per_batch"] == 5].copy()
                    d["ayar"] = d["shuffle_partition"].map(lambda s: f"{s} partition")
                    bar = alt.Chart(d).mark_bar(cornerRadiusEnd=4, size=42, color=RENK_TEK).encode(
                        x=alt.X("ayar:N", title=None, sort="-y", axis=alt.Axis(labelAngle=0)),
                        y=alt.Y("medyan_batch_ms:Q", title="medyan micro-batch süresi (ms)"),
                        tooltip=[alt.Tooltip("ayar:N", title="Ayar"),
                                 alt.Tooltip("medyan_batch_ms:Q", title="Medyan (ms)", format=","),
                                 alt.Tooltip("max_batch_ms:Q", title="En kötü (ms)", format=",")],
                    )
                    yazi = bar.mark_text(dy=-8, color="#111827", fontSize=12).encode(
                        text=alt.Text("medyan_batch_ms:Q", format=","))
                    st.altair_chart(_grafik_ayar(bar + yazi), use_container_width=True)
                with g2:
                    st.markdown("**Micro-batch büyüdükçe throughput** (16 partition)")
                    d = a[a["shuffle_partition"] == a["shuffle_partition"].min()]
                    taban = alt.Chart(d).encode(
                        x=alt.X("kayit_per_batch:Q", scale=alt.Scale(type="log"), title="micro-batch başına kayıt (log)",
                                axis=alt.Axis(format="~s")),
                        tooltip=[alt.Tooltip("dosya_per_batch:Q", title="Dosya / batch"),
                                 alt.Tooltip("kayit_per_batch:Q", title="Kayıt / batch", format=","),
                                 alt.Tooltip("throughput_kayit_sn:Q", title="Kayıt / sn", format=","),
                                 alt.Tooltip("medyan_batch_ms:Q", title="Batch süresi (ms)", format=",")],
                    )
                    c = (taban.mark_line(strokeWidth=2, color=RENK_TEK).encode(
                            y=alt.Y("throughput_kayit_sn:Q", title="kayıt / sn", axis=alt.Axis(format="~s")))
                         + taban.mark_point(size=70, filled=True, color=RENK_TEK).encode(y="throughput_kayit_sn:Q"))
                    st.altair_chart(_grafik_ayar(c), use_container_width=True)

                    st.markdown("**...ama her batch biraz daha uzun sürüyor**")
                    c = (taban.mark_line(strokeWidth=2, color=RENK_TEK).encode(
                            y=alt.Y("medyan_batch_ms:Q", title="medyan batch süresi (ms)", scale=alt.Scale(zero=False)))
                         + taban.mark_point(size=70, filled=True, color=RENK_TEK).encode(y="medyan_batch_ms:Q"))
                    st.altair_chart(_grafik_ayar(c, 200), use_container_width=True)

                d = a[a["shuffle_partition"] == a["shuffle_partition"].min()].sort_values("kayit_per_batch")
                ilk, son = d.iloc[0], d.iloc[-1]
                st.markdown(
                    f"- **Partition ayarı:** Spark'ın varsayılanı 200, büyük kümeler için. 16 çekirdekte her batch'te "
                    "200 küçük task ve 200 state store parçası açılıyor. Batch işlerde AQE bunu gizliyor; streaming'de devrede değil.\n"
                    f"- **Batch boyutu:** kayıt/batch {son['kayit_per_batch'] / ilk['kayit_per_batch']:.0f} kat arttı, "
                    f"batch süresi sadece %{100 * (son['medyan_batch_ms'] / ilk['medyan_batch_ms'] - 1):.0f} uzadı, "
                    f"throughput {son['throughput_kayit_sn'] / ilk['throughput_kayit_sn']:.0f} kat arttı. "
                    "Ama büyük batch, kaydın daha uzun beklemesi demek: **throughput ile gecikme takası**."
                )
                _gorsel(fig, "burhan_stream_mikrobatch.png", "Notebook grafiği (PNG)")
            else:
                _eksik_uyarisi("docs/results/burhan_stream_mikrobatch.csv")

        # ---------------- 4. Canli gecikme ----------------
        with t4:
            if gecikme is not None:
                g = gecikme.copy()
                tekrarlar = sorted(g["checkpoint"].unique())
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Medyan", f"{stream_med:.1f} sn")
                m2.metric("p95 (en kötü %5)", f"{stream_p95:.1f} sn")
                m3.metric("En kötü", f"{g['uctan_uca_ms'].max() / 1000:.1f} sn")
                m4.metric("İşlenen dosya", f"{len(g)} / {30 * len(tekrarlar)}")

                secim = st.radio("Tekrar", tekrarlar, horizontal=True, key="burhan_tekrar")
                d = g[g["checkpoint"] == secim].sort_values("dosya").reset_index(drop=True)
                d["sira"] = d.index + 1
                d["uctan_uca_sn"] = d["uctan_uca_ms"] / 1000
                d["islem_sn"] = d["islem_ms"] / 1000
                bar = alt.Chart(d).mark_bar(cornerRadiusEnd=3, color=RENK_TEK).encode(
                    x=alt.X("sira:O", title="log dosyası (geliş sırası)", axis=alt.Axis(labelAngle=0)),
                    y=alt.Y("uctan_uca_sn:Q", title="log gelişi → alarm (sn)"),
                    tooltip=[alt.Tooltip("dosya:N", title="Dosya"), alt.Tooltip("kayit:Q", title="Kayıt", format=","),
                             alt.Tooltip("uctan_uca_sn:Q", title="Uçtan uca (sn)", format=".2f"),
                             alt.Tooltip("islem_sn:Q", title="Spark tespit işi (sn)", format=".2f"),
                             alt.Tooltip("batch_id:Q", title="Micro-batch"),
                             alt.Tooltip("alarm_sayisi:Q", title="Alarm")],
                )
                medyan = alt.Chart(pd.DataFrame({"y": [d["uctan_uca_sn"].median()]})).mark_rule(
                    strokeDash=[5, 4], color="#111827").encode(y="y:Q")
                st.altair_chart(_grafik_ayar(bar + medyan), use_container_width=True)
                st.caption(f"Kesikli çizgi: bu tekrarın medyanı ({d['uctan_uca_sn'].median():.1f} sn). "
                           "Merdiven deseni: Spark birkaç saniye yeni batch başlatmadığında dosyalar birikip tek seferde işleniyor.")

                st.markdown("**Tekrar bazında uçtan uca gecikme (ms)**")
                ozet = g.groupby("checkpoint")["uctan_uca_ms"].describe(percentiles=[.5, .95])[["count", "50%", "95%", "max"]]
                st.dataframe(ozet.rename(columns={"count": "dosya", "50%": "medyan", "95%": "p95", "max": "en kötü"}),
                             use_container_width=True)

            if asamalar is not None:
                st.markdown("**Bir micro-batch'in içi: Spark aşamaları** (medyan, ms)")
                anlam = {"latestOffset": "yeni dosyaları bul", "walCommit": "plan günlüğe yaz (checkpoint)",
                         "queryPlanning": "sorgu planı", "addBatch": "tespit işi (asıl iş)",
                         "commitOffsets": "bitti diye işaretle (checkpoint)"}
                med = asamalar[list(anlam)].median().reset_index()
                med.columns = ["asama", "ms"]
                med["aciklama"] = med["asama"].map(anlam)
                med["etiket"] = med["asama"] + " · " + med["aciklama"]
                bar = alt.Chart(med).mark_bar(cornerRadiusEnd=4, size=18, color=RENK_TEK).encode(
                    y=alt.Y("etiket:N", title=None, sort=list(med["etiket"])),
                    x=alt.X("ms:Q", title="medyan süre (ms)"),
                    tooltip=["asama", "aciklama", alt.Tooltip("ms:Q", format=".0f")],
                )
                yazi = bar.mark_text(align="left", dx=4, color="#111827").encode(text=alt.Text("ms:Q", format=".0f"))
                st.altair_chart(_grafik_ayar(bar + yazi, 190), use_container_width=True)
                st.caption("walCommit + commitOffsets = checkpoint maliyeti: süreç çökerse Spark kaldığı yerden devam eder, "
                           "hiçbir log kaybolmaz ya da iki kez işlenmez. Ara sıra görülen ~9 sn'lik sıçramalar bu aşamalarda "
                           "ve GC'de değil (en uzun GC ≈ 15 ms); Docker'ın Windows üzerindeki sanal makinesinden "
                           "kaynaklandığı düşünülüyor, kesin kanıtlanamadı.")
            if gecikme is None and asamalar is None:
                _eksik_uyarisi("docs/results/burhan_stream_canli_gecikme.csv")
            _gorsel(fig, "burhan_stream_gecikme.png", "Notebook grafiği (PNG)")

        # ---------------- 5. Batch vs streaming ----------------
        with t5:
            if karsi is not None:
                k = karsi.copy()
                k["tur"] = k["mimari"].map(lambda m: "Streaming" if m.startswith("Streaming") else "Batch")
                bar = alt.Chart(k).mark_bar(cornerRadiusEnd=4, size=22).encode(
                    y=alt.Y("mimari:N", title=None, sort=list(k["mimari"])),
                    x=alt.X("ortalama_tespit_gecikmesi_sn:Q", scale=alt.Scale(type="log"),
                            title="ortalama tespit gecikmesi (sn, log ölçek)"),
                    color=alt.Color("tur:N", title="Mimari",
                                    scale=alt.Scale(domain=["Streaming", "Batch"], range=[RENK_STREAM, RENK_BATCH])),
                    tooltip=[alt.Tooltip("mimari:N", title="Mimari"), alt.Tooltip("okunur:N", title="Gecikme"),
                             alt.Tooltip("streaminge_gore_kat:Q", title="Streaming'e göre kat")],
                )
                yazi = bar.mark_text(align="left", dx=4, color="#111827").encode(text="okunur:N")
                st.markdown("**Saldırı ne kadar sürede görülür?**")
                st.altair_chart(_grafik_ayar(bar + yazi, 230), use_container_width=True)
                st.caption("Batch'te gecikme ≈ periyot / 2 + işlem süresi: saldırı periyodun rastgele bir anında başlar, "
                           "ortalama yarım periyot bekler.")

            if islem_1m is not None and stream_med is not None:
                st.markdown("**Kendin dene: batch kaç dakikada bir çalışsın?**")
                periyot_dk = st.select_slider("Batch periyodu",
                                              options=[1, 5, 15, 30, 60, 180, 360, 720, 1440], value=60,
                                              format_func=lambda v: f"{v} dk" if v < 60 else f"{v // 60} saat",
                                              key="burhan_periyot")
                batch_gecikme = periyot_dk * 60 / 2 + islem_1m
                s1, s2, s3 = st.columns(3)
                s1.metric("Batch ortalama gecikme", _sure_okunur(batch_gecikme))
                s2.metric("Streaming medyan", f"{stream_med:.1f} sn")
                s3.metric("Fark", f"{batch_gecikme / stream_med:,.0f} kat")
                st.caption(f"İşlem süresi (1M kayıt, Parquet) yalnızca {islem_1m:.2f} sn. Gecikmeyi işlem süresi değil, "
                           "**bekleme periyodu** belirliyor: işi 10 kat hızlandırmak saatlik batch'i neredeyse hiç hızlandırmaz.")
            _gorsel(fig, "burhan_tespit_gecikmesi.png", "Notebook grafiği (PNG)")

        # ---------------- 6. Kuralin dogrulugu ----------------
        with t6:
            if kural is not None:
                r = kural.iloc[0]
                m1, m2, m3 = st.columns(3)
                m1.metric("Precision", f"{r['precision']:.2f}", help="Verilen alarmların kaçı gerçek saldırı?")
                m2.metric("Recall", f"{r['recall']:.2f}", help="Gerçek saldırıların kaçı yakalandı?")
                m3.metric("F1", f"{r['f1']:.3f}", help="Precision ve recall'un harmonik ortalaması")

                hucre = ("padding:14px;border-radius:10px;text-align:center;border:1px solid #E5E7EB;")
                st.markdown(
                    f"""
                    <div class="bva-card">
                    {_kart_baslik("KARIŞIKLIK MATRİSİ (1M GERÇEK ÖRNEKLEM)")}
                    <div style="display:grid;grid-template-columns:140px 1fr 1fr;gap:8px;font-size:0.85rem;">
                      <div></div>
                      <div style="text-align:center;font-weight:700;color:#4B5563;">Gerçekte saldırı</div>
                      <div style="text-align:center;font-weight:700;color:#4B5563;">Gerçekte normal</div>
                      <div style="font-weight:700;color:#4B5563;align-self:center;">Alarm verdi</div>
                      <div style="{hucre}background:#E8F5E9;"><b style="font-size:1.2rem;">{int(r['TP']):,}</b><br>TP · doğru alarm</div>
                      <div style="{hucre}background:#FEF3C7;"><b style="font-size:1.2rem;">{int(r['FP']):,}</b><br>FP · yanlış alarm</div>
                      <div style="font-weight:700;color:#4B5563;align-self:center;">Alarm vermedi</div>
                      <div style="{hucre}background:#FEE2E2;"><b style="font-size:1.2rem;">{int(r['FN']):,}</b><br>FN · kaçırılan saldırı</div>
                      <div style="{hucre}background:#F9FAFB;"><b style="font-size:1.2rem;">{int(r['TN']):,}</b><br>TN · doğru sessizlik</div>
                    </div></div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                _eksik_uyarisi("docs/results/burhan_kural_dogrulugu.csv")

            if sinif is not None:
                st.markdown("**Kural hangi saldırıları görüyor?** (saldırı türüne göre recall)")
                s = sinif.copy()
                s["yuzde"] = s["recall"] * 100
                bar = alt.Chart(s).mark_bar(cornerRadiusEnd=4, size=16, color=RENK_TEK).encode(
                    y=alt.Y("attack_cat:N", title=None, sort="-x"),
                    x=alt.X("yuzde:Q", title="yakalanan oran (%)", scale=alt.Scale(domain=[0, 100])),
                    tooltip=[alt.Tooltip("attack_cat:N", title="Tür"), alt.Tooltip("n:Q", title="Saldırı sayısı", format=","),
                             alt.Tooltip("yuzde:Q", title="Recall (%)", format=".1f")],
                )
                yazi = bar.mark_text(align="left", dx=4, color="#111827").encode(text=alt.Text("yuzde:Q", format=".0f"))
                st.altair_chart(_grafik_ayar(bar + yazi, 300), use_container_width=True)
                iyi = s.sort_values("recall", ascending=False).head(2)
                kotu = s.sort_values("recall").head(3)
                st.markdown(
                    "- **İyi yakalananlar:** " + ", ".join(f"{a} %{v * 100:.0f}" for a, v in zip(iyi.attack_cat, iyi.recall)) +
                    ". Kısa sürede çok bağlantı/port üreten, yani **hacim** yaratan davranışlar.\n"
                    "- **Kaçırılanlar:** " + ", ".join(f"{a} %{v * 100:.0f}" for a, v in zip(kotu.attack_cat, kotu.recall)) +
                    ". Tek bağlantının **içeriğinde** zararlı olan saldırılar; sayma kuralı bunları göremez.\n"
                    "- Eşiği düşürmek recall'u artırır ama yanlış alarmı da artırır: kuralın kendi içinde bile "
                    "**precision / recall takası** var. Bu yüzden doğruluk katmanında öğrenen bir model (Ali) gerekiyor."
                )

        # ---------------- 7. Ham olcumler ----------------
        with t7:
            st.caption("Dashboard'daki her sayı bu tablolardan geliyor (notebooks/04_mimari_performans.ipynb çıktıları).")
            for ad, df in [("burhan_batch_olcumleri.csv", batch), ("burhan_stream_mikrobatch.csv", stream_a),
                           ("burhan_stream_canli_gecikme.csv", gecikme), ("burhan_stream_asamalar.csv", asamalar),
                           ("burhan_batch_vs_stream.csv", karsi), ("burhan_kural_dogrulugu.csv", kural),
                           ("burhan_kural_sinif_recall.csv", sinif), ("burhan_kural_esikleri.csv", esik),
                           ("burhan_hiz_dogruluk.csv", karar)]:
                with st.expander(f"{ad}" + ("" if df is not None else " (yok)")):
                    if df is not None:
                        st.dataframe(df, use_container_width=True, hide_index=True)

    # ---------------- Sag panel ----------------
    with sag:
        st.markdown(
            f"""
            <div class="bva-card">
                {_kart_baslik("ARAŞTIRMA SORUSU")}
                <div style="font-size:0.92rem;font-weight:600;margin-bottom:8px;">
                    Hız mı, doğruluk mu daha kritik?
                </div>
                <div style="font-size:0.84rem;color:#374151;">
                    İkisi de kritik, ama farklı katmanlarda:
                    <b>hız</b> saldırının ne kadar hasar vereceğini,
                    <b>doğruluk</b> alarmlara güvenilip güvenilmeyeceğini belirler.
                </div>
                <div style="margin-top:10px;">
                    {_satir("Hız katmanı: streaming + kural", "saniye", "pill-green")}
                    {_satir("Doğruluk katmanı: batch + ML", "periyodik", "pill-amber")}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        bulgular = []
        if stream_med is not None and karsi is not None and (karsi["mimari"] == "Batch (1 saat periyot)").any():
            kat = int(karsi.loc[karsi["mimari"] == "Batch (1 saat periyot)", "streaminge_gore_kat"].iloc[0])
            bulgular.append(_satir("Streaming, saatlik batch'ten hızlı", f"{kat}x", "pill-green"))
        if kural is not None:
            bulgular.append(_satir("Hızlı kuralın yakaladığı saldırı", f"%{kural.iloc[0]['recall'] * 100:.0f}", "pill-red"))
        if stream_a is not None:
            bulgular.append(_satir("Varsayılan 200 partition", "6x yavaş", "pill-amber"))
        if p5m and c5m:
            bulgular.append(_satir("Parquet vs CSV", f"{c5m / p5m:.2f}x hızlı", "pill-purple"))
        if stream_p95 is not None:
            bulgular.append(_satir("Kuyruk gecikmesi (p95)", f"{stream_p95:.1f} sn", "pill-amber"))
        if bulgular:
            st.markdown(f'<div class="bva-card">{_kart_baslik("KRİTİK BULGULAR")}{"".join(bulgular)}</div>',
                        unsafe_allow_html=True)

        if karar is not None:
            st.markdown("**Yaklaşımların karşılaştırması**")
            st.dataframe(karar, use_container_width=True, hide_index=True)

        ortam = "".join([
            _satir("Spark", "4.2.1"),
            _satir("Çalışma modu", "local[*] · 16 çekirdek"),
            _satir("Ortam", "Docker (Linux)"),
            _satir("Shuffle partition", "200 → 16"),
            _satir("Ölçüm kuralı", "1 ısınma + 3 tekrar, medyan"),
            _satir("Tohum", "SEED = 42"),
        ])
        st.markdown(f'<div class="bva-card">{_kart_baslik("DENEY ORTAMI")}{ortam}</div>', unsafe_allow_html=True)

        adimlar = [
            ("Mimari şema", (proje / "docs" / "mimari.md").exists()),
            ("Batch ölçekleme", batch is not None),
            ("Kural doğruluğu", kural is not None),
            ("Micro-batch deneyi", stream_a is not None),
            ("Canlı gecikme", gecikme is not None),
            ("Batch vs stream", karsi is not None),
        ]
        rows_html = "".join(_satir(ad, "Hazır" if ok else "Bekliyor", "pill-green" if ok else "pill-gray")
                            for ad, ok in adimlar)
        st.markdown(f'<div class="bva-card">{_kart_baslik("DENEY DURUMU")}{rows_html}</div>', unsafe_allow_html=True)

        ekip = "".join([
            _satir("Kübra → deney setleri", "Hazır" if batch is not None else "Bekliyor",
                   "pill-green" if batch is not None else "pill-gray"),
            _satir("Ali → model sonuçları", "Hazır" if ali_dosyalar else "Bekliyor",
                   "pill-green" if ali_dosyalar else "pill-gray"),
        ])
        st.markdown(f'<div class="bva-card">{_kart_baslik("EKİPTEN GELEN GİRDİLER")}{ekip}</div>',
                    unsafe_allow_html=True)

    # ---------------- Sonuc: katmanli mimari ----------------
    st.markdown("### Sonuç: Katmanlı Mimari (Lambda)")
    c1, c2, c3 = st.columns(3)
    hiz_metin = (f"Streaming + kural. Saldırı göstergesi <b>medyan {stream_med:.1f} sn</b>, p95 {stream_p95:.1f} sn içinde "
                 "alarma dönüşür. Tarama ve flood gibi hacimli saldırılar için ilk uyarı (triage)."
                 if stream_med is not None else "Streaming + kural: saniyeler içinde ilk uyarı.")
    if kural is not None:
        hiz_metin += f" Bedeli: recall {kural.iloc[0]['recall']:.2f}."
    dogruluk_metin = ("Periyodik batch + ML modeli. Tüm geçmişle eğitilir; kuralın kaçırdığı içerik tabanlı saldırıları "
                      "(Exploits, Shellcode) yakalar ve kural eşiklerini günceller. ")
    dogruluk_metin += ("Model sonuçları: " + ", ".join(p.name for p in ali_dosyalar)) if ali_dosyalar \
        else "Model sonuçları Ali'nin defterinden gelecek."
    for kol, baslik, rozet, sinif, metin in [
        (c1, "HIZ KATMANI", "saniye", "pill-green", hiz_metin),
        (c2, "DOĞRULUK KATMANI", "periyodik", "pill-amber", dogruluk_metin),
        (c3, "SUNUM KATMANI", "SOC", "pill-purple",
         "Anlık alarmlar ve periyodik raporlar aynı ekranda birleşir. SOC analisti hızlı uyarıyla müdahale eder, "
         "batch sonuçlarıyla doğrular. Hız hasarı, doğruluk güveni belirler."),
    ]:
        with kol:
            st.markdown(
                f'<div class="bva-card" style="min-height:190px;">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;">'
                f'{_kart_baslik(baslik)}<span class="pill {sinif}">{rozet}</span></div>'
                f'<div style="font-size:0.86rem;color:#374151;">{metin}</div></div>',
                unsafe_allow_html=True,
            )

    st.markdown(
        '<div class="footer-bar">'
        '<span>Bölüm 4 · Mimari ve Performans · Batch vs Streaming</span>'
        '<span><b>223311046 — Burhan Taş</b></span>'
        "</div>",
        unsafe_allow_html=True,
    )

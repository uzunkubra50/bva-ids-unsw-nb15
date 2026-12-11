"""Bolum 3: Makine Ogrenmesi — Ali Huseyinoglu (233311068).

Sunum modu: 7 adim, tum sayilar notebooks/03_model.ipynb ciktilarindan
(docs/results/*.csv ve docs/figures/*.png) gercek olcumlerle okunur.
Ortak acik tema (#F8FAFC / #FFFFFF / #2E6F40) ile uyumludur.
"""
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ADIMLAR = [
    "1 · Strateji & Tuzak",
    "2 · Modeller & CM",
    "3 · Eşik & Hız-Doğruluk",
    "4 · Ölçek (100k/1M/5M)",
    "5 · Spark vs sklearn",
    "6 · Özellik Önemliliği",
    "7 · Hata Analizi",
]
YESIL, KIRMIZI, GRI, TURUNCU, MAVI = "#2E6F40", "#B42318", "#9CA3AF", "#DD8452", "#1F4E79"

# Sunumda ozellik cubuklarinin ustune gelince (hover) gosterilecek Turkce aciklamalar
OZELLIK_ACIKLAMA = {
    "sttl": "Kaynak → hedef paket yaşam süresi (TTL). Saldırılar genelde yüksek (~254), yerel normal trafik düşük (~31) TTL taşır.",
    "ct_state_ttl": "Bağlantı durumu (state) ile kaynak/hedef TTL aralığına göre hesaplanan bileşik gösterge.",
    "src_farkli_port_1dk": "[Kübra] Aynı kaynak IP'nin 1 dakikada bağlandığı farklı hedef port sayısı (port tarama / Reconnaissance göstergesi).",
    "dload": "Hedeften kaynağa veri aktarım hızı (bit/saniye).",
    "src_farkli_hedef_1dk": "[Kübra] Aynı kaynak IP'nin 1 dakikada ulaştığı farklı hedef IP sayısı (ağ tarama / solucan yayılım göstergesi).",
    "dmeansz": "Hedef tarafından iletilen akış paketlerinin ortalama boyutu (bayt).",
    "dttl": "Hedef → kaynak paket yaşam süresi (TTL) değeri.",
    "tcprtt": "TCP el sıkışma gidiş-dönüş süresi (synack + ackdat toplamı).",
    "src_baglanti_1dk": "[Kübra] Bir kaynak IP'nin 1 dakikadaki toplam bağlantı sayısı (DoS / flood yoğunluk göstergesi).",
    "byte_orani": "[Kübra] Gönderilen / (alınan + 1) bayt oranı. Yüksek değer asimetrik saldırı/istek patlamasını gösterir.",
    "ackdat": "TCP kurulumunda SYN_ACK ile ACK paketi arasındaki süre.",
    "synack": "TCP kurulumunda SYN ile SYN_ACK paketi arasındaki süre.",
    "dintpkt": "Hedef paketleri arasındaki ortalama varış aralığı (ms).",
    "sload": "Kaynaktan hedefe veri aktarım hızı (bit/saniye).",
    "dpkts": "Hedeften kaynağa gönderilen toplam paket sayısı.",
    "saat": "[Kübra] Akış başlangıcının gün içindeki saati (0–23 UTC).",
    "dsport": "Hedef port numarası (ör. 80 HTTP, 53 DNS, 22 SSH).",
    "dbytes": "Hedeften kaynağa aktarılan toplam bayt miktarı.",
    "iyi_bilinen_port": "[Kübra] Hedef portun iyi bilinen servis aralığında (0–1023) olup olmadığını gösteren ikili bayrak.",
    "sport": "Kaynak port numarası.",
    "sintpkt": "Kaynak paketleri arasındaki ortalama varış aralığı (ms).",
    "smeansz": "Kaynak tarafından iletilen akış paketlerinin ortalama boyutu (bayt).",
    "sjit": "Kaynak paket gecikme titreşimi (jitter, ms).",
    "paket_basi_byte": "[Kübra] Toplam bayt / toplam paket. Çok küçük paketler tarama/flood, büyük paketler yük (payload) sinyali verir.",
    "sbytes": "Kaynaktan hedefe aktarılan toplam bayt miktarı.",
    "ct_src_ltm": "Son 100 bağlantıda aynı kaynak IP'ye sahip kayıt sayısı.",
    "dloss": "Hedefte yeniden iletilen veya düşen paket sayısı.",
    "ct_dst_ltm": "Son 100 bağlantıda aynı hedef IP'ye sahip kayıt sayısı.",
    "state": "Bağlantı protokol durumu (FIN, CON, INT, RST vb.).",
    "ct_srv_dst": "Son 100 bağlantıda aynı servis ve hedef IP'yi paylaşan kayıt sayısı.",
    "port_sinifi": "[Kübra] Hedef port sınıfı (well_known / registered / dynamic / yok).",
    "proto": "Ağ iletişim protokolü (tcp, udp, icmp vb.).",
    "dur": "Bağlantı akışının toplam süresi (saniye).",
    "service": "Uygulama katmanı servisi (http, dns, ftp, smtp, ssh veya '-').",
}

CSS = """
<style>
.a-hero { font-size: 1.85rem; font-weight: 800; color:#111827; margin: 0 0 .2rem 0; line-height:1.25; }
.a-sub  { font-size: 1.02rem; color:#4B5563; margin-bottom: 1rem; }
.a-big  { background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:14px 16px; height:100%; }
.a-big .lbl { font-size:.84rem; color:#4B5563; font-weight:600; }
.a-big .num { font-size:clamp(1.25rem, 1.75vw, 1.9rem); font-weight:800; color:#111827; line-height:1.2; margin:.25rem 0; white-space:nowrap; }
.a-big .num.g { color:#2E6F40; } .a-big .num.r { color:#B42318; } .a-big .num.b { color:#1F4E79; }
.a-big .cap { font-size:.80rem; color:#6B7280; min-height:1.2em; }
.a-win { background:#F0FDF4; border:2px solid #2E6F40; border-radius:14px; padding:13px 16px; font-size:1.03rem; font-weight:700; color:#14532D; margin-top:.6rem; }
.a-warn { background:#FEF3C7; border:1.5px solid #D97706; border-radius:12px; padding:11px 14px; font-size:.92rem; color:#92400E; margin-top:.6rem; }
.a-tag { display:inline-block; padding:3px 10px; border-radius:999px; font-size:.82rem; font-weight:700; margin:2px 5px 2px 0; }
.a-tag.ok  { background:#E8F5E9; color:#1B5E20; }
.a-tag.bad { background:#FEE2E2; color:#991B1B; }
</style>
"""


def _csv(path: Path):
    return pd.read_csv(path) if path.exists() else None


def _kart(lbl: str, num: str, cap: str = "&nbsp;", renk: str = ""):
    st.markdown(
        f'<div class="a-big"><div class="lbl">{lbl}</div>'
        f'<div class="num {renk}">{num}</div><div class="cap">{cap or "&nbsp;"}</div></div>',
        unsafe_allow_html=True,
    )


def _baslik(hero: str, sub: str):
    st.markdown(f'<div class="a-hero">{hero}</div><div class="a-sub">{sub}</div>', unsafe_allow_html=True)


def _yok(ne: str):
    st.info(
        f"`{ne}` henüz üretilmedi. `data/samples/` klasörü yerindeyken "
        "`notebooks/03_model.ipynb` defterini çalıştırdığınızda tüm gerçek ölçümler ve grafikler burada otomatik görünecektir."
    )


# ---------------------------------------------------------------- adimlar
def adim_strateji(res: Path):
    _baslik(
        "Accuracy neden yanıltıcı? Önce sızıntıyı önle, sonra doğru metriği seç",
        "1M gerçek veri (stratified %80/%20, SEED=42) · 5M sentetik set yalnızca ölçeklenebilirlik ölçümünde",
    )
    mk = _csv(res / "model_karsilastirma.csv")
    if mk is None:
        return _yok("docs/results/model_karsilastirma.csv")

    dummy = mk[mk["motor"] == "Baseline"].iloc[0]
    gercek = mk[mk["motor"] != "Baseline"]
    en_iyi = gercek.sort_values("f1", ascending=False).iloc[0]

    c = st.columns(4)
    with c[0]:
        _kart("Dummy Accuracy", f"%{100 * dummy['accuracy']:.2f}", "her kayda 'Normal' derse", "r")
    with c[1]:
        _kart("Dummy Recall / F1", "0,000", "tek bir saldırı bile yakalamaz", "r")
    with c[2]:
        _kart(f"En İyi Model ({en_iyi['motor']})", f"F1 {en_iyi['f1']:.4f}", f"{en_iyi['model']}", "g")
    with c[3]:
        _kart("En İyi Recall", f"%{100 * en_iyi['recall']:.1f}", f"Precision %{100 * en_iyi['precision']:.1f}", "g")

    st.write("")
    st.markdown("#### Modelleme Tasarım Kararlarımız (Sızıntı Koruması · Dengesizlik · Adil Ölçüm)")
    k1, k2, k3 = st.columns(3)
    with k1:
        st.markdown(
            '<div class="bva-card">'
            '<div style="font-weight:700;color:#111827;margin-bottom:6px;">1 · IP Ezberleme Yerine Davranış</div>'
            '<div style="font-size:.88rem;color:#374151;line-height:1.45;">'
            '<code>attack_cat</code> (hedef sızıntısı) ile ham <code>srcip</code>, <code>dstip</code>, '
            '<code>stime/ltime</code> çıkarıldı. Böylece model laboratuvar IP\'lerini ezberlemek yerine '
            '1 dakikalık port/bağlantı davranışını öğrendi; bilinmeyen yeni bir IP\'den gelen saldırıyı da yakalar.'
            '</div></div>',
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            '<div class="bva-card">'
            '<div style="font-weight:700;color:#111827;margin-bottom:6px;">2 · Sınıf Dengesizliği Çözümü</div>'
            '<div style="font-size:.88rem;color:#374151;line-height:1.45;">'
            'Trafiğin yalnızca <b>%4,87</b>\'si saldırı olduğu için hem scikit-learn\'de '
            '<code>class_weight="balanced"</code> hem Spark ML\'de <code>weightCol</code> ile saldırı sınıfının '
            'hata cezası <b>~10 kat</b> artırıldı; modelin azınlık sınıfı görmezden gelmesi engellendi.'
            '</div></div>',
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            '<div class="bva-card">'
            '<div style="font-weight:700;color:#111827;margin-bottom:6px;">3 · Gerçek vs. 5M Sentetik Ayrımı</div>'
            '<div style="font-size:.88rem;color:#374151;line-height:1.45;">'
            '5M seti 2,06M gerçek verinin zaman kaydırılmış ve ±%1 gürültülü kopyalarıyla üretildi. '
            'Test sızıntısını önlemek için <b>model doğruluğu yalnızca %100 gerçek 1M veride</b>, '
            '<b>5M seti ise yalnızca süre/bellek ölçeklenebilirliğinde</b> kullanıldı.'
            '</div></div>',
            unsafe_allow_html=True,
        )
    st.markdown(
        '<div class="a-win">Tekrarlanabilirlik için tüm veri bölmelerinde (%80/%20 stratified) ve tüm modellerde '
        'sabit <code>SEED = 42</code> kullanıldı.</div>',
        unsafe_allow_html=True,
    )


def adim_modeller(res: Path, fig: Path):
    _baslik(
        "Spark ML ve scikit-learn Model Karşılaştırması (1M Gerçek Veri)",
        "Precision, Recall, F1-Score, PR-AUC, ROC-AUC ve Confusion Matrix",
    )
    mk = _csv(res / "model_karsilastirma.csv")
    if mk is None:
        return _yok("docs/results/model_karsilastirma.csv")

    m1, m2 = st.columns(2)
    with m1:
        st.markdown(
            '<div class="bva-card">'
            '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">'
            '<span style="font-weight:700;color:#111827;">Spark ML (Dağıtık Pipeline)</span>'
            '<span class="pill pill-green">3 Model · weightCol</span></div>'
            '<div style="font-size:.86rem;color:#374151;line-height:1.55;">'
            '• <b>Spark LogisticRegression</b> — en hızlı doğrusal baz model<br>'
            '• <b>Spark RandomForestClassifier</b> — 50 paralel karar ağacı<br>'
            '• <b>Spark GBTClassifier</b> — 30 sıralı hata-düzeltici ağaç<br>'
            '<span style="color:#6B7280;font-size:.80rem;">Ön işleme: StringIndexer → OneHotEncoder → VectorAssembler</span>'
            '</div></div>',
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            '<div class="bva-card">'
            '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">'
            '<span style="font-weight:700;color:#111827;">scikit-learn (Tek Makine Pipeline)</span>'
            '<span class="pill pill-amber">3 Model · class_weight="balanced"</span></div>'
            '<div style="font-size:.86rem;color:#374151;line-height:1.55;">'
            '• <b>LogisticRegression</b> — StandardScaler + OneHotEncoder ile doğrusal model<br>'
            '• <b>RandomForestClassifier</b> — 60 paralel karar ağacı (OrdinalEncoder)<br>'
            '• <b>HistGradientBoostingClassifier</b> — 120 histogram tabanlı sıralı ağaç<br>'
            '<span style="color:#6B7280;font-size:.80rem;">Referans: Baseline Dummy (Hep Normal → %95,13 Accuracy, 0 F1)</span>'
            '</div></div>',
            unsafe_allow_html=True,
        )

    uzun = mk.melt(
        id_vars=["motor", "model"],
        value_vars=["accuracy", "precision", "recall", "f1"],
        var_name="metrik",
        value_name="skor",
    )
    uzun["etiket"] = uzun["motor"] + " · " + uzun["model"].str.replace("Spark ", "", regex=False)

    chart = (
        alt.Chart(uzun)
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X(
                "etiket:N",
                title=None,
                axis=alt.Axis(labelAngle=-25, labelFontSize=11.5, labelLimit=0, labelOverlap=False),
            ),
            xOffset="metrik:N",
            y=alt.Y("skor:Q", title="Skor", scale=alt.Scale(domain=[0, 1.05])),
            color=alt.Color(
                "metrik:N",
                scale=alt.Scale(
                    domain=["accuracy", "precision", "recall", "f1"],
                    range=[GRI, MAVI, TURUNCU, YESIL],
                ),
                legend=alt.Legend(orient="top", title=None),
            ),
            tooltip=["motor", "model", "metrik", alt.Tooltip("skor:Q", format=".4f")],
        )
        .properties(height=390)
    )
    st.altair_chart(chart, use_container_width=True)

    st.markdown("#### Hız (Throughput) vs. Doğruluk (PR-AUC) Özeti")
    mod_only = mk[mk["motor"] != "Baseline"].copy()
    if not mod_only.empty:
        mod_only["etiket"] = mod_only["motor"] + " · " + mod_only["model"].str.replace("Spark ", "", regex=False)
        # Ustte yakin duran 5 modelin etiketleri cakisip sikismasin diye dikey kaydirma
        dy_map = {
            "HistGradientBoosting": -14,
            "RandomForest": 16,
            "Spark GBTClassifier": -14,
            "Spark RandomForest": 16,
            "LogisticRegression": 16,
            "Spark LogisticRegression": -14,
        }
        mod_only["y_lbl"] = mod_only["pr_auc"] + mod_only["model"].map(lambda m: 0.008 if dy_map.get(m, -10) < 0 else -0.012)
        sc = (
            alt.Chart(mod_only)
            .mark_circle(size=200, opacity=0.9)
            .encode(
                x=alt.X(
                    "throughput_kayit_sn:Q",
                    title="Tahmin Hızı — Throughput (kayıt / saniye)",
                    scale=alt.Scale(domain=[200000, 760000]),
                ),
                y=alt.Y(
                    "pr_auc:Q",
                    title="PR-AUC (Dengesiz Veri Başarımı)",
                    scale=alt.Scale(domain=[0.81, 1.015]),
                ),
                color=alt.Color(
                    "motor:N",
                    scale=alt.Scale(domain=["Spark ML", "scikit-learn"], range=[YESIL, TURUNCU]),
                    legend=alt.Legend(orient="top", title=None),
                ),
                tooltip=[
                    "motor",
                    "model",
                    alt.Tooltip("throughput_kayit_sn:Q", title="Hız (kayıt/sn)", format=",.0f"),
                    alt.Tooltip("pr_auc:Q", title="PR-AUC", format=".4f"),
                    alt.Tooltip("f1:Q", title="F1", format=".4f"),
                ],
            )
            .properties(height=390)
        )
        lbl = (
            alt.Chart(mod_only)
            .mark_text(align="center", fontSize=11.5, fontWeight="bold")
            .encode(
                x=alt.X("throughput_kayit_sn:Q", scale=alt.Scale(domain=[200000, 760000])),
                y=alt.Y("y_lbl:Q", scale=alt.Scale(domain=[0.81, 1.015])),
                text="etiket:N",
                color=alt.Color("motor:N", scale=alt.Scale(domain=["Spark ML", "scikit-learn"], range=[YESIL, TURUNCU]), legend=None),
            )
        )
        st.altair_chart(sc + lbl, use_container_width=True)

    st.markdown("#### Sayısal Sonuç Tablosu (1M Gerçek Veri · 200k Test)")
    tablo_df = pd.DataFrame({
        "Motor": mk["motor"],
        "Model": mk["model"],
        "Accuracy": mk["accuracy"].map(lambda v: f"%{100*v:.2f}"),
        "Precision": mk["precision"].map(lambda v: f"%{100*v:.2f}"),
        "Recall": mk["recall"].map(lambda v: f"%{100*v:.2f}"),
        "F1": mk["f1"].map(lambda v: f"{v:.4f}"),
        "PR-AUC": mk["pr_auc"].map(lambda v: f"{v:.4f}"),
        "ROC-AUC": mk["roc_auc"].map(lambda v: f"{v:.4f}"),
        "TP": mk["tp"].map(lambda v: f"{int(v):,}".replace(",", ".")),
        "FP": mk["fp"].map(lambda v: f"{int(v):,}".replace(",", ".")),
        "FN": mk["fn"].map(lambda v: f"{int(v):,}".replace(",", ".")),
        "Eğitim (sn)": mk["egitim_sn"].map(lambda v: f"{v:.1f}"),
        "Hız (kayıt/sn)": mk["throughput_kayit_sn"].map(lambda v: "—" if pd.isna(v) else f"{int(round(v)):,}".replace(",", ".")),
    })
    st.table(tablo_df)

    cm_png = fig / "confusion_matrix.png"
    if cm_png.exists():
        st.markdown("#### Confusion Matrix (En İyi scikit-learn vs. En İyi Spark ML)")
        st.image(str(cm_png), use_container_width=True)


def adim_esik(res: Path):
    _baslik(
        "Karar Eşiği: Yanlış Alarm (FP) mı, Kaçırılan Saldırı (FN) mı?",
        "Eşiği kaydırarak SOC alarm yorgunluğu ile saldırı yakalama oranı arasındaki dengeyi görün",
    )
    ea = _csv(res / "esik_analizi.csv")
    if ea is None:
        return _yok("docs/results/esik_analizi.csv")

    sec_esik = st.select_slider(
        "Karar Eşiği (Threshold)",
        options=sorted(ea["esik"].unique().tolist()),
        value=float(ea.sort_values("f1", ascending=False).iloc[0]["esik"]),
        key="a_esik_slider",
    )
    satir = ea.loc[ea["esik"] == sec_esik].iloc[0]

    c = st.columns(5)
    with c[0]: _kart("F1-Score", f"{satir['f1']:.4f}", f"eşik = {sec_esik:.2f}", "g")
    with c[1]: _kart("Precision", f"%{100 * satir['precision']:.1f}", "alarm doğruluğu", "b")
    with c[2]: _kart("Recall", f"%{100 * satir['recall']:.1f}", "saldırı yakalama", "g")
    with c[3]: _kart("Yanlış Alarm (FP)", f"{int(satir['fp']):,}".replace(",", "."), "SOC ekibine giden boş alarm")
    with c[4]: _kart("Kaçırılan (FN)", f"{int(satir['fn']):,}".replace(",", "."), f"%{satir['kacirilan_saldiri_%']:.2f} kaçırıldı", "r")

    st.write("")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### Precision / Recall / F1 Eğrisi")
        uzun = ea.melt(id_vars="esik", value_vars=["precision", "recall", "f1"], var_name="metrik", value_name="deger")
        g1 = (
            alt.Chart(uzun)
            .mark_line(point=True, strokeWidth=2.5)
            .encode(
                x=alt.X("esik:Q", title="Karar Eşiği"),
                y=alt.Y("deger:Q", title="Skor", scale=alt.Scale(domain=[0.7, 1.02])),
                color=alt.Color(
                    "metrik:N",
                    scale=alt.Scale(domain=["precision", "recall", "f1"], range=[MAVI, TURUNCU, YESIL]),
                    legend=alt.Legend(orient="top", title=None),
                ),
                tooltip=["esik", "metrik", alt.Tooltip("deger:Q", format=".4f")],
            )
            .properties(height=310)
        )
        st.altair_chart(g1, use_container_width=True)
    with c2:
        st.markdown("##### Yanlış Alarm (FP) vs. Kaçırılan Saldırı (FN)")
        err = ea.melt(id_vars="esik", value_vars=["fp", "fn"], var_name="hata", value_name="kayit")
        err["hata"] = err["hata"].map({"fp": "Yanlış Alarm (FP)", "fn": "Kaçırılan Saldırı (FN)"})
        g2 = (
            alt.Chart(err)
            .mark_line(point=True, strokeWidth=2.5)
            .encode(
                x=alt.X("esik:Q", title="Karar Eşiği"),
                y=alt.Y("kayit:Q", title="Kayıt Sayısı (200k test)"),
                color=alt.Color(
                    "hata:N",
                    scale=alt.Scale(domain=["Yanlış Alarm (FP)", "Kaçırılan Saldırı (FN)"], range=[TURUNCU, KIRMIZI]),
                    legend=alt.Legend(orient="top", title=None),
                ),
                tooltip=["esik", "hata", alt.Tooltip("kayit:Q", format=",")],
            )
            .properties(height=310)
        )
        st.altair_chart(g2, use_container_width=True)


def adim_olcek(res: Path):
    _baslik(
        "Eğitim Süresi vs. Veri Boyutu (100k / 1M / 5M)",
        "Veri 50 kat büyüdüğünde Spark ML ve scikit-learn eğitim süreleri nasıl ölçekleniyor?",
    )
    ol = _csv(res / "spark_vs_sklearn_olcek.csv")
    if ol is None:
        return _yok("docs/results/spark_vs_sklearn_olcek.csv")

    ok = ol[ol["durum"] == "OK"].copy()
    model_sec = st.radio(
        "Model Ailesi",
        sorted(ok["model"].unique().tolist()),
        horizontal=True,
        key="a_olcek_model",
    )
    sub = ok[ok["model"] == model_sec]

    g = (
        alt.Chart(sub)
        .mark_line(point=alt.OverlayMarkDef(size=90), strokeWidth=3)
        .encode(
            x=alt.X("set:N", sort=["100k", "1M", "5M_SENTETIK"], title="Veri Seti Ölçeği", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("egitim_sn:Q", title="Eğitim Süresi (saniye)"),
            color=alt.Color(
                "motor:N",
                scale=alt.Scale(domain=["Spark ML", "scikit-learn"], range=[YESIL, TURUNCU]),
                legend=alt.Legend(orient="top", title=None),
            ),
            tooltip=["set", "motor", "egitim_sn", "okuma_hazirlik_sn", "tahmin_sn", "toplam_sn"],
        )
        .properties(height=360)
    )
    st.altair_chart(g, use_container_width=True)
    st.markdown(
        '<div class="a-warn"><b>Sentetik Ölçekleme Notu:</b> 5M seti 2,06M gerçek + 2,94M zaman kaydırılmış/gürültülü '
        'sentetik kayıttan oluşur; burada yalnızca <b>süre ve bellek ölçeklenebilirliği</b> ölçülmüştür.</div>',
        unsafe_allow_html=True,
    )


def adim_spark_vs_sk(res: Path):
    _baslik(
        "Spark ML vs. scikit-learn: Süre ve Bellek Karşılaştırması",
        "Küçük veride scikit-learn neden hızlı, büyük veride Spark ML neden ölçeklenebilir?",
    )
    ol = _csv(res / "spark_vs_sklearn_olcek.csv")
    if ol is None:
        return _yok("docs/results/spark_vs_sklearn_olcek.csv")

    ok = ol[ol["durum"] == "OK"].copy()
    ok["etkin_bellek_mb"] = ok.apply(
        lambda r: r["jvm_heap_mb"] if r["motor"] == "Spark ML" else r["python_rss_mb"], axis=1
    )

    model_sec = st.radio(
        "Karşılaştırılacak Model",
        ["RandomForest", "LogisticRegression"],
        horizontal=True,
        key="a_svs_model",
    )
    sub = ok[ok["model"] == model_sec]

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"##### {model_sec} · Toplam Süre (sn)")
        g1 = (
            alt.Chart(sub)
            .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X("set:N", sort=["100k", "1M", "5M_SENTETIK"], title=None, axis=alt.Axis(labelAngle=0, labelFontSize=12)),
                xOffset="motor:N",
                y=alt.Y("toplam_sn:Q", title="Toplam Süre (sn)"),
                color=alt.Color(
                    "motor:N",
                    scale=alt.Scale(domain=["Spark ML", "scikit-learn"], range=[YESIL, TURUNCU]),
                    legend=alt.Legend(orient="top", title=None),
                ),
                tooltip=["set", "motor", "okuma_hazirlik_sn", "egitim_sn", "tahmin_sn", "toplam_sn"],
            )
            .properties(height=320)
        )
        st.altair_chart(g1, use_container_width=True)
    with c2:
        st.markdown(f"##### {model_sec} · Bellek Kullanımı (MB)")
        g2 = (
            alt.Chart(sub)
            .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X("set:N", sort=["100k", "1M", "5M_SENTETIK"], title=None, axis=alt.Axis(labelAngle=0, labelFontSize=12)),
                xOffset="motor:N",
                y=alt.Y("etkin_bellek_mb:Q", title="Bellek (MB: JVM Heap / Python RSS)"),
                color=alt.Color(
                    "motor:N",
                    scale=alt.Scale(domain=["Spark ML", "scikit-learn"], range=[YESIL, TURUNCU]),
                    legend=alt.Legend(orient="top", title=None),
                ),
                tooltip=["set", "motor", "python_rss_mb", "jvm_heap_mb"],
            )
            .properties(height=320)
        )
        st.altair_chart(g2, use_container_width=True)

    st.dataframe(ol, use_container_width=True, hide_index=True)
    st.markdown(
        '<div class="a-win"><b>Mimari Ölçeklenebilirlik Çıkarımı:</b> Ölçeklenebilirlik elimizdeki makine sayısından değil '
        'yazılım mimarisinden gelir. <code>100k</code>\'da JVM başlangıç ve DAG planlama maliyeti nedeniyle scikit-learn 4x hızlıdır; '
        'ancak <code>5M</code> ölçeğinde <b>Spark ML hem LogisticRegression\'da (fit 10,8x) hem RandomForest\'ta (fit 1,55x) öne geçer</b> '
        've tek bilgisayarda (<code>local[*]</code>) geliştirilen bu Spark ML kodu tek satır değişmeden çok düğümlü kümeye '
        '(cluster) ve Spark Structured Streaming hattına taşınabilir.</div>',
        unsafe_allow_html=True,
    )


def adim_ozellik(res: Path):
    _baslik(
        "Model Kararını En Çok Hangi Özellikler Belirliyor?",
        "İlk 20 özellik (çubuğun üzerine gelin: Türkçe açıklaması görünür) ve Kübra'nın özelliklerinin ablasyon katkısı",
    )
    imp = _csv(res / "ozellik_onemlileri.csv")
    abl = _csv(res / "ablasyon_ozellik.csv")
    if imp is None:
        return _yok("docs/results/ozellik_onemlileri.csv")

    kubra_pay = float(imp.loc[imp["kaynak"] == "Kübra (Türetilmiş)", "onemlilik_%"].sum())
    ilk10_kubra = int((imp.head(10)["kaynak"] == "Kübra (Türetilmiş)").sum())

    if abl is not None and len(abl) >= 2:
        ham_r, tum_r = abl.iloc[0], abl.iloc[1]
        fp_fark = int(ham_r["fp"]) - int(tum_r["fp"])
        c = st.columns(3)
        with c[0]:
            _kart("Kübra'nın Özellik Payı", f"%{kubra_pay:.1f}", f"İlk 10 özelliğin {ilk10_kubra}'ü Kübra'nın üretimi", "g")
        with c[1]:
            _kart("PR-AUC Artışı (Ablasyon)", f"{ham_r['pr_auc']:.4f} → {tum_r['pr_auc']:.4f}", "8 yeni güvenlik özelliği eklendiğinde", "g")
        with c[2]:
            _kart("Yanlış Alarm (FP) Azalışı", f"-{fp_fark} FP", f"{int(ham_r['fp']):,} → {int(tum_r['fp']):,} yanlış alarm".replace(",", "."), "b")
        st.write("")

    top20 = imp.head(20).copy()
    top20["aciklama"] = top20["ozellik"].map(
        lambda o: OZELLIK_ACIKLAMA.get(o, "UNSW-NB15 ağ akışı (flow) özniteliği.")
    )

    g = (
        alt.Chart(top20)
        .mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4)
        .encode(
            y=alt.Y("ozellik:N", sort="-x", title=None, axis=alt.Axis(labelFontSize=12)),
            x=alt.X("onemlilik_%:Q", title="Gini Safsızlık Azaltma Önemliliği (%)"),
            color=alt.Color(
                "kaynak:N",
                scale=alt.Scale(
                    domain=["Kübra (Türetilmiş)", "UNSW-NB15 (Orijinal)"],
                    range=[YESIL, MAVI],
                ),
                legend=alt.Legend(orient="top", title=None),
            ),
            tooltip=[
                alt.Tooltip("ozellik:N", title="Özellik"),
                alt.Tooltip("kaynak:N", title="Kaynak"),
                alt.Tooltip("onemlilik_%:Q", title="Önem (%)", format=".2f"),
                alt.Tooltip("aciklama:N", title="Ne işe yarar?"),
            ],
        )
        .properties(height=470)
    )
    st.altair_chart(g, use_container_width=True)

    if abl is not None and len(abl) >= 2:
        ham_r, tum_r = abl.iloc[0], abl.iloc[1]
        fp_fark = int(ham_r["fp"]) - int(tum_r["fp"])
        st.markdown(
            f'<div class="a-win">Kübra\'nın ürettiği 8 davranışsal güvenlik özelliği toplam model kararının '
            f'<b>%{kubra_pay:.1f}</b>\'ini sırtlıyor; ablasyon testinde PR-AUC\'yi '
            f'<b>{ham_r["pr_auc"]:.4f} → {tum_r["pr_auc"]:.4f}</b>\'e yükseltti ve '
            f'<b>{fp_fark} yanlış alarmı (FP)</b> azalttı.</div>',
            unsafe_allow_html=True,
        )
        st.write("")
        st.markdown("#### Ablasyon Testi: Kübra'nın 8 Güvenlik Özelliği Modele Ne Kattı?")
        st.dataframe(
            abl[["senaryo", "ozellik_sayisi", "precision", "recall", "f1", "pr_auc", "fp", "fn"]],
            use_container_width=True,
            hide_index=True,
        )


def adim_hata(res: Path):
    _baslik(
        "Model Nerede Hata Yapıyor? Saldırı Türüne Göre Yakalama Analizi",
        "Hangi saldırı aileleri yüksek başarıyla yakalanıyor, hangileri kaçırılıyor (FN) ve yanlış alarmlar (FP) neden oluyor?",
    )
    ha = _csv(res / "hata_analizi_sinif.csv")
    if ha is None:
        return _yok("docs/results/hata_analizi_sinif.csv")

    sal = ha[ha["attack_cat"] != "Normal"].sort_values("basari_orani_%")
    en_zor = sal.iloc[0]
    en_kolay = sal.iloc[-1]
    nrm = ha[ha["attack_cat"] == "Normal"].iloc[0]

    c = st.columns(3)
    with c[0]:
        _kart("En Zor Saldırı Türü", f"{en_zor['attack_cat']}", f"yakalama %{en_zor['basari_orani_%']:.1f} · FN={int(en_zor['hatali'])}", "r")
    with c[1]:
        _kart("En İyi Yakalanan", f"{en_kolay['attack_cat']}", f"yakalama %{en_kolay['basari_orani_%']:.1f}", "g")
    with c[2]:
        _kart("Normal Trafik Doğruluğu", f"%{nrm['basari_orani_%']:.2f}", f"FP={int(nrm['hatali']):,} yanlış alarm".replace(",", "."), "b")

    st.write("")
    g = (
        alt.Chart(sal)
        .mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4)
        .encode(
            y=alt.Y("attack_cat:N", sort="x", title=None, axis=alt.Axis(labelFontSize=13)),
            x=alt.X("basari_orani_%:Q", title="Yakalama Oranı — Recall (%)", scale=alt.Scale(domain=[0, 105])),
            color=alt.condition(alt.datum["basari_orani_%"] < 85, alt.value(KIRMIZI), alt.value(YESIL)),
            tooltip=["attack_cat", "toplam", "dogru", "hatali", "basari_orani_%", "hata_orani_%"],
        )
        .properties(height=340)
    )
    st.altair_chart(g, use_container_width=True)

    prof = _csv(res / "hata_profil_ortalamalar.csv")
    if prof is not None and "durum" in prof.columns:
        p = prof.set_index("durum")
        if all(k in p.index for k in ["TN (Doğru Normal)", "FP (Yanlış Alarm)", "TP (Yakalanan Saldırı)"]):
            st.markdown(
                f'<div class="a-warn"><b>Yanlış Alarmlar (FP) Neden Oluşuyor?</b> '
                f'Doğru bilinen Normal trafikte ortalama <code>sttl = {p.loc["TN (Doğru Normal)", "sttl"]:.1f}</code> ve '
                f'<code>byte_orani = {p.loc["TN (Doğru Normal)", "byte_orani"]:.1f}</code> iken, '
                f'yanlış alarm (FP) verilen Normal kayıtlarda ortalama <code>sttl = {p.loc["FP (Yanlış Alarm)", "sttl"]:.1f}</code> ve '
                f'<code>byte_orani = {p.loc["FP (Yanlış Alarm)", "byte_orani"]:.1f}</code> — yani istatistiksel olarak '
                f'gerçek saldırı profiliyle (<code>sttl = {p.loc["TP (Yakalanan Saldırı)", "sttl"]:.1f}</code>) birebir örtüşüyorlar.</div>',
                unsafe_allow_html=True,
            )
            st.write("")

    st.dataframe(ha, use_container_width=True, hide_index=True)

    if prof is not None:
        with st.expander("FN (Kaçırılan) vs. TP (Yakalanan) vs. Normal — Ortalama Özellik Profili Tablosu"):
            st.dataframe(prof, use_container_width=True, hide_index=True)


# ---------------------------------------------------------------- giris
def render(proje: Path):
    res, fig = proje / "docs" / "results", proje / "docs" / "figures"
    st.markdown(CSS, unsafe_allow_html=True)

    if "a_adim" not in st.session_state:
        st.session_state["a_adim"] = ADIMLAR[0]
    secim = st.segmented_control("Adım", ADIMLAR, key="a_adim", label_visibility="collapsed")
    if secim is None:
        secim = ADIMLAR[0]
    i = ADIMLAR.index(secim)
    st.progress((i + 1) / len(ADIMLAR))

    if i == 0: adim_strateji(res)
    elif i == 1: adim_modeller(res, fig)
    elif i == 2: adim_esik(res)
    elif i == 3: adim_olcek(res)
    elif i == 4: adim_spark_vs_sk(res)
    elif i == 5: adim_ozellik(res)
    else: adim_hata(res)

    st.write("")
    c1, _, c3 = st.columns([1, 4, 1])

    def _git(d: int):
        st.session_state["a_adim"] = ADIMLAR[max(0, min(len(ADIMLAR) - 1, i + d))]

    c1.button("◀  Önceki", on_click=_git, args=(-1,), disabled=i == 0, use_container_width=True, key="a_onceki")
    c3.button("Sonraki  ▶", on_click=_git, args=(1,), disabled=i == len(ADIMLAR) - 1, use_container_width=True, key="a_sonraki")

    st.markdown(
        '<div class="footer-bar">'
        '<span>Bölüm 3 · Makine Öğrenmesi · UNSW-NB15</span>'
        '<span><b>233311068 — Ali Hüseyinoğlu</b></span>'
        "</div>",
        unsafe_allow_html=True,
    )

"""Bolum 4: Mimari ve Performans — Burhan Tas (223311046).

Sunum modu: 8 adim + ek, her adimda tek mesaj + buyuk sayilar + grafik + tek cumle ders.
Tum degerler notebooks/04_mimari_performans.ipynb ciktilarindan (docs/results/burhan_*.csv) okunur.
Son adimdaki model karsilastirmasi Ali'nin defterinin ciktisindan (docs/results/model_karsilastirma.csv) gelir.
"""
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ADIMLAR = [
    "1 · Soru",
    "2 · Mimari ve kural",
    "3 · Batch",
    "4 · Micro-batch",
    "5 · Canlı gecikme",
    "6 · Batch vs streaming",
    "7 · Doğruluk",
    "8 · Sonuç",
    "Ek · Ham ölçümler",
]

# Renkler (renk korlugu dogrulamasindan gecti): format ve mimari kimligi
RENK_CSV, RENK_PARQUET = "#D97706", "#2563EB"
RENK_STREAM, RENK_BATCH = "#2E6F40", "#D97706"
RENK_TEK = "#2563EB"
RENK_KURAL, RENK_MODEL = "#D97706", "#2563EB"

CSS = """
<style>
.b-hero { font-size: 2.4rem; font-weight: 800; color:#111827; margin: 0 0 .2rem 0; line-height:1.25; }
.b-sub  { font-size: 1.3rem; color:#4B5563; margin-bottom: 1rem; }
.b-h2   { font-size: 1.8rem; font-weight: 800; color:#111827; margin: 1.6rem 0 .3rem 0; line-height:1.25; }
.b-big  { background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:16px 18px; height:100%; }
.b-big .lbl { font-size:1.08rem; color:#4B5563; font-weight:600; }
.b-big .num { font-size:clamp(1.7rem, 2.5vw, 2.7rem); font-weight:800; color:#111827; line-height:1.2; margin:.25rem 0; white-space:nowrap; }
.b-big .num.g { color:#2E6F40; } .b-big .num.r { color:#B42318; } .b-big .num.b { color:#1F4E79; } .b-big .num.a { color:#B45309; }
.b-big .cap { font-size:1.02rem; color:#6B7280; min-height:1.2em; }
.b-flow { display:flex; align-items:stretch; gap:6px; overflow-x:auto; margin:.6rem 0 1rem 0; }
.b-node { background:#F8FAFC; border:1.5px solid #CBD5E1; border-radius:10px; padding:10px 13px; font-size:1.02rem; min-width:140px; }
.b-node b { display:block; font-size:1.12rem; color:#111827; }
.b-node.hot { border-color:#B42318; background:#FEF2F2; }
.b-node.done { border-color:#2E6F40; background:#F0FDF4; }
.b-node.amb { border-color:#D97706; background:#FFFBEB; }
.b-arr { color:#9CA3AF; font-weight:700; align-self:center; }
.b-ders { display:flex; gap:14px; align-items:flex-start; background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px;
          padding:14px 18px; margin:.6rem 0 .4rem 0; font-size:1.25rem; line-height:1.5; color:#111827; }
.b-etiket { flex:none; font-size:.95rem; font-weight:700; padding:3px 10px; border-radius:999px; margin-top:2px; }
.b-ders.ok .b-etiket { background:#E8F5E9; color:#1B5E20; }
.b-ders.warn .b-etiket { background:#FEF3C7; color:#92400E; }
.b-kutu { background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:14px 16px; margin:.4rem 0; }
.b-kutu-bas { font-size:1.08rem; font-weight:700; color:#4B5563; margin-bottom:10px; }
.b-sozluk { display:grid; grid-template-columns:repeat(auto-fill, minmax(320px, 1fr)); gap:12px 20px; }
.b-terim { display:flex; gap:10px; align-items:baseline; font-size:1.08rem; color:#374151; line-height:1.4; }
.b-terim code { flex:none; font-family:ui-monospace,Consolas,monospace; font-size:1rem; font-weight:600;
          background:#F3F4F6; color:#111827; padding:2px 8px; border-radius:6px; min-width:64px; text-align:center; }
.b-cm { display:grid; grid-template-columns:150px 1fr 1fr; gap:8px; font-size:1.08rem; }
.b-cm .h { text-align:center; font-weight:700; color:#4B5563; }
.b-cm .s { font-weight:700; color:#4B5563; align-self:center; }
.b-cm .c { padding:14px; border-radius:10px; text-align:center; border:1px solid #E5E7EB; }
.b-cm .c b { font-size:1.7rem; display:block; }
[data-testid="stCaptionContainer"] p { font-size:1.05rem !important; }
[data-testid="stMain"] [data-testid="stMarkdownContainer"] > p { font-size:1.15rem; }
[data-testid="stMain"] [data-testid="stMarkdownContainer"] h4 { font-size:1.5rem; }
</style>
"""


# ---------------------------------------------------------------- yardimcilar
def _csv(path: Path):
    return pd.read_csv(path) if path.exists() else None


def _tr(n) -> str:
    """Binlik ayraci nokta: 1.890.506"""
    return f"{int(round(n)):,}".replace(",", ".")


def _ond(x: float, n: int = 1) -> str:
    """Ondalik ayraci virgul: 2,1"""
    return f"{x:.{n}f}".replace(".", ",")


def _sure(sn: float) -> str:
    if sn < 60:
        return f"{_ond(sn)} sn"
    if sn < 3600:
        return f"{_ond(sn / 60)} dk"
    return f"{_ond(sn / 3600)} saat"


def _kart(lbl, num, cap="&nbsp;", renk=""):
    st.markdown(f'<div class="b-big"><div class="lbl">{lbl}</div>'
                f'<div class="num {renk}">{num}</div><div class="cap">{cap or "&nbsp;"}</div></div>',
                unsafe_allow_html=True)


def _baslik(hero, sub, ikinci=False):
    sinif = "b-h2" if ikinci else "b-hero"
    st.markdown(f'<div class="{sinif}">{hero}</div><div class="b-sub">{sub}</div>', unsafe_allow_html=True)


def _ders(metin, tip="ok"):
    etiket = "Ders" if tip == "ok" else "Dikkat"
    st.markdown(f'<div class="b-ders {tip}"><span class="b-etiket">{etiket}</span><div>{metin}</div></div>',
                unsafe_allow_html=True)


def _sozluk(baslik, ogeler):
    hucre = "".join(f'<div class="b-terim"><code>{t}</code><span>{a}</span></div>' for t, a in ogeler)
    st.markdown(f'<div class="b-kutu"><div class="b-kutu-bas">{baslik}</div><div class="b-sozluk">{hucre}</div></div>',
                unsafe_allow_html=True)


def _akis(dugumler):
    """[(baslik, alt_yazi, sinif), ...] -> yatay akis seridi"""
    parca = []
    for k, (b, a, s) in enumerate(dugumler):
        parca.append(f'<div class="b-node {s}"><b>{b}</b>{a}</div>')
        if k < len(dugumler) - 1:
            parca.append('<div class="b-arr">➜</div>')
    st.markdown(f'<div class="b-flow">{"".join(parca)}</div>', unsafe_allow_html=True)


def _yok(dosya):
    st.info(f"`{dosya}` bulunamadı. `notebooks/04_mimari_performans.ipynb` çalıştırıldığında bu alan dolar.")


def _gorsel(fig: Path, ad: str):
    img = fig / ad
    if img.exists():
        with st.expander("Defterdeki grafik (PNG)"):
            st.image(str(img), use_container_width=True)


def _grafik(c: alt.Chart, yukseklik: int = 300) -> alt.Chart:
    return (c.properties(height=yukseklik)
             .configure_axis(gridColor="#F3F4F6", domainColor="#D1D5DB", tickColor="#D1D5DB",
                             labelColor="#374151", titleColor="#374151", labelFontSize=16, titleFontSize=16)
             .configure_legend(labelColor="#374151", titleColor="#374151", orient="top", labelFontSize=16)
             .configure_view(strokeWidth=0))


MIMARI_DOT = """
digraph {
  rankdir=LR; bgcolor="transparent";
  node [shape=box, style="rounded,filled", fillcolor="#FFFFFF", color="#9CA3AF",
        fontname="Helvetica", fontsize=15];
  edge [color="#6B7280"];
  ham   [label="Ağ logları\\nUNSW-NB15"];
  set   [label="Deney setleri\\n100k · 1M · 5M\\n(Kübra)", shape=cylinder];
  batch [label="Spark batch işi\\nsaatte bir, tüm veri", fillcolor="#FEF3C7"];
  ml    [label="ML modeli\\n(Ali)", fillcolor="#FEF3C7"];
  rapor [label="Periyodik rapor"];
  kafka [label="Log dosyaları\\n(gerçekte Kafka)", fillcolor="#E8F5E9"];
  ss    [label="Structured Streaming\\nmicro-batch, sadece yeni veri", fillcolor="#E8F5E9"];
  kural [label="1 dk pencere\\n+ tespit kuralı", fillcolor="#E8F5E9"];
  alarm [label="Anlık alarm", fillcolor="#FEE2E2"];
  soc   [label="SOC analisti", shape=ellipse];
  ham -> set;
  set -> batch -> rapor;
  batch -> ml -> rapor;
  set -> kafka -> ss -> kural -> alarm;
  rapor -> soc; alarm -> soc;
}
"""


class Veri:
    """Tum CSV'ler ve onlardan turetilen degerler (hepsi olcum)."""

    def __init__(self, proje: Path):
        res = proje / "docs" / "results"
        self.fig = proje / "docs" / "figures"
        self.batch = _csv(res / "burhan_batch_olcumleri.csv")
        self.stream_a = _csv(res / "burhan_stream_mikrobatch.csv")
        self.gecikme = _csv(res / "burhan_stream_canli_gecikme.csv")
        self.asamalar = _csv(res / "burhan_stream_asamalar.csv")
        self.karsi = _csv(res / "burhan_batch_vs_stream.csv")
        self.kural = _csv(res / "burhan_kural_dogrulugu.csv")
        self.sinif = _csv(res / "burhan_kural_sinif_recall.csv")
        self.esik = _csv(res / "burhan_kural_esikleri.csv")
        self.karar = _csv(res / "burhan_hiz_dogruluk.csv")
        self.model = _csv(res / "model_karsilastirma.csv")          # Ali
        self.onem = _csv(res / "ozellik_onemlileri.csv")            # Ali

        self.p5m = self.b("5M", "Parquet", "medyan_sn")
        self.c5m = self.b("5M", "CSV", "medyan_sn")
        self.p100k = self.b("100k", "Parquet", "medyan_sn")
        self.islem_1m = self.b("1M", "Parquet", "medyan_sn")
        self.tp5m = self.b("5M", "Parquet", "throughput_kayit_sn")
        g = self.gecikme
        self.s_med = g["uctan_uca_ms"].median() / 1000 if g is not None else None
        self.s_p95 = g["uctan_uca_ms"].quantile(.95) / 1000 if g is not None else None
        self.s_max = g["uctan_uca_ms"].max() / 1000 if g is not None else None
        self.saatlik = None
        if self.karsi is not None and (self.karsi["mimari"] == "Batch (1 saat periyot)").any():
            self.saatlik = self.karsi[self.karsi["mimari"] == "Batch (1 saat periyot)"].iloc[0]
        self.k = self.kural.iloc[0] if self.kural is not None else None
        # Ali'nin en iyi modeli (F1'e gore, baseline haric)
        self.eniyi = None
        if self.model is not None:
            m = self.model[self.model["motor"] != "Baseline"]
            if len(m):
                self.eniyi = m.loc[m["f1"].idxmax()]
        # Shuffle partition: ayni is (5 dosya / batch), 200 vs 16
        self.shuf = None
        if self.stream_a is not None:
            v = self.stream_a[self.stream_a["dosya_per_batch"] == 5].set_index("shuffle_partition")["medyan_batch_ms"]
            if len(v) == 2:
                self.shuf = (int(v.index.max()), float(v.loc[v.index.max()]), int(v.index.min()), float(v.loc[v.index.min()]))

    def b(self, s, f, kolon):
        if self.batch is None:
            return None
        r = self.batch[(self.batch["set"] == s) & (self.batch["format"] == f)]
        return float(r[kolon].iloc[0]) if len(r) else None


# ---------------------------------------------------------------- adimlar
def adim_soru(v: Veri):
    _baslik("Saldırıyı ne kadar hızlı görebiliriz?",
            "Araştırma sorusu: güvenlik analitiğinde hız mı, doğruluk mu daha kritik? · Benim payım: <b>hız</b>")
    c = st.columns(4)
    with c[0]:
        _kart("Streaming gecikmesi", f"{_ond(v.s_med)} sn" if v.s_med else "—",
              f"log → alarm, medyan · p95 {_ond(v.s_p95)} sn" if v.s_p95 else "", "g")
    with c[1]:
        _kart("Saatlik batch gecikmesi", v.saatlik["okunur"].replace(".", ",") if v.saatlik is not None else "—",
              f"streaming'in {_tr(v.saatlik['streaminge_gore_kat'])} katı" if v.saatlik is not None else "", "r")
    with c[2]:
        _kart("Batch işleme hızı", f"{_ond(v.tp5m / 1e6, 2)} M/sn" if v.tp5m else "—",
              f"5 M kayıt {_ond(v.p5m, 2)} sn'de" if v.p5m else "", "b")
    with c[3]:
        _kart("Kuralın F1 skoru", _ond(v.k["f1"], 2) if v.k is not None else "—",
              "hızlı ama doğruluğu düşük", "a")
    st.write("")
    st.markdown("#### Ekipteki yerim")
    _akis([("Kübra", "temiz veri, deney setleri", "done"),
           ("Fetih", "Spark ile örüntüler", "done"),
           ("Ali", "doğruluk: ML modeli", "done"),
           ("Burhan", "hız: batch vs streaming", "hot")])
    st.markdown("#### Deney akışım")
    _akis([("Kural", "normal trafikten eşik", ""),
           ("Batch deneyi", "100k · 1M · 5M × CSV / Parquet", ""),
           ("Micro-batch deneyi", "boyut ve partition ayarı", ""),
           ("Canlı gecikme", "3 tekrar, uçtan uca", ""),
           ("Karşılaştırma", "hız ve doğruluk", "hot")])
    _ders("<b>Aynı tespit işi, iki mimari.</b> İki hatta da aynı kural çalışıyor; "
          "ölçtüğüm fark yalnızca mimariden geliyor.")


def adim_mimari(v: Veri):
    _baslik("İki hat, aynı iş: periyodik batch ve sürekli streaming",
            "Batch biriken logu saatte bir baştan tarar · Streaming yalnızca yeni geleni saniyeler içinde işler")
    st.graphviz_chart(MIMARI_DOT, use_container_width=True)
    c = st.columns(2)
    with c[0]:
        _kart("Batch", "bekle → hepsini işle", "güçlü: hacim, tüm geçmiş, ağır model · zayıf: bekleme", "a")
    with c[1]:
        _kart("Streaming", "geldikçe işle", "güçlü: saniyeler · zayıf: az veri görür, durum (state) tutar", "g")

    _baslik("Tespit kuralı: her kaynak IP, 1 dakikalık pencerede", "Biri bile eşiği aşarsa alarm", ikinci=True)
    if v.esik is None:
        return _yok("burhan_kural_esikleri.csv")
    e = v.esik.iloc[0]
    c = st.columns(3)
    with c[0]: _kart("Farklı hedef port", f"> {int(e['farkli_port'])}", "port tarama", "r")
    with c[1]: _kart("Farklı hedef IP", f"> {int(e['farkli_hedef'])}", "ağ tarama, solucan", "r")
    with c[2]: _kart("Bağlantı sayısı", f"> {int(e['baglanti'])}", "flood / DoS", "r")
    st.write("")
    _ders("<b>Eşikleri uydurmadım, veriden öğrendim.</b> 1 M gerçek kayıtta yalnızca normal trafiğe baktım: "
          "normal davranışın <b>%99,9</b>'u bu değerlerin altında kalıyor.")
    _ders("Log kaynağı olarak dosya kullandım; gerçek sistemde burada <b>Kafka</b> olurdu. "
          "Kafka taşıma katmanıdır, işlem motoru değil: sorgu kodu aynı kalır, yalnızca okuma satırı değişir.", "warn")
    _sozluk("Kısa sözlük", [
        ("batch", "biriken veriyi belirli aralıklarla toplu işleme"),
        ("streaming", "veriyi geldikçe, sürekli işleme"),
        ("micro-batch", "Spark streaming'i saniyede bir küçük paketlerle yapar"),
        ("%99,9 dilim", "normal değerlerin 1000'de 999'unun altında kaldığı sınır"),
    ])


def adim_batch(v: Veri):
    _baslik("Batch yavaş değil: 5 milyon kaydı 3 saniyenin altında işliyor",
            "Aynı tespit işi · 3 veri boyutu × 2 format · her ölçüm 1 ısınma + 3 tekrar, medyan")
    if v.batch is None:
        return _yok("burhan_batch_olcumleri.csv")
    dc, dp = v.b("5M", "CSV", "disk_mb"), v.b("5M", "Parquet", "disk_mb")
    c = st.columns(4)
    with c[0]: _kart("5 M kayıt, Parquet", f"{_ond(v.p5m, 2)} sn", f"{_ond(v.tp5m / 1e6, 2)} milyon kayıt / sn", "b")
    with c[1]: _kart("Ölçeklenme", f"50× → {_ond(v.p5m / v.p100k)}×", "veri → süre", "g")
    with c[2]: _kart("Parquet hızı", f"{_ond(v.c5m / v.p5m, 2)}×", f"CSV {_ond(v.c5m, 2)} sn → {_ond(v.p5m, 2)} sn", "g")
    with c[3]: _kart("Parquet diski", f"{_ond(dc / dp, 2)}× küçük", f"{_tr(dc)} MB → {_tr(dp)} MB", "g")
    st.write("")
    renk = alt.Color("format:N", title=None, scale=alt.Scale(domain=["CSV", "Parquet"], range=[RENK_CSV, RENK_PARQUET]))
    taban = alt.Chart(v.batch).encode(
        x=alt.X("satir:Q", scale=alt.Scale(type="log"), title="kayıt sayısı (log ölçek)",
                axis=alt.Axis(values=[100_000, 1_000_000, 5_000_000], format="~s")),
        color=renk,
        tooltip=[alt.Tooltip("set:N", title="Set"), alt.Tooltip("format:N", title="Format"),
                 alt.Tooltip("medyan_sn:Q", title="Medyan süre (sn)"),
                 alt.Tooltip("throughput_kayit_sn:Q", title="Kayıt / sn", format=","),
                 alt.Tooltip("disk_mb:Q", title="Disk (MB)")])
    g = st.columns(2)
    with g[0]:
        st.markdown("**Süre** (medyan, saniye)")
        ch = (taban.mark_line(strokeWidth=2.5).encode(y=alt.Y("medyan_sn:Q", title="saniye"))
              + taban.mark_point(size=90, filled=True).encode(y="medyan_sn:Q"))
        st.altair_chart(_grafik(ch), use_container_width=True)
    with g[1]:
        st.markdown("**Throughput** (saniyede işlenen kayıt)")
        ch = (taban.mark_line(strokeWidth=2.5).encode(
                  y=alt.Y("throughput_kayit_sn:Q", title="kayıt / sn", axis=alt.Axis(format="~s")))
              + taban.mark_point(size=90, filled=True).encode(y="throughput_kayit_sn:Q"))
        st.altair_chart(_grafik(ch), use_container_width=True)
    _ders(f"<b>Veri 50 kat büyüdü, süre yalnızca {_ond(v.p5m / v.p100k)} kat arttı.</b> Küçük veride sürenin çoğu "
          "Spark'ın sabit maliyeti (plan kurma, görev dağıtma); veri büyüdükçe bu maliyet paylaşılıyor.")
    _ders("<b>Parquet sütun bazlı:</b> kural 16 sütundan yalnızca 4'ünü kullanıyor, Parquet sadece onları okuyor "
          "(column pruning). CSV her satırı baştan sona okumak zorunda.")
    _sozluk("Kısa sözlük", [
        ("throughput", "saniyede işlenen kayıt sayısı"),
        ("medyan", "ortadaki değer; tek bir yavaş ölçüm sonucu bozmaz"),
        ("ısınma turu", "ilk çalıştırma yavaş olduğu için ölçüme katılmaz"),
        ("Parquet", "sütun bazlı, sıkıştırılmış dosya formatı"),
    ])
    _gorsel(v.fig, "burhan_batch_olcekleme.png")


def adim_mikrobatch(v: Veri):
    _baslik("Tek bir ayar streaming'i 6 kat hızlandırdı",
            "Streaming deneyi A · aynı iş: micro-batch başına 100 bin kayıt · değişen: shuffle partition sayısı")
    if v.stream_a is None or v.shuf is None:
        return _yok("burhan_stream_mikrobatch.csv")
    n_b, ms_b, n_k, ms_k = v.shuf
    a = v.stream_a
    d16 = a[a["shuffle_partition"] == n_k].sort_values("kayit_per_batch")
    c = st.columns(3)
    with c[0]: _kart(f"Varsayılan ({n_b} partition)", f"{_tr(ms_b)} ms", "bir micro-batch'in süresi", "r")
    with c[1]: _kart(f"Ayarlı ({n_k} partition)", f"{_tr(ms_k)} ms", "çekirdek sayısı kadar", "g")
    with c[2]: _kart("Hızlanma", f"{_ond(ms_b / ms_k)}×", "tek satır ayar", "g")
    st.write("")
    g = st.columns(2)
    with g[0]:
        st.markdown("**Micro-batch süresi** (ms)")
        d = a[a["dosya_per_batch"] == 5].copy()
        d["ayar"] = d["shuffle_partition"].map(lambda s: f"{s} partition")
        bar = alt.Chart(d).mark_bar(cornerRadiusEnd=4, size=60).encode(
            x=alt.X("ayar:N", title=None, sort="-y", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("medyan_batch_ms:Q", title="ms"),
            color=alt.Color("ayar:N", legend=None,
                            scale=alt.Scale(domain=[f"{n_b} partition", f"{n_k} partition"], range=["#B42318", RENK_STREAM])),
            tooltip=[alt.Tooltip("ayar:N", title="Ayar"), alt.Tooltip("medyan_batch_ms:Q", title="Medyan (ms)", format=",")])
        yazi = bar.mark_text(dy=-10, color="#111827", fontSize=16).encode(text=alt.Text("medyan_batch_ms:Q", format=","))
        st.altair_chart(_grafik(bar + yazi), use_container_width=True)
    with g[1]:
        st.markdown(f"**Paket büyüdükçe throughput** ({n_k} partition)")
        taban = alt.Chart(d16).encode(
            x=alt.X("kayit_per_batch:Q", scale=alt.Scale(type="log"), title="micro-batch başına kayıt (log)",
                    axis=alt.Axis(format="~s")),
            tooltip=[alt.Tooltip("kayit_per_batch:Q", title="Kayıt / batch", format=","),
                     alt.Tooltip("throughput_kayit_sn:Q", title="Kayıt / sn", format=","),
                     alt.Tooltip("medyan_batch_ms:Q", title="Batch süresi (ms)", format=",")])
        ch = (taban.mark_line(strokeWidth=2.5, color=RENK_TEK).encode(
                  y=alt.Y("throughput_kayit_sn:Q", title="kayıt / sn", axis=alt.Axis(format="~s")))
              + taban.mark_point(size=90, filled=True, color=RENK_TEK).encode(y="throughput_kayit_sn:Q"))
        st.altair_chart(_grafik(ch), use_container_width=True)
    ilk, son = d16.iloc[0], d16.iloc[-1]
    _ders(f"<b>Varsayılan {n_b} partition büyük kümeler için.</b> 16 çekirdekte her micro-batch {n_b} küçük görev "
          "açıyor; iş değil yönetim maliyeti. Batch'te Spark bunu kendisi düzeltiyor (AQE), streaming'de düzeltemiyor.")
    _ders(f"Paket {_tr(ilk['kayit_per_batch'])} → {_tr(son['kayit_per_batch'])} kayda büyüyünce throughput "
          f"{_tr(ilk['throughput_kayit_sn'])} → {_tr(son['throughput_kayit_sn'])} kayıt/sn'ye çıktı. "
          "Ama büyük paket, kaydın daha uzun beklemesi demek: <b>hacim ile gecikme takası</b>.", "warn")
    _sozluk("Kısa sözlük", [
        ("partition", "verinin bir parçası; 1 parça = 1 görev = 1 çekirdek"),
        ("shuffle", "gruplamada aynı IP'nin satırlarını bir araya taşıma; en pahalı adım"),
        ("AQE", "Spark'ın batch'te partition sayısını kendiliğinden düzeltmesi"),
    ])
    _gorsel(v.fig, "burhan_stream_mikrobatch.png")


def adim_gecikme(v: Veri):
    _baslik("Canlı akışta saldırı 2 saniyede alarma dönüşüyor",
            "Streaming deneyi B · log dosyaları gerçek zamanlı hızda bırakıldı · 3 tekrar, uçtan uca ölçüm")
    g = v.gecikme
    if g is None:
        return _yok("burhan_stream_canli_gecikme.csv")
    c = st.columns(4)
    with c[0]: _kart("Medyan", f"{_ond(v.s_med)} sn", "log gelişi → alarm", "g")
    with c[1]: _kart("p95", f"{_ond(v.s_p95)} sn", "en kötü %5'in sınırı", "a")
    with c[2]: _kart("En kötü", f"{_ond(v.s_max)} sn", "tek dosya", "a")
    with c[3]: _kart("Ölçülen dosya", str(len(g)), f"{g['checkpoint'].nunique()} tekrar", "b")
    st.write("")
    tekrarlar = sorted(g["checkpoint"].unique())
    secim = st.radio("Tekrar", tekrarlar, horizontal=True, key="b_tekrar")
    d = g[g["checkpoint"] == secim].sort_values("dosya").reset_index(drop=True)
    d["sira"] = d.index + 1
    d["uctan_uca_sn"] = d["uctan_uca_ms"] / 1000
    bar = alt.Chart(d).mark_bar(cornerRadiusEnd=3, color=RENK_STREAM).encode(
        x=alt.X("sira:O", title="log dosyası (geliş sırası)", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("uctan_uca_sn:Q", title="log gelişi → alarm (sn)"),
        tooltip=[alt.Tooltip("dosya:N", title="Dosya"), alt.Tooltip("kayit:Q", title="Kayıt", format=","),
                 alt.Tooltip("uctan_uca_sn:Q", title="Uçtan uca (sn)", format=".2f"),
                 alt.Tooltip("alarm_sayisi:Q", title="Alarm")])
    medyan = alt.Chart(pd.DataFrame({"y": [d["uctan_uca_sn"].median()]})).mark_rule(
        strokeDash=[6, 4], color="#111827", strokeWidth=1.5).encode(y="y:Q")
    st.altair_chart(_grafik(bar + medyan, 320), use_container_width=True)
    st.caption(f"Kesikli çizgi: bu tekrarın medyanı ({_ond(d['uctan_uca_sn'].median())} sn).")
    _ders("<b>Ortalamaya değil kuyruğa da bakıyorum:</b> güvenlikte kötü anlar önemli. "
          f"Dosyaların %95'i {_ond(v.s_p95)} saniyenin altında alarma dönüştü.")
    _ders("~9 saniyelik sıçramalar çöp toplamadan (GC) değil, en uzun GC ≈ 15 ms. "
          "Docker'ın Windows üzerindeki sanal makinesinden kaynaklandığını düşünüyorum, kesin kanıtlayamadım.", "warn")
    if v.asamalar is not None:
        with st.expander("Bir micro-batch'in içi: Spark aşamaları"):
            anlam = {"latestOffset": "yeni dosyaları bul", "walCommit": "planı günlüğe yaz (checkpoint)",
                     "queryPlanning": "sorgu planı", "addBatch": "tespit işi (asıl iş)",
                     "commitOffsets": "bitti diye işaretle (checkpoint)"}
            med = v.asamalar[list(anlam)].median().reset_index()
            med.columns = ["asama", "ms"]
            med["etiket"] = med["asama"] + " · " + med["asama"].map(anlam)
            b = alt.Chart(med).mark_bar(cornerRadiusEnd=4, size=18, color=RENK_TEK).encode(
                y=alt.Y("etiket:N", title=None, sort=list(med["etiket"])), x=alt.X("ms:Q", title="medyan süre (ms)"),
                tooltip=["asama", alt.Tooltip("ms:Q", format=".0f")])
            t = b.mark_text(align="left", dx=4, color="#111827").encode(text=alt.Text("ms:Q", format=".0f"))
            st.altair_chart(_grafik(b + t, 200), use_container_width=True)
            st.caption("Checkpoint adımları sayesinde süreç çökerse Spark kaldığı yerden devam eder; "
                       "hiçbir log kaybolmaz ya da iki kez işlenmez.")
    _sozluk("Kısa sözlük", [
        ("uçtan uca", "log dosyasının gelmesinden alarmın çıkmasına kadar geçen süre"),
        ("p95", "ölçümlerin %95'i bu değerin altında"),
        ("checkpoint", "Spark'ın nerede kaldığını diske yazması"),
    ])


def adim_karsilastirma(v: Veri):
    _baslik("Batch'in sorunu hız değil, bekleme",
            "Batch tespit gecikmesi ≈ periyodun yarısı + işlem süresi · saldırı periyodun rastgele bir anında başlar")
    if v.karsi is not None:
        k = v.karsi.copy()
        k["tur"] = k["mimari"].map(lambda m: "Streaming" if m.startswith("Streaming") else "Batch")
        k["etiket"] = k["okunur"].str.replace(".", ",", regex=False)
        bar = alt.Chart(k).mark_bar(cornerRadiusEnd=4, size=26).encode(
            y=alt.Y("mimari:N", title=None, sort=list(k["mimari"]), axis=alt.Axis(labelFontSize=16, labelLimit=360)),
            x=alt.X("ortalama_tespit_gecikmesi_sn:Q", scale=alt.Scale(type="log"),
                    title="ortalama tespit gecikmesi (sn, log ölçek)"),
            color=alt.Color("tur:N", title=None,
                            scale=alt.Scale(domain=["Streaming", "Batch"], range=[RENK_STREAM, RENK_BATCH])),
            tooltip=[alt.Tooltip("mimari:N", title="Mimari"), alt.Tooltip("etiket:N", title="Gecikme"),
                     alt.Tooltip("streaminge_gore_kat:Q", title="Streaming'e göre kat", format=",")])
        yazi = bar.mark_text(align="left", dx=5, color="#111827", fontSize=16).encode(text="etiket:N")
        st.altair_chart(_grafik(bar + yazi, 260), use_container_width=True)
    else:
        _yok("burhan_batch_vs_stream.csv")

    if v.islem_1m is not None and v.s_med is not None:
        _baslik("Canlı deneme: batch kaç dakikada bir çalışsın?", "Kaydırıcıyı sola çek", ikinci=True)
        periyot = st.select_slider("Batch periyodu", options=[1, 5, 15, 30, 60, 180, 360, 720, 1440], value=60,
                                   format_func=lambda x: f"{x} dk" if x < 60 else f"{x // 60} saat", key="b_periyot")
        bg = periyot * 60 / 2 + v.islem_1m
        c = st.columns(3)
        with c[0]: _kart("Batch ortalama gecikme", _sure(bg), f"{periyot} dk / 2 + {_ond(v.islem_1m, 2)} sn işlem", "r")
        with c[1]: _kart("Streaming medyan", f"{_ond(v.s_med)} sn", "ölçülen", "g")
        with c[2]: _kart("Fark", f"{_tr(bg / v.s_med)}×", "batch / streaming", "a")
        st.write("")
        _ders(f"İşlem süresi yalnızca <b>{_ond(v.islem_1m, 2)} saniye</b> (1 M kayıt). Gecikmeyi işlem değil "
              "<b>bekleme periyodu</b> belirliyor: batch'i 1 dakikaya indirsem bile streaming'in çok gerisinde kalıyor.")
        _ders("Batch'in işlem süresi ölçüldü, bekleme kısmı formülle hesaplandı (saatlerce beklemek anlamsızdı). "
              "Streaming gecikmesi ise uçtan uca ölçüldü.", "warn")
    _gorsel(v.fig, "burhan_tespit_gecikmesi.png")


def adim_dogruluk(v: Veri):
    _baslik("Hızın bedeli: kural saldırıların çoğunu kaçırıyor",
            "Kuralın 1 M gerçek kayıttaki sonucu · alarm verdiği akışlar gerçek etiketle karşılaştırıldı")
    if v.k is None:
        return _yok("burhan_kural_dogrulugu.csv")
    r = v.k
    c = st.columns(3)
    with c[0]: _kart("Precision", f"%{_ond(r['precision'] * 100, 0)}", "alarmların kaçı gerçek saldırı?", "a")
    with c[1]: _kart("Recall", f"%{_ond(r['recall'] * 100, 0)}", "saldırıların kaçı yakalandı?", "r")
    with c[2]: _kart("F1", _ond(r["f1"], 2), "ikisinin dengesi (0–1)", "r")
    st.write("")
    g = st.columns([1, 1.2])
    with g[0]:
        st.markdown(
            f'<div class="b-kutu"><div class="b-kutu-bas">Karışıklık matrisi</div><div class="b-cm">'
            f'<div></div><div class="h">Gerçekte saldırı</div><div class="h">Gerçekte normal</div>'
            f'<div class="s">Alarm verdi</div>'
            f'<div class="c" style="background:#E8F5E9;"><b>{_tr(r["TP"])}</b>doğru alarm</div>'
            f'<div class="c" style="background:#FEF3C7;"><b>{_tr(r["FP"])}</b>yanlış alarm</div>'
            f'<div class="s">Alarm vermedi</div>'
            f'<div class="c" style="background:#FEE2E2;"><b>{_tr(r["FN"])}</b>kaçırılan saldırı</div>'
            f'<div class="c" style="background:#F9FAFB;"><b>{_tr(r["TN"])}</b>doğru sessizlik</div>'
            f'</div></div>', unsafe_allow_html=True)
    with g[1]:
        if v.sinif is not None:
            st.markdown("**Saldırı türüne göre yakalanan oran**")
            s = v.sinif.copy()
            s["yuzde"] = s["recall"] * 100
            bar = alt.Chart(s).mark_bar(cornerRadiusEnd=4, size=16, color=RENK_KURAL).encode(
                y=alt.Y("attack_cat:N", title=None, sort="-x", axis=alt.Axis(labelFontSize=16, labelLimit=320)),
                x=alt.X("yuzde:Q", title="yakalanan (%)", scale=alt.Scale(domain=[0, 100])),
                tooltip=[alt.Tooltip("attack_cat:N", title="Tür"), alt.Tooltip("n:Q", title="Saldırı sayısı", format=","),
                         alt.Tooltip("yuzde:Q", title="Recall (%)", format=".1f")])
            yazi = bar.mark_text(align="left", dx=4, color="#111827", fontSize=16).encode(
                text=alt.Text("yuzde:Q", format=".0f"))
            st.altair_chart(_grafik(bar + yazi, 300), use_container_width=True)
    _ders("<b>Sayma kuralı sadece hacim yaratan saldırıları görüyor.</b> Çok bağlantı açan Analysis ve Backdoors "
          "yakalanıyor; tek bağlantının <b>içeriğinde</b> saklanan Exploits ve Shellcode görünmüyor.")
    _ders("Eşiği düşürsem daha çok saldırı yakalardım ama yanlış alarm da artardı: <b>precision / recall takası</b>. "
          "Kuralın kaçırdıkları için öğrenen bir model gerekiyor.", "warn")
    _sozluk("Kısa sözlük", [
        ("precision", "verilen alarmların yüzde kaçı gerçekten saldırı"),
        ("recall", "gerçek saldırıların yüzde kaçı yakalandı"),
        ("F1", "precision ve recall'un ortak skoru"),
    ])


def adim_sonuc(v: Veri):
    _baslik("Cevap: hız da doğruluk da gerekli, ama farklı katmanlarda",
            "Hızlı kural (benim ölçümüm) ve öğrenen model (Ali'nin ölçümü) · ikisi de 1 M gerçek örneklemden "
            "(model, ayrılmış %20 test kısmında)")
    e, k = v.eniyi, v.k
    c = st.columns(4)
    with c[0]: _kart("Kural · gecikme", f"{_ond(v.s_med)} sn" if v.s_med else "—", "streaming'de, ölçülen", "g")
    with c[1]: _kart("Kural · F1", _ond(k["f1"], 2) if k is not None else "—",
                     f"recall %{_ond(k['recall'] * 100, 0)}" if k is not None else "", "r")
    with c[2]: _kart("Model · F1", _ond(e["f1"], 2) if e is not None else "—",
                     f"{e['model']} (Ali)" if e is not None else "Ali'nin sonuçları yok", "g")
    with c[3]: _kart("Model · recall", f"%{_ond(e['recall'] * 100, 1)}" if e is not None else "—",
                     f"yanlış alarm oranı %{_ond(e['fpr'] * 100, 1)}" if e is not None else "", "g")
    st.write("")
    if e is not None and k is not None:
        d = pd.DataFrame([
            {"yontem": "Kural (hızlı)", "olcut": o, "deger": float(k[o])} for o in ["precision", "recall", "f1"]
        ] + [
            {"yontem": f"Model: {e['model']}", "olcut": o, "deger": float(e[o])} for o in ["precision", "recall", "f1"]
        ])
        d["olcut"] = d["olcut"].map({"precision": "Precision", "recall": "Recall", "f1": "F1"})
        ch = alt.Chart(d).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("olcut:N", title=None, sort=["Precision", "Recall", "F1"], axis=alt.Axis(labelAngle=0, labelFontSize=16)),
            xOffset=alt.XOffset("yontem:N"),
            y=alt.Y("deger:Q", title=None, scale=alt.Scale(domain=[0, 1])),
            color=alt.Color("yontem:N", title=None,
                            scale=alt.Scale(domain=["Kural (hızlı)", f"Model: {e['model']}"], range=[RENK_KURAL, RENK_MODEL])),
            tooltip=["yontem", "olcut", alt.Tooltip("deger:Q", format=".3f")])
        yazi = ch.mark_text(dy=-8, color="#111827", fontSize=16).encode(text=alt.Text("deger:Q", format=".2f"))
        st.altair_chart(_grafik(ch + yazi, 300), use_container_width=True)

    _baslik("Önerim: katmanlı (Lambda) mimari", "İki hat birlikte çalışır, sonuçlar SOC ekranında birleşir", ikinci=True)
    _akis([("Hız katmanı", f"streaming + kural · {_ond(v.s_med)} sn · ilk uyarı" if v.s_med else "streaming + kural", "done"),
           ("Doğruluk katmanı", "batch + ML modeli · kuralın kaçırdıklarını yakalar", "amb"),
           ("SOC analisti", "hızlı uyarıyla müdahale, modelle doğrulama", "hot")])
    _ders("<b>Hız hasarı, doğruluk güveni belirler.</b> Kural saniyeler içinde uyarır ama saldırıların küçük bir "
          "kısmını görür; model neredeyse hepsini görür. İkisi birlikte gerekli.")
    if v.onem is not None:
        ttl = v.onem[v.onem["ozellik"].isin(["sttl", "ct_state_ttl"])]["onemlilik_%"].sum()
        _ders(f"Modelin başarısının yaklaşık <b>%{_ond(ttl, 0)}</b>'ı TTL sütunlarından (sttl, ct_state_ttl) geliyor. "
              "Bu laboratuvara özgü bir iz; gerçek ağda modelin skoru düşebilir.", "warn")
    _ders("Modelin tahmin kısmı da hızlı (saniyede yüz binlerce kayıt); batch'te kalması gereken asıl iş "
          "<b>eğitim</b>. Sonraki adım: eğitilen modeli streaming hattına taşımak.", "warn")


def adim_ham(v: Veri):
    _baslik("Ham ölçümler", "Bu sayfadaki her sayı aşağıdaki tablolardan geliyor (defterin çıktıları)")
    c = st.columns(3)
    with c[0]: _kart("Spark", "4.2.1", "local[*] · 16 çekirdek")
    with c[1]: _kart("Ortam", "Docker", "Linux container, Jupyter")
    with c[2]: _kart("Ölçüm kuralı", "1 + 3", "1 ısınma, 3 tekrar, medyan · SEED 42")
    st.write("")
    for ad, df in [("burhan_batch_olcumleri.csv", v.batch), ("burhan_stream_mikrobatch.csv", v.stream_a),
                   ("burhan_stream_canli_gecikme.csv", v.gecikme), ("burhan_stream_asamalar.csv", v.asamalar),
                   ("burhan_batch_vs_stream.csv", v.karsi), ("burhan_kural_esikleri.csv", v.esik),
                   ("burhan_kural_dogrulugu.csv", v.kural), ("burhan_kural_sinif_recall.csv", v.sinif),
                   ("burhan_hiz_dogruluk.csv", v.karar), ("model_karsilastirma.csv (Ali)", v.model)]:
        with st.expander(ad + ("" if df is not None else " (yok)")):
            if df is not None:
                st.dataframe(df, use_container_width=True, hide_index=True)


# ---------------------------------------------------------------- giris
def render(proje: Path):
    st.markdown(CSS, unsafe_allow_html=True)
    v = Veri(proje)

    if st.session_state.get("b_adim") not in ADIMLAR:
        st.session_state["b_adim"] = ADIMLAR[0]
    secim = st.segmented_control("Adım", ADIMLAR, key="b_adim", label_visibility="collapsed")
    if secim is None:
        secim = ADIMLAR[0]
    i = ADIMLAR.index(secim)
    st.progress((i + 1) / len(ADIMLAR))

    [adim_soru, adim_mimari, adim_batch, adim_mikrobatch, adim_gecikme,
     adim_karsilastirma, adim_dogruluk, adim_sonuc, adim_ham][i](v)

    st.write("")
    c1, c2, c3 = st.columns([1, 4, 1])

    def _git(d):
        st.session_state["b_adim"] = ADIMLAR[max(0, min(len(ADIMLAR) - 1, i + d))]

    c1.button("◀  Önceki", on_click=_git, args=(-1,), disabled=i == 0, width="stretch", key="b_onceki")
    if i + 1 < len(ADIMLAR):
        c2.markdown(f'<div style="text-align:center;color:#6B7280;padding-top:8px;">Sıradaki: <b>{ADIMLAR[i + 1]}</b></div>',
                    unsafe_allow_html=True)
    c3.button("Sonraki  ▶", on_click=_git, args=(1,), disabled=i == len(ADIMLAR) - 1, width="stretch", key="b_sonraki")

    st.markdown('<div class="footer-bar"><span>Bölüm 4 · Mimari ve Performans · Batch vs Streaming</span>'
                '<span><b>223311046 — Burhan Taş</b></span></div>', unsafe_allow_html=True)

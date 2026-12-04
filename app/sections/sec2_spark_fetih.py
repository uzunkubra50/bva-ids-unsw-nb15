"""Bolum 2: Spark Analizi — Fetih Cakmak (233311050).

Sunum modu: 9 adim, her adimda tek mesaj + buyuk sayilar + Spark kodu + canli deneme.
Sayilar notebooks/02_spark_analiz.ipynb ciktilarindan (docs/results/fetih_*.csv) okunur.
Canli denemeler hiz icin pyarrow/pandas ile ayni hesabi yapar; asil hesap defterde Spark ile.
Konusma notlari bilerek ekranda yok (calisma kagidinda).
"""
from pathlib import Path
import json
import time

import altair as alt
import pandas as pd
import streamlit as st

ADIMLAR = [
    "1 · Genel bakış",
    "2 · Kim ve ne zaman",
    "3 · Protokol ve bayt",
    "4 · Saldırı örüntüleri",
    "5 · Ölçek ve sonuç",
]
YESIL, KIRMIZI, GRI, MAVI, TURUNCU, MOR = "#2E6F40", "#B42318", "#9CA3AF", "#1F4E79", "#DD8452", "#6D28D9"

CSS = """
<style>
.f-hero { font-size: 1.9rem; font-weight: 800; color:#111827; margin: 0 0 .2rem 0; line-height:1.25; }
.f-sub  { font-size: 1.05rem; color:#4B5563; margin-bottom: 1rem; }
.f-h2   { font-size: 1.45rem; font-weight: 800; color:#111827; margin: .4rem 0 .15rem 0; line-height:1.25; }
.f-sep  { border:0; border-top:2px solid #E5E7EB; margin: 2.2rem 0 1.2rem 0; }
.f-big  { background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:14px 16px; height:100%; }
.f-big .lbl { font-size:.86rem; color:#4B5563; font-weight:600; }
.f-big .num { font-size:clamp(1.3rem, 1.8vw, 2.0rem); font-weight:800; color:#111827; line-height:1.2; margin:.25rem 0; white-space:nowrap; }
.f-big .num.g { color:#2E6F40; } .f-big .num.r { color:#B42318; } .f-big .num.b { color:#1F4E79; }
.f-big .cap { font-size:.82rem; color:#6B7280; min-height:1.2em; }
.f-flow { display:flex; align-items:stretch; gap:6px; overflow-x:auto; margin:.6rem 0 1rem 0; }
.f-node { background:#F8FAFC; border:1.5px solid #CBD5E1; border-radius:10px; padding:8px 11px; font-size:.84rem; min-width:118px; }
.f-node b { display:block; font-size:.9rem; color:#111827; }
.f-node.lazy { border-style:dashed; }
.f-node.hot { border-color:#B42318; background:#FEF2F2; }
.f-node.done { border-color:#2E6F40; background:#F0FDF4; }
.f-arr { color:#9CA3AF; font-weight:700; align-self:center; }
.f-q { display:inline-block; padding:4px 12px; border-radius:999px; font-weight:700; font-size:.9rem; background:#EEF2FF; color:#1F4E79; margin:0 6px 6px 0; }
.f-win { background:#F0FDF4; border:2px solid #2E6F40; border-radius:14px; padding:14px 18px; font-size:1.2rem; font-weight:800; color:#14532D; }
.f-warn { background:#FFF7ED; border:2px solid #DD8452; border-radius:14px; padding:14px 18px; font-size:1.1rem; font-weight:700; color:#7C2D12; }
</style>
"""


# ---------------------------------------------------------------- yardimcilar
def _csv(path: Path):
    return pd.read_csv(path) if path.exists() else None


def _kart(lbl, num, cap="&nbsp;", renk=""):
    st.markdown(f'<div class="f-big"><div class="lbl">{lbl}</div>'
                f'<div class="num {renk}">{num}</div><div class="cap">{cap or "&nbsp;"}</div></div>',
                unsafe_allow_html=True)


def _baslik(hero, sub, ikinci=False):
    """Adimin ana basligi; ikinci=True ayni adimdaki ikinci bolumun basligi (ayracla)."""
    if ikinci:
        st.markdown(f'<hr class="f-sep"><div class="f-h2">{hero}</div><div class="f-sub">{sub}</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="f-hero">{hero}</div><div class="f-sub">{sub}</div>', unsafe_allow_html=True)


def _yok(ne):
    st.warning(f"{ne} bulunamadı. Önce `notebooks/02_spark_analiz.ipynb` defterini çalıştırın "
               "veya veriyi Drive'dan `data/` altına indirin.")


def _tr(n):
    return f"{int(n):,}".replace(",", ".")


def _spark_kodu(kod):
    with st.expander("Spark kodu (defterde çalışan hâli)"):
        st.code(kod.strip(), language="python")


@st.cache_data(show_spinner=False)
def _parquet(path: str, cols: tuple):
    import pyarrow.dataset as ds
    return ds.dataset(path, format="parquet").to_table(columns=list(cols)).to_pandas()


@st.cache_data(show_spinner=False)
def _explain_ciktisi(nb_path: str):
    """Defterde calismis explain() hucresinin ciktisini dondurur."""
    p = Path(nb_path)
    if not p.exists():
        return None
    nb = json.loads(p.read_text(encoding="utf-8"))
    for c in nb["cells"]:
        if c["cell_type"] == "code" and ".explain()" in "".join(c["source"]):
            for o in c.get("outputs", []):
                metin = "".join(o.get("text", []))
                if "Physical Plan" in metin:
                    return metin
    return None


@st.cache_data(show_spinner=False)
def _ip_dakika(path: str):
    d = _parquet(path, ("srcip", "dakika", "dsport", "label"))
    return (d.groupby(["srcip", "dakika"])
             .agg(farkli_port=("dsport", "nunique"), saldiri_var=("label", "max"))
             .reset_index())


def _bar_xoffset(veri, x, y, renk_alan, renkler, log=False, sira=None, h=340, ytitle=None):
    veri = veri[veri[y] > 0].copy() if log else veri
    if log:
        # Log olcekte cubuk 0'dan baslayamaz (log 0 tanimsiz): tabani 1'e sabitle, yoksa hic cizilmez
        veri["taban"] = 1
        y_enc = alt.Y(f"{y}:Q", title=(ytitle or y) + " (log)",
                      scale=alt.Scale(type="log", domain=[1, float(veri[y].max()) * 2]),
                      axis=alt.Axis(labelFontSize=12, titleFontSize=13, format="~s"))
    else:
        y_enc = alt.Y(f"{y}:Q", title=ytitle or y, axis=alt.Axis(labelFontSize=12, titleFontSize=13))
    enc = dict(
        x=alt.X(f"{x}:N", sort=sira, title=None, axis=alt.Axis(labelAngle=-30, labelFontSize=13, labelOverlap=False)),
        xOffset=alt.XOffset(f"{renk_alan}:N"),
        y=y_enc,
        color=alt.Color(f"{renk_alan}:N", scale=alt.Scale(domain=list(renkler), range=list(renkler.values())),
                        legend=alt.Legend(title=None, orient="top", labelFontSize=13)),
        tooltip=[x, renk_alan, alt.Tooltip(f"{y}:Q", format=",")],
    )
    if log:
        enc["y2"] = alt.Y2("taban:Q")
    return alt.Chart(veri).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(**enc).properties(height=h)


# ---------------------------------------------------------------- adimlar
def adim_gorev(res: Path):
    _baslik("2 milyon ağ bağlantısını PySpark ile inceledim",
            "Girdi: Kübra'nın temizlediği özellikli veri · Araç: PySpark 4.3 · Çıktı: 16 tablo + 7 grafik")
    ol = _csv(res / "fetih_olcumler.csv")
    c = st.columns(4)
    with c[0]: _kart("Analiz edilen kayıt", "2.059.414", "temiz + özellikli (61 sütun)")
    with c[1]: _kart("Ölçülen Spark işi", str(len(ol)) if ol is not None else "—", "her birinin süresi kaydedildi")
    with c[2]: _kart("Ölçek deneyi", "3 set", "100k · 1M · 5M")
    with c[3]: _kart("Ana bulgu", "5", "her adımın sonunda bir ders")
    st.write("")
    st.markdown("#### Analiz akışı")
    st.markdown(
        '<div class="f-flow">'
        '<div class="f-node"><b>2 · Kim ve ne zaman</b>IP, alt ağ, saat, kayıt oturumu</div><div class="f-arr">➜</div>'
        '<div class="f-node"><b>3 · Protokol ve bayt</b>proto, gönderilen / alınan bayt</div><div class="f-arr">➜</div>'
        '<div class="f-node"><b>4 · Saldırı örüntüleri</b>port tarama, hedef port, DoS</div><div class="f-arr">➜</div>'
        '<div class="f-node"><b>5 · Ölçek ve sonuç</b>100k → 5M, hız mı doğruluk mu</div>'
        '</div>', unsafe_allow_html=True)
    st.markdown("#### Ekipteki yerim")
    st.markdown(
        '<div class="f-flow">'
        '<div class="f-node done"><b>Kübra</b>temiz Parquet</div><div class="f-arr">➜</div>'
        '<div class="f-node hot"><b>Fetih · Spark</b>groupBy, Window, F.window</div><div class="f-arr">➜</div>'
        '<div class="f-node"><b>Ali</b>ayırt edici işaretler</div><div class="f-arr">·</div>'
        '<div class="f-node"><b>Burhan</b>5 dk pencere → streaming</div>'
        '</div>', unsafe_allow_html=True)
    st.markdown("Her analizde kalıp aynı: **tek Spark sorgusu → grafik → tek cümle ders.**")


def adim_spark(res: Path, proje: Path):
    _baslik("Spark kodu hemen çalıştırmaz: önce plan yapar, sonra yalnızca gerekeni okur",
            "Örnek sorgu: saldırı türüne göre ortalama gönderilen bayt", ikinci=True)
    st.markdown(
        '<div class="f-flow">'
        '<div class="f-node lazy"><b>1 · Kod</b>groupBy, agg</div><div class="f-arr">➜</div>'
        '<div class="f-node lazy"><b>2 · Plan</b>gereksiz sütun atılır</div><div class="f-arr">➜</div>'
        '<div class="f-node"><b>3 · Aksiyon</b>toPandas() / count()</div><div class="f-arr">➜</div>'
        '<div class="f-node"><b>4 · Bölümler</b>17 parça, 16 çekirdek</div><div class="f-arr">➜</div>'
        '<div class="f-node"><b>5 · Kısmi toplam</b>her bölümde</div><div class="f-arr">➜</div>'
        '<div class="f-node hot"><b>6 · Shuffle</b>en pahalı adım</div><div class="f-arr">➜</div>'
        '<div class="f-node done"><b>7 · Sonuç</b>küçük tablo</div>'
        '</div>', unsafe_allow_html=True)
    st.caption("Kesik çizgili adımlarda hiçbir şey hesaplanmaz (tembel değerlendirme). Kırmızı adım verinin çekirdekler arasında taşındığı yer.")
    ol = _csv(res / "fetih_olcumler.csv")
    c = st.columns(3)
    with c[0]: _kart("Okunan sütun", "2 / 61", "column pruning (Parquet)", "g")
    if ol is not None:
        ilk = float(ol.loc[ol.adim == "okuma_ve_cache_count", "sure_sn"].iloc[0])
        sonra = ol.loc[ol.adim != "okuma_ve_cache_count", "sure_sn"]
        with c[1]: _kart("İlk okuma + cache", f"{ilk:.0f} sn", "2 M satır belleğe alındı", "r")
        with c[2]: _kart("Sonraki sorgular", f"{sonra.min():.1f}–{sonra.max():.1f} sn", f"{len(sonra)} sorgu, bellekten", "g")
    st.write("")
    st.markdown("#### Defterde çalışan sorgu planı (`explain()`)")
    plan = _explain_ciktisi(str(proje / "notebooks" / "02_spark_analiz.ipynb"))
    if plan:
        satirlar = plan.splitlines()
        okunan = next((s for s in satirlar if "ReadSchema" in s), "")
        st.code(plan, language=None)
        if okunan:
            st.markdown(f'<div class="f-win">ReadSchema: {okunan.split("ReadSchema:")[-1].strip()} → 61 sütundan yalnızca 2\'si okundu</div>',
                        unsafe_allow_html=True)
    else:
        _yok("explain() çıktısı")
    _spark_kodu("""
parcalar = sorted(glob.glob("data/parquet/unsw_nb15_features/part-*.parquet"))
df = spark.read.parquet(*parcalar).persist(StorageLevel.MEMORY_AND_DISK)
df.count()                                  # aksiyon: okuma + belleğe alma
df.groupBy("attack_cat").agg(F.avg("sbytes")).explain()
""")


def adim_kim(res: Path, proje: Path):
    _baslik("En çok bağlantı kuran IP'ler saldırgan değil",
            "groupBy(srcip) · bağlantı sayısı ve saldırı oranı")
    top = _csv(res / "fetih_top10_ip.csv")
    ag = _csv(res / "fetih_alt_ag.csv")
    sal = _csv(res / "fetih_top_saldirgan_ip.csv")
    if top is None or ag is None:
        return _yok("fetih_top10_ip.csv")
    saldirgan = ag.loc[ag["saldiri_%"].idxmax()]
    c = st.columns(4)
    with c[0]: _kart("İlk 10 IP'nin saldırı oranı", "%0", "hepsi 59.166.0.x", "g")
    with c[1]: _kart("Saldırgan ağ", str(saldirgan.alt_ag), f"{int(saldirgan.ip_sayisi)} IP", "r")
    with c[2]: _kart("Saldırgan ağın saldırı oranı", f"%{saldirgan['saldiri_%']:.0f}", f"{_tr(saldirgan.baglanti)} bağlantı", "r")
    with c[3]: _kart("En aktif saldırgan", str(sal.iloc[0].srcip) if sal is not None else "—",
                     f"{_tr(sal.iloc[0].saldiri_baglantisi)} saldırı" if sal is not None else "", "r")
    st.write("")
    veri = pd.concat([top.assign(grup="ilk 10 (hacim)"), sal.assign(grup="saldırgan") if sal is not None else None])
    g = alt.Chart(veri).mark_bar().encode(
        y=alt.Y("srcip:N", sort="-x", title=None, axis=alt.Axis(labelFontSize=13)),
        x=alt.X("baglanti:Q", title="bağlantı sayısı", axis=alt.Axis(labelFontSize=12, format="~s")),
        color=alt.condition(alt.datum["saldiri_%"] > 0, alt.value(KIRMIZI), alt.value(YESIL)),
        tooltip=["srcip", alt.Tooltip("baglanti:Q", format=","), "saldiri_%"],
    ).properties(height=380)
    st.altair_chart(g, use_container_width=True)
    st.markdown('<div class="f-win">Hacim ≠ tehdit: saldırganlar hacim sıralamasında görünmüyor, tespit orana ve davranışa bakmalı</div>',
                unsafe_allow_html=True)
    st.write("")
    st.markdown("#### Canlı: hesabı şimdi yap")
    yol = proje / "data" / "parquet" / "unsw_nb15_features"
    if not yol.exists():
        return _yok("data/parquet/unsw_nb15_features")
    sirala = st.radio("Sırala", ["bağlantı sayısına göre", "saldırı oranına göre"], horizontal=True, key="f_kim_sira")
    if st.button("▶  2 M satırı grupla", type="primary", key="f_kim_btn"):
        t0 = time.perf_counter()
        d = _parquet(str(yol), ("srcip", "label"))
        o = d.groupby("srcip").agg(baglanti=("label", "size"), saldiri_orani=("label", "mean")).reset_index()
        o["saldiri_orani"] = (100 * o["saldiri_orani"]).round(1)
        o = o.sort_values("baglanti" if sirala.startswith("bağ") else "saldiri_orani", ascending=False).head(10)
        st.caption(f"{_tr(len(d))} satır · {len(o)} sonuç · {time.perf_counter() - t0:.2f} sn")
        st.dataframe(o, hide_index=True, use_container_width=True)
    _spark_kodu("""
ip_ozet = (df.groupBy("srcip")
             .agg(F.count("*").alias("baglanti"),
                  F.sum("label").alias("saldiri_baglantisi"),       # label 0/1 → toplam = saldırı sayısı
                  F.round(100 * F.avg("label"), 2).alias("saldiri_%"))  # ortalama = saldırı oranı
             .orderBy(F.desc("baglanti")))
top10 = ip_ozet.limit(10).toPandas()
""")


def adim_zaman(res: Path, proje: Path):
    _baslik("Saldırıların saati yok: fark verinin nasıl toplandığından geliyor",
            "groupBy(saat) ve groupBy(gün) · saatlik trafik ve kayıt oturumları", ikinci=True)
    s = _csv(res / "fetih_saatlik_trafik.csv")
    o = _csv(res / "fetih_kayit_oturumlari.csv")
    if s is None or o is None:
        return _yok("fetih_saatlik_trafik.csv")
    c = st.columns(3)
    with c[0]: _kart("Oturum 1 · 22 Ocak", "%1,4 saldırı", "11:49 → 00:25 (UTC)", "g")
    with c[1]: _kart("Oturum 2 · 18 Şubat", "%8,2 saldırı", "00:23 → 12:21 (UTC)", "r")
    with c[2]: _kart("14:00–23:00 arası saldırı", "0", "o saatler yalnızca 1. oturumda")
    st.write("")
    yol = proje / "data" / "parquet" / "unsw_nb15_features"
    gun = st.radio("Gün", ["İkisi birlikte", "22 Ocak", "18 Şubat"], horizontal=True, key="f_gun",
                   help="Canlı: seçilen günün saatlik trafiği parquet'ten yeniden hesaplanır")
    if gun != "İkisi birlikte" and yol.exists():
        d = _parquet(str(yol), ("stime_ts", "saat", "label"))
        hedef = pd.Timestamp("2015-01-22" if gun == "22 Ocak" else "2015-02-18").date()
        d = d[(d["stime_ts"].dt.date == hedef) | ((gun == "22 Ocak") & (d["stime_ts"].dt.date == pd.Timestamp("2015-01-23").date()))]
        s = d.groupby("saat").agg(toplam=("label", "size"), saldiri=("label", "sum")).reset_index()
        s["normal"] = s["toplam"] - s["saldiri"]
    uzun = s.melt(id_vars="saat", value_vars=["normal", "saldiri"], var_name="tür", value_name="bağlantı")
    st.altair_chart(alt.Chart(uzun).mark_bar().encode(
        x=alt.X("saat:O", title="saat (UTC)", axis=alt.Axis(labelAngle=0, labelFontSize=12)),
        y=alt.Y("bağlantı:Q", title="bağlantı", axis=alt.Axis(format="~s", labelFontSize=12)),
        color=alt.Color("tür:N", scale=alt.Scale(domain=["normal", "saldiri"], range=[YESIL, KIRMIZI]),
                        legend=alt.Legend(title=None, orient="top", labelFontSize=13)),
        tooltip=["saat", "tür", alt.Tooltip("bağlantı:Q", format=",")],
    ).properties(height=320), use_container_width=True)
    st.markdown('<div class="f-warn">Örnekleme yanlılığı: "saldırılar sabah olur" demek yanlış. Önce verinin hangi zamanı kapsadığına bakılmalı.</div>',
                unsafe_allow_html=True)
    _spark_kodu("""
saatlik = df.groupBy("saat").agg(F.count("*").alias("toplam"), F.sum("label").alias("saldiri"))
oturum  = df.groupBy(F.to_date("stime_ts").alias("gun")).agg(
            F.count("*"), F.min("stime_ts"), F.max("stime_ts"), F.avg("label"))
""")


def adim_nasil(res: Path):
    _baslik("Nadir protokolün tamamı saldırı; DoS hedefe en çok yükü bindiriyor",
            "groupBy(proto) · protokol dağılımı   |   groupBy(attack_cat) + avg · bayt ve paket")
    p = _csv(res / "fetih_protokol.csv")
    b = _csv(res / "fetih_saldiri_bayt_paket.csv")
    if p is None or b is None:
        return _yok("fetih_protokol.csv")
    tam = p[p["saldiri_%"] == 100]
    c = st.columns(4)
    with c[0]: _kart("Farklı protokol", str(len(p)), "veride görülen")
    esit = int((tam.baglanti == tam.baglanti.mode().iloc[0]).sum()) if len(tam) else 0
    with c[1]: _kart("Tamamı saldırı olan", str(len(tam)),
                     f"{esit} tanesinde tam {int(tam.baglanti.mode().iloc[0])}'şar bağlantı" if len(tam) else "", "r")
    dos = b[b.attack_cat == "DoS"].iloc[0]
    nrm = b[b.attack_cat == "Normal"].iloc[0]
    with c[2]: _kart("DoS ort. gönderilen", f"{dos.ort_sbytes / 1000:.0f} bin bayt", "hedefe yük", "r")
    with c[3]: _kart("Normal: gönderilen / alınan", f"{nrm.ort_sbytes / 1000:.1f} / {nrm.ort_dbytes / 1000:.0f} bin", "az gönderir, çok alır", "g")
    st.write("")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**En sık 8 protokol (log ölçek)**")
        u = p.head(8).melt(id_vars="proto", value_vars=["normal", "saldiri"], var_name="tür", value_name="bağlantı")
        u = u[u["bağlantı"] > 0]
        st.altair_chart(_bar_xoffset(u, "proto", "bağlantı", "tür", {"normal": YESIL, "saldiri": KIRMIZI},
                                     log=True, sira=list(p.head(8).proto), h=320), use_container_width=True)
        st.caption("tcp: güvenilir bağlantı (web, e-posta) · udp: hızlı, onaysız (DNS) · arp: yerel adres bulma · "
                   "ospf: yönlendirici yol bilgisi · icmp: ping · unas: atanmamış protokol numarası · "
                   "sctp: telekom sinyalleşmesi · any: belirli bir uygulamaya ait olmayan numara")
    with c2:
        st.markdown("**Saldırı türüne göre ortalama bayt (log ölçek)**")
        u = b.melt(id_vars="attack_cat", value_vars=["ort_sbytes", "ort_dbytes"], var_name="yön", value_name="bayt")
        u["yön"] = u["yön"].map({"ort_sbytes": "gönderilen", "ort_dbytes": "alınan"})
        st.altair_chart(_bar_xoffset(u, "attack_cat", "bayt", "yön", {"gönderilen": KIRMIZI, "alınan": MAVI},
                                     log=True, sira=list(b.attack_cat), h=320), use_container_width=True)
    tcpudp = f"{100 * p[p.proto.isin(['tcp', 'udp'])].baglanti.sum() / p.baglanti.sum():.1f}".replace(".", ",")
    st.markdown(f'<div class="f-win">TCP + UDP trafiğin %{tcpudp}\'i. Aynı sayıda bağlantıyla sırayla denenen nadir protokoller '
                'protokol taramasının izi: TCP / UDP / ARP / OSPF dışında protokol görürsen alarm ver</div>',
                unsafe_allow_html=True)
    _spark_kodu("""
protokol   = df.groupBy("proto").agg(F.count("*").alias("baglanti"), F.sum("label").alias("saldiri"))
bayt_paket = df.groupBy("attack_cat").agg(*[F.avg(c) for c in ["sbytes", "dbytes", "spkts", "dpkts", "dur"]])
""")


def adim_port(res: Path, proje: Path):
    _baslik("Ortalama port taramayı gizliyor, tepe değer ele veriyor",
            "IP × dakika başına farklı hedef port · countDistinct + percentile_approx · Window ile hedef portlar")
    d = _csv(res / "fetih_port_tarama_dagilim.csv")
    t = _csv(res / "fetih_port_tarama_top.csv")
    hp = _csv(res / "fetih_saldiri_hedef_port.csv")
    if d is None:
        return _yok("fetih_port_tarama_dagilim.csv")
    n = d.set_index("grup")
    nm, sl = n.loc["normal dakika"], n.loc["saldiri iceren dakika"]
    c = st.columns(4)
    with c[0]: _kart("Medyan · normal", f"{int(nm.medyan)} port/dk", "çok servis kullanıyor", "g")
    with c[1]: _kart("Medyan · saldırgan", f"{int(sl.medyan)} port/dk", "çoğu zaman sessiz", "r")
    with c[2]: _kart("En büyük · normal", f"{int(nm.en_buyuk)}", "hiç aşılmıyor", "g")
    with c[3]: _kart("En büyük · saldırgan", f"{int(sl.en_buyuk)}", f"{t.iloc[0].srcip} · {t.iloc[0].dakika[5:]}" if t is not None else "", "r")
    st.write("")
    c1, c2 = st.columns([1.3, 1])
    with c1:
        u = d.melt(id_vars="grup", value_vars=["ortalama", "medyan", "p99", "en_buyuk"], var_name="ölçü", value_name="port")
        u["grup"] = u["grup"].map({"normal dakika": "normal", "saldiri iceren dakika": "saldırgan"})
        st.altair_chart(_bar_xoffset(u, "ölçü", "port", "grup", {"normal": YESIL, "saldırgan": KIRMIZI},
                                     sira=["ortalama", "medyan", "p99", "en_buyuk"], h=300, ytitle="farklı port / dk"),
                        use_container_width=True)
    with c2:
        st.markdown("**Her saldırı türünün hedefi** (`Window` + `row_number`, ilk 3)")
        if hp is not None:
            ad = {0: "port yok/ICMP", 25: "SMTP", 53: "DNS", 80: "HTTP", 111: "RPC", 179: "BGP", 445: "SMB", 520: "RIP"}
            ilk = hp[hp.sira == 1].copy()
            ilk["servis"] = ilk.dsport.map(ad).fillna("-")
            st.dataframe(ilk[["attack_cat", "dsport", "servis", "tur_payi_%"]], hide_index=True, use_container_width=True, height=300)
            st.caption("Port = sunucudaki servisin kapı numarası. 53 DNS · 80 web · 25 e-posta · 111 RPC (çalışan servisleri söyler) · "
                       "179 BGP · 445 SMB dosya paylaşımı · 0 = port kavramı olmayan protokoller (unas, ospf, sctp…), "
                       "yani protokol taramasının izi. Shellcode her denemede rastgele bir port seçiyor.")
    st.markdown("#### Canlı: eşik kuralını dene")
    yol = proje / "data" / "parquet" / "unsw_nb15_features"
    esik = st.slider("Alarm eşiği (bir IP 1 dakikada kaç farklı porta dokunursa?)", 20, 200, 105, 5, key="f_esik")
    if yol.exists() and st.button("▶  Eşiği uygula", type="primary", key="f_esik_btn"):
        with st.spinner("IP × dakika tablosu hesaplanıyor…"):
            ipd = _ip_dakika(str(yol))
        ust = ipd[ipd.farkli_port >= esik]
        c = st.columns(3)
        with c[0]: _kart("Alarm veren dakika", _tr(len(ust)), f"eşik ≥ {esik}")
        with c[1]: _kart("Saldırgan", _tr(int(ust.saldiri_var.sum())), "doğru alarm", "g")
        with c[2]: _kart("Normal", _tr(int((ust.saldiri_var == 0).sum())), "yanlış alarm", "r")
    _spark_kodu("""
ip_dakika = df.groupBy("srcip", "dakika").agg(F.countDistinct("dsport").alias("farkli_port"),
                                              F.max("label").alias("saldiri_var"))
ip_dakika.groupBy("saldiri_var").agg(F.expr("percentile_approx(farkli_port, 0.5)"), F.max("farkli_port"))

w = Window.partitionBy("attack_cat").orderBy(F.desc("baglanti"), F.asc("dsport"))
(df.filter("label = 1").groupBy("attack_cat", "dsport").agg(F.count("*").alias("baglanti"))
   .withColumn("sira", F.row_number().over(w)).filter("sira <= 3"))
""")


def adim_dos(res: Path, proje: Path):
    _baslik("DoS 2 saatte bir, 5 dakikada 10 kat patlıyor",
            "18 Şubat 2015 · F.window(stime_ts, \"5 minutes\") ile zaman pencereleri", ikinci=True)
    p = _csv(res / "fetih_dos_generic_5dk.csv")
    pt = _csv(res / "fetih_dos_patlamalari.csv")
    if p is None:
        return _yok("fetih_dos_generic_5dk.csv")
    pv = p.pivot(index="pencere_baslangic", columns="attack_cat", values="count").fillna(0)
    c = st.columns(4)
    with c[0]: _kart("DoS · normal seviye", f"{pv['DoS'].median():.0f}", "bağlantı / 5 dk (medyan)", "g")
    with c[1]: _kart("DoS · tepe", f"{pv['DoS'].max():.0f}", f"~{pv['DoS'].max() / pv['DoS'].median():.0f} kat", "r")
    with c[2]: _kart("Patlama sayısı", str(len(pt)) if pt is not None else "—", "DoS > 150 / 5 dk", "r")
    with c[3]: _kart("Aralık", "~120 dk", "01:30 · 03:30 · 05:25 · 07:25 · 09:25 · 11:25", "b")
    st.write("")
    pencere = st.radio("Pencere süresi (canlı)", ["5 dakika", "1 dakika", "15 dakika"], horizontal=True, key="f_pencere")
    yol = proje / "data" / "parquet" / "unsw_nb15_features"
    veri = p.rename(columns={"pencere_baslangic": "zaman", "count": "bağlantı"})
    if pencere != "5 dakika" and yol.exists():
        d = _parquet(str(yol), ("stime_ts", "attack_cat"))
        d = d[d.attack_cat.isin(["DoS", "Exploits", "Generic"]) & (d.stime_ts.dt.date == pd.Timestamp("2015-02-18").date())]
        f = "1min" if pencere.startswith("1 ") else "15min"
        veri = (d.groupby([pd.Grouper(key="stime_ts", freq=f), "attack_cat"]).size()
                 .reset_index(name="bağlantı").rename(columns={"stime_ts": "zaman"}))
    veri["zaman"] = pd.to_datetime(veri["zaman"])
    st.altair_chart(alt.Chart(veri).mark_line(strokeWidth=2).encode(
        x=alt.X("zaman:T", title="18 Şubat 2015 (UTC)", axis=alt.Axis(format="%H:%M", labelFontSize=12)),
        y=alt.Y("bağlantı:Q", title=f"bağlantı / {pencere}", axis=alt.Axis(labelFontSize=12)),
        color=alt.Color("attack_cat:N", scale=alt.Scale(domain=["DoS", "Exploits", "Generic"], range=[KIRMIZI, TURUNCU, MOR]),
                        legend=alt.Legend(title=None, orient="top", labelFontSize=13)),
        tooltip=[alt.Tooltip("zaman:T", format="%H:%M"), "attack_cat", "bağlantı"],
    ).properties(height=330), use_container_width=True)
    if pt is not None:
        with st.expander("Patlama anları (DoS > 150 / 5 dk)"):
            st.dataframe(pt, hide_index=True, use_container_width=True)
    st.markdown('<div class="f-win">Aynı pencere hesabı Burhan\'ın streaming sisteminde canlı çalışırsa patlama anında alarm üretir</div>',
                unsafe_allow_html=True)
    _spark_kodu("""
(df.filter(F.col("attack_cat").isin("DoS", "Exploits", "Generic")
           & (F.to_date("stime_ts") == "2015-02-18"))
   .groupBy(F.window("stime_ts", "5 minutes"), "attack_cat").count())
""")


def adim_olcek(res: Path, proje: Path):
    _baslik("Veri 50 kat büyüdü, sorgu süresi 2 kat arttı",
            "Aynı 4 sorgu · 100k / 1M / 5M · 1 ısınma + 3 ölçüm, medyan · önbelleksiz okuma")
    o = _csv(res / "fetih_olcek_sureleri.csv")
    if o is None:
        return _yok("fetih_olcek_sureleri.csv")
    k = o[o.sorgu == "top10_ip"].set_index("set")
    c = st.columns(4)
    for i, (ad, r) in enumerate(k.iterrows()):
        with c[i]: _kart(f"Top 10 IP · {ad}", f"{r.medyan_sn:.2f} sn", f"{_tr(r.satir)} satır", "g" if i < 2 else "b")
    with c[3]:
        hiz = k.iloc[-1].satir / k.iloc[-1].medyan_sn / 1e6
        _kart("Throughput · 5M", f"{hiz:.0f} M kayıt/sn", f"100k'da {k.iloc[0].satir / k.iloc[0].medyan_sn / 1e6:.1f} M", "g")
    st.write("")
    st.altair_chart(alt.Chart(o).mark_line(point=alt.OverlayMarkDef(size=80), strokeWidth=2.5).encode(
        x=alt.X("satir:Q", title="kayıt sayısı (log)", scale=alt.Scale(type="log"), axis=alt.Axis(format="~s", labelFontSize=12)),
        y=alt.Y("medyan_sn:Q", title="medyan süre (sn)", scale=alt.Scale(domain=[0, float(o.medyan_sn.max()) * 1.2]),
                axis=alt.Axis(labelFontSize=12)),
        color=alt.Color("sorgu:N", legend=alt.Legend(title=None, orient="top", labelFontSize=13)),
        tooltip=["set", "sorgu", "medyan_sn"],
    ).properties(height=320), use_container_width=True)
    st.markdown('<div class="f-win">Küçük veride sürenin çoğu sabit maliyet (plan, görev dağıtma, dosya açma). Spark\'ın gücü veri büyüdükçe çıkıyor.</div>',
                unsafe_allow_html=True)
    st.markdown("#### Canlı: bir set seç, top 10 IP'yi şimdi hesapla")
    yollar = {"100k": "unsw_100k", "1M": "unsw_1m", "5M (sentetik)": "unsw_5m_SENTETIK"}
    secim = st.radio("Set", list(yollar), horizontal=True, label_visibility="collapsed", key="f_set")
    yol = proje / "data" / "samples" / yollar[secim]
    if yol.exists() and st.button("▶  Hesapla", type="primary", key="f_olcek_btn"):
        import pyarrow.dataset as ds
        t0 = time.perf_counter()
        tbl = ds.dataset(str(yol), format="parquet").to_table(columns=["srcip"])
        sonuc = tbl.group_by("srcip").aggregate([("srcip", "count")]).sort_by([("srcip_count", "descending")]).slice(0, 10)
        st.caption(f"{_tr(tbl.num_rows)} satır · {time.perf_counter() - t0:.2f} sn (canlı deneme pyarrow ile; tablodaki süreler defterde Spark ile ölçüldü)")
        st.dataframe(sonuc.to_pandas(), hide_index=True, use_container_width=True)


def adim_sonuc(res: Path):
    _baslik("Hız mı, doğruluk mu? İkisi farklı katmanlarda gerekli",
            "Araştırma sorusu · benim göstergelerim 5 M kayıtta bile 1 saniyenin altında hesaplanıyor", ikinci=True)
    c = st.columns(5)
    with c[0]: _kart("Kim?", "4 IP", "hacim ≠ tehdit", "r")
    with c[1]: _kart("Ne zaman?", "2 oturum", "örnekleme yanlılığı")
    with c[2]: _kart("Nasıl?", "126 / 135", "nadir protokol = tarama", "r")
    with c[3]: _kart("Örüntü", "197 · 120 dk", "tepe port · DoS döngüsü", "r")
    with c[4]: _kart("Ölçek", "50× → 2×", "veri → süre", "g")
    st.write("")
    st.markdown(
        '<div class="f-flow">'
        '<div class="f-node done"><b>1 · Hızlı göstergeler</b>nadir protokol, port tepe, 5 dk sayım<br>&lt; 1 sn</div><div class="f-arr">➜</div>'
        '<div class="f-node hot"><b>2 · İlk alarm</b>gerçek zamanlı (Burhan)</div><div class="f-arr">➜</div>'
        '<div class="f-node"><b>3 · Model doğrular</b>daha yavaş, daha doğru (Ali)</div>'
        '</div>', unsafe_allow_html=True)
    st.markdown('<div class="f-win">Cevabım: hızlı istatistiksel göstergeler ilk alarmı verir, makine öğrenmesi modeli arkadan doğrular.</div>',
                unsafe_allow_html=True)


# ---------------------------------------------------------------- giris
def render(proje: Path):
    res = proje / "docs" / "results"
    st.markdown(CSS, unsafe_allow_html=True)

    if "f_adim" not in st.session_state:
        st.session_state["f_adim"] = ADIMLAR[0]
    secim = st.segmented_control("Adım", ADIMLAR, key="f_adim", label_visibility="collapsed")
    if secim is None:
        secim = ADIMLAR[0]
    i = ADIMLAR.index(secim)
    st.progress((i + 1) / len(ADIMLAR))

    if i == 0:
        adim_gorev(res); adim_spark(res, proje)
    elif i == 1:
        adim_kim(res, proje); adim_zaman(res, proje)
    elif i == 2:
        adim_nasil(res)
    elif i == 3:
        adim_port(res, proje); adim_dos(res, proje)
    else:
        adim_olcek(res, proje); adim_sonuc(res)

    st.write("")
    c1, _, c3 = st.columns([1, 4, 1])

    def _git(d):
        st.session_state["f_adim"] = ADIMLAR[max(0, min(len(ADIMLAR) - 1, i + d))]

    c1.button("◀  Önceki", on_click=_git, args=(-1,), disabled=i == 0, use_container_width=True, key="f_onceki")
    c3.button("Sonraki  ▶", on_click=_git, args=(1,), disabled=i == len(ADIMLAR) - 1, use_container_width=True, key="f_sonraki")

    st.markdown('<div class="footer-bar"><span>Bölüm 2 · Spark Analizi · UNSW-NB15</span>'
                '<span><b>233311050 — Fetih Çakmak</b></span></div>', unsafe_allow_html=True)

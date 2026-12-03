"""Bolum 1: Veri ve Ozellik Muhendisligi — Kubra Uzun (233311053).

Sunum modu: 7 adim, her adimda tek mesaj + buyuk sayilar + canli calisan demo.
Tum sayilar notebooks/01_veri_hazirlama.ipynb ciktilarindan (docs/results) ve
data/ altindaki gercek dosyalardan okunur. Konusma notlari bilerek ekranda yok.
"""
from pathlib import Path
import time

import altair as alt
import pandas as pd
import streamlit as st

ADIMLAR = [
    "1 · Problem",
    "2 · Ham Log",
    "3 · Temizlik",
    "4 · Dağılım",
    "5 · CSV vs Parquet",
    "6 · 100k / 1M / 5M",
    "7 · Özellikler",
    "Ek · Sözlük",
]
SINIF_SIRASI = ["Normal", "Exploits", "Generic", "Fuzzers", "Reconnaissance",
                "DoS", "Analysis", "Backdoors", "Shellcode", "Worms"]
YESIL, KIRMIZI, GRI, TURUNCU, MAVI = "#2E6F40", "#B42318", "#9CA3AF", "#DD8452", "#1F4E79"

CSS = """
<style>
.k-hero { font-size: 1.9rem; font-weight: 800; color:#111827; margin: 0 0 .2rem 0; line-height:1.25; }
.k-sub  { font-size: 1.05rem; color:#4B5563; margin-bottom: 1rem; }
.k-big  { background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:14px 16px; height:100%; }
.k-big .lbl { font-size:.86rem; color:#4B5563; font-weight:600; }
.k-big .num { font-size:clamp(1.3rem, 1.8vw, 2.0rem); font-weight:800; color:#111827; line-height:1.2; margin:.25rem 0; white-space:nowrap; }
.k-big .num.g { color:#2E6F40; } .k-big .num.r { color:#B42318; }
.k-big .cap { font-size:.82rem; color:#6B7280; min-height:1.2em; }
.k-arrow { font-size:2rem; color:#9CA3AF; text-align:center; padding-top:1.6rem; }
.k-flow { display:flex; align-items:center; gap:6px; flex-wrap:nowrap; overflow-x:auto; margin:.6rem 0 1rem 0; }
.k-node { background:#F0FDF4; border:1.5px solid #2E6F40; border-radius:10px; padding:8px 11px; font-weight:700; font-size:.86rem; white-space:nowrap; }
.k-node.gray { background:#F9FAFB; border-color:#D1D5DB; }
.k-tag { display:inline-block; padding:3px 10px; border-radius:999px; font-size:.85rem; font-weight:700; margin:2px 4px 2px 0; }
.k-tag.bad { background:#FEE2E2; color:#991B1B; font-family:ui-monospace,Consolas,monospace; }
.k-tag.ok  { background:#E8F5E9; color:#1B5E20; }
.k-win { background:#F0FDF4; border:2px solid #2E6F40; border-radius:14px; padding:14px 18px; font-size:1.25rem; font-weight:800; color:#14532D; }
</style>
"""


# ---------------------------------------------------------------- yardimcilar
def _csv(path: Path, **kw):
    return pd.read_csv(path, **kw) if path.exists() else None


def _kart(lbl, num, cap="&nbsp;", renk=""):
    st.markdown(f'<div class="k-big"><div class="lbl">{lbl}</div>'
                f'<div class="num {renk}">{num}</div><div class="cap">{cap or "&nbsp;"}</div></div>',
                unsafe_allow_html=True)


def _baslik(hero, sub):
    st.markdown(f'<div class="k-hero">{hero}</div><div class="k-sub">{sub}</div>', unsafe_allow_html=True)


def _yok(ne):
    st.warning(f"{ne} bu bilgisayarda bulunamadı. Veriyi Drive'dan indirip `data/` altına koyun "
               "veya önce `01_veri_hazirlama.ipynb` defterini çalıştırın.")


def _sutun_adlari(raw: Path):
    p = next((x for x in [raw / "NUSW-NB15_features.csv", raw / "UNSW-NB15_features.csv"] if x.exists()), None)
    if p is None:
        return None
    f = pd.read_csv(p, encoding="cp1252")
    f.columns = [c.strip() for c in f.columns]
    return f["Name"].str.strip().str.replace(" ", "", regex=False).str.lower().tolist()


@st.cache_data(show_spinner=False)
def _ham_ilk_satirlar(path: str, n: int = 5):
    return pd.read_csv(path, header=None, nrows=n, low_memory=False)


@st.cache_data(show_spinner=False)
def _ham_attack_cat_say(paths: tuple):
    """4 ham CSV'de sadece attack_cat (48. alan) ve label (49.) sutunlarini okur."""
    import pyarrow.csv as pcsv
    t0 = time.perf_counter()
    opts = pcsv.ReadOptions(autogenerate_column_names=True, block_size=64 << 20)
    conv = pcsv.ConvertOptions(include_columns=["f47"], column_types={"f47": "string"},
                               strings_can_be_null=False)
    parcalar = []
    for p in paths:
        parcalar.append(pcsv.read_csv(p, read_options=opts, convert_options=conv).column("f47").to_pandas())
    s = pd.concat(parcalar, ignore_index=True)
    sure = time.perf_counter() - t0
    ham = s.fillna("").map(lambda v: f"'{v}'" if v != "" else "(boş)").value_counts()
    return ham, len(s), sure


def _yaris(path: Path, fmt: str):
    import pyarrow.dataset as ds
    t0 = time.perf_counter()
    tbl = ds.dataset(str(path), format=fmt).to_table(columns=["attack_cat", "sbytes"])
    sonuc = tbl.group_by("attack_cat").aggregate([("sbytes", "mean")]).to_pandas()
    return time.perf_counter() - t0, tbl.num_rows, sonuc


@st.cache_data(show_spinner=False)
def _ornek_satirlar(path: str, sinif: str, n: int = 5):
    import pyarrow.dataset as ds
    d = ds.dataset(path, format="parquet")
    kol = ["proto", "dsport", "byte_orani", "src_baglanti_1dk", "src_farkli_port_1dk"]
    tbl = d.scanner(columns=kol, filter=ds.field("attack_cat") == sinif).head(n)
    return tbl.to_pandas()


# ---------------------------------------------------------------- adimlar
def adim_problem(res: Path):
    _baslik("Milyonlarca ağ kaydında saldırıyı nasıl buluruz?",
            "UNSW-NB15 · UNSW Canberra Siber Menzil Laboratuvarı · gerçek normal trafik + sentetik saldırılar")
    c = st.columns(5)
    with c[0]: _kart("Ham kayıt", "2,54 M", "ağ akışı (flow)")
    with c[1]: _kart("Ham boyut", "559 MB", "4 CSV dosyası")
    with c[2]: _kart("Sütun", "49", "IP, port, protokol, bayt, zaman…")
    with c[3]: _kart("Sınıf", "10", "Normal + 9 saldırı türü")
    with c[4]: _kart("Zaman aralığı", "27 gün", "22 Oca → 18 Şub 2015")
    st.write("")
    st.markdown("#### Benim görevim: ham logu ekibin kullanabileceği hale getirmek")
    st.markdown(
        '<div class="k-flow">'
        '<div class="k-node gray">4 ham CSV<br><span style="font-weight:500">başlıksız · kirli</span></div><div>➜</div>'
        '<div class="k-node">Explicit şema</div><div>➜</div>'
        '<div class="k-node">Temizlik</div><div>➜</div>'
        '<div class="k-node">Özellik çıkarımı</div><div>➜</div>'
        '<div class="k-node">Parquet</div><div>➜</div>'
        '<div class="k-node">100k · 1M · 5M</div>'
        '</div>', unsafe_allow_html=True)
    c = st.columns(3)
    with c[0]: _kart("Fetih · Spark analizi", "features", "özellikli tam veri (Parquet)")
    with c[1]: _kart("Ali · Makine öğrenmesi", "3 boyut", "100k / 1M / 5M deney setleri")
    with c[2]: _kart("Burhan · Mimari", "CSV ↔ Parquet", "boyut ve süre ölçümleri")


def adim_ham(raw: Path):
    _baslik("Ham log böyle görünüyor: başlık yok, sadece virgüllü sayılar",
            "UNSW-NB15_1.csv dosyasının ilk 5 satırı, hiçbir işlem yapılmadan")
    f1 = raw / "UNSW-NB15_1.csv"
    if not f1.exists():
        return _yok("UNSW-NB15_1.csv")
    adlar = _sutun_adlari(raw)
    c1, c2 = st.columns([1, 1])
    goster = c1.button("▶  Ham dosyayı aç", type="primary", use_container_width=True, key="k_ham_ac")
    sema = c2.toggle("Şemayı uygula (features.csv → 49 sütun adı)", key="k_sema")
    if goster or sema or st.session_state.get("k_ham_acildi"):
        st.session_state["k_ham_acildi"] = True
        t0 = time.perf_counter()
        df = _ham_ilk_satirlar(str(f1)).copy()
        if sema and adlar and len(adlar) == df.shape[1]:
            df.columns = adlar
            vurgu = ["srcip", "sport", "dstip", "dsport", "proto", "service", "sbytes", "dbytes",
                     "stime", "attack_cat", "label"]
            st.dataframe(df[vurgu], use_container_width=True, hide_index=True)
            st.success("Aynı satırlar artık okunabiliyor: kim, kime, hangi port/protokol, ne kadar veri, saldırı mı?")
        else:
            with open(f1, "r", encoding="utf-8", errors="replace") as fh:
                satirlar = [fh.readline().rstrip() for _ in range(3)]
            st.code("\n".join(s[:160] + " …" for s in satirlar), language=None)
            st.dataframe(df, use_container_width=True, hide_index=True, height=230)
            st.error(f"Sütun adları yok: 0, 1, 2 … {df.shape[1] - 1}. Hangisi IP, hangisi saldırı etiketi belli değil.")
        st.caption(f"Okuma süresi: {time.perf_counter() - t0:.3f} sn")


def adim_temizlik(res: Path, raw: Path):
    _baslik("Veri kirli geldi: tekrarlar, boşluklar, yazım farkları",
            "Aynı saldırı türü ham veride farklı yazılmış. Temizlemezsek model bunları ayrı sınıf sanar.")
    kal = _csv(res / "kalite_once_sonra.csv", index_col=0)
    if kal is not None:
        c = st.columns(4)
        with c[0]: _kart("Satır", f"{int(kal.loc['satir','once']):,}".replace(",", "."),
                         f"→ {int(kal.loc['satir','sonra']):,}".replace(",", "."), "")
        with c[1]: _kart("Birebir tekrar", f"{int(kal.loc['tekrar_eden_satir','once']):,}".replace(",", "."),
                         "→ 0  (silindi)", "r")
        with c[2]: _kart("Boş hücre", f"{int(kal.loc['eksik_hucre','once']) / 1e6:.1f} M", "→ 0  (dolduruldu)", "r")
        with c[3]: _kart("Hatalı port değeri", f"{int(kal.loc['hatali_tip','once'])}", "'-' → -1 (port yok)", "r")
    st.write("")
    st.markdown("#### Canlı: ham veride `attack_cat` sütununda kaç farklı yazım var?")
    ham_dosyalar = tuple(str(raw / f"UNSW-NB15_{i}.csv") for i in range(1, 5))
    if not all(Path(p).exists() for p in ham_dosyalar):
        return _yok("Ham CSV dosyaları")
    if st.button("▶  4 ham dosyayı tara (2,54 M satır)", type="primary", key="k_tara") or st.session_state.get("k_tarandi"):
        st.session_state["k_tarandi"] = True
        with st.spinner("559 MB okunuyor…"):
            ham, n, sure = _ham_attack_cat_say(ham_dosyalar)
        c1, c2 = st.columns([1.1, 1])
        with c1:
            st.markdown(f"**{n:,} satır · {sure:.1f} sn · {len(ham)} farklı değer**".replace(",", "."))
            tablo = ham.rename_axis("ham değer (tırnak içinde)").reset_index(name="satır")
            st.dataframe(tablo, use_container_width=True, hide_index=True, height=420)
        with c2:
            sorunlu = [v for v in ham.index if v.startswith("' ") or v.endswith(" '") or v == "'Backdoor'"]
            st.markdown("**Sorunlu yazımlar:**")
            st.markdown("".join(f'<span class="k-tag bad">{v}</span>' for v in sorunlu), unsafe_allow_html=True)
            st.markdown("**Kural:** baştaki/sondaki boşluk silinir · `Backdoor` → `Backdoors` · boş + label=0 → `Normal`")
            st.markdown(f'<div class="k-win">{len(ham)} farklı yazım → 10 temiz sınıf</div>', unsafe_allow_html=True)


def adim_dagilim(res: Path):
    _baslik("Trafiğin %95'i normal: saldırılar samanlıkta iğne",
            "Temizlenmiş 2.059.414 kayıtta sınıf dağılımı")
    dag = _csv(res / "sinif_dagilimi.csv")
    if dag is None:
        return _yok("sinif_dagilimi.csv")
    top = dag["count"].sum()
    nrm = int(dag.loc[dag.attack_cat == "Normal", "count"].sum())
    c = st.columns(4)
    with c[0]: _kart("Normal", f"%{100 * nrm / top:.1f}", f"{nrm:,} kayıt".replace(",", "."), "g")
    with c[1]: _kart("Saldırı", f"%{100 * (top - nrm) / top:.1f}", f"{top - nrm:,} kayıt".replace(",", "."), "r")
    mn = dag.loc[dag["count"].idxmin()]
    with c[2]: _kart("En nadir sınıf", f"{mn.attack_cat}", f"sadece {int(mn['count'])} kayıt")
    with c[3]: _kart("En büyük / en küçük", f"{dag['count'].max() / dag['count'].min():,.0f} kat".replace(",", "."), "sınıf dengesizliği")
    st.write("")
    c1, c2 = st.columns([3, 1])
    with c2:
        log = st.toggle("Logaritmik ölçek", value=False, key="k_log")
        normalsiz = st.toggle("Normal'i gizle", value=False, key="k_nrm")
    veri = (dag if not normalsiz else dag[dag.attack_cat != "Normal"]).copy()
    veri["taban"] = 1
    ymax = float(veri["count"].max())
    y_enc = (
        alt.Y("count:Q", title="kayıt sayısı (log)", scale=alt.Scale(type="log", domain=[1, ymax * 2.5]),
              axis=alt.Axis(labelFontSize=12, titleFontSize=13))
        if log else
        alt.Y("count:Q", title="kayıt sayısı", scale=alt.Scale(domain=[0, ymax * 1.15]),
              axis=alt.Axis(labelFontSize=12, titleFontSize=13))
    )
    bar_enc = dict(
        x=alt.X("attack_cat:N", sort=SINIF_SIRASI, title=None,
                axis=alt.Axis(labelAngle=-30, labelFontSize=13, labelOverlap=False)),
        y=y_enc,
        color=alt.condition(alt.datum.attack_cat == "Normal", alt.value(YESIL), alt.value(KIRMIZI)),
        tooltip=["attack_cat", alt.Tooltip("count:Q", format=","), "oran_%"],
    )
    if log:
        bar_enc["y2"] = alt.Y2("taban:Q")
    grafik = alt.Chart(veri).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(**bar_enc).properties(height=380)
    etiket = alt.Chart(veri).mark_text(dy=-8, fontSize=12, fontWeight="bold").encode(
        x=alt.X("attack_cat:N", sort=SINIF_SIRASI),
        y=y_enc,
        text=alt.Text("count:Q", format=","),
    )
    with c1:
        st.altair_chart(grafik + etiket, use_container_width=True)
    st.markdown(f'<div class="k-win">Her kayda "normal" diyen model %{100 * nrm / top:.1f} doğruluk alır '
                f'ama tek bir saldırıyı bile yakalayamaz → accuracy yerine Precision / Recall / F1</div>',
                unsafe_allow_html=True)


def adim_format(res: Path, proje: Path):
    _baslik("Aynı veri, iki format: CSV mi Parquet mi?",
            "Temizlenmiş 2.059.414 kayıt hem CSV hem Parquet olarak yazıldı")
    fmt = _csv(res / "csv_vs_parquet.csv", index_col=0)
    csv_yol = proje / "data" / "csv" / "unsw_nb15_clean_csv"
    pq_yol = proje / "data" / "parquet" / "unsw_nb15_clean"
    if fmt is not None:
        c = st.columns([1, 1, 1.2])
        with c[0]: _kart("CSV (diskte)", f"{fmt.loc['CSV','disk_mb']:.0f} MB", "düz metin, satır satır")
        with c[1]: _kart("Parquet (diskte)", f"{fmt.loc['Parquet','disk_mb']:.0f} MB", "sütun bazlı + Snappy sıkıştırma", "g")
        with c[2]: _kart("Kazanç", f"{fmt.loc['CSV','disk_mb'] / fmt.loc['Parquet','disk_mb']:.1f}x küçük",
                         f"%{100 * (1 - fmt.loc['Parquet','disk_mb'] / fmt.loc['CSV','disk_mb']):.0f} daha az disk", "g")
    st.write("")
    st.markdown("#### Canlı yarış: *“Her saldırı türünde ortalama kaç bayt gönderiliyor?”*  (49 sütundan sadece 2'si gerekli)")
    if not (csv_yol.exists() and pq_yol.exists()):
        return _yok("data/csv ve data/parquet klasörleri")
    if st.button("▶  Yarışı başlat", type="primary", key="k_yaris"):
        c1, c2 = st.columns(2)
        with c1:
            with st.spinner("Parquet okunuyor…"):
                t_pq, n_pq, sonuc = _yaris(pq_yol, "parquet")
            st.session_state["k_pq"] = (t_pq, n_pq)
        with c2:
            with st.spinner("CSV okunuyor…"):
                t_csv, n_csv, _ = _yaris(csv_yol, "csv")
            st.session_state["k_csv"] = (t_csv, n_csv)
        st.session_state["k_sonuc"] = sonuc
    if "k_pq" in st.session_state and "k_csv" in st.session_state:
        t_pq, n_pq = st.session_state["k_pq"]
        t_csv, n_csv = st.session_state["k_csv"]
        c = st.columns([1, 1, 1.2])
        with c[0]: _kart("CSV süresi", f"{t_csv:.2f} sn", f"{n_csv:,} satır, tüm satır okunup ayrıştırıldı".replace(",", "."), "r")
        with c[1]: _kart("Parquet süresi", f"{t_pq:.2f} sn", f"{n_pq:,} satır, sadece 2 sütun okundu".replace(",", "."), "g")
        with c[2]: _kart("Sonuç", f"{t_csv / max(t_pq, 1e-9):.1f}x hızlı", "Parquet, aynı sorgu", "g")
        yaris = pd.DataFrame({"format": ["CSV", "Parquet"], "saniye": [t_csv, t_pq]})
        st.altair_chart(alt.Chart(yaris).mark_bar(height=36).encode(
            y=alt.Y("format:N", title=None, axis=alt.Axis(labelFontSize=15)),
            x=alt.X("saniye:Q", title="saniye", axis=alt.Axis(labelFontSize=13)),
            color=alt.Color("format:N", scale=alt.Scale(range=[TURUNCU, MAVI]), legend=None),
        ).properties(height=130), use_container_width=True)
        s = st.session_state["k_sonuc"].rename(columns={"sbytes_mean": "ortalama sbytes"})
        s["ortalama sbytes"] = s["ortalama sbytes"].round(0).astype(int)
        with st.expander("Sorgunun cevabı"):
            st.dataframe(s.sort_values("ortalama sbytes", ascending=False), hide_index=True, use_container_width=True)
    if fmt is not None:
        with st.expander("Spark ile ölçülen tablo (3 tekrar, medyan saniye)"):
            st.dataframe(fmt, use_container_width=True)


def adim_boyut(res: Path, proje: Path):
    _baslik("3 deney boyutu: 100 bin · 1 milyon · 5 milyon",
            "100k ve 1M gerçek veriden rastgele (seed = 42) · 5M sentetik olarak büyütüldü ve işaretlendi")
    b = _csv(res / "veri_boyutlari.csv")
    if b is None:
        return _yok("veri_boyutlari.csv")
    c = st.columns(3)
    for i, r in b.iterrows():
        ad = "5 M (sentetik)" if "5M" in r["set"] else r["set"]
        alt_yazi = (f"{int(r['gercek']):,} gerçek + {int(r['sentetik']):,} sentetik" if r["sentetik"] > 0
                    else "tamamı gerçek").replace(",", ".")
        with c[i]:
            _kart(ad, f"{r['disk_mb']:.0f} MB", f"{alt_yazi}<br>saldırı oranı %{r['saldiri_%']:.2f}",
                  "r" if r["sentetik"] > 0 else "g")
    uzun = b.melt(id_vars="set", value_vars=["gercek", "sentetik"], var_name="tür", value_name="kayıt")
    st.altair_chart(alt.Chart(uzun).mark_bar().encode(
        x=alt.X("set:N", title=None, sort=list(b["set"]), axis=alt.Axis(labelFontSize=15, labelAngle=0)),
        y=alt.Y("kayıt:Q", title="kayıt", axis=alt.Axis(labelFontSize=13, format="~s")),
        color=alt.Color("tür:N", scale=alt.Scale(domain=["gercek", "sentetik"], range=[YESIL, KIRMIZI]),
                        legend=alt.Legend(title=None, labelFontSize=14, orient="top")),
    ).properties(height=300), use_container_width=True)
    st.markdown('<span class="k-tag ok">Saldırı oranı üç sette de ≈ %4,8 → dağılım korundu</span>'
                '<span class="k-tag bad">5M: zaman kaydırma + ±%1 gürültü · is_synthetic = 1</span>',
                unsafe_allow_html=True)
    st.write("")
    st.markdown("#### Canlı: seti aç ve say")
    yollar = {"100k": "unsw_100k", "1M": "unsw_1m", "5M (sentetik)": "unsw_5m_SENTETIK"}
    secim = st.radio("Set", list(yollar), horizontal=True, label_visibility="collapsed", key="k_set")
    yol = proje / "data" / "samples" / yollar[secim]
    if not yol.exists():
        return _yok(f"data/samples/{yollar[secim]}")
    if st.button("▶  Oku", type="primary", key="k_oku"):
        import pyarrow.dataset as ds
        t0 = time.perf_counter()
        d = ds.dataset(str(yol), format="parquet")
        tbl = d.to_table(columns=["is_synthetic", "label"])
        sure = time.perf_counter() - t0
        df = tbl.to_pandas()
        c = st.columns(4)
        with c[0]: _kart("Satır", f"{len(df):,}".replace(",", "."), "toplam kayıt")
        with c[1]: _kart("Gerçek", f"{int((df.is_synthetic == 0).sum()):,}".replace(",", "."), "is_synthetic = 0", "g")
        with c[2]: _kart("Sentetik", f"{int(df.is_synthetic.sum()):,}".replace(",", "."), "is_synthetic = 1", "r")
        with c[3]: _kart("Okuma süresi", f"{sure:.2f} sn", "Parquet")
        st.dataframe(d.head(5, columns=["srcip", "dstip", "proto", "stime", "attack_cat", "label", "is_synthetic"]).to_pandas(),
                     hide_index=True, use_container_width=True)


def adim_ozellik(res: Path, proje: Path):
    _baslik("Tek satır masum görünür, davranış ele verir",
            "Her IP için 1 dakikalık pencerede yeni sütunlar ürettik")
    oz = _csv(res / "ozellik_sinif_ortalamalari.csv")
    if oz is None:
        return _yok("ozellik_sinif_ortalamalari.csv")
    secenek = {
        "byte_orani  (gönderilen / alınan bayt)": "byte_orani",
        "src_baglanti_1dk  (IP'nin 1 dakikadaki bağlantı sayısı)": "src_baglanti_1dk",
        "paket_basi_byte  (paket başına bayt)": "paket_basi_byte",
        "src_farkli_port_1dk  (1 dakikada farklı port)": "src_farkli_port_1dk",
    }
    secim = st.radio("Özellik", list(secenek), horizontal=False, label_visibility="collapsed", key="k_oz")
    kol = secenek[secim]
    nrm = float(oz.loc[oz.attack_cat == "Normal", kol].iloc[0])
    oz = oz.assign(normale_gore=(oz[kol] / nrm).round(1))
    c1, c2 = st.columns([3, 1.1])
    with c1:
        ymax = float(oz[kol].max())
        g = alt.Chart(oz).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("attack_cat:N", sort="-y", title=None,
                    axis=alt.Axis(labelAngle=-30, labelFontSize=13, labelOverlap=False)),
            y=alt.Y(f"{kol}:Q", title=f"ortalama {kol}", scale=alt.Scale(domain=[0, ymax * 1.15]),
                    axis=alt.Axis(labelFontSize=12, titleFontSize=13)),
            color=alt.condition(alt.datum.attack_cat == "Normal", alt.value(YESIL), alt.value(KIRMIZI)),
            tooltip=["attack_cat", kol, "normale_gore", "n"],
        ).properties(height=380)
        st.altair_chart(g + g.mark_text(dy=-8, fontSize=12, fontWeight="bold").encode(text=f"{kol}:Q"),
                        use_container_width=True)
    with c2:
        enb = oz.loc[oz[kol].idxmax()]
        _kart("Normal ortalaması", f"{nrm:,.1f}".replace(",", "."), "yeşil çubuk", "g")
        st.write("")
        _kart("En yüksek", f"{enb.attack_cat}", f"{enb[kol]:,.1f} · Normal'in {enb[kol] / nrm:.0f} katı".replace(",", "."), "r")
    st.write("")
    st.markdown("#### Canlı: gerçek kayıtlara bak")
    yol = proje / "data" / "parquet" / "unsw_nb15_features"
    if not yol.exists():
        return _yok("data/parquet/unsw_nb15_features")
    sinif = st.selectbox("Saldırı türü", [s for s in SINIF_SIRASI if s != "Normal"], index=6, key="k_sinif")
    if st.button("▶  Normal ve saldırı kayıtlarını getir", type="primary", key="k_getir"):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Normal**")
            st.dataframe(_ornek_satirlar(str(yol), "Normal"), hide_index=True, use_container_width=True)
        with c2:
            st.markdown(f"**{sinif}**")
            st.dataframe(_ornek_satirlar(str(yol), sinif), hide_index=True, use_container_width=True)


def adim_sozluk(raw: Path, proje: Path):
    _baslik("Ek: 49 sütunluk veri sözlüğü", "Kaynak: NUSW-NB15_features.csv · arama yapılabilir")
    p = next((x for x in [raw / "NUSW-NB15_features.csv", raw / "UNSW-NB15_features.csv"] if x.exists()), None)
    if p is None:
        s = proje / "docs" / "veri_sozlugu.md"
        return st.markdown(s.read_text(encoding="utf-8")) if s.exists() else _yok("features.csv")
    f = pd.read_csv(p, encoding="cp1252")
    f.columns = [c.strip() for c in f.columns]
    ara = st.text_input("Ara", placeholder="ör. port, ttl, byte", key="k_ara")
    if ara.strip():
        f = f[f.astype(str).apply(lambda r: ara.lower() in " ".join(r).lower(), axis=1)]
    st.dataframe(f, use_container_width=True, hide_index=True, height=520)


# ---------------------------------------------------------------- giris
def render(proje: Path):
    res, raw = proje / "docs" / "results", proje / "data" / "raw"
    st.markdown(CSS, unsafe_allow_html=True)

    if "k_adim" not in st.session_state:
        st.session_state["k_adim"] = ADIMLAR[0]
    secim = st.segmented_control("Adım", ADIMLAR, key="k_adim", label_visibility="collapsed")
    if secim is None:
        secim = ADIMLAR[0]
    i = ADIMLAR.index(secim)
    st.progress((i + 1) / len(ADIMLAR))

    if i == 0: adim_problem(res)
    elif i == 1: adim_ham(raw)
    elif i == 2: adim_temizlik(res, raw)
    elif i == 3: adim_dagilim(res)
    elif i == 4: adim_format(res, proje)
    elif i == 5: adim_boyut(res, proje)
    elif i == 6: adim_ozellik(res, proje)
    else: adim_sozluk(raw, proje)

    st.write("")
    c1, _, c3 = st.columns([1, 4, 1])

    def _git(d):
        st.session_state["k_adim"] = ADIMLAR[max(0, min(len(ADIMLAR) - 1, i + d))]

    c1.button("◀  Önceki", on_click=_git, args=(-1,), disabled=i == 0, use_container_width=True, key="k_onceki")
    c3.button("Sonraki  ▶", on_click=_git, args=(1,), disabled=i == len(ADIMLAR) - 1, use_container_width=True, key="k_sonraki")

    st.markdown('<div class="footer-bar"><span>Bölüm 1 · Veri ve Özellik Mühendisliği · UNSW-NB15</span>'
                '<span><b>233311053 — Kübra Uzun</b></span></div>', unsafe_allow_html=True)

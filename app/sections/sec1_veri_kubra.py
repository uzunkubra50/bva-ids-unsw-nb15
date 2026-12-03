"""Bolum 1: Veri ve Ozellik Muhendisligi — Kubra Uzun (233311053).

Sunum modu: 8 adim + ek. Her adim ayni iskeleti izler:
    ADIM n / 8  ->  baslik  ->  Sorun · Ne yaptim · Sonuc seridi  ->  buyuk sayilar
    ->  canli demo  ->  "Spark kodu" acilir kutusu (notebook'taki gercek kod).
Tum sayilar notebooks/01_veri_hazirlama.ipynb ciktilarindan (docs/results) ve
data/ altindaki gercek dosyalardan okunur.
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
    "5 · Parquet",
    "6 · 100k–5M",
    "7 · Özellikler",
    "8 · Özet",
    "Ek · Sözlük",
]
SINIF_SIRASI = ["Normal", "Exploits", "Generic", "Fuzzers", "Reconnaissance",
                "DoS", "Analysis", "Backdoors", "Shellcode", "Worms"]
YESIL, KIRMIZI, GRI, TURUNCU, MAVI = "#2E6F40", "#B42318", "#9CA3AF", "#DD8452", "#1F4E79"
# Vega eksen etiketlerinde Turkce binlik ayraci (1.959.771)
TR_EKSEN = "replace(format(datum.value, ',d'), regexp(',', 'g'), '.')"

CSS = """
<style>
/* sunum: Streamlit'in Deploy / menu dugmeleri gorunmesin, ust bosluk azalsin */
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"] { display:none !important; }
.block-container { padding-top: 3.6rem !important; }

.k-eyebrow { font-size:.82rem; font-weight:800; letter-spacing:.08em; color:#2E6F40; margin:.2rem 0 .1rem 0; }
.k-hero { font-size: 1.95rem; font-weight: 800; color:#111827; margin: 0 0 .2rem 0; line-height:1.25; }
.k-sub  { font-size: 1.08rem; color:#4B5563; margin-bottom: .9rem; }

/* Sorun -> Ne yaptim -> Sonuc seridi */
.k-sys { display:grid; grid-template-columns: 1fr auto 1fr auto 1fr; gap:8px; align-items:stretch; margin:.2rem 0 1rem 0; }
.k-s { background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; padding:10px 14px; font-size:.98rem; color:#111827; line-height:1.4; }
.k-s .h { font-size:.74rem; font-weight:800; letter-spacing:.08em; margin-bottom:4px; }
.k-s.sorun { border-left:5px solid #B42318; } .k-s.sorun .h { color:#B42318; }
.k-s.yontem { border-left:5px solid #1F4E79; } .k-s.yontem .h { color:#1F4E79; }
.k-s.sonuc { border-left:5px solid #2E6F40; background:#F0FDF4; } .k-s.sonuc .h { color:#2E6F40; }
.k-s code { font-size:.86rem; }
.k-sys .ok { align-self:center; color:#9CA3AF; font-size:1.4rem; font-weight:700; }
@media (max-width: 1000px) { .k-sys { grid-template-columns: 1fr; } .k-sys .ok { display:none; } }

.k-big { background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:14px 16px; height:100%; }
.k-big .lbl { font-size:.9rem; color:#4B5563; font-weight:600; }
.k-big .num { font-size:clamp(1.3rem, 1.8vw, 2.0rem); font-weight:800; color:#111827; line-height:1.2; margin:.25rem 0; white-space:nowrap; }
.k-big .num.g { color:#2E6F40; } .k-big .num.r { color:#B42318; } .k-big .num.b { color:#1F4E79; }
.k-big .cap { font-size:.85rem; color:#6B7280; min-height:1.2em; }

.k-flow { display:flex; align-items:stretch; gap:6px; flex-wrap:nowrap; overflow-x:auto; margin:.6rem 0 1rem 0; }
.k-flow .ar { align-self:center; color:#9CA3AF; font-weight:700; }
.k-node { flex:1 1 0; min-width:0; background:#F0FDF4; border:1.5px solid #2E6F40; border-radius:10px; padding:8px 8px; font-weight:700; font-size:.9rem; text-align:center; }
.k-node .n { display:block; font-size:.7rem; font-weight:800; color:#2E6F40; letter-spacing:.06em; }
.k-node .d { display:block; font-weight:500; font-size:.78rem; color:#4B5563; }
.k-node.gray { background:#F9FAFB; border-color:#D1D5DB; }
.k-node.gray .n { color:#6B7280; }

.k-tag { display:inline-block; padding:3px 10px; border-radius:999px; font-size:.88rem; font-weight:700; margin:2px 4px 2px 0; }
.k-tag.bad { background:#FEE2E2; color:#991B1B; font-family:ui-monospace,Consolas,monospace; }
.k-tag.ok  { background:#E8F5E9; color:#1B5E20; }
.k-win { background:#F0FDF4; border:2px solid #2E6F40; border-radius:14px; padding:14px 18px; font-size:1.2rem; font-weight:800; color:#14532D; margin:.4rem 0; }
.k-note { background:#F9FAFB; border:1px solid #E5E7EB; border-radius:12px; padding:12px 16px; font-size:.98rem; color:#111827; line-height:1.5; }

/* once / sonra tablosu */
.k-tbl { width:100%; border-collapse:separate; border-spacing:0; background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; overflow:hidden; font-size:.98rem; }
.k-tbl th { background:#F9FAFB; text-align:left; padding:9px 14px; font-size:.82rem; color:#4B5563; font-weight:700; border-bottom:1px solid #E5E7EB; }
.k-tbl td { padding:9px 14px; border-bottom:1px solid #F3F4F6; color:#111827; }
.k-tbl tr:last-child td { border-bottom:none; }
.k-tbl td.num { text-align:right; font-variant-numeric: tabular-nums; font-weight:700; white-space:nowrap; }
.k-tbl td.r { color:#B42318; } .k-tbl td.g { color:#2E6F40; }
.k-tbl td.how { color:#4B5563; font-size:.9rem; }

/* CSV satir / Parquet sutun cizimi */
.k-grid { display:grid; gap:3px; margin:6px 0 8px 0; }
.k-grid div { height:14px; border-radius:3px; background:#E5E7EB; }
.k-grid div.c { background:#DD8452; } .k-grid div.p { background:#1F4E79; }
.k-fmt { background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:12px 16px; height:100%; }
.k-fmt .t { font-weight:800; font-size:1.05rem; }
.k-fmt .s { font-size:.9rem; color:#4B5563; line-height:1.45; }
</style>
"""

# ------------------------------------------------- notebook'taki gercek kodlar
KOD_SEMA = '''# 2. features.csv -> explicit schema (49 sutun ad + tip)
feat = pd.read_csv(RAW / "NUSW-NB15_features.csv", encoding="cp1252")
TIP_MAP = {"nominal": "string", "integer": "bigint", "float": "double",
           "timestamp": "bigint", "binary": "int"}

# 4. Once TUM sutunlar String okunur: bozuk deger sessizce null olmasin
ham_schema = T.StructType([T.StructField(c, T.StringType(), True) for c in KOLONLAR])
ham = (spark.read.option("header", HEADER).option("mode", "PERMISSIVE")
       .schema(ham_schema)
       .csv([str(f) for f in ham_dosyalar]))

# 5. Sonra hedef tipe cevrilir; cevrilemeyen deger null olur ve SAYILIR
F.expr(f"try_cast(trim(`{c}`) AS {TIPLER[c]})")'''

KOD_TEMIZLIK = '''def temizle(df):
    # 1) zorunlu alanlar
    df = df.dropna(subset=["stime", "ltime", "label", "srcip", "dstip"])
    df = df.filter(F.col("label").isin(0, 1))
    # 2) attack_cat: trim + bos -> Normal + yazim esleme ("Backdoor" -> "Backdoors")
    cat = F.coalesce(bos_null(F.col("attack_cat")), F.lit("Normal"))
    for eski, yeni in ATTACK_CAT_ESLEME.items():
        cat = F.when(cat == eski, yeni).otherwise(cat)
    df = df.withColumn("attack_cat", cat)
    # 3) NaN / Infinity -> null
    # 4) eksik doldurma: port -> -1, sayi -> 0, metin -> "-"
    df = df.fillna(-1, subset=PORTLAR)
    df = df.fillna(0, subset=[c for c in SAYISAL_KOLONLAR if c not in PORTLAR])
    df = df.fillna("-", subset=[c for c in KOLONLAR if TIPLER[c] == "string"])
    # 5) 49 alanin hepsi ayni olan satirlar tek kopyaya iner
    df = df.dropDuplicates(KOLONLAR)
    return df'''

KOD_DAGILIM = '''dag_cat = temiz.groupBy("attack_cat").count().orderBy(F.desc("count")).toPandas()
dag_cat["oran_%"] = (100 * dag_cat["count"] / dag_cat["count"].sum()).round(3)
dag_cat.to_csv(RES / "sinif_dagilimi.csv", index=False)'''

KOD_FORMAT = '''temiz_out.write.mode("overwrite").option("header", True).csv(str(CSV_YOL))
temiz_out.write.mode("overwrite").parquet(str(PARQ_YOL))      # Snappy sikistirma

# Her senaryo: 1 isinma + 3 olcum, medyan alinir
senaryolar = {
    "count":           lambda d: d.count(),
    "tam_tarama":      lambda d: d.select(F.bit_xor(F.xxhash64(*d.columns))).first(),
    "iki_sutun_sorgu": lambda d: d.groupBy("attack_cat").agg(F.avg("sbytes")).collect(),
}'''

KOD_BOYUT = '''# 100k ve 1M: gercek veriden rastgele orneklem (seed = 42)
gercek.sample(withReplacement=False, fraction=frac, seed=SEED).orderBy(F.rand(SEED)).limit(n)

# 5M: gercek veri k kez kopyalanir, her kopya
#   - zaman ekseninde veri araligi kadar ileri kaydirilir
#   - 12 sayisal sutuna +-%1 gurultu eklenir
#   - is_synthetic = 1 ile isaretlenir
carpan = F.lit(1.0) + F.lit(0.01) * F.randn(SEED + i)
sent = (sent.withColumn("stime", F.col("stime") + F.col("kopya_no") * ARALIK)
            .withColumn("is_synthetic", F.lit(1)))
set_5m = gercek.unionByName(sent.orderBy(F.rand(SEED)).limit(HEDEF - N))'''

KOD_OZELLIK = '''df = (df.withColumn("dakika", F.date_trunc("minute", "stime_ts"))
        .withColumn("byte_orani", F.round(F.col("sbytes") / (F.col("dbytes") + 1), 4))
        .withColumn("paket_basi_byte", F.round((F.col("sbytes") + F.col("dbytes")) /
                    F.greatest(F.col("spkts") + F.col("dpkts"), F.lit(1)), 2)))

# Her kaynak IP icin 1 dakikalik pencere
pencere = (df.groupBy("srcip", "dakika")
             .agg(F.countDistinct("dsport").alias("src_farkli_port_1dk"),
                  F.countDistinct("dstip").alias("src_farkli_hedef_1dk"),
                  F.count("*").alias("src_baglanti_1dk")))
ozellik = df.join(pencere, on=["srcip", "dakika"], how="left")'''


# ---------------------------------------------------------------- yardimcilar
def _n(x) -> str:
    """Tam sayi, Turkce binlik ayraci: 1959771 -> 1.959.771"""
    return f"{int(round(float(x))):,}".replace(",", ".")


def _d(x, k: int = 1) -> str:
    """Ondalik, Turkce virgul: 2.4 -> 2,4 · 1234.5 -> 1.234,5"""
    return f"{float(x):,.{k}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _csv(path: Path, **kw):
    return pd.read_csv(path, **kw) if path.exists() else None


def _kart(lbl, num, cap="&nbsp;", renk=""):
    st.markdown(f'<div class="k-big"><div class="lbl">{lbl}</div>'
                f'<div class="num {renk}">{num}</div><div class="cap">{cap or "&nbsp;"}</div></div>',
                unsafe_allow_html=True)


def _baslik(hero, sub):
    st.markdown(f'<div class="k-hero">{hero}</div><div class="k-sub">{sub}</div>', unsafe_allow_html=True)


def _serit(sorun, yontem, sonuc):
    """Her adimda ayni yerde duran uc kutu: neden, nasil, ne cikti."""
    st.markdown(
        '<div class="k-sys">'
        f'<div class="k-s sorun"><div class="h">SORUN</div>{sorun}</div><div class="ok">➜</div>'
        f'<div class="k-s yontem"><div class="h">NE YAPTIM</div>{yontem}</div><div class="ok">➜</div>'
        f'<div class="k-s sonuc"><div class="h">SONUÇ</div>{sonuc}</div>'
        '</div>', unsafe_allow_html=True)


def _kod(kod, baslik="Spark kodu · 01_veri_hazirlama.ipynb"):
    with st.expander(baslik, icon=":material/code:"):
        st.code(kod, language="python")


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
    """4 ham CSV'de sadece attack_cat (48. alan) sutununu okur."""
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
    with c[0]: _kart("Ham kayıt", "2,54 M", "ağ akışı (flow) = bir bağlantı")
    with c[1]: _kart("Ham boyut", "559 MB", "4 CSV dosyası")
    with c[2]: _kart("Sütun", "49", "IP, port, protokol, bayt, zaman…")
    with c[3]: _kart("Sınıf", "10", "Normal + 9 saldırı türü")
    with c[4]: _kart("Zaman aralığı", "27 gün", "22 Oca → 18 Şub 2015")
    st.write("")
    st.markdown("#### Benim görevim: ham logu ekibin kullanabileceği hale getirmek")
    dugumler = [
        ("GİRDİ", "4 ham CSV", "başlıksız · kirli", "gray"),
        ("ADIM 2", "Explicit şema", "49 sütuna ad + tip", ""),
        ("ADIM 3", "Temizlik", "tekrar · boşluk · yazım", ""),
        ("ADIM 4", "Dağılım", "sınıf dengesizliği", ""),
        ("ADIM 5", "Parquet", "CSV ile kıyas", ""),
        ("ADIM 6", "100k · 1M · 5M", "deney setleri", ""),
        ("ADIM 7", "Özellikler", "1 dk'lık pencere", ""),
    ]
    st.markdown('<div class="k-flow">' + '<div class="ar">➜</div>'.join(
        f'<div class="k-node {cls}"><span class="n">{n}</span>{ad}<span class="d">{d}</span></div>'
        for n, ad, d, cls in dugumler) + '</div>', unsafe_allow_html=True)
    st.markdown("#### Ekibin geri kalanı benim çıktımla çalışıyor")
    c = st.columns(3)
    with c[0]: _kart("Fetih · Spark analizi", "Özellikli veri", "temiz + yeni sütunlu tam veri (Parquet)", "b")
    with c[1]: _kart("Ali · Makine öğrenmesi", "100k · 1M · 5M", "3 boyutlu deney setleri", "b")
    with c[2]: _kart("Burhan · Mimari", "CSV ↔ Parquet", "aynı verinin iki formatı + ölçümler", "b")


def adim_ham(raw: Path):
    _baslik("Ham log böyle görünüyor: başlık yok, sadece virgüllü sayılar",
            "UNSW-NB15_1.csv dosyasının ilk 5 satırı, hiçbir işlem yapılmadan")
    _serit("Dosyalarda <b>başlık satırı yok</b>. 49 alanın hangisinin IP, hangisinin saldırı etiketi "
           "olduğu belli değil.",
           "Veri setiyle gelen <code>NUSW-NB15_features.csv</code>'den <b>explicit şema</b> kurdum. "
           "Önce her alan metin olarak okundu, sonra <code>try_cast</code> ile tipine çevrildi.",
           "49 sütunun hepsi adlandırıldı ve tiplendi. Tipe uymayan değerler kaybolmadı, "
           "<b>sayıldı</b> (Adım 3).")
    f1 = raw / "UNSW-NB15_1.csv"
    if not f1.exists():
        _yok("UNSW-NB15_1.csv")
    else:
        adlar = _sutun_adlari(raw)
        c1, c2 = st.columns([1, 1])
        goster = c1.button("▶  Ham dosyayı aç", type="primary", width="stretch", key="k_ham_ac")
        sema = c2.toggle("Şemayı uygula (features.csv → 49 sütun adı)", key="k_sema")
        if goster or sema or st.session_state.get("k_ham_acildi"):
            st.session_state["k_ham_acildi"] = True
            t0 = time.perf_counter()
            df = _ham_ilk_satirlar(str(f1)).copy()
            if sema and adlar and len(adlar) == df.shape[1]:
                df.columns = adlar
                vurgu = ["srcip", "sport", "dstip", "dsport", "proto", "service", "sbytes", "dbytes",
                         "stime", "attack_cat", "label"]
                st.dataframe(df[vurgu], width="stretch", hide_index=True)
                st.success("Aynı satırlar artık okunabiliyor: kim, kime, hangi port/protokol, ne kadar veri, saldırı mı?")
            else:
                with open(f1, "r", encoding="utf-8", errors="replace") as fh:
                    satirlar = [fh.readline().rstrip() for _ in range(3)]
                st.code("\n".join(s[:160] + " …" for s in satirlar), language=None)
                st.dataframe(df, width="stretch", hide_index=True, height=230)
                st.error(f"Sütun adları yok: 0, 1, 2 … {df.shape[1] - 1}. Hangisi IP, hangisi saldırı etiketi belli değil.")
            st.caption(f"Okuma süresi: {_d(time.perf_counter() - t0, 3)} sn")
    st.write("")
    st.markdown('<div class="k-note"><b>Neden <code>inferSchema</code> kullanmadım?</b> Spark tipi kendisi '
                'tahmin etsin diye veriyi bir kez fazladan baştan sona tarar; <code>-</code> ya da <code>0x…</code> '
                'gibi değerler görünce sütunu yanlışlıkla metin sayabilir. Açık şema hem hızlı hem denetlenebilir.</div>',
                unsafe_allow_html=True)
    _kod(KOD_SEMA)


def adim_temizlik(res: Path, raw: Path):
    _baslik("Veri kirli geldi: tekrarlar, boşluklar, yazım farkları",
            "Aynı saldırı türü ham veride farklı yazılmış. Temizlemezsek model bunları ayrı sınıf sanar.")
    kal = _csv(res / "kalite_once_sonra.csv", index_col=0)
    if kal is not None:
        once, sonra = kal["once"], kal["sonra"]
        silinen = int(once["satir"] - sonra["satir"])
        _serit(f"Satırların <b>%{_d(100 * once['tekrar_eden_satir'] / once['satir'])}</b>'i birebir tekrar, "
               f"<b>{_d(once['eksik_hucre'] / 1e6)} milyon</b> boş hücre, aynı sınıf farklı yazılmış.",
               "Tekrarları sildim, boşlukları doldurdum, sınıf adlarını tek yazıma indirdim. "
               "Her ölçümü temizlikten <b>önce ve sonra</b> aldım.",
               f"<b>{_n(sonra['satir'])}</b> temiz satır, <b>10</b> sınıf, <b>0</b> boş hücre.")
        c = st.columns(4)
        with c[0]: _kart("Satır", _n(once["satir"]), f"→ {_n(sonra['satir'])}")
        with c[1]: _kart("Birebir tekrar", _n(once["tekrar_eden_satir"]), "→ 0  (silindi)", "r")
        with c[2]: _kart("Boş hücre", f"{_d(once['eksik_hucre'] / 1e6)} M", "→ 0  (dolduruldu)", "r")
        with c[3]: _kart("Hatalı port değeri", _n(once["hatali_tip"]), "'-' → -1 (port yok)", "r")
        st.write("")
        satirlar = [
            ("Satır sayısı", "satir", f"−{_n(silinen)} satır (%{_d(100 * silinen / once['satir'])})"),
            ("Birebir tekrar eden satır", "tekrar_eden_satir", "49 alanın hepsi aynı → tek kopya bırakıldı"),
            ("Boş (eksik) hücre", "eksik_hucre", "port → -1 · sayı → 0 · metin → “-”"),
            ("Tipe uymayan değer", "hatali_tip", "<code>try_cast</code> ile bulundu, düzeltildi"),
            ("NaN / Infinity", "nan_inf", "kontrol edildi, yok"),
            ("label ↔ attack_cat çelişkisi", "etiket_tutarsiz", "kontrol edildi, yok"),
        ]
        govde = "".join(
            f'<tr><td>{ad}</td><td class="num {"r" if once[k] > 0 else ""}">{_n(once[k])}</td>'
            f'<td class="num g">{_n(sonra[k])}</td><td class="how">{ne}</td></tr>'
            for ad, k, ne in satirlar)
        st.markdown('<table class="k-tbl"><tr><th>Kontrol</th><th style="text-align:right">Önce</th>'
                    '<th style="text-align:right">Sonra</th><th>Ne yapıldı</th></tr>' + govde + '</table>',
                    unsafe_allow_html=True)
    st.write("")
    st.markdown("#### Canlı: ham veride `attack_cat` sütununda kaç farklı yazım var?")
    ham_dosyalar = tuple(str(raw / f"UNSW-NB15_{i}.csv") for i in range(1, 5))
    if not all(Path(p).exists() for p in ham_dosyalar):
        _yok("Ham CSV dosyaları")
    elif st.button("▶  4 ham dosyayı tara (2,54 M satır)", type="primary", key="k_tara") or st.session_state.get("k_tarandi"):
        st.session_state["k_tarandi"] = True
        with st.spinner("559 MB okunuyor…"):
            ham, n, sure = _ham_attack_cat_say(ham_dosyalar)
        c1, c2 = st.columns([1.1, 1])
        with c1:
            st.markdown(f"**{_n(n)} satır · {_d(sure)} sn · {len(ham)} farklı değer**")
            tablo = ham.rename_axis("ham değer (tırnak içinde)").reset_index(name="satır")
            st.dataframe(tablo, width="stretch", hide_index=True, height=420)
        with c2:
            sorunlu = [v for v in ham.index if v.startswith("' ") or v.endswith(" '") or v == "'Backdoor'"]
            st.markdown("**Sorunlu yazımlar:**")
            st.markdown("".join(f'<span class="k-tag bad">{v}</span>' for v in sorunlu), unsafe_allow_html=True)
            st.markdown("**Kural:** baştaki/sondaki boşluk silinir · `Backdoor` → `Backdoors` · boş + label=0 → `Normal`")
            st.markdown(f'<div class="k-win">{len(ham)} farklı yazım → 10 temiz sınıf</div>', unsafe_allow_html=True)
    _kod(KOD_TEMIZLIK)


def adim_dagilim(res: Path):
    _baslik("Trafiğin %95'i normal: saldırılar samanlıkta iğne",
            "Temizlenmiş 2.059.414 kayıtta sınıf dağılımı")
    dag = _csv(res / "sinif_dagilimi.csv")
    if dag is None:
        return _yok("sinif_dagilimi.csv")
    top = dag["count"].sum()
    nrm = int(dag.loc[dag.attack_cat == "Normal", "count"].sum())
    mn = dag.loc[dag["count"].idxmin()]
    kat = dag["count"].max() / dag["count"].min()
    _serit("Model hangi sınıfı ne kadar görecek? Az görülen sınıfı öğrenmek zordur.",
           "Temiz veride her sınıfı saydım: <code>groupBy(\"attack_cat\").count()</code>.",
           f"Kayıtların <b>%{_d(100 * nrm / top)}</b>'i normal. En büyük sınıf en küçüğün "
           f"<b>{_n(kat)} katı</b>.")
    c = st.columns(4)
    with c[0]: _kart("Normal", f"%{_d(100 * nrm / top)}", f"{_n(nrm)} kayıt", "g")
    with c[1]: _kart("Saldırı", f"%{_d(100 * (top - nrm) / top)}", f"{_n(top - nrm)} kayıt", "r")
    with c[2]: _kart("En nadir sınıf", f"{mn.attack_cat}", f"sadece {_n(mn['count'])} kayıt")
    with c[3]: _kart("En büyük / en küçük", f"{_n(kat)} kat", "sınıf dengesizliği")
    st.write("")
    c1, c2 = st.columns([3, 1])
    with c2:
        st.write("")
        log = st.toggle("Logaritmik ölçek", value=False, key="k_log",
                        help="Küçük sınıfları da görünür yapar: her çizgi 10 kat artış")
        normalsiz = st.toggle("Normal'i gizle", value=False, key="k_nrm",
                              help="Sadece 9 saldırı türünü karşılaştır")
        st.caption("🟩 Normal  ·  🟥 Saldırı")
    veri = (dag if not normalsiz else dag[dag.attack_cat != "Normal"]).copy()
    veri["taban"] = 1
    veri["etiket"] = veri["count"].map(_n)
    veri["oran"] = veri["oran_%"].map(lambda v: f"%{_d(v, 2)}")
    ymax = float(veri["count"].max())
    eksen = alt.Axis(labelFontSize=12, titleFontSize=13, labelExpr=TR_EKSEN)
    y_enc = (
        alt.Y("count:Q", title="kayıt sayısı (log)", scale=alt.Scale(type="log", domain=[1, ymax * 2.5]), axis=eksen)
        if log else
        alt.Y("count:Q", title="kayıt sayısı", scale=alt.Scale(domain=[0, ymax * 1.15]), axis=eksen)
    )
    bar_enc = dict(
        x=alt.X("attack_cat:N", sort=SINIF_SIRASI, title=None,
                axis=alt.Axis(labelAngle=-30, labelFontSize=13, labelOverlap=False)),
        y=y_enc,
        color=alt.condition(alt.datum.attack_cat == "Normal", alt.value(YESIL), alt.value(KIRMIZI)),
        tooltip=[alt.Tooltip("attack_cat", title="sınıf"), alt.Tooltip("etiket", title="kayıt"),
                 alt.Tooltip("oran", title="oran")],
    )
    if log:
        bar_enc["y2"] = alt.Y2("taban:Q")
    grafik = alt.Chart(veri).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(**bar_enc).properties(height=380)
    etiket = alt.Chart(veri).mark_text(dy=-8, fontSize=12, fontWeight="bold").encode(
        x=alt.X("attack_cat:N", sort=SINIF_SIRASI), y=y_enc, text="etiket:N")
    with c1:
        st.altair_chart(grafik + etiket, width="stretch")
    st.markdown(f'<div class="k-win">Her kayda "normal" diyen model %{_d(100 * nrm / top)} doğruluk alır '
                f'ama tek bir saldırıyı bile yakalayamaz → accuracy yerine Precision / Recall / F1 '
                f'<span style="font-weight:600">(Ali\'nin bölümü)</span></div>',
                unsafe_allow_html=True)
    _kod(KOD_DAGILIM)


def _sutun_cizimi(satir=6, sutun=14, secili=(3, 9)):
    """CSV: her satir butun olarak okunur · Parquet: yalniz gereken sutunlar okunur."""
    stil = f'grid-template-columns: repeat({sutun}, 1fr);'
    csv = "".join('<div class="c"></div>' for _ in range(satir * sutun))
    pq = "".join(f'<div class="{"p" if j in secili else ""}"></div>' for _ in range(satir) for j in range(sutun))
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f'<div class="k-fmt"><div class="t" style="color:{TURUNCU}">CSV · satır satır saklar</div>'
                    f'<div class="k-grid" style="{stil}">{csv}</div>'
                    '<div class="s">2 sütun lazım olsa bile her satır baştan sona okunur ve '
                    '49 alanın hepsi metinden sayıya çevrilir.</div></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="k-fmt"><div class="t" style="color:{MAVI}">Parquet · sütun sütun saklar</div>'
                    f'<div class="k-grid" style="{stil}">{pq}</div>'
                    '<div class="s">Sadece istenen sütunlar diskten okunur (<b>column pruning</b>). '
                    'Aynı tipteki değerler yan yana durduğu için iyi sıkışır, şema dosyanın içindedir.</div></div>',
                    unsafe_allow_html=True)


def adim_format(res: Path, proje: Path):
    _baslik("Aynı veri, iki format: CSV mi Parquet mi?",
            "Temizlenmiş 2.059.414 kayıt hem CSV hem Parquet olarak yazıldı")
    fmt = _csv(res / "csv_vs_parquet.csv", index_col=0)
    csv_yol = proje / "data" / "csv" / "unsw_nb15_clean_csv"
    pq_yol = proje / "data" / "parquet" / "unsw_nb15_clean"
    if fmt is not None:
        oran = fmt.loc["CSV", "disk_mb"] / fmt.loc["Parquet", "disk_mb"]
        _serit("Ekip aynı veriyi defalarca okuyacak. Hangi format daha az yer kaplar, sorguya daha hızlı cevap verir?",
               "Aynı temiz veriyi iki formatta yazdım; boyutu ve okuma sürelerini ölçtüm "
               "(Burhan ile ortak).",
               f"Parquet diskte <b>{_d(oran)} kat küçük</b>. Hız farkını aşağıda canlı ölçüyoruz.")
        c = st.columns([1, 1, 1.2])
        with c[0]: _kart("CSV (diskte)", f"{_n(fmt.loc['CSV','disk_mb'])} MB", "düz metin, satır satır")
        with c[1]: _kart("Parquet (diskte)", f"{_n(fmt.loc['Parquet','disk_mb'])} MB", "sütun bazlı + Snappy sıkıştırma", "g")
        with c[2]: _kart("Kazanç", f"{_d(oran)} kat küçük",
                         f"%{_n(100 * (1 - 1 / oran))} daha az disk", "g")
    st.write("")
    _sutun_cizimi()
    st.write("")
    st.markdown("#### Canlı yarış: *“Her saldırı türünde ortalama kaç bayt gönderiliyor?”*  (49 sütundan sadece 2'si gerekli)")
    if not (csv_yol.exists() and pq_yol.exists()):
        _yok("data/csv ve data/parquet klasörleri")
    else:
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
            with c[0]: _kart("CSV süresi", f"{_d(t_csv, 2)} sn", f"{_n(n_csv)} satır, tüm satır okunup ayrıştırıldı", "r")
            with c[1]: _kart("Parquet süresi", f"{_d(t_pq, 2)} sn", f"{_n(n_pq)} satır, sadece 2 sütun okundu", "g")
            with c[2]: _kart("Sonuç", f"{_d(t_csv / max(t_pq, 1e-9))} kat hızlı", "Parquet, aynı sorgu", "g")
            yaris = pd.DataFrame({"format": ["CSV", "Parquet"], "saniye": [t_csv, t_pq]})
            yaris["etiket"] = yaris["saniye"].map(lambda v: f"{_d(v, 2)} sn")
            taban = alt.Chart(yaris).encode(
                y=alt.Y("format:N", title=None, axis=alt.Axis(labelFontSize=15)),
                x=alt.X("saniye:Q", title="saniye", axis=alt.Axis(labelFontSize=13, labelExpr="replace(format(datum.value, '.1f'), '.', ',')")))
            st.altair_chart((taban.mark_bar(height=36).encode(
                color=alt.Color("format:N", scale=alt.Scale(range=[TURUNCU, MAVI]), legend=None))
                + taban.mark_text(align="left", dx=6, fontSize=14, fontWeight="bold").encode(text="etiket:N")
            ).properties(height=130), width="stretch")
            s = st.session_state["k_sonuc"].rename(columns={"sbytes_mean": "ortalama gönderilen bayt"})
            s["ortalama gönderilen bayt"] = s["ortalama gönderilen bayt"].round(0).astype(int)
            with st.expander("Sorgunun cevabı"):
                st.dataframe(s.sort_values("ortalama gönderilen bayt", ascending=False), hide_index=True, width="stretch")
    if fmt is not None:
        with st.expander("Notebook'ta Spark ile ölçülen tablo (3 tekrar, medyan saniye)"):
            st.dataframe(fmt.rename(columns={
                "disk_mb": "disk (MB)", "yazma_sn": "yazma (sn)", "count_sn": "satır sayma (sn)",
                "tam_tarama_sn": "tüm sütunları tarama (sn)", "iki_sutun_sorgu_sn": "2 sütunlu sorgu (sn)",
                "inferSchema_okuma_sn": "inferSchema ile okuma (sn)"}), width="stretch")
    _kod(KOD_FORMAT)


def adim_boyut(res: Path, proje: Path):
    _baslik("3 deney boyutu: 100 bin · 1 milyon · 5 milyon",
            "100k ve 1M gerçek veriden rastgele (seed = 42) · 5M sentetik olarak büyütüldü ve işaretlendi")
    b = _csv(res / "veri_boyutlari.csv")
    if b is None:
        return _yok("veri_boyutlari.csv")
    _serit("Ekip, veri büyüdükçe süre ve belleğin nasıl değiştiğini ölçecek. Temiz gerçek veri "
           "2,06 M satır, yani 5 M'ye yetmiyor.",
           "100k ve 1M'yi gerçek veriden <b>seed = 42</b> ile seçtim. 5M için gerçek veriyi kopyalayıp zamanda "
           "kaydırdım, ±%1 gürültü ekledim.",
           "Sentetik satırlar <code>is_synthetic = 1</code> ile ayrı. Saldırı oranı üç sette de ≈ %4,8.")
    c = st.columns(3)
    for i, r in b.iterrows():
        ad = "5 M (sentetik)" if "5M" in r["set"] else r["set"]
        alt_yazi = (f"{_n(r['gercek'])} gerçek + {_n(r['sentetik'])} sentetik" if r["sentetik"] > 0
                    else "tamamı gerçek")
        with c[i]:
            _kart(ad, f"{_d(r['disk_mb'])} MB", f"{alt_yazi}<br>saldırı oranı %{_d(r['saldiri_%'], 2)}",
                  "r" if r["sentetik"] > 0 else "g")
    uzun = b.melt(id_vars="set", value_vars=["gercek", "sentetik"], var_name="tür", value_name="kayıt")
    uzun["tür"] = uzun["tür"].map({"gercek": "gerçek", "sentetik": "sentetik"})
    uzun["etiket"] = uzun["kayıt"].map(_n)
    st.altair_chart(alt.Chart(uzun).mark_bar().encode(
        x=alt.X("set:N", title=None, sort=list(b["set"]), axis=alt.Axis(labelFontSize=15, labelAngle=0)),
        y=alt.Y("kayıt:Q", title="kayıt", axis=alt.Axis(labelFontSize=13, labelExpr=TR_EKSEN)),
        color=alt.Color("tür:N", scale=alt.Scale(domain=["gerçek", "sentetik"], range=[YESIL, KIRMIZI]),
                        legend=alt.Legend(title=None, labelFontSize=14, orient="top")),
        tooltip=["set", "tür", alt.Tooltip("etiket", title="kayıt")],
    ).properties(height=300), width="stretch")
    st.markdown('<span class="k-tag ok">Saldırı oranı üç sette de ≈ %4,8 → dağılım korundu</span>'
                '<span class="k-tag bad">5M: zaman kaydırma + ±%1 gürültü · is_synthetic = 1</span>',
                unsafe_allow_html=True)
    st.markdown('<div class="k-note" style="margin-top:8px"><b>Sınırlama:</b> 5M seti sistemin '
                '<b>ölçeklenebilirliğini</b> (süre, bellek) ölçmek içindir; modelin yeni saldırıları '
                'tanıyıp tanımadığını ölçmek için değil.</div>', unsafe_allow_html=True)
    st.write("")
    st.markdown("#### Canlı: seti aç ve say")
    yollar = {"100k": "unsw_100k", "1M": "unsw_1m", "5M (sentetik)": "unsw_5m_SENTETIK"}
    secim = st.radio("Set", list(yollar), horizontal=True, label_visibility="collapsed", key="k_set")
    yol = proje / "data" / "samples" / yollar[secim]
    if not yol.exists():
        _yok(f"data/samples/{yollar[secim]}")
    elif st.button("▶  Oku", type="primary", key="k_oku"):
        import pyarrow.dataset as ds
        t0 = time.perf_counter()
        d = ds.dataset(str(yol), format="parquet")
        tbl = d.to_table(columns=["is_synthetic", "label"])
        sure = time.perf_counter() - t0
        df = tbl.to_pandas()
        c = st.columns(4)
        with c[0]: _kart("Satır", _n(len(df)), "toplam kayıt")
        with c[1]: _kart("Gerçek", _n((df.is_synthetic == 0).sum()), "is_synthetic = 0", "g")
        with c[2]: _kart("Sentetik", _n(df.is_synthetic.sum()), "is_synthetic = 1", "r")
        with c[3]: _kart("Okuma süresi", f"{_d(sure, 2)} sn", "Parquet")
        st.dataframe(d.head(5, columns=["srcip", "dstip", "proto", "stime", "attack_cat", "label", "is_synthetic"]).to_pandas(),
                     hide_index=True, width="stretch")
    _kod(KOD_BOYUT)


def adim_ozellik(res: Path, proje: Path):
    _baslik("Tek satır masum görünür, davranış ele verir",
            "Her IP için 1 dakikalık pencerede yeni sütunlar ürettik")
    oz = _csv(res / "ozellik_sinif_ortalamalari.csv")
    tablo = _csv(res / "ozellik_tablosu.csv")
    if oz is None:
        return _yok("ozellik_sinif_ortalamalari.csv")
    _serit("Tek bir bağlantı kaydı zararsız görünebilir. Saldırı çoğu zaman <b>davranışta</b> görülür: "
           "kısa sürede çok bağlantı, tek yönlü trafik.",
           "Her kaynak IP için <b>1 dakikalık pencerede</b> bağlantı ve farklı port sayısını hesapladım, "
           "satır bazında bayt oranlarını ekledim.",
           f"<b>{len(tablo) if tablo is not None else 10}</b> yeni özellik. Aşağıda her birinin saldırı "
           "türlerinde Normal'den ne kadar ayrıştığı görülüyor.")
    secenek = {
        "byte_orani  (gönderilen / alınan bayt)": "byte_orani",
        "src_baglanti_1dk  (IP'nin 1 dakikadaki bağlantı sayısı)": "src_baglanti_1dk",
        "paket_basi_byte  (paket başına bayt)": "paket_basi_byte",
        "src_farkli_port_1dk  (1 dakikada farklı port)": "src_farkli_port_1dk",
    }
    secim = st.radio("Özellik", list(secenek), horizontal=True, label_visibility="collapsed", key="k_oz")
    kol = secenek[secim]
    nrm = float(oz.loc[oz.attack_cat == "Normal", kol].iloc[0])
    oz = oz.assign(normale_gore=(oz[kol] / nrm).round(1))
    oz["etiket"] = oz[kol].map(lambda v: _d(v))
    c1, c2 = st.columns([3, 1.2])
    with c1:
        ymax = float(oz[kol].max())
        g = alt.Chart(oz).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("attack_cat:N", sort="-y", title=None,
                    axis=alt.Axis(labelAngle=-30, labelFontSize=13, labelOverlap=False)),
            y=alt.Y(f"{kol}:Q", title=f"ortalama {kol}", scale=alt.Scale(domain=[0, ymax * 1.15]),
                    axis=alt.Axis(labelFontSize=12, titleFontSize=13)),
            color=alt.condition(alt.datum.attack_cat == "Normal", alt.value(YESIL), alt.value(KIRMIZI)),
            tooltip=[alt.Tooltip("attack_cat", title="sınıf"), alt.Tooltip("etiket", title="ortalama"),
                     alt.Tooltip("normale_gore", title="Normal'in kaç katı"), alt.Tooltip("n", title="kayıt", format=",")],
        ).properties(height=360)
        st.altair_chart(g + g.mark_text(dy=-8, fontSize=12, fontWeight="bold").encode(text="etiket:N"),
                        width="stretch")
    with c2:
        if tablo is not None:
            t = tablo[tablo["ozellik"].str.strip() == kol]
            if not t.empty:
                r = t.iloc[0]
                neden = str(r["neden"]).replace("**", "")
                st.markdown(f'<div class="k-note"><b>{kol}</b><br><span style="color:#4B5563">'
                            f'Tanım: {r["tanim"]}</span><br><br><b>Neden?</b> {neden}</div>',
                            unsafe_allow_html=True)
                st.write("")
        saldiri = oz[oz.attack_cat != "Normal"]
        enb = saldiri.loc[saldiri[kol].idxmax()]
        _kart("Normal ortalaması", _d(nrm), "yeşil çubuk", "g")
        st.write("")
        _kart("En yüksek saldırı türü", f"{enb.attack_cat}",
              f"{_d(enb[kol])} · Normal'in {_d(enb[kol] / nrm)} katı", "r")
    saldiri_ustte = int((saldiri[kol] > nrm).sum())
    if saldiri_ustte == len(saldiri):
        st.markdown(f'<div class="k-win">9 saldırı türünün hepsinde Normal\'den yüksek → '
                    f'<code>{kol}</code> saldırıyı ayırt etmeye yardım eden bir özellik</div>', unsafe_allow_html=True)
    elif saldiri_ustte == 0:
        st.markdown(f'<div class="k-note"><b>Bulgu:</b> bu veri setinde <code>{kol}</code> ortalaması '
                    f'Normal trafikte saldırılardan yüksek çıktı. Yani tek başına ortalamaya bakınca saldırıyı '
                    f'ayırmıyor; model bunu diğer özelliklerle birlikte kullanacak.</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="k-note">9 saldırı türünün <b>{saldiri_ustte}</b> tanesinde ortalama '
                    f'Normal\'den yüksek.</div>', unsafe_allow_html=True)
    if tablo is not None:
        with st.expander(f"Tüm yeni özellikler ({len(tablo)}) · tanım ve neden"):
            st.dataframe(tablo.assign(neden=tablo["neden"].str.replace("**", "", regex=False))
                         .rename(columns={"ozellik": "özellik", "kaynak_sutunlar": "kaynak sütunlar",
                                          "tanim": "tanım"}),
                         hide_index=True, width="stretch")
    st.write("")
    st.markdown("#### Canlı: gerçek kayıtlara bak")
    yol = proje / "data" / "parquet" / "unsw_nb15_features"
    if not yol.exists():
        _yok("data/parquet/unsw_nb15_features")
    else:
        sinif = st.selectbox("Saldırı türü", [s for s in SINIF_SIRASI if s != "Normal"], index=6, key="k_sinif")
        if st.button("▶  Normal ve saldırı kayıtlarını getir", type="primary", key="k_getir"):
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Normal**")
                st.dataframe(_ornek_satirlar(str(yol), "Normal"), hide_index=True, width="stretch")
            with c2:
                st.markdown(f"**{sinif}**")
                st.dataframe(_ornek_satirlar(str(yol), sinif), hide_index=True, width="stretch")
    _kod(KOD_OZELLIK)


def adim_ozet(res: Path):
    _baslik("Özet: ham logdan ekibin kullandığı veriye",
            "Benim bölümümün çıktıları ve araştırma sorusuna katkısı")
    kal = _csv(res / "kalite_once_sonra.csv", index_col=0)
    dag = _csv(res / "sinif_dagilimi.csv")
    fmt = _csv(res / "csv_vs_parquet.csv", index_col=0)
    b = _csv(res / "veri_boyutlari.csv")
    olc = _csv(res / "kubra_olcumler.csv")
    tablo = _csv(res / "ozellik_tablosu.csv")

    c = st.columns(4)
    if kal is not None:
        with c[0]: _kart("Silinen tekrar", _n(kal.loc["tekrar_eden_satir", "once"]),
                         f"→ {_n(kal.loc['satir', 'sonra'])} temiz satır", "r")
    if dag is not None:
        nrm = dag.loc[dag.attack_cat == "Normal", "count"].sum()
        with c[1]: _kart("Saldırı oranı", f"%{_d(100 * (1 - nrm / dag['count'].sum()))}", "sınıf dengesizliği", "r")
    if fmt is not None:
        with c[2]: _kart("Parquet", f"{_d(fmt.loc['CSV','disk_mb'] / fmt.loc['Parquet','disk_mb'])} kat küçük",
                         "CSV'ye göre disk", "g")
    with c[3]: _kart("Yeni özellik", f"{len(tablo) if tablo is not None else 10}", "IP · port · zaman · bayt", "g")
    st.write("")

    st.markdown("#### Ekibe teslim ettiğim veri")
    teslim = []
    if fmt is not None:
        teslim.append(("Temiz veri · Parquet", "data/parquet/unsw_nb15_clean", fmt.loc["Parquet", "disk_mb"], "Burhan · format kıyası"))
        teslim.append(("Temiz veri · CSV", "data/csv/unsw_nb15_clean_csv", fmt.loc["CSV", "disk_mb"], "Burhan · format kıyası"))
    if olc is not None:
        oz = olc.loc[olc.adim == "ozellik_parquet_yazma", "disk_mb"]
        if not oz.empty:
            teslim.append(("Özellikli tam veri · Parquet", "data/parquet/unsw_nb15_features", oz.iloc[0], "Fetih · Spark analizi"))
    if b is not None:
        for _, r in b.iterrows():
            teslim.append((f"Deney seti · {r['set'].replace('_SENTETIK', ' (sentetik)')}", r["klasor"], r["disk_mb"],
                           "Ali · model · Burhan · ölçek"))
    govde = "".join(f'<tr><td><b>{ad}</b></td><td class="how"><code>{yol}</code></td>'
                    f'<td class="num">{_d(mb)} MB</td><td class="how">{kim}</td></tr>'
                    for ad, yol, mb, kim in teslim)
    st.markdown('<table class="k-tbl"><tr><th>Çıktı</th><th>Klasör</th><th style="text-align:right">Boyut</th>'
                '<th>Kim kullanıyor</th></tr>' + govde + '</table>', unsafe_allow_html=True)
    st.write("")

    st.markdown("#### Araştırma sorusu: *hız mı, doğruluk mu?*  Benim bölümümün katkısı")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="k-s yontem" style="height:100%"><div class="h">HIZ İÇİN</div>'
                    'Parquet ile veri diskte daha az yer kaplıyor ve sorgu yalnız gereken sütunları okuyor. '
                    'Açık şema, <code>inferSchema</code>\'nın fazladan taramasını ortadan kaldırıyor.</div>',
                    unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="k-s sonuc" style="height:100%"><div class="h">DOĞRULUK İÇİN</div>'
                    'Tekrarlar silinmeseydi sınıf dağılımı ve model başarısı yapay olarak şişerdi. '
                    'Sınıf dengesizliği, modelin accuracy yerine Precision / Recall / F1 ile ölçülmesi gerektiğini gösteriyor.</div>',
                    unsafe_allow_html=True)
    st.write("")
    st.markdown('<div class="k-note"><b>Kaynakça (APA):</b> Moustafa, N., &amp; Slay, J. (2015). UNSW-NB15: A comprehensive '
                'data set for network intrusion detection systems. <i>MilCIS</i>, IEEE. · Moustafa, N., &amp; Slay, J. (2016). '
                'The evaluation of Network Anomaly Detection Systems: Statistical analysis of the UNSW-NB15 dataset and the '
                'comparison with the KDD99 dataset. <i>Information Security Journal: A Global Perspective, 25</i>(1–3), 18–31. '
                '· Apache Software Foundation. <i>Apache Spark Documentation</i>.</div>', unsafe_allow_html=True)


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
    st.dataframe(f, width="stretch", hide_index=True, height=520)


# ---------------------------------------------------------------- giris
def render(proje: Path):
    res, raw = proje / "docs" / "results", proje / "data" / "raw"
    st.markdown(CSS, unsafe_allow_html=True)

    if st.session_state.get("k_adim") not in ADIMLAR:
        st.session_state["k_adim"] = ADIMLAR[0]
    secim = st.segmented_control("Adım", ADIMLAR, key="k_adim", label_visibility="collapsed")
    if secim is None:
        secim = ADIMLAR[0]
    i = ADIMLAR.index(secim)
    numarali = len(ADIMLAR) - 1  # "Ek" sayilmaz
    ust = (f"ADIM {i + 1} / {numarali} · {secim.split('·', 1)[1].strip().upper()}"
           if i < numarali else "EK")
    st.markdown(f'<div class="k-eyebrow">{ust}</div>', unsafe_allow_html=True)

    if i == 0: adim_problem(res)
    elif i == 1: adim_ham(raw)
    elif i == 2: adim_temizlik(res, raw)
    elif i == 3: adim_dagilim(res)
    elif i == 4: adim_format(res, proje)
    elif i == 5: adim_boyut(res, proje)
    elif i == 6: adim_ozellik(res, proje)
    elif i == 7: adim_ozet(res)
    else: adim_sozluk(raw, proje)

    st.write("")
    c1, c2, c3 = st.columns([1, 4, 1])

    def _git(d):
        st.session_state["k_adim"] = ADIMLAR[max(0, min(len(ADIMLAR) - 1, i + d))]

    c1.button("◀  Önceki", on_click=_git, args=(-1,), disabled=i == 0, width="stretch", key="k_onceki")
    if i + 1 < len(ADIMLAR):
        c2.markdown(f'<div style="text-align:center;color:#6B7280;font-size:.9rem;padding-top:.5rem">'
                    f'Sıradaki: <b>{ADIMLAR[i + 1]}</b></div>', unsafe_allow_html=True)
    c3.button("Sonraki  ▶", on_click=_git, args=(1,), disabled=i == len(ADIMLAR) - 1, width="stretch", key="k_sonraki")

    st.markdown('<div class="footer-bar"><span>Bölüm 1 · Veri ve Özellik Mühendisliği · UNSW-NB15</span>'
                '<span><b>233311053 — Kübra Uzun</b></span></div>', unsafe_allow_html=True)

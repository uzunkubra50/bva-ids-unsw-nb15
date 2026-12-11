"""Bolum 1: Veri ve Ozellik Muhendisligi — Kubra Uzun (233311053).

Sunum modu (~5 dk): 8 adim + ek. Her adim ayni iskeleti izler:
    VERI HAZIRLAMA > Adim n / 8 > ad
    baslik
    SAYILARLA SONUC: KPI kartlari (adimin ana sonucu yesil kartta)
    sol: SORUN | NE YAPTIM + ana gorsel karti    sag: veri hatti adim listesi, NEDEN? karti, Spark kodu
Klavye: <- / -> (sunum kumandasinin PageUp / PageDown tuslari da) adim degistirir.
Tum sayilar docs/results/*.csv (notebook ciktilari) ve data/ altindaki gercek dosyalardan
hesaplanir; hesaplanamayan sayi tahmin edilmez, "henüz hesaplanmadı" yazilir.
"""
from pathlib import Path
import html
import random
import re
import threading
import time

import altair as alt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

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
VURGU, GRI, ACIK = "#2E6F40", "#9CA3AF", "#E5E7EB"   # tek vurgu rengi: tema yesili
KRITIK = ["srcip", "sport", "dstip", "dsport", "proto", "state", "dur", "label"]
KOL_SINIF = {"srcip": "ip", "dstip": "ip", "sport": "port", "dsport": "port", "label": "etiket"}
KOL_TR = {"srcip": "kaynak IP", "sport": "kaynak port", "dstip": "hedef IP", "dsport": "hedef port",
          "proto": "protokol", "state": "bağlantı durumu", "dur": "süre (sn)", "label": "saldırı mı?"}
SINIF_TR = {
    "Normal": ("Normal trafik", "Saldırı değil."),
    "Exploits": ("Açık istismarı", "Bilinen bir yazılım açığını kullanır."),
    "Generic": ("Genel şifre saldırısı", "Şifreleme yöntemine, anahtarı bilmeden saldırır."),
    "Fuzzers": ("Rastgele veri deneme", "Bozuk veya rastgele veri gönderip açık arar."),
    "Reconnaissance": ("Keşif", "Saldırmadan önce hangi kapıların açık olduğunu öğrenir."),
    "DoS": ("Hizmet engelleme", "Sunucuyu istek yağmuruna tutup çalışamaz hale getirir."),
    "Analysis": ("Analiz saldırıları", "Port tarama, web ve spam yoluyla sistemi kurcalar."),
    "Backdoors": ("Arka kapı", "Sisteme sonradan gizlice girmek için açık bir kapı bırakır."),
    "Shellcode": ("Zararlı kod", "Açıktan içeri küçük bir komut kodu sokar."),
    "Worms": ("Solucan", "Kendini kopyalayıp başka bilgisayarlara yayılır."),
}
# ozellik -> (Turkce ad, nasil hesaplandi, neye bakiyor); secenek sirasi grafikteki dugmelerle ayni
OZELLIK_TR = {
    "byte_orani": ("Giden / gelen oranı", "gönderilen bayt / (alınan bayt + 1)",
                   "Yüksekse: çok gönderilmiş, az cevap alınmış."),
    "src_baglanti_1dk": ("Dakikadaki bağlantı sayısı", "aynı kaynak IP'nin 1 dakikadaki bağlantıları",
                         "Yüksekse: kısa sürede istek yağmuru (DoS işareti)."),
    "paket_basi_byte": ("Ortalama paket büyüklüğü", "toplam bayt / toplam paket",
                        "Alışılmadık küçük ya da büyük paketleri gösterir."),
    "src_farkli_port_1dk": ("Dakikada denenen farklı port", "aynı kaynak IP'nin 1 dakikada gittiği farklı hedef port",
                            "Port taraması ölçüsü; bu veride Normal ort. 58,1, saldırılar 8,7–9,8."),
}
YOK = "henüz hesaplanmadı"
# Vega eksen etiketlerinde Turkce binlik ayraci (1.959.771)
TR_EKSEN = "replace(format(datum.value, ',d'), regexp(',', 'g'), '.')"

CSS = """
<style>
/* ---- sunum zemini: beyaz arka plan, siyah yazi, tek vurgu rengi ---- */
.stApp { background:#FFFFFF !important; }
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"] { display:none !important; }
.block-container { padding-top: 3.2rem !important; padding-bottom: 1rem !important;
                   padding-left: 2.2rem !important; padding-right: 2.2rem !important; }
.bva-topbar { margin-bottom: 6px !important; padding: 8px 18px !important; }
.footer-bar { margin-top: .5rem !important; font-size: 16px !important; }

/* projeksiyon: govde en az 20px */
.stMain [data-testid="stMarkdownContainer"] p,
.stMain [data-testid="stMarkdownContainer"] li { font-size: 20px; }
.stMain [data-testid="stExpander"] summary p,
.stMain .stTabs [data-baseweb="tab"] p { font-size: 20px !important; }
.stMain .stButton button p { font-size: 20px; }
.stMain [data-testid="stButtonGroup"] button p { font-size: 18px !important; }
.stMain .stTabs [data-baseweb="tab-list"] { gap: 18px; }

/* ust bolum: yol (breadcrumb) + baslik */
.k-crumb { font-size:16px; font-weight:600; color:#6B7280; margin:4px 0 4px 0; }
.k-crumb b { color:#2E6F40; font-weight:800; letter-spacing:.04em; }
.k-crumb span { margin:0 8px; color:#D1D5DB; }
.k-hero { font-size: 38px; font-weight: 800; color:#111827; margin: 0; line-height:1.18; }

/* kartlar: beyaz, ince kenar, yumusak golge */
.k-kart, [class*="st-key-k_kart"] { background:#FFFFFF; border:1px solid #E5E7EB !important; border-radius:16px !important;
          box-shadow:0 1px 3px rgba(16,24,40,.06); }
[class*="st-key-k_kart"] { padding:16px 20px !important; }

/* SORUN | NE YAPTIM */
.k-sys { display:grid; grid-template-columns: 1fr 1fr; gap:14px; margin-bottom:6px; }
.k-s { display:flex; gap:14px; align-items:flex-start; background:#FFFFFF; border:1px solid #E5E7EB;
       border-radius:16px; padding:14px 18px; font-size:20px; color:#111827; line-height:1.4; }
.k-s .ic { flex:0 0 34px; height:34px; border-radius:50%; display:flex; align-items:center; justify-content:center;
           font-weight:800; font-size:19px; background:#F3F4F6; color:#111827; }
.k-s .h { font-size:15px; font-weight:800; letter-spacing:.08em; margin-bottom:2px; color:#4B5563; }
.k-s.s2 { background:#F0FDF4; border-color:#B7E1C1; }
.k-s.s2 .ic { background:#2E6F40; color:#FFFFFF; } .k-s.s2 .h { color:#2E6F40; }
.k-s code, .k-neden code, .k-tbl code { font-size:.86em; color:#111827; background:#F3F4F6; }

/* NEDEN? karti */
.k-neden { background:#FFFFFF; border:1px solid #E5E7EB; border-radius:16px; padding:16px 20px; margin-bottom:6px;
           box-shadow:0 1px 3px rgba(16,24,40,.06); font-size:20px; line-height:1.45; color:#111827; }
.k-neden .h { display:flex; align-items:center; gap:10px; font-size:15px; font-weight:800; letter-spacing:.08em; color:#2E6F40; }
.k-neden .h i { font-style:normal; width:28px; height:28px; border-radius:50%; background:#2E6F40; color:#FFF;
                display:flex; align-items:center; justify-content:center; font-size:17px; letter-spacing:0; }
.k-neden .q { font-weight:800; margin:8px 0 4px 0; }

/* SAYILARLA SONUC: KPI kartlari */
.k-nums { margin:18px 0 10px 0; }
.k-nums .h { font-size:15px; font-weight:800; letter-spacing:.08em; color:#111827; margin:0 0 8px 0; }
.k-nums .h span { font-weight:500; letter-spacing:0; color:#9CA3AF; margin-left:10px; font-size:15px; }
.k-nums .g { display:grid; gap:14px; }
.k-nums .c { background:#FFFFFF; border:1px solid #E5E7EB; border-radius:16px; padding:14px 18px; min-width:0;
             box-shadow:0 1px 3px rgba(16,24,40,.06); }
.k-nums .c.on { background:#F0FDF4; border:1.5px solid #2E6F40; }
.k-nums .l { font-size:18px; font-weight:600; color:#4B5563; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.k-nums .v { font-size:clamp(24px, 1.9vw, 34px); font-weight:800; color:#111827; line-height:1.2; white-space:nowrap;
             margin-top:4px; }
.k-nums .c.on .v { color:#14532D; }
.k-nums .v.yok { font-size:18px; font-weight:600; color:#9CA3AF; font-style:italic; padding-top:8px; }
.k-nums .s { font-size:16px; color:#6B7280; line-height:1.35; overflow-wrap:anywhere; margin-top:2px; }

/* sag panel: veri hatti adimlari (ilerleme) */
.k-rail { background:#FFFFFF; border:1px solid #E5E7EB; border-radius:16px; padding:14px 14px 10px 14px;
          box-shadow:0 1px 3px rgba(16,24,40,.06); }
.k-rail .hd { display:flex; justify-content:space-between; align-items:baseline; font-size:19px; font-weight:800;
              color:#111827; padding:0 4px; }
.k-rail .hd b { font-size:16px; color:#2E6F40; background:#F0FDF4; border-radius:999px; padding:2px 10px; }
.k-rail .bar { height:7px; border-radius:4px; background:#E5E7EB; margin:10px 4px 10px 4px; overflow:hidden; }
.k-rail .bar i { display:block; height:100%; background:#2E6F40; border-radius:4px; }
.k-rail .r { display:flex; align-items:center; gap:12px; padding:5px 10px; border-radius:10px; font-size:18px;
             color:#111827; border:1px solid transparent; margin-bottom:3px; }
.k-rail .r .ic { flex:0 0 24px; height:24px; border-radius:50%; border:2px solid #D1D5DB; display:flex;
                 align-items:center; justify-content:center; font-size:14px; font-weight:800; box-sizing:border-box; }
.k-rail .r .ad { flex:1; min-width:0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.k-rail .r .t { font-size:16px; color:#6B7280; font-variant-numeric:tabular-nums; white-space:nowrap; }
.k-rail .r.bitti .ic { background:#2E6F40; border-color:#2E6F40; color:#FFFFFF; }
.k-rail .r.bitti .ad { color:#4B5563; }
.k-rail .r.simdi { background:#F0FDF4; border-color:#2E6F40; font-weight:800; }
.k-rail .r.simdi .ic { border-color:#2E6F40; border-width:3px; border-top-color:#B7E1C1; }
.k-rail .r.sonra { color:#9CA3AF; } .k-rail .r.sonra .t { color:#C4C8CF; }
.k-rail .ft { font-size:14px; color:#9CA3AF; padding:6px 6px 0 6px; border-top:1px solid #F3F4F6; margin-top:6px; }

.k-flow { display:flex; align-items:stretch; gap:6px; }
.k-flow .ar { align-self:center; color:#9CA3AF; font-weight:700; font-size:20px; }
.k-node { flex:1 1 0; min-width:0; background:#FFFFFF; border:1.5px solid #2E6F40; border-radius:10px;
          padding:8px 6px; font-weight:800; font-size:19px; text-align:center; line-height:1.2; }
.k-node .n { display:block; font-size:13px; font-weight:800; color:#2E6F40; letter-spacing:.06em; }
.k-node .d { display:block; font-weight:500; font-size:16px; color:#4B5563; margin-top:3px; }
.k-node.gray { border-color:#D1D5DB; } .k-node.gray .n { color:#6B7280; }
.k-ekip { display:grid; grid-template-columns: repeat(3, 1fr); gap:12px; }
.k-ekip div { border:1px solid #E5E7EB; border-radius:12px; padding:10px 14px; font-size:20px; line-height:1.3; }
.k-ekip b { display:block; font-size:16px; color:#2E6F40; letter-spacing:.04em; }
.k-alt { font-size:20px; font-weight:800; color:#111827; margin:4px 0 2px 0; }

/* ham log: metin + 8 sutunluk tablo, baslik animasyonu */
.k-log { border:1px solid #E5E7EB; border-radius:12px; overflow:hidden; margin-bottom:12px; }
.k-log .lh { display:flex; justify-content:space-between; font-size:16px; font-weight:700; color:#374151;
             background:#F9FAFB; border-bottom:1px solid #E5E7EB; padding:8px 14px; }
.k-log .lh span { font-weight:500; color:#9CA3AF; }
.k-raw { font-family:ui-monospace,Consolas,monospace; font-size:17px; line-height:1.55; white-space:pre-wrap;
         word-break:break-all; background:#FFFFFF; padding:10px 14px; }
.k-raw b { color:#9CA3AF; font-weight:600; }
.k-cap { font-size:16px; color:#6B7280; margin:0 0 2px 0; }
.k-not { font-size:20px; color:#374151; margin:6px 0 6px 0; }
.k-hesap { font-size:17px; color:#6B7280; }
.k-yaris { display:grid; grid-template-columns:max-content 1fr max-content; gap:14px 16px; align-items:center;
           margin:10px 0 6px 0; }
.k-yaris .ad { font-size:20px; font-weight:700; color:#111827; }
.k-yaris .iz { position:relative; height:40px; background:#F3F4F6; border-radius:8px; overflow:hidden; }
.k-yaris .dolu { height:100%; border-radius:8px; background-size:34px 34px;
                 background-image:linear-gradient(45deg, rgba(255,255,255,.22) 25%, transparent 25%, transparent 50%,
                 rgba(255,255,255,.22) 50%, rgba(255,255,255,.22) 75%, transparent 75%, transparent); }
@keyframes k-akis { from { background-position:0 0; } to { background-position:34px 0; } }
.k-yaris .rozet { position:absolute; right:10px; top:6px; font-size:17px; font-weight:700; color:#FFFFFF;
                  background:#111827; border-radius:999px; padding:1px 12px; line-height:26px; }
.k-yaris .sn { font-size:20px; font-weight:700; color:#111827; text-align:right; white-space:nowrap; }
.k-soyle { border:2px solid #2E6F40; background:#F0FDF4; border-radius:12px; padding:12px 18px; font-size:20px;
           line-height:1.45; color:#111827; margin-top:8px; }
.k-soyle > div { margin:3px 0; }
.k-alt2 { font-size:20px; font-weight:700; color:#111827; margin:14px 0 6px 0; }
.k-kod { display:block; font-family:ui-monospace,Consolas,monospace; font-size:13px; color:#9CA3AF; }
.k-ham { width:100%; max-width:100%; border-collapse:collapse; font-family:ui-monospace,Consolas,monospace;
         font-size:clamp(12px, 0.95vw, 18px); }
.k-ham th { text-align:left; vertical-align:top; padding:5px 0.4vw; border-bottom:2px solid #111827; font-weight:700; }
.k-ham td { padding:4px 0.4vw; border-bottom:1px solid #F3F4F6; overflow-wrap:anywhere; color:#111827; }
.k-ham .st { display:grid; } .k-ham .st > span { grid-area:1 / 1; }
.k-ham .no0 { color:#9CA3AF; }
.k-ham .tr { font-family:"Source Sans Pro","Source Sans 3",sans-serif; font-size:clamp(11px, 0.7vw, 13px); font-weight:500; color:#6B7280;
            line-height:1.25; margin-top:2px; opacity:0; animation:k-gir .5s ease forwards; animation-delay:calc(var(--d) + .25s); }
.k-ham .no { color:#9CA3AF; animation:k-cik .35s ease forwards; animation-delay:var(--d); }
.k-ham .ad { opacity:0; padding:0 0.3vw; border-radius:6px; animation:k-gir .5s ease forwards;
             animation-delay:calc(var(--d) + .25s); justify-self:start; }
.k-ham .ad.dz { color:#111827; background:#F3F4F6; }
.k-ham .ad.ip { color:#1D4ED8; background:#DBEAFE; }
.k-ham .ad.port { color:#15803D; background:#DCFCE7; }
.k-ham .ad.etiket { color:#B91C1C; background:#FEE2E2; }
.k-ham td.ip { color:#1D4ED8; } .k-ham td.port { color:#15803D; } .k-ham td.etiket { color:#B91C1C; font-weight:700; }
@keyframes k-cik { to { opacity:0; transform:translateY(-10px); } }
@keyframes k-gir { from { opacity:0; transform:translateY(10px) scale(.9); } to { opacity:1; transform:none; } }
.k-lej { font-size:17px; color:#374151; margin-top:4px; }
.k-lej span { display:inline-block; width:12px; height:12px; border-radius:3px; margin:0 5px 0 14px; vertical-align:-1px; }

/* tablolar */
.k-tbl { width:100%; border-collapse:collapse; font-size:20px; }
.k-tbl th { text-align:left; padding:6px 12px; font-size:16px; color:#4B5563; font-weight:700; border-bottom:2px solid #111827; }
.k-tbl td { padding:6px 12px; border-bottom:1px solid #F3F4F6; color:#111827; }
.k-tbl td.num { text-align:right; font-variant-numeric: tabular-nums; white-space:nowrap; }
.k-tbl td.g { color:#2E6F40; font-weight:800; } .k-tbl td.b { font-weight:800; }
.k-tbl td.how { color:#374151; font-size:18px; line-height:1.35; }
.k-tbl.kal td:first-child { width:33%; }
.k-tbl td .alt { display:block; font-size:15px; color:#6B7280; line-height:1.3; }
.k-tbl.k-yeni th, .k-tbl.k-yeni td { font-size:16px; vertical-align:top; line-height:1.35; }
.k-tbl td.r { color:#B42318; font-weight:800; }

/* CSV satir / Parquet sutun cizimi */
@property --k-n { syntax:"<integer>"; initial-value:0; inherits:false; }
.k-soru { font-size:20px; color:#111827; margin:2px 0 10px 0; }
.k-iki { display:grid; grid-template-columns:1fr 1fr; gap:14px; }
.k-grid { display:grid; gap:4px; margin:4px 0 10px 0; }
.k-grid div { height:18px; border-radius:4px; background:#F3F4F6; }
.k-grid div.atla { background:#FFFFFF; box-shadow:inset 0 0 0 1px #E5E7EB; }
.k-kolad { display:grid; gap:4px; margin-top:8px; }
.k-kolad span { justify-self:center; white-space:nowrap; font:700 13px ui-monospace,Consolas,monospace; color:#2E6F40; }
.k-fmt { border:1px solid #E5E7EB; border-radius:14px; padding:12px 16px; min-width:0; }
.k-fmt .t { font-weight:800; font-size:21px; }
.k-fmt .s { font-size:18px; color:#374151; line-height:1.4; margin-top:8px; }
.k-durum { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:6px; min-height:34px; }
.k-durum .say { font-size:20px; color:#111827; font-variant-numeric:tabular-nums; }
.k-durum .say b { font-size:26px; counter-reset:kn var(--k-n); }
.k-durum .say b::after { content:counter(kn); }
.k-durum .rz { font-size:17px; font-weight:700; border-radius:999px; padding:3px 12px; opacity:0; }
.k-durum .rz.csv { background:#E5E7EB; color:#111827; }
.k-durum .rz.pq { background:#2E6F40; color:#FFFFFF; }

.k-soz { max-height:520px; overflow-y:auto; border:1px solid #E5E7EB; border-radius:12px; }
.k-soz table { width:100%; border-collapse:collapse; margin:0; }
.k-soz th { position:sticky; top:0; background:#F3F4F6; text-align:left; font-size:17px; padding:8px 10px; border:0; }
.k-soz td { font-size:18px; line-height:1.35; padding:7px 10px; border:0; border-top:1px solid #E5E7EB; vertical-align:top; }
.k-soz td.no { color:#6B7280; }
.k-soz td.ad { font:700 16px ui-monospace,Consolas,monospace; color:#2E6F40; white-space:nowrap; }
.k-soz td.tip { color:#6B7280; font-size:16px; white-space:nowrap; }
/* grafik girisi: cubuklar sifirdan buyur (clip-path, Vega'nin konum transform'una dokunmaz), etiketler sonra */
@keyframes k-gdikey { from { clip-path:inset(100% 0 0 0); } to { clip-path:inset(0 0 0 0); } }
@keyframes k-gyatay { from { clip-path:inset(0 100% 0 0); } to { clip-path:inset(0 0 0 0); } }
@keyframes k-gyazi { from { opacity:0; } to { opacity:1; } }
[class*="st-key-k_grd_"] g.mark-rect.role-mark path { animation:k-gdikey .9s cubic-bezier(.2,.8,.2,1) both; }
[class*="st-key-k_gry_"] g.mark-rect.role-mark path { animation:k-gyatay 1s cubic-bezier(.2,.8,.2,1) both; }
[class*="st-key-k_gr"] g.mark-text.role-mark text { animation:k-gyazi .5s ease 1.1s both; }
[class*="st-key-k_gr"] g.mark-rect.role-mark path:nth-child(2) { animation-delay:0.07s; }
[class*="st-key-k_gr"] g.mark-rect.role-mark path:nth-child(3) { animation-delay:0.14s; }
[class*="st-key-k_gr"] g.mark-rect.role-mark path:nth-child(4) { animation-delay:0.21s; }
[class*="st-key-k_gr"] g.mark-rect.role-mark path:nth-child(5) { animation-delay:0.28s; }
[class*="st-key-k_gr"] g.mark-rect.role-mark path:nth-child(6) { animation-delay:0.35s; }
[class*="st-key-k_gr"] g.mark-rect.role-mark path:nth-child(7) { animation-delay:0.42s; }
[class*="st-key-k_gr"] g.mark-rect.role-mark path:nth-child(8) { animation-delay:0.49s; }
[class*="st-key-k_gr"] g.mark-rect.role-mark path:nth-child(9) { animation-delay:0.56s; }
[class*="st-key-k_gr"] g.mark-rect.role-mark path:nth-child(10) { animation-delay:0.63s; }
[class*="st-key-k_gr"] g.mark-rect.role-mark path:nth-child(11) { animation-delay:0.70s; }
[class*="st-key-k_gr"] g.mark-rect.role-mark path:nth-child(12) { animation-delay:0.77s; }
/* tekrar oynat dugmesi: sagda, kucuk */
[class*="st-key-k_tk_"] { align-items:flex-end; margin:-4px 0 -12px 0; }
[class*="st-key-k_tk_"] button { min-height:0; padding:0 4px; }
[class*="st-key-k_tk_"] button p { font-size:15px; color:#2E6F40; font-weight:600; }
/* veri hatti: kutudaki gercek sonuc */
.k-kim { display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:16px; margin:4px 0 12px 0; }
.k-kim .kart { background:#FFFFFF; border:1px solid #E5E7EB; border-radius:16px; padding:14px 18px; }
.k-kim .bl, .k-bs .bl { font-size:15px; font-weight:800; letter-spacing:.08em; color:#2E6F40; margin-bottom:6px; }
.k-kim .sat { display:grid; grid-template-columns:84px minmax(0, 1fr); gap:10px; padding:5px 0;
              border-top:1px solid #F3F4F6; font-size:20px; line-height:1.3; color:#111827; }
.k-kim .sat span { font-size:16px; color:#6B7280; padding-top:3px; }
.k-kim .alt { font-size:15px; color:#9CA3AF; margin-top:6px; }
.k-bs { background:#FFFFFF; border:1px solid #E5E7EB; border-radius:16px; padding:14px 18px; margin:0 0 6px 0; }
.k-bs .s { display:grid; grid-template-columns:72px minmax(0, 1fr); align-items:center; gap:12px; margin:8px 0; }
.k-bs .ad { font-size:18px; font-weight:700; color:#374151; }
.k-bs .iz { position:relative; height:40px; background:#F3F4F6; border-radius:8px; overflow:hidden; }
.k-bs .dolu { height:100%; border-radius:8px; display:flex; align-items:center; padding:0 14px; color:#FFFFFF;
              font-size:20px; font-weight:800; white-space:nowrap; overflow:hidden; }
.k-bs .fark { position:absolute; right:12px; top:0; line-height:40px; font-size:18px; font-weight:700; color:#6B7280; }
.k-bs .not { font-size:18px; color:#374151; margin-top:4px; }
.k-hat { display:grid; grid-template-columns:repeat(4, 1fr); gap:26px 28px; margin:4px 0 16px 0; }
.k-hat .k-node { position:relative; }
.k-hat .ok { position:absolute; font-weight:700; font-size:20px; line-height:20px; color:#D1D5DB; }
.k-hat .ok > span { display:inline-block; }
.k-hat .ok.sol { left:-24px; top:50%; margin-top:-10px; }
.k-hat .ok.ust { top:-24px; left:50%; margin-left:-10px; transform:rotate(90deg); }
.k-hat .ok.sag { right:-24px; top:50%; margin-top:-10px; transform:rotate(180deg); }
.k-node .v { display:block; font-size:15px; font-weight:800; color:#2E6F40; margin-top:6px; line-height:1.25;
             font-variant-numeric:tabular-nums; }
/* samanlikta igne */
.k-igne .bas { font-size:26px; font-weight:800; color:#111827; line-height:1.25; margin:0 0 4px 0; }
.k-igne .bas b { color:#2E6F40; font-variant-numeric:tabular-nums; }
.k-igne .ust { display:flex; flex-wrap:wrap; gap:4px 22px; font-size:17px; color:#4B5563; margin:0 0 10px 0;
               align-items:center; }
.k-igne .ust i { display:inline-block; width:13px; height:13px; border-radius:50%; margin-right:6px; vertical-align:-1px; }
.k-igne .iz { display:grid; grid-template-columns:repeat(50, 1fr); gap:3px; }
.k-igne .iz i { aspect-ratio:1; border-radius:50%; background:#D1D5DB; }
.k-igne .iz i.s { background:#2E6F40; }
.k-igne .ara { font-size:20px; font-weight:700; color:#111827; margin:16px 0 4px 0; }
.k-igne .tur { display:grid; grid-template-columns:190px minmax(0, 1fr) 130px; align-items:center; gap:12px;
               padding:6px 8px; border-top:1px solid #F3F4F6; border-radius:10px; cursor:default; }
.k-igne .tur:hover { background:#F0FDF4; }
.k-igne .tur .ad b { display:block; font-size:20px; line-height:1.15; color:#111827; }
.k-igne .tur .ad span { font-size:15px; color:#6B7280; }
.k-igne .tur .nk { display:flex; flex-wrap:wrap; gap:4px; }
.k-igne .tur .nk i { width:16px; height:16px; border-radius:50%; background:#2E6F40; }
.k-igne .tur .nk em { font-style:normal; font-size:16px; color:#9CA3AF; }
.k-igne .tur .say { text-align:right; font-size:20px; color:#111827; line-height:1.15; }
.k-igne .tur .say b { font-variant-numeric:tabular-nums; }
.k-igne .tur .say span { display:block; font-size:15px; color:#6B7280; }
.k-igne .tur.az .ad b, .k-igne .tur.az .say { color:#6B7280; }
.k-igne:has(.tur:hover) .iz i { filter:opacity(.25); }
.k-tag { display:inline-block; padding:3px 10px; border-radius:999px; font-size:18px; font-weight:700;
         margin:3px 5px 3px 0; background:#F3F4F6; color:#111827; font-family:ui-monospace,Consolas,monospace; }
.k-esle .ust { font-size:20px; line-height:1.4; color:#111827; margin:2px 0 10px 0; }
.k-esle code { font-family:ui-monospace,Consolas,monospace; }
.k-esle .ust code { font-size:18px; }
.k-esle .bas { display:grid; grid-template-columns:minmax(0,1fr) 34px 200px; gap:10px; font-size:16px; font-weight:700;
               color:#6B7280; padding:0 4px 4px 4px; }
.k-esle .sat { display:grid; grid-template-columns:minmax(0,1fr) 34px 200px; gap:10px; align-items:center;
               border-top:1px solid #E5E7EB; padding:8px 4px; }
.k-esle .ham { display:flex; flex-wrap:wrap; gap:6px; font-size:20px; }
.k-esle .y { display:inline-flex; flex-wrap:wrap; align-items:baseline; column-gap:8px; background:#F3F4F6; border-radius:10px;
             padding:4px 10px; }
.k-esle .y code { font-size:20px; font-weight:700; color:#111827; background:none; padding:0; white-space:nowrap; }
.k-esle .y b { font-size:18px; font-variant-numeric:tabular-nums; color:#374151; }
.k-esle .y em { font-style:normal; font-size:15px; color:#6B7280; white-space:nowrap; }
.k-esle .y em.d { color:#2E6F40; }
.k-esle .y.ok { background:#F0FDF4; }
.k-esle i.sp { display:inline-block; width:.62em; height:.95em; vertical-align:-.12em; margin:0 2px;
               border:2px dashed #374151; border-radius:3px; background:#FFFFFF; }
.k-esle i.bos { font-style:italic; color:#6B7280; }
.k-esle .ok { font-size:24px; font-weight:800; color:#2E6F40; text-align:center; }
.k-esle .tem b { display:block; font-size:21px; font-weight:800; color:#14532D; }
.k-esle .tem > span { font-size:16px; color:#6B7280; font-variant-numeric:tabular-nums; }
.k-esle .dogru .ham { font-size:20px; color:#374151; }
.k-esle .k-terim { border-bottom-width:2px; }
.k-esle .sat:hover { position:relative; z-index:20; }
.k-esle .tem .k-terim:hover::after { left:auto; right:0; }
.k-esle .tem .k-terim:hover::before { left:auto; right:14px; }
.k-esle .alt { font-size:16px; color:#6B7280; margin-top:8px; line-height:1.4; }
.k-win { background:#F0FDF4; border:2px solid #2E6F40; border-radius:12px; padding:8px 16px;
         font-size:21px; font-weight:800; color:#14532D; }
.k-note { background:#F9FAFB; border:1px solid #E5E7EB; border-radius:12px; padding:8px 16px;
          font-size:20px; color:#111827; line-height:1.4; }
.k-tanim { border:1px solid #E5E7EB; border-radius:12px; padding:10px 16px; font-size:20px; line-height:1.4; }
.k-sira { text-align:center; color:#6B7280; font-size:17px; }

/* terim aciklamasi: noktali alt cizgi, uzerine gelince tek cumlelik aciklama */
.k-terim { border-bottom:2px dotted #2E6F40; cursor:help; position:relative; }
.k-terim:hover::after { content:attr(data-tip); position:absolute; left:0; top:calc(100% + 8px); z-index:1000;
    width:max-content; max-width:380px; white-space:normal; background:#111827; color:#FFFFFF;
    font:500 17px/1.45 "Source Sans Pro", sans-serif; letter-spacing:0; text-transform:none; text-align:left;
    padding:10px 14px; border-radius:10px; box-shadow:0 8px 24px rgba(0,0,0,.18); }
.k-terim:hover::before { content:""; position:absolute; left:14px; top:calc(100% + 2px); z-index:1000;
    border:6px solid transparent; border-bottom-color:#111827; }

/* temizlik hunisi */
.k-huni { margin:4px 0 14px 0; }
.k-huni .b { margin:0 auto; height:58px; border-radius:12px; display:flex; align-items:center;
             justify-content:space-between; padding:0 22px; font-size:20px; font-weight:700; box-sizing:border-box;
             white-space:nowrap; overflow:hidden; }
.k-huni .b > span { font-weight:600; font-size:19px; }
.k-huni .b.ham { background:#E5E7EB; color:#111827; }
.k-huni .b.temiz { background:#2E6F40; color:#FFFFFF; }
.k-huni .ara { text-align:center; font-size:19px; color:#374151; padding:2px 0 8px 0; line-height:1.6; }
.k-huni .ara b { color:#111827; }
.k-huni .ara .ok { color:#2E6F40; font-weight:800; margin-right:6px; }
.k-huni .dok { position:relative; height:30px; }
.k-huni .dok i { position:absolute; top:0; width:9px; height:9px; border-radius:2px; background:#9CA3AF;
                 animation:k-dus .9s ease-in infinite; }
@keyframes k-dus { from { transform:translateY(0) rotate(0); opacity:1; } to { transform:translateY(30px) rotate(120deg); opacity:0; } }
.k-huni .son { text-align:center; font-size:18px; font-weight:700; color:#2E6F40; margin-top:4px; }
.k-sayac { display:inline-grid; font-variant-numeric:tabular-nums; }
.k-sayac > span { grid-area:1 / 1; text-align:right; }

/* 1 dakikalik pencere */
.k-pen { display:grid; grid-template-columns:3fr 1fr; gap:12px; }
.k-pen .kutu { border:2px dashed #D1D5DB; border-radius:14px; padding:10px; min-width:0; }
.k-pen .kutu.ana { border:2px solid #2E6F40; }
.k-pen .bl { font-size:18px; font-weight:800; color:#111827; margin-bottom:8px; }
.k-pen .cipler { display:grid; grid-template-columns:repeat(auto-fill, minmax(96px, 1fr)); gap:8px; min-height:118px;
                 align-content:start; }
.k-pen .cip { background:#F3F4F6; border-radius:10px; padding:6px 8px; text-align:center; font-size:17px; color:#374151; }
.k-pen .cip b { display:block; font-family:ui-monospace,Consolas,monospace; font-size:15px; color:#111827; }
.k-olc { display:grid; grid-template-columns:1fr 1fr; gap:12px; margin:12px 0 10px 0; }
.k-olc > div { border:1px solid #E5E7EB; border-radius:14px; padding:8px 14px; font-size:18px; color:#374151; }
.k-olc > div > span { display:block; font:700 14px ui-monospace,Consolas,monospace; color:#2E6F40; }
.k-olc > div > b { font-size:40px; color:#111827; margin-right:8px; }
.k-olc .pl { min-height:36px; }

/* 5M uretimi */
.k-adimlar { display:flex; flex-wrap:wrap; gap:8px; margin:2px 0 10px 0; }
.k-adimlar span { border-radius:999px; padding:4px 14px; font-size:18px; font-weight:700; }
.k-sent td { font-variant-numeric:tabular-nums; }
.k-sent tr.kop td { background:#F0FDF4; }
.k-sent .don { display:inline-grid; } .k-sent .don > span { grid-area:1 / 1; }
.k-sent .don .y { color:#2E6F40; font-weight:800; }
.k-bes { display:flex; height:44px; margin:12px 0 10px 0; background:#F9FAFB; border-radius:10px; overflow:hidden; }
.k-bes > div { display:flex; align-items:center; justify-content:center; white-space:nowrap; overflow:hidden;
               font-size:17px; font-weight:700; }
.k-bes .g { background:#2E6F40; color:#FFFFFF; } .k-bes .s { background:#D1D5DB; color:#111827; }
</style>
"""

# Klavye: <- / -> ve sunum kumandasi (PageUp / PageDown) Onceki / Sonraki dugmesine basar.
KLAVYE_JS = """
<script>
const P = window.parent;
if (!P.__kubraKlavye) {
  P.__kubraKlavye = true;
  P.document.addEventListener('keydown', function (e) {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    const t = e.target || {};
    const etiket = (t.tagName || '').toLowerCase();
    if (etiket === 'input' || etiket === 'textarea' || etiket === 'select' || t.isContentEditable) return;
    if (t.closest && t.closest('[role="radiogroup"],[role="tablist"],[role="slider"],[role="listbox"]')) return;
    let s = null;
    if (e.key === 'ArrowRight' || e.key === 'PageDown') s = '.st-key-k_sonraki button';
    if (e.key === 'ArrowLeft' || e.key === 'PageUp') s = '.st-key-k_onceki button';
    if (!s) return;
    const b = P.document.querySelector(s);
    if (b && !b.disabled) { e.preventDefault(); b.click(); }
  });
}
</script>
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

KOD_DOGRULAMA = '''# Dakika gruplu bölünme: aynı dakikanın kayıtları aynı tarafa düşer (sızıntı olmaz)
egitim_dakika = np.random.RandomState(tohum).rand(len(uniq)) < 0.7
tr_, te_ = egitim_dakika[inv], ~egitim_dakika[inv]
m = HistGradientBoostingClassifier(max_iter=100, early_stopping=False, random_state=42,
                                   categorical_features="from_dtype")
m.fit(df.loc[tr_, HAM + SATIR + PENCERE], y[tr_])      # karşılaştırma: yalnız HAM

# Spark ve pandas: aynı Parquet, aynı sorgu
s = sdf.groupBy("attack_cat").agg(F.avg("sbytes")).toPandas()
p = pdf.groupby("attack_cat")["sbytes"].mean()'''


# ---------------------------------------------------------------- bicim yardimcilari
def _n(x) -> str:
    """Tam sayi, Turkce binlik ayraci: 1959771 -> 1.959.771"""
    return f"{int(round(float(x))):,}".replace(",", ".")


def _d(x, k: int = 1) -> str:
    """Ondalik, Turkce virgul: 2.4 -> 2,4 · 1234.5 -> 1.234,5"""
    return f"{float(x):,.{k}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _ek3(s) -> str:
    """Sayinin okunusuna gore 3. tekil iyelik eki: 2 -> si, 3 -> ü, 18,9 -> u, 75 -> i, 0 -> ı."""
    tam, _, ond = re.sub(r"[^\d,]", "", str(s)).partition(",")
    n = int((ond.rstrip("0") or tam) or 0)
    if n == 0:
        return "ı"
    if n % 10:
        return {1: "i", 2: "si", 3: "ü", 4: "ü", 5: "i", 6: "sı", 7: "si", 8: "i", 9: "u"}[n % 10]
    if n % 100:
        return {1: "u", 2: "si", 3: "u", 4: "ı", 5: "si", 6: "ı", 7: "i", 8: "i", 9: "ı"}[n // 10 % 10]
    return "ü" if n % 1000 else "i"


def _ekli(s, hal: str = "") -> str:
    """'18,9' -> "18,9'u" · hal="i" ile belirtme: "18,9'unu". Sayi yoksa metni oldugu gibi birakir."""
    if not re.search(r"\d", str(s)):
        return str(s)
    e = _ek3(s)
    return f"{s}'{e}" + (("n" + e[-1]) if hal == "i" else "")


def _g(x, fn, *a):
    """Deger yoksa None doner (ekranda 'henüz hesaplanmadı' yazilir), varsa bicimlenir."""
    if x is None:
        return None
    try:
        if pd.isna(x):
            return None
    except (TypeError, ValueError):
        pass
    return fn(x, *a)


def _m(x, k: int = 1) -> str:
    return f"{_d(x, k)} MB"


def _s(x, k: int = 1) -> str:
    return f"{_d(x, k)} sn"


# ---------------------------------------------------------------- gercek veri
@st.cache_data(show_spinner=False, persist="disk")
def _pq_bilgi_onbellek(yol_s: str, zaman: bool, damga: float):
    return _pq_bilgi(Path(yol_s), zaman)


def _pq(proje: Path, ad: str, zaman: bool = False):
    """Parquet satir/sutun/dosya (+ zaman araligi). Ilk okuma yavas olabilir, sonra diskten gelir."""
    yol = proje / "data" / "parquet" / ad
    if not yol.exists():
        return None
    with st.spinner("Parquet bilgisi okunuyor (yalnız ilk açılışta)…"):
        return _pq_bilgi_onbellek(str(yol), zaman, yol.stat().st_mtime)


def _pq_bilgi(yol: Path, zaman: bool = False):
    if not yol.exists():
        return None
    try:
        import pyarrow.compute as pc
        import pyarrow.dataset as ds
        d = ds.dataset(str(yol), format="parquet")
        b = {"satir": d.count_rows(), "sutun": len(d.schema.names), "dosya": len(d.files)}
        if zaman and "stime" in d.schema.names:
            mm = pc.min_max(d.to_table(columns=["stime"])["stime"]).as_py()
            b["t0"], b["t1"] = mm["min"], mm["max"]
        return b
    except Exception:
        return None


def _ek_sutun(proje: Path, V: dict):
    """Ozellik adiminda eklenen sutunlar: (ham, eklenen, ozellik, takip) ya da None.
    Tablodaki "stime_ts / ltime_ts" satiri 2 sutundur; kalan fark takip sutunudur (kaynak_dosya)."""
    temiz, ozpq = _pq(proje, "unsw_nb15_clean"), _pq(proje, "unsw_nb15_features")
    if not (temiz and ozpq) or V["tablo"] is None:
        return None
    ozellik = sum(len(o.split("/")) for o in V["tablo"]["ozellik"])
    eklenen = ozpq["sutun"] - temiz["sutun"]
    return temiz["sutun"], eklenen, ozellik, eklenen - ozellik


@st.cache_data(show_spinner=False, ttl=900)
def _veriler(proje_s: str) -> dict:
    """Ekrandaki butun sayilarin tek kaynagi: notebook ciktilari + data/ altindaki dosyalar."""
    proje = Path(proje_s)
    res, raw, data = proje / "docs" / "results", proje / "data" / "raw", proje / "data"

    def oku(ad, **kw):
        p = res / ad
        try:
            return pd.read_csv(p, **kw) if p.exists() else None
        except Exception:
            return None

    V = {"kal": oku("kalite_once_sonra.csv", index_col=0), "dag": oku("sinif_dagilimi.csv"),
         "fmt": oku("csv_vs_parquet.csv", index_col=0), "olc": oku("kubra_olcumler.csv"),
         "oz": oku("ozellik_sinif_ortalamalari.csv"), "tablo": oku("ozellik_tablosu.csv"),
         "boy": oku("veri_boyutlari.csv"), "disk": oku("csv_vs_parquet_disk.csv"),
         "env": oku("sutun_envanteri.csv"), "yeni": oku("yeni_sutunlar.csv"),
         "gun": oku("kayit_gunleri.csv")}
    hamlar = [raw / f"UNSW-NB15_{i}.csv" for i in range(1, 5)]
    V["ham_mb"] = sum(p.stat().st_size for p in hamlar) / 2**20 if all(p.exists() for p in hamlar) else None
    V["ham1_mb"] = hamlar[0].stat().st_size / 2**20 if hamlar[0].exists() else None
    V["sutunlar"], V["tipler"], V["sozluk"] = None, None, None
    p = next((x for x in [raw / "NUSW-NB15_features.csv", raw / "UNSW-NB15_features.csv"] if x.exists()), None)
    if p is not None:
        f = pd.read_csv(p, encoding="cp1252")
        f.columns = [c.strip() for c in f.columns]
        V["sozluk"] = f
        V["sutunlar"] = f["Name"].str.strip().str.replace(" ", "", regex=False).str.lower().tolist()
        V["tipler"] = f["Type"].str.strip().str.lower().value_counts()
    return V


def _kal(V, satir, kol="once"):
    k = V["kal"]
    return None if k is None or satir not in k.index else float(k.loc[satir, kol])


def _olc(V, adim, kol="sure_sn"):
    o = V["olc"]
    if o is None:
        return None
    r = o.loc[o["adim"] == adim, kol]
    return float(r.iloc[0]) if len(r) and pd.notna(r.iloc[0]) else None


def _fmt(V, satir, kol):
    f = V["fmt"]
    return None if f is None or satir not in f.index or kol not in f.columns or pd.isna(f.loc[satir, kol]) \
        else float(f.loc[satir, kol])


def _disk(V, konum: str, fmt: str, senaryo: str = "iki_sutun_sorgu"):
    """csv_vs_parquet_disk.csv: ayni olcumun proje diski (/mnt/c) ve Linux diski tekrari."""
    d = V.get("disk")
    if d is None:
        return None
    r = d.loc[(d["konum"] == konum) & (d["format"] == fmt) & (d["senaryo"] == senaryo), "medyan_sn"]
    return float(r.iloc[0]) if len(r) and pd.notna(r.iloc[0]) else None


def _normal(V):
    """(toplam, normal) kayit sayisi ya da (None, None)."""
    d = V["dag"]
    if d is None:
        return None, None
    return float(d["count"].sum()), float(d.loc[d.attack_cat == "Normal", "count"].sum())


# ---------------------------------------------------------------- ekran parcalari
# Sayfa iskeleti render() icinde kurulur; adim fonksiyonlari parcalarini buradaki yerlere yazar:
#   baslik · sayilar (KPI kartlari) · yan (sag panel: adim listesi, NEDEN, kod)
_YER = threading.local()


def _yer(ad):
    y = getattr(_YER, ad, None)
    return y if y is not None else st.container()


# Teknik terimler: sayfada ilk gectigi yerde noktali cizilir, uzerine gelince aciklama cikar.
TERIMLER = {
    "inferSchema": "Spark'ın sütun tiplerini veriye bakarak tahmin etmesi; bunun için veriyi fazladan bir kez baştan sona okur.",
    "try_cast": "Değeri hedef tipe çevirmeyi dener; çevrilemezse hata vermek yerine boş (null) döner, böylece bozuk değer sayılabilir.",
    "açık şema": "Her sütunun adını ve tipini (sayı, metin…) okumadan önce elle tanımlamak.",
    "features.csv": "Veri setiyle gelen dosya: 49 sütunun adını, tipini ve açıklamasını verir.",
    "Parquet": "Veriyi sütun sütun ve sıkıştırarak saklayan dosya biçimi; sorgu yalnız gereken sütunları okur.",
    "column pruning": "Sorgunun diskten yalnız ihtiyaç duyduğu sütunları okuması; Parquet bunu sütun bazlı saklamayla sağlar.",
    "Spark": "Büyük veriyi çok çekirdekte ya da bir kümede paralel işleyen veri işleme motoru (burada PySpark).",
    "groupBy": "Kayıtları bir sütunun değerine göre gruplar; her grup sonra sayılır ya da özetlenir.",
    "accuracy": "Doğru tahminlerin oranı. Dengesiz veride yanıltır: her şeye “normal” diyen model bile yüksek alır.",
    "Recall": "Gerçek saldırıların ne kadarının yakalandığı. Precision: alarmların ne kadarının gerçekten saldırı olduğu. F1: ikisinin dengesi.",
    "seed = 42": "Rastgele seçimi tekrarlanabilir yapan sabit sayı: aynı seed her çalıştırmada aynı örneği seçer.",
    "is_synthetic": "Satırın üretilmiş (1) mi gerçek (0) mi olduğunu gösteren işaret sütunu.",
    "1 dakikalık pencere": "Aynı kaynak IP'nin aynı dakika içindeki bütün bağlantılarını birlikte saymak.",
}


def _terimle(metin: str) -> str:
    """HTML metindeki terimleri (etiketlerin disinda, sayfada ilk geciste) aciklamali hale getirir."""
    import re
    gorulen = getattr(_YER, "terimler", None)
    if gorulen is None:
        gorulen = _YER.terimler = set()
    parcalar = re.split(r"(<[^>]+>)", metin)
    for terim, tip in TERIMLER.items():
        if terim in gorulen:
            continue
        desen = re.compile(r"(?<![\w])" + re.escape(terim) + r"(?![\w])" if terim[0].isalpha() else re.escape(terim))
        for j, prc in enumerate(parcalar):
            if prc.startswith("<"):
                continue
            m = desen.search(prc)
            if m:
                parcalar[j] = (prc[:m.start()] + f'<span class="k-terim" data-tip="{html.escape(tip)}">'
                               + m.group(0) + "</span>" + prc[m.end():])
                gorulen.add(terim)
                parcalar = re.split(r"(<[^>]+>)", "".join(parcalar))   # yeni etiket metin sanilmasin
                break
    return "".join(parcalar)


def _baslik(metin):
    with _yer("baslik"):
        st.markdown(f'<div class="k-hero">{metin}</div>', unsafe_allow_html=True)


def _serit(a, b):
    (h1, t1), (h2, t2) = a, b
    st.markdown('<div class="k-sys">'
                f'<div class="k-s s1"><div class="ic">!</div><div><div class="h">{h1}</div>{_terimle(t1)}</div></div>'
                f'<div class="k-s s2"><div class="ic">✓</div><div><div class="h">{h2}</div>{_terimle(t2)}</div></div>'
                '</div>', unsafe_allow_html=True)


def _govde():
    """(ana gorsel karti, sag panel). Sag panelde bunlarin altinda adim listesi durur."""
    return st.container(border=True, key="k_kart_ana"), _yer("yan")


def _neden(soru, metin):
    st.markdown(f'<div class="k-neden"><div class="h"><i>?</i>NEDEN BÖYLE YAPTIM?</div><div class="q">{soru}</div>'
                f'{_terimle(metin)}</div>', unsafe_allow_html=True)


def _sayilar(ogeler, kaynak, vurgu=0):
    """ogeler: (etiket, deger | None, alt yazi). Deger yoksa tahmin edilmez.
    vurgu: adimin ana sonucunu tasiyan kartin sirasi (yesil kart)."""
    hucre = []
    for j, (et, deg, alt_) in enumerate(ogeler):
        on = " on" if j == vurgu else ""
        if deg is None:
            hucre.append(f'<div class="c"><div class="l">{et}</div><div class="v yok">{YOK}</div></div>')
        else:
            alt_html = f'<div class="s">{alt_}</div>' if alt_ else ""
            hucre.append(f'<div class="c{on}"><div class="l">{et}</div><div class="v">{deg}</div>{alt_html}</div>')
    with _yer("sayilar"):
        st.markdown(f'<div class="k-nums"><div class="h">SAYILARLA SONUÇ<span>kaynak: {kaynak}</span></div>'
                    f'<div class="g" style="grid-template-columns:repeat({len(ogeler)}, minmax(0, 1fr))">'
                    + "".join(hucre) + '</div></div>', unsafe_allow_html=True)


def _spark_sureleri(V):
    """Sag paneldeki adim listesi icin notebook'ta olculen Spark sureleri (yoksa None)."""
    b = V["boy"]
    return [
        _olc(V, "ham_csv_okuma_count"),
        _olc(V, "tip_kontrol_agg"),
        _olc(V, "temizlik_count"),
        None,
        _olc(V, "parquet_yazma"),
        float(b["yazma_sn"].sum()) if b is not None else None,
        _olc(V, "ozellik_parquet_yazma"),
        None,
        None,
        None,
    ]


def _adim_listesi(i, V):
    numarali = len(ADIMLAR) - 1
    sureler = _spark_sureleri(V)
    satir = []
    for j, ad in enumerate(ADIMLAR):
        durum = "bitti" if j < i else ("simdi" if j == i else "sonra")
        ic = "✓" if durum == "bitti" else ""
        ad_ = ad.split("·", 1)[1].strip()
        no = f"{j + 1}." if j < numarali else "Ek"
        t = _s(sureler[j]) if sureler[j] is not None else ""
        satir.append(f'<div class="r {durum}"><span class="ic">{ic}</span>'
                     f'<span class="ad">{no} {ad_}</span><span class="t">{t}</span></div>')
    dolu = min(i + 1, numarali)
    st.markdown(f'<div class="k-rail"><div class="hd">Veri hattı<b>{dolu} / {numarali}</b></div>'
                f'<div class="bar"><i style="width:{100 * dolu / numarali:.1f}%"></i></div>'
                + "".join(satir) +
                '<div class="ft">Sağdaki süre: adımın notebook\'taki Spark ölçümü</div></div>',
                unsafe_allow_html=True)


def _kod(kod, baslik="Spark kodu · 01_veri_hazirlama.ipynb"):
    with st.expander(baslik, icon=":material/code:"):
        st.code(kod, language="python")


def _yok(ne):
    st.markdown(f'<div class="k-note"><b>{ne}</b> bu bilgisayarda bulunamadı; bu kısım {YOK}. '
                'Veriyi Drive\'dan indirip <code>data/</code> altına koyun ya da '
                '<code>01_veri_hazirlama.ipynb</code> defterini çalıştırın.</div>', unsafe_allow_html=True)


def _bar_renk(alan, deger="Normal"):
    return alt.condition(alt.datum[alan] == deger, alt.value(GRI), alt.value(VURGU))


# ---------------------------------------------------------------- canli demolar
@st.cache_data(show_spinner=False)
def _ham_metin(path: str, n: int = 2):
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return [fh.readline().rstrip("\r\n") for _ in range(n)]


@st.cache_data(show_spinner=False)
def _ham_ilk_satirlar(path: str, n: int = 4):
    return pd.read_csv(path, header=None, nrows=n, dtype=str, keep_default_na=False)


def _ham_attack_cat_say(paths: tuple, ilerleme=None):
    """4 ham CSV'de sadece attack_cat (48. alan) sutununu okur.

    Onbellek yok: her basista dosyalar yeniden okunur. ilerleme(sira, satir) her dosyadan once ve sonda cagrilir."""
    import pyarrow.csv as pcsv
    t0 = time.perf_counter()
    opts = pcsv.ReadOptions(autogenerate_column_names=True, block_size=64 << 20)
    conv = pcsv.ConvertOptions(include_columns=["f47"], column_types={"f47": "string"},
                               strings_can_be_null=False)
    parcalar, okunan = [], 0
    for i, p in enumerate(paths):
        if ilerleme:
            ilerleme(i, okunan)
        parcalar.append(pcsv.read_csv(p, read_options=opts, convert_options=conv).column("f47").to_pandas())
        okunan += len(parcalar[-1])
    if ilerleme:
        ilerleme(len(paths), okunan)
    s = pd.concat(parcalar, ignore_index=True)
    sure = time.perf_counter() - t0
    return s.fillna("").value_counts(), len(s), sure


ATTACK_CAT_ESLEME = {"Backdoor": "Backdoors"}  # notebook'taki esleme ile ayni


def _yazim_temiz(v: str) -> str:
    """Notebook'taki kural: trim, bos -> Normal, yazim esleme."""
    v = v.strip()
    return ATTACK_CAT_ESLEME.get(v, v) if v else "Normal"


def _yazim_sorun(v: str) -> str:
    if v.strip() == "":
        return "boş = Normal kayıt"
    if v != v.strip():
        return "başta / sonda boşluk"
    if v in ATTACK_CAT_ESLEME:
        return "farklı yazım"
    return ""


def _yazim_goster(v: str) -> str:
    """Bosluklari gorunur yapar: her bosluk kesik cizgili kucuk bir kutu olur."""
    if v.strip() == "":
        return '<i class="bos">(boş)</i>'
    return "".join('<i class="sp"></i>' if ch == " " else html.escape(ch) for ch in v)


def _sinif_ipucu(ad: str, metin: str | None = None) -> str:
    """Sinif adini, uzerine gelince ne oldugunu soyleyen ipucuna sarar."""
    tr, ne = SINIF_TR.get(ad, ("", ""))
    tip = f"{ad} ({tr}): {ne}" if tr else ad
    return f'<span class="k-terim" data-tip="{html.escape(tip)}">{metin if metin is not None else html.escape(ad)}</span>'


def _esleme_html(ham: pd.Series, no: int) -> str:
    gruplar: dict[str, list] = {}
    for v, n in ham.items():
        gruplar.setdefault(_yazim_temiz(v), []).append((v, int(n)))
    sorunlu = {k: g for k, g in gruplar.items() if len(g) > 1 or any(_yazim_sorun(v) for v, _ in g)}
    dogru = [k for k in gruplar if k not in sorunlu]
    sira = sorted((k for k in sorunlu if k != "Normal"), key=lambda k: -sum(n for _, n in sorunlu[k]))
    if "Normal" in sorunlu:
        sira.append("Normal")
    satirlar = []
    for i, k in enumerate(sira):
        g = sorted(sorunlu[k], key=lambda x: -x[1])
        hucre = "".join(
            f'<span class="y{" ok" if not _yazim_sorun(v) else ""}"><code>{_sinif_ipucu(k, _yazim_goster(v))}</code><b>{_n(n)}</b>'
            + (f'<em>{_yazim_sorun(v)}</em>' if _yazim_sorun(v) else '<em class="d">doğru yazım</em>') + '</span>'
            for v, n in g)
        satirlar.append(
            f'<div class="sat" style="animation:k-es{no} .5s ease {.15 + i * .35:.2f}s both">'
            f'<div class="ham">{hucre}</div><div class="ok">→</div>'
            f'<div class="tem"><b>{_sinif_ipucu(k)}</b><span>{_n(sum(n for _, n in g))} satır</span></div></div>')
    if dogru:
        satirlar.append(
            f'<div class="sat dogru" style="animation:k-es{no} .5s ease {.15 + len(sira) * .35:.2f}s both">'
            f'<div class="ham">{" · ".join(_sinif_ipucu(k) for k in dogru)}</div><div class="ok">→</div>'
            f'<div class="tem"><b>✓ değişmedi</b><span>zaten tek yazım</span></div></div>')
    return (f"<style>@keyframes k-es{no} {{ from {{ opacity:0; transform:translateX(-14px); }} "
            f"to {{ opacity:1; transform:none; }} }}</style>"
            '<div class="k-esle"><div class="ust">Aynı sınıf farklı yazılınca Spark onu <b>ayrı sınıf</b> sayar. '
            'Temizlikte boşluklar kırpıldı, <code>Backdoor</code> → <code>Backdoors</code> yapıldı, '
            'boş hücrelere <code>Normal</code> yazıldı. Saldırı türünün ne olduğunu görmek için adın üstüne gel.</div>'
            '<div class="bas"><span>Ham dosyadaki yazımlar</span><span></span><span>Temiz sınıf</span></div>'
            + "".join(satirlar)
            + f'<div class="k-win" style="margin-top:10px">{len(ham)} farklı ham yazım → {len(gruplar)} temiz sınıf</div>'
            '<div class="alt"><i class="sp"></i> = boşluk karakteri · sayılar ham dosyadan, tekrarlar '
            'silinmeden önce (bu yüzden 4 · Dağılım\'daki sayılardan büyük)</div></div>')


@st.cache_data(show_spinner=False)
def _canli_sinif_say(path: str):
    """Temiz Parquet'te sinif sayimi; CSV'deki sonucla karsilastirmak icin."""
    import pyarrow.dataset as ds
    t0 = time.perf_counter()
    t = ds.dataset(path, format="parquet").to_table(columns=["attack_cat"])
    say = t.group_by("attack_cat").aggregate([("attack_cat", "count")]).to_pandas()
    return dict(zip(say["attack_cat"], say["attack_cat_count"])), time.perf_counter() - t0


def _yaris_html(t_csv: float, t_pq: float, satir: int, no: int) -> str:
    """Olculen surelerle oynatilan yaris: her cubuk kendi suresi kadar dolar (5 sn'den uzunsa orantili hizlanir).

    Animasyon adlari kosu numarasini tasir; boylece her yeni yarista bastan oynar."""
    enuzun = max(t_csv, t_pq, 1e-9)
    olcek = min(1.0, 5.0 / enuzun)
    hizli, yavas = ("Parquet", "CSV") if t_pq < t_csv else ("CSV", "Parquet")
    dol, gel = f"k-dol{no}", f"k-gel{no}"
    stil = (f"<style>@keyframes {dol} {{ from {{ width:0; }} }}"
            f"@keyframes {gel} {{ from {{ opacity:0; transform:scale(.7); }} to {{ opacity:1; transform:none; }} }}"
            "</style>")
    satirlar = ""
    for ad, sn, renk in (("CSV", t_csv, GRI), ("Parquet", t_pq, VURGU)):
        sure = sn * olcek
        bitis = f"animation:{gel} .45s cubic-bezier(.2,1.6,.4,1) {sure:.2f}s both"
        rozet = f'<span class="rozet" style="{bitis}">🏁 kazandı</span>' if ad == hizli else ""
        satirlar += (f'<div class="ad">{ad}</div><div class="iz"><div class="dolu" style="width:{sn / enuzun * 100:.1f}%;'
                     f'background-color:{renk};animation:{dol} {sure:.2f}s linear both, k-akis .6s linear '
                     f'{int(sure / .6) + 1}"></div>{rozet}</div><div class="sn" style="{bitis}">{_d(sn, 2)} sn</div>')
    sonuc = (f'<div class="k-win" style="animation:{gel} .5s cubic-bezier(.2,1.6,.4,1) {enuzun * olcek + .2:.2f}s both">'
             f'{hizli} bu sorguda {_d(enuzun / max(min(t_csv, t_pq), 1e-9))} kat hızlı · her ikisi {_n(satir)} '
             'satır okudu</div>')
    hiz = "gerçek hızında" if olcek == 1 else "orantılı hızlandırılmış"
    return (f'{stil}<div class="k-yaris">{satirlar}</div>'
            f'<div class="k-cap">Ölçülen sürelerin {hiz} tekrarı · ilk dolan kazanır</div>{sonuc}')


def _yaris(path: Path, fmt: str):
    import pyarrow.dataset as ds
    t0 = time.perf_counter()
    tbl = ds.dataset(str(path), format=fmt).to_table(columns=["attack_cat", "sbytes"])
    sonuc = tbl.group_by("attack_cat").aggregate([("sbytes", "mean")]).to_pandas()
    return time.perf_counter() - t0, tbl.num_rows, sonuc


@st.cache_data(show_spinner=False)
def _ortanca_oran(path: str) -> dict:
    """byte_orani'nin sinif basina ortancasi; ortalamayi buyuten uc degerlerden etkilenmez."""
    import pyarrow.dataset as ds
    df = ds.dataset(path, format="parquet").to_table(columns=["attack_cat", "byte_orani"]).to_pandas()
    return {str(k): float(v) for k, v in df.groupby("attack_cat", observed=True)["byte_orani"].median().items()}


def _sonuc_html(oz: pd.DataFrame, sinif: str, ortanca: dict | None) -> str:
    """Secilen tur icin sunumda dogrudan okunabilecek cumleler; hepsi ortalamalardan hesaplanir."""
    nr = oz.loc[oz.attack_cat == "Normal"].iloc[0]
    sr = oz.loc[oz.attack_cat == sinif].iloc[0]
    farklar = []
    for kol, (ad, _, _) in OZELLIK_TR.items():
        a, b = float(nr[kol]), float(sr[kol])
        if min(a, b) > 0:
            farklar.append((max(a, b) / min(a, b), ad, a, b))
    yuksek = sorted([f for f in farklar if f[3] > f[2] and f[0] >= 1.05], reverse=True)
    dusuk = [f[1] for f in farklar if f[2] > f[3] and f[0] >= 1.05]
    ayni = [f[1] for f in farklar if f[0] < 1.05]
    satirlar = [f"<b>{sinif}</b> = {SINIF_TR[sinif][0]}. {SINIF_TR[sinif][1]}"]
    if yuksek:
        oran, ad, a, b = yuksek[0]
        satirlar.append(f"Normalden en belirgin farkı <b>{ad.lower()}</b>: normalde {_d(a)}, "
                        f"{sinif} trafiğinde {_d(b)}. Yani ortalamada <b>{_d(oran)} kat</b> yüksek.")
        if len(yuksek) > 1:
            satirlar.append("Saldırıda yüksek çıkan diğerleri: "
                            + ", ".join(f"{f[1].lower()} ({_d(f[0])} kat)" for f in yuksek[1:]) + ".")
    if ortanca:
        a, b = ortanca["Normal"], ortanca[sinif]
        yon = (f"yine yüksek, yaklaşık <b>{_d(b / a, 0)} kat</b>" if a > 0 and b > a else "yüksek değil")
        satirlar.append(f"Ortalama uç değerlerden etkileniyor. <b>Tipik bağlantıda</b> (ortanca) giden / gelen oranı: "
                        f"normalde {_d(a)}, {sinif} trafiğinde {_d(b)}; {yon}.")
    if dusuk:
        satirlar.append("Normal trafikte daha yüksek olanlar: " + ", ".join(x.lower() for x in dusuk) + ".")
    if ayni:
        satirlar.append("Neredeyse aynı: " + ", ".join(x.lower() for x in ayni) + ".")
    if dusuk or ayni:
        satirlar.append("<b>Sonuç:</b> tek bir ölçü saldırıyı ele vermiyor; model hepsini birlikte kullanacak.")
    return '<div class="k-soyle">' + "".join(f"<div>{x}</div>" for x in satirlar) + "</div>"


def _kiyas_html(oz: pd.DataFrame, sinif: str, ortanca: dict | None) -> str:
    """Normal ile secilen saldiri turunun butun kayitlar uzerinden ortalamalari, yan yana."""
    nr = oz.loc[oz.attack_cat == "Normal"].iloc[0]
    sr = oz.loc[oz.attack_cat == sinif].iloc[0]
    govde = ""
    for kol, (ad, _, _) in OZELLIK_TR.items():
        a, b = float(nr[kol]), float(sr[kol])
        buyuk, kucuk = max(a, b), min(a, b)
        kazanan = sinif if b > a else "Normal"
        fark = f"{kazanan} {_d(buyuk / kucuk)} kat yüksek" if kucuk > 0 and buyuk / kucuk >= 1.05 else "neredeyse aynı"
        govde += (f'<tr><td>{ad}<span class="k-kod">{kol}</span></td>'
                  f'<td class="num {"g" if a > b else ""}">{_d(a)}</td>'
                  f'<td class="num {"g" if b > a else ""}">{_d(b)}</td><td>{fark}</td></tr>')
        if kol == "byte_orani":
            if ortanca:
                a, b = ortanca["Normal"], ortanca[sinif]
                fark = (f"{sinif if b > a else 'Normal'} {_d(max(a, b) / min(a, b))} kat yüksek"
                        if min(a, b) > 0 else "—")
                hucre = (f'<td class="num {"g" if a > b else ""}">{_d(a)}</td>'
                         f'<td class="num {"g" if b > a else ""}">{_d(b)}</td><td>{fark}</td>')
            else:
                hucre = f'<td colspan="3">{YOK}</td>'
            govde += f'<tr><td>↳ tipik bağlantı<span class="k-kod">ortanca</span></td>{hucre}</tr>'
    return (f'<div class="k-alt2">Ortalamalar (ve ortanca) · bütün kayıtlar (Normal {_n(nr["n"])} · {sinif} {_n(sr["n"])})</div>'
            f'<table class="k-tbl"><tr><th>Ne ölçüyor</th><th style="text-align:right">Normal</th>'
            f'<th style="text-align:right">{sinif}</th><th>Fark</th></tr>{govde}</table>')


def _kimlik_cizimi(proje: Path, V: dict, temiz) -> str:
    """Veri kimligi: veri nereden geldi, bir satir neyi anlatir, basta ve sonda kac kayit var (gercek sayilar)."""
    T = 9.0
    kf = []

    def kay(ad, an):
        p = an / T * 100
        kf.append(f"@keyframes {ad} {{ 0%,{p:.2f}% {{ opacity:0; transform:translateX(-10px); }} "
                  f"{p + 4:.2f}%,100% {{ opacity:1; transform:none; }} }}")
        return f"animation:{ad} {T}s ease {BIR}"

    def sat(ad, deger, an, k):
        return (f'<div class="sat" style="{kay(k, an)}"><span>{ad}</span>'
                f'<div>{deger if deger is not None else YOK}</div></div>')

    tarih = lambda t: pd.to_datetime(t, unit="s", utc=True).strftime("%d.%m.%Y")  # noqa: E731
    gun_df = V.get("gun")
    if gun_df is not None and not gun_df.empty:
        zaman = f"{len(gun_df)} kayıt günü ({', '.join(gun_df['tarih'].astype(str))})"
    else:
        zaman = f"{tarih(temiz['t0'])} → {tarih(temiz['t1'])}" if temiz and "t0" in temiz else None
    saldiri = len(V["dag"]) - 1 if V["dag"] is not None else None
    ek = _ek_sutun(proje, V)
    alan_txt = (f"49 ham → {ek[0] + ek[1]} özellikli → {ek[0] + ek[1] + 1} deney seti"
                if ek else _g(len(V["sutunlar"]) if V["sutunlar"] else None, lambda x: f"{x} sütun (başlıksız)"))
    sol = [("Veri seti", "<b>UNSW-NB15</b>"),
           ("Üreten", "UNSW Canberra · Cyber Range Lab"),
           ("Trafik", "gerçek normal trafik + laboratuvar saldırıları"),
           ("Dosya", _g(V["ham_mb"], lambda x: f"4 ham CSV · {_m(x, 0)} (başlıksız)")),
           ("Sütun", alan_txt),
           ("Sınıf", _g(saldiri, lambda x: f"Normal + {x} saldırı türü")),
           ("Kayıt günleri", zaman)]
    kart1 = "".join(sat(a, d, .3 + i * .2, f"k-ki{i}") for i, (a, d) in enumerate(sol))

    # bir satir ornegi: UNSW-NB15_1.csv'nin ilk satiri, oldugu gibi
    f1, adlar, sag = proje / "data" / "raw" / "UNSW-NB15_1.csv", V["sutunlar"], []
    if f1.exists() and adlar:
        r = [str(x).lstrip("﻿").strip() for x in _ham_ilk_satirlar(str(f1), 1).iloc[0]]
        h = {ad: r[i] for i, ad in enumerate(adlar) if i < len(r)}
        sinif = h.get("attack_cat") or "Normal"
        sag = [("Kaynak", f"{h['srcip']} : {h['sport']}"),
               ("Hedef", f"{h['dstip']} : {h['dsport']}"),
               ("Protokol", f"{h['proto']} · {h['service'] if h['service'] != '-' else 'servis yok'}"),
               ("Bayt", f"{_n(int(h['sbytes']))} gitti · {_n(int(h['dbytes']))} geldi"),
               ("Zaman", pd.to_datetime(int(h["stime"]), unit="s", utc=True).strftime("%d.%m.%Y %H:%M")),
               ("Etiket", f"<b>{sinif}</b> (label = {h['label']})")]
    kart2 = ("".join(sat(a, d, 1.9 + i * .2, f"k-kr{i}") for i, (a, d) in enumerate(sag)) if sag
             else f'<div class="sat"><div>{YOK}</div></div>')

    # basta -> sonda
    once, sonra, tekrar = _kal(V, "satir"), _kal(V, "satir", "sonra"), _kal(V, "tekrar_eden_satir")
    bos, hatali = _kal(V, "eksik_hucre"), _kal(V, "hatali_tip")
    alt = ""
    if once and sonra:
        oran = 100 * sonra / once
        p = lambda s: f"{s / T * 100:.2f}"  # noqa: E731
        kf.append(f"@keyframes k-kbh {{ 0%,{p(3.5)}% {{ width:0; }} {p(4.3)}%,100% {{ width:100%; }} }}")
        kf.append(f"@keyframes k-kbt {{ 0%,{p(4.5)}% {{ width:0; }} {p(5.7)}%,100% {{ width:{oran:.1f}%; }} }}")
        notlar = [f"<b>{_n(tekrar)}</b> birebir tekrar silindi" if tekrar else "",
                  f"<b>{_n(bos)}</b> boş hücre dolduruldu" if bos else "",
                  f"<b>{_n(hatali)}</b> hatalı tip düzeltildi" if hatali else ""]
        alt = (f'<div class="k-bs"><div class="bl">BAŞTA → SONDA</div>'
               f'<div class="s"><div class="ad">Ham</div><div class="iz"><div class="dolu" style="background:{GRI};'
               f'animation:k-kbh {T}s ease-out {BIR}">{_n(once)} satır</div></div></div>'
               f'<div class="s"><div class="ad">Temiz</div><div class="iz"><div class="dolu" style="background:{VURGU};'
               f'animation:k-kbt {T}s ease-out {BIR}">{_n(sonra)} satır · %{_d(oran)}</div>'
               f'<span class="fark" style="{kay("k-kbf", 5.8)}">−{_n(once - sonra)}</span></div></div>'
               f'<div class="not" style="{kay("k-kbn", 6.1)}">{" · ".join(n for n in notlar if n)}</div></div>')
    return (f'<style>{"".join(kf)}</style><div class="k-kim">'
            f'<div class="kart"><div class="bl">VERİ NEREDEN?</div>{kart1}</div>'
            f'<div class="kart"><div class="bl">BİR SATIR = BİR AĞ BAĞLANTISI</div>{kart2}'
            '<div class="alt">UNSW-NB15_1.csv dosyasının ilk satırı, olduğu gibi</div></div></div>' + alt)


# ================================================================ ADIMLAR
def adim_problem(proje: Path, V: dict):
    ham_satir, temiz = _kal(V, "satir"), _pq(proje, "unsw_nb15_features", zaman=True)
    sutun = len(V["sutunlar"]) if V["sutunlar"] else None
    sinif = len(V["dag"]) if V["dag"] is not None else None
    gun = (temiz["t1"] - temiz["t0"]) / 86400 if temiz and "t0" in temiz else None
    ek = _ek_sutun(proje, V)
    _baslik("UNSW-NB15 veri hazırlığı: 2.540.047 ham kayıttan temiz Parquet setlerine")
    _serit(("SORUN", "4 ham CSV dosyasında sütun başlığı yok; 480.633 tekrar satır, 6,43 milyon boş hücre ve 14 farklı sınıf yazımı var."),
           ("NE YAPTIM", "49 sütunluk açık şema tanımladım, veriyi temizledim (2.059.414 satır), +12 sütun ekledim (61 sütun) ve 100k / 1M / 5M Parquet setlerini ürettim (62 sütun)."))
    sol, sag = _govde()
    with sol:
        st.markdown('<div class="k-alt">Veri setinin kimliği ve tek satır yapısı</div>', unsafe_allow_html=True)
        _oynat_md("kimlik", _kimlik_cizimi(proje, V, temiz))
        st.markdown('<div class="k-alt" style="margin-top:10px">Veri hazırlama adımları ve üretilen çıktılar</div>', unsafe_allow_html=True)
        _oynat_md("hat1", _hat_cizimi(V, ek))
        st.markdown('<div class="k-alt" style="margin-top:10px">Diğer bölümlere teslim edilen veri setleri</div>'
                    '<div class="k-ekip">'
                    '<div><b>FETİH · SPARK ANALİZİ</b>unsw_nb15_features (61 sütun, Parquet)</div>'
                    '<div><b>ALİ · MAKİNE ÖĞRENMESİ</b>100k · 1M · 5M setleri (62 sütun, Parquet)</div>'
                    '<div><b>BURHAN · MİMARİ</b>unsw_nb15_clean CSV & Parquet (49 sütun)</div>'
                    '</div>', unsafe_allow_html=True)
    with sag:
        _neden("Neden tek merkezde PySpark ile hazırladım?",
               "Analiz, model ve mimari bölümlerinin birebir aynı kayıtlarla çalışması için temizlik tek yerde yapıldı. "
               f"{_g(ham_satir, _n) or YOK} ham satır ve 5 milyonluk ölçek seti PySpark ile işlendi.")
    gun_df = V.get("gun")
    if gun_df is not None and not gun_df.empty:
        k_gun = (f"{len(gun_df)} gün", "22 Oca · 23 Oca · 18 Şub 2015")
    else:
        zaman = None
        if gun is not None:
            t0 = pd.to_datetime(temiz["t0"], unit="s", utc=True).strftime("%d.%m.%Y")
            t1 = pd.to_datetime(temiz["t1"], unit="s", utc=True).strftime("%d.%m.%Y")
            zaman = f"{t0} → {t1}"
        k_gun = (_g(gun, lambda x: f"{_d(x, 0)} gün"), zaman)
    sutun_alt = f"temiz 49 → özellikli {ek[0] + ek[1]} → deney {ek[0] + ek[1] + 1}" if ek else "features.csv alan sayısı"
    _sayilar([
        ("Ham kayıt (satır)", _g(ham_satir, _n), "4 CSV dosyası toplamı"),
        ("Sütun sayısı", _g(sutun, _n), sutun_alt),
        ("Ham boyut", _g(V["ham_mb"], _m, 0), "4 CSV, diskte"),
        ("Kayıt günleri", *k_gun),
        ("Spark: oku + say", _g(_olc(V, "ham_csv_okuma_count"), _s), f"{sinif or YOK} sınıf (Normal + 9 saldırı)"),
    ], "kalite_once_sonra.csv · sutun_envanteri.csv · kayit_gunleri.csv")


def _ham_tablo(df: pd.DataFrame, adlar, sema: bool):
    idx = [adlar.index(k) for k in KRITIK]
    bas = []
    for j, (k, c) in enumerate(zip(KRITIK, idx)):
        if sema:
            bas.append(f'<th style="--d:{j * 0.3:.2f}s"><div class="st"><span class="no">{c}</span>'
                       f'<span class="ad {KOL_SINIF.get(k, "dz")}">{k}</span></div><div class="tr">{KOL_TR[k]}</div></th>')
        else:
            bas.append(f'<th><div class="st"><span class="no0">{c}</span></div></th>')
    govde = ""
    for _, r in df.iterrows():
        hucre = "".join(
            f'<td class="{KOL_SINIF.get(k, "") if sema else ""}">{html.escape(str(r[c])) or "&nbsp;"}</td>'
            for k, c in zip(KRITIK, idx))
        govde += f"<tr>{hucre}</tr>"
    return f'<table class="k-ham"><thead><tr>{"".join(bas)}</tr></thead><tbody>{govde}</tbody></table>'


def adim_ham(proje: Path, V: dict):
    raw = proje / "data" / "raw"
    f1 = raw / "UNSW-NB15_1.csv"
    hatali = _kal(V, "hatali_tip")
    infer = _fmt(V, "CSV", "inferSchema_okuma_sn")
    adlar = V["sutunlar"]
    _baslik("Ham CSV yapısı: başlık satırı yok, 49 alan virgülle ayrılmış")
    _serit(("SORUN", "Dosyalarda başlık satırı yok; 49 alandan hangisinin IP, hangisinin saldırı etiketi "
                     "olduğu belli değil."),
           ("NE YAPTIM", "<code>features.csv</code>'den açık şema kurdum: önce her alanı metin okudum, sonra "
                         "<code>try_cast</code> ile tipine çevirdim."))
    sol, sag = _govde()
    with sol:
        if not f1.exists() or not adlar:
            _yok("UNSW-NB15_1.csv veya features.csv")
        else:
            sema = st.toggle("Şemayı uygula  (features.csv → 49 sütun adı)", key="k_sema")
            satirlar = _ham_metin(str(f1), 2)
            st.markdown('<div class="k-log"><div class="lh">data/raw/UNSW-NB15_1.csv'
                        '<span>ilk 2 satır · hiç işlem yapılmadan</span></div>'
                        '<div class="k-raw">' + "\n".join(f"<b>{j + 1}│</b> {html.escape(s)}"
                                                          for j, s in enumerate(satirlar)) + '</div></div>',
                        unsafe_allow_html=True)
            df = _ham_ilk_satirlar(str(f1), 4)
            st.markdown(_ham_tablo(df, adlar, sema), unsafe_allow_html=True)
            if sema:
                st.markdown(f'<div class="k-lej"><span style="background:#1D4ED8;margin-left:0"></span>IP adresi'
                            f'<span style="background:#15803D"></span>port'
                            f'<span style="background:#B91C1C"></span>saldırı etiketi (label: 0 normal · 1 saldırı)</div>',
                            unsafe_allow_html=True)
            kalan = [c for c in range(df.shape[1]) if adlar[c] not in KRITIK] if len(adlar) == df.shape[1] else []
            if kalan:
                with st.expander(f"+{len(kalan)} sütun daha"):
                    ek = df[kalan].copy()
                    ek.columns = [adlar[c] if sema else str(c) for c in kalan]
                    st.dataframe(ek, hide_index=True, width="stretch")
    with sag:
        _neden("Neden <code>inferSchema</code> kullanmadım?",
               "Spark tipi tahmin etmek için veriyi fazladan baştan sona tarar"
               + (f" (temiz CSV'de {_s(infer)})" if infer is not None else "")
               + " ve “-” gibi bir değer görünce sayı sütununu metin sanabilir. Önce metin okuyup "
               f"<code>try_cast</code> ile çevirmek, bozuk değeri kaybetmek yerine saymamı sağladı: "
               f"{_g(hatali, _n) or YOK} değer.")
        _kod(KOD_SEMA)
    _sayilar([
        ("Ham kayıt (satır)", _g(_kal(V, "satir"), _n), "4 dosya toplamı, Spark count"),
        ("Sütun", _g(len(adlar) if adlar else None, _n), "başlıksız; adlar features.csv'den"),
        ("Bu dosya", _g(V["ham1_mb"], _m), "UNSW-NB15_1.csv"),
        ("Tipe uymayan değer", _g(hatali, _n), "try_cast ile bulundu"),
        ("Spark: tip kontrolü", _g(_olc(V, "tip_kontrol_agg"), _s), "49 sütunda try_cast sayımı"),
    ], "kalite_once_sonra.csv · kubra_olcumler.csv · data/raw", vurgu=1)


# ---------------------------------------------------------------- dongulu CSS animasyonlari
# Cizim animasyonlari bir kez oynar: keyframe'lerin %94'unde durup o kareyi tutar (sonraki dilim basa donus karesidir).
# Sekme ya da adim degistirip geri donunce oge yeniden gosterildigi icin bastan baslar.
BIR = "0.94 both"


PARLA = "box-shadow:0 0 0 6px rgba(46,111,64,.22);"   # beliren ogede kisa yesil hale
SONUK = "box-shadow:0 0 0 0 rgba(46,111,64,0);"


def _tekrar(anahtar: str) -> int:
    """Animasyonun ustunde kucuk 'Tekrar oynat' dugmesi; her basista artan kosu numarasi."""
    k = f"k_tekrar_{anahtar}"
    with st.container(key=f"k_tk_{anahtar}"):
        if st.button("↻ Tekrar oynat", key=f"{k}_b", type="tertiary"):
            st.session_state[k] = st.session_state.get(k, 0) + 1
    return st.session_state.get(k, 0)


def _yeniden(icerik: str, n: int) -> str:
    """Keyframe adlarina kosu numarasi ekler: HTML degisince tarayici animasyonu bastan oynatir."""
    if not n:
        return icerik
    for ad in sorted(set(re.findall(r"@keyframes ([\w-]+)", icerik)), key=len, reverse=True):
        icerik = re.sub(rf"(?<![\w-]){re.escape(ad)}(?![\w-])", f"{ad}-r{n}", icerik)
    return icerik


def _oynat_md(anahtar: str, icerik: str, **_):
    """Animasyonlu HTML'i 'Tekrar oynat' dugmesiyle birlikte basar."""
    st.markdown(_yeniden(icerik, _tekrar(anahtar)), unsafe_allow_html=True)


def _grafik(anahtar: str, grafik, **kw):
    """Altair grafigini anahtarli kapta cizer; CSS cubuklari bu anahtara gore sifirdan buyutur
    (k_grd_: dikey, k_gry_: yatay)."""
    with st.container(key=anahtar):
        st.altair_chart(grafik, **kw)


def _belir(kf: list, ad: str, an: float, T: float) -> str:
    """an saniyesinde ziplayarak beliren oge icin animation degeri."""
    p = an / T * 100
    kf.append(f"@keyframes {ad} {{ 0%,{p:.2f}% {{ opacity:0; transform:translateY(8px) scale(.7); {SONUK} }} "
              f"{p + 2:.2f}% {{ opacity:1; transform:scale(1.1); {PARLA} }} "
              f"{p + 6:.2f}%,96% {{ opacity:1; transform:none; {SONUK} }} 100% {{ opacity:0; }} }}")
    return f"animation:{ad} {T}s cubic-bezier(.2,.8,.2,1) {BIR}"


def _sayac(kf: list, ad: str, degerler: list, anlar: list, T: float) -> str:
    """Degerleri verilen saniyelerde sirayla gosteren sayac; anlar[i], degerler[i + 1]'in belirdigi an."""
    sinirlar = [0.0] + [a / T * 100 for a in anlar] + [100.0]
    spanlar = ""
    for i, d in enumerate(degerler):
        bas, son = sinirlar[i], sinirlar[i + 1]
        kare = f"0% {{ opacity:{1 if i == 0 else 0}; }} "
        if i:
            kare += f"{bas:.2f}% {{ opacity:1; }} "
        if i < len(degerler) - 1:
            kare += f"{son:.2f}% {{ opacity:0; }} "
        kf.append(f"@keyframes {ad}{i} {{ {kare}}}")
        spanlar += f'<span style="animation:{ad}{i} {T}s step-end {BIR}">{d}</span>'
    return f'<span class="k-sayac">{spanlar}</span>'


def _igne_cizimi(dag: pd.DataFrame):
    """1.000 noktalik izgara, her nokta ~toplam/1.000 kayit: once normal dolar, sonra saldirilar yanar.

    Oranlar gercek (sinif_dagilimi.csv); saldiri noktalarinin yeri tohumlu rastgele, yalniz temsili."""
    N, SUT, T = 1000, 50, 12.0
    toplam = float(dag["count"].sum())
    pay = dag.set_index("attack_cat")["count"].astype(float) / toplam * N
    normal = int(round(pay.get("Normal", 0.0)))
    saldiri = N - normal
    sal = pay.drop("Normal", errors="ignore").sort_values(ascending=False)
    adet = sal.astype(int)
    for k in (sal - adet).sort_values(ascending=False).index[:max(0, saldiri - int(adet.sum()))]:
        adet[k] += 1
    yerler = random.Random(42).sample(range(N), int(adet.sum()))
    sinif_of, j = {}, 0
    for ad, a in adet.items():
        for _ in range(int(a)):
            sinif_of[yerler[j]] = (ad, j)
            j += 1
    # zaman cizelgesi: izgara dolar -> saldirilar yanar -> izgaradan cikar (bos halka) -> asagida ture gore dizilir
    yan = lambda j: 2.4 + j * .05  # noqa: E731
    cik = lambda j: 5.4 + j * .015  # noqa: E731
    dizi0, satir_ara = 6.4, .32
    kf = []
    stil = ["@keyframes k-ig-gel { from { opacity:0; transform:scale(.3); } to { opacity:1; transform:none; } }",
            f"@keyframes k-ig-yan {{ 0% {{ background:#D1D5DB; }} 45% {{ background:{VURGU}; "
            f"box-shadow:0 0 0 4px rgba(46,111,64,.35); }} 100% {{ background:{VURGU}; {SONUK} }} }}",
            f"@keyframes k-ig-cik {{ from {{ background:{VURGU}; transform:none; }} "
            f"to {{ background:#FFFFFF; box-shadow:inset 0 0 0 2px {VURGU}; transform:scale(.85); }} }}",
            "@keyframes k-ig-tur { from { opacity:0; transform:translateX(-14px); } to { opacity:1; transform:none; } }",
            ".k-igne .iz i { animation:k-ig-gel .35s ease both; }",
            ".k-igne .iz i.s { animation-name:k-ig-gel, k-ig-yan, k-ig-cik; animation-duration:.35s, .6s, .5s; "
            "animation-fill-mode:both, both, forwards; }"]
    stil += [f".k-igne .iz i:nth-child(n+{r * SUT + 1}) {{ animation-delay:{.2 + r * .08:.2f}s; }}"
             for r in range(N // SUT)]
    # bir ture gelince izgaradaki noktalari dolu yesil ve cerceveli gosterilir
    stil += [f'.k-igne:has(.tur[data-c="{ad}"]:hover) .iz i[data-c="{ad}"] {{ filter:none; '
             f'background:{VURGU} !important; outline:2px solid #111827; outline-offset:1px; }}' for ad in adet.index]
    noktalar = ""
    for i in range(N):
        if i in sinif_of:
            ad, j = sinif_of[i]
            noktalar += (f'<i class="s" data-c="{ad}" style="animation-delay:{.2 + i // SUT * .08:.2f}s,'
                         f'{yan(j):.2f}s,{cik(j):.2f}s"></i>')
        else:
            noktalar += "<i></i>"
    sayac = _sayac(kf, "k-igs", [_n(k) for k in range(saldiri + 1)], [yan(j) + .1 for j in range(saldiri)], T)
    turler = ""
    for r, (ad, a) in enumerate(adet.items()):
        kayit = int(dag.loc[dag.attack_cat == ad, "count"].iloc[0])
        t = dizi0 + r * satir_ara
        nk = ("".join(f'<i style="animation:k-ig-gel .3s ease {t + .15 + k * .04:.2f}s both"></i>' for k in range(int(a)))
              if a else "<em>1 noktadan az</em>")
        turler += (f'<div class="tur{"" if a else " az"}" data-c="{ad}" '
                   f'style="animation:k-ig-tur .45s ease {t:.2f}s both">'
                   f'<div class="ad"><b>{ad}</b><span>{SINIF_TR.get(ad, ("", ""))[0]}</span></div>'
                   f'<div class="nk">{nk}</div>'
                   f'<div class="say"><b>{int(a) if a else "<1"}</b> nokta<span>{_n(kayit)} kayıt</span></div></div>')
    # sonuc: saldiri kayitlarinin ne kadari en buyuk 3 turde (gercek kayit sayilarindan)
    sal_kayit = dag[dag.attack_cat != "Normal"].sort_values("count", ascending=False)
    ilk3 = sal_kayit.head(3)
    pay3 = 100 * float(ilk3["count"].sum()) / float(sal_kayit["count"].sum())
    son = _belir(kf, "k-igw", dizi0 + len(adet) * satir_ara + .5, T)
    ara = f"animation:k-ig-tur .45s ease {dizi0 - .3:.2f}s both"
    return (f'<style>{"".join(stil + kf)}</style><div class="k-igne">'
            f'<div class="bas">Her 1.000 kayıttan <b>{sayac}</b> tanesi saldırı</div>'
            f'<div class="ust"><span><i style="background:#D1D5DB"></i>normal ({normal})</span>'
            f'<span><i style="background:{VURGU}"></i>saldırı ({saldiri})</span>'
            f'<span>1 nokta ≈ {_n(toplam / N)} kayıt</span></div>'
            f'<div class="iz">{noktalar}</div>'
            f'<div class="ara" style="{ara}">1.000 noktadaki {saldiri} saldırı kaydının 9 türe dağılımı:</div>'
            f'{turler}'
            f'<div class="k-win" style="{son};margin-top:10px">Saldırı kayıtlarının %{_ekli(_d(pay3, 0))} yalnız 3 türde: '
            f'{", ".join(ilk3["attack_cat"])}</div>'
            '<div class="k-cap" style="margin-top:6px">Oranlar gerçek, ızgaradaki yerler temsili · bir türün üstüne '
            'gel, ızgarada nerede olduğu görünsün</div></div>')


def _hat_cizimi(V: dict, ek) -> str:
    """Veri hatti: kutular sirayla yanar, aradaki oklar yesile doner, her kutuda gercek sonuc belirir.
    ek: _ek_sutun sonucu (ozellik adiminda eklenen sutunlar) ya da None."""
    top, nrm = _normal(V)
    once, sonra = _kal(V, "satir"), _kal(V, "satir", "sonra")
    csv_mb, pq_mb = _fmt(V, "CSV", "disk_mb"), _fmt(V, "Parquet", "disk_mb")
    b = V["boy"]
    dugumler = [
        ("GİRDİ", "4 ham CSV", "başlıksız, kirli", _g(once, lambda x: f"{_n(x)} satır")),
        ("ADIM 2", "Şema", "49 sütun ad + tip", _g(len(V["sutunlar"]) if V["sutunlar"] else None,
                                                    lambda x: f"{_n(x)} sütun")),
        ("ADIM 3", "Temizlik", "tekrar, boşluk", _g(sonra, lambda x: f"{_n(x)} satır")),
        ("ADIM 4", "Dağılım", "dengesizlik", _g(100 * (1 - nrm / top) if top else None,
                                                lambda x: f"%{_d(x)} saldırı")),
        ("ADIM 5", "Parquet", "CSV ile kıyas", _g(csv_mb / pq_mb if csv_mb and pq_mb else None,
                                                  lambda x: f"{_d(x)} kat küçük")),
        ("ADIM 6", "Deney seti", "100k · 1M · 5M", _g(float(b["satir"].max()) if b is not None else None,
                                                       lambda x: f"{_n(x)} satıra kadar")),
        ("ADIM 7", "Özellik", "1 dk pencere",
         f"+{ek[1]} sütun<br>({ek[2]} özellik + {ek[3]} kaynak_dosya)" if ek else None),
        ("ÇIKTI", "Ekip", "Fetih · Ali · Burhan", "3 bölüm kullanıyor"),
    ]
    # yilan duzeni: ust satir soldan saga, alt satir sagdan sola; ok yonu buna gore
    yer = [(i + 1, 1) if i < 4 else (8 - i, 2) for i in range(len(dugumler))]
    ok_tur = ["", "sol", "sol", "sol", "ust", "sag", "sag", "sag"]
    T, bas, ara = 8.0, .4, .75
    kf, parca = [], []
    for i, (n, ad, d, v) in enumerate(dugumler):
        an = bas + i * ara
        p = an / T * 100
        son = "#9CA3AF" if i == 0 else VURGU
        kf.append(f"@keyframes k-hn{i} {{ 0%,{p:.2f}% {{ opacity:.4; border-color:#D1D5DB; transform:none; {SONUK} }} "
                  f"{p + 3:.2f}% {{ opacity:1; border-color:{VURGU}; transform:translateY(-3px); {PARLA} }} "
                  f"{p + 9:.2f}%,100% {{ opacity:1; border-color:{son}; transform:none; {SONUK} }} }}")
        if i:
            pa = (an - .3) / T * 100
            kf.append(f"@keyframes k-ha{i} {{ 0%,{pa:.2f}% {{ color:#D1D5DB; }} "
                      f"{pa + 2:.2f}% {{ color:{VURGU}; text-shadow:0 0 8px rgba(46,111,64,.6); }} "
                      f"{pa + 6:.2f}%,100% {{ color:{VURGU}; text-shadow:none; }} }}")
        ok = (f'<span class="ok {ok_tur[i]}"><span style="animation:k-ha{i} {T}s ease {BIR}">➜</span></span>'
              if i else "")
        deger = f'<span class="v" style="{_belir(kf, f"k-hv{i}", an + .25, T)}">{v or YOK}</span>'
        kol, sat = yer[i]
        parca.append(f'<div class="k-node{" gray" if i == 0 else ""}" style="grid-column:{kol};grid-row:{sat};'
                     f'animation:k-hn{i} {T}s ease {BIR}">{ok}'
                     f'<span class="n">{n}</span>{ad}<span class="d">{d}</span>{deger}</div>')
    return f'<style>{"".join(kf)}</style><div class="k-hat">{"".join(parca)}</div>'


def _huni(once, sonra, tekrar, bos, hatali):
    """Ham satir -> temiz satir: tekrarlar dokulurken cubuk daralir ve sayac iner (gercek sayilar)."""
    T, bas, bit, kare = 10.0, 1.2, 3.8, 20
    kayip, oran = once - sonra, 100 * sonra / once
    kf = []
    anlar = [bas + (bit - bas) * (i + 1) / kare for i in range(kare)]
    inen = _sayac(kf, "k-hi", [_n(once - kayip * i / kare) for i in range(kare)] + [_n(sonra)], anlar, T)
    p0, p1 = bas / T * 100, bit / T * 100
    kf.append(f"@keyframes k-hdar {{ 0%,{p0:.2f}% {{ width:100%; background:#9CA3AF; }} "
              f"{p1:.2f}%,96% {{ width:{oran:.1f}%; background:{VURGU}; }} 100% {{ width:100%; background:#9CA3AF; }} }}")
    satirlar = []
    if tekrar:
        silinen = _sayac(kf, "k-hs", [_n(tekrar * i / kare) for i in range(kare)] + [_n(tekrar)], anlar, T)
        satirlar.append(f'<div><span class="ok">−</span><b>{silinen}</b> birebir tekrar siliniyor '
                        f'(%{_d(100 * tekrar / once)})</div>')
    if kayip - (tekrar or 0) > 0:
        satirlar.append(f'<div><span class="ok">−</span><b>{_n(kayip - (tekrar or 0))}</b> satır zorunlu alan / etiket '
                        'kontrolünden geçmedi</div>')
    if bos:
        satirlar.append(f'<div style="{_belir(kf, "k-hb", bit + .5, T)}"><span class="ok">✓</span><b>{_n(bos)}</b> '
                        'boş hücre dolduruldu (satır kaybı yok)</div>')
    if hatali:
        satirlar.append(f'<div style="{_belir(kf, "k-ht", bit + 1.5, T)}"><span class="ok">✓</span><b>{_n(hatali)}</b> '
                        'tipe uymayan değer düzeltildi</div>')
    # dokulen tekrarlar: yalniz cubuk daralirken gorunur
    kf.append(f"@keyframes k-hdok {{ 0%,{p0:.2f}% {{ opacity:0; }} {p0 + 2:.2f}%,{p1 - 2:.2f}% {{ opacity:1; }} "
              f"{p1 + 1:.2f}%,100% {{ opacity:0; }} }}")
    damla = "".join(f'<i style="left:{oran + 1 + (i * 37 % 100) / 100 * (98 - oran):.1f}%;'
                    f'animation-delay:{-i * .13:.2f}s"></i>' for i in range(14))
    son = _belir(kf, "k-hy", bit + .1, T)
    return (f'<style>{"".join(kf)}</style><div class="k-huni">'
            f'<div class="b ham" style="width:100%">Ham log<span>{_n(once)} satır</span></div>'
            f'<div class="dok" style="animation:k-hdok {T}s linear {BIR}">{damla}</div>'
            '<div class="ara">' + "".join(satirlar) + '</div>'
            f'<div class="b temiz" style="animation:k-hdar {T}s ease-in-out {BIR}">Temiz veri'
            f'<span>{inen} satır</span></div>'
            f'<div class="son" style="{son}">'
            f'ham verinin %{_ekli(_d(oran))} kaldı</div></div>')


def _pencere_cizimi():
    """Temsili ornek: tek kaynak IP'nin baglantilari 1 dakikalik pencereye duser, iki ozellik sayilir."""
    T, bas, ara = 11.0, .6, .95
    olaylar = [("12:00:04", 80), ("12:00:11", 443), ("12:00:19", 80), ("12:00:27", 22),
               ("12:00:38", 53), ("12:00:51", 80), ("12:01:07", 80)]
    kf, kutu1, kutu2, portlar, anlar, port_anlar, gorulen = [], "", "", "", [], [], []
    for i, (saat, port) in enumerate(olaylar):
        an = bas + i * ara
        yeni = port not in gorulen
        cip = (f'<div class="cip" style="{_belir(kf, f"k-w{i}", an, T)}"><b>{saat}</b>port {port}</div>')
        if saat.startswith("12:00"):
            kutu1 += cip
            anlar.append(an)
            if yeni:
                gorulen.append(port)
                port_anlar.append(an + .25)
                portlar += f'<span class="k-tag" style="{_belir(kf, f"k-wp{port}", an + .25, T)}">{port}</span>'
        else:
            kutu2 += cip
    n, m = len(anlar), len(gorulen)
    say_b = _sayac(kf, "k-wb", list(range(n + 1)), anlar, T)
    say_p = _sayac(kf, "k-wf", list(range(m + 1)), port_anlar, T)
    sonuc = _belir(kf, "k-ws", bas + len(olaylar) * ara + .4, T)
    # tek satirlik ozet: sayilar yukaridaki ornek olaylardan turetilir
    ilk = [p for s, p in olaylar if s.startswith("12:00")]
    tekrar = max(set(ilk), key=ilk.count)
    sozle = {2: "iki", 3: "üç", 4: "dört", 5: "beş"}
    sonraki = ", ".join(s for s, _ in olaylar if not s.startswith("12:00"))
    ozet = (f"Örnek: 12:00'da {n} bağlantı var; port {tekrar} {sozle.get(ilk.count(tekrar), ilk.count(tekrar))} "
            f"kez geldiği için farklı port sayısı {m}. {sonraki} bir sonraki dakikaya sayılır.")
    _oynat_md("pencere",
        f'<style>{"".join(kf)}</style>'
        '<div class="k-soru">Aynı kaynak IP\'den gelen bağlantılar dakika dakika kutulanır:</div>'
        f'<div class="k-pen"><div class="kutu ana"><div class="bl">12:00 penceresi</div><div class="cipler">{kutu1}</div></div>'
        f'<div class="kutu"><div class="bl">12:01 penceresi</div><div class="cipler">{kutu2}</div></div></div>'
        f'<div class="k-not">{ozet}</div>'
        f'<div class="k-olc"><div><span>src_baglanti_1dk</span><b>{say_b}</b>bağlantı</div>'
        f'<div><span>src_farkli_port_1dk</span><b>{say_p}</b>farklı port<div class="pl">{portlar}</div></div></div>'
        f'<div class="k-win" style="{sonuc}">12:00 penceresindeki {n} satırın hepsine yazılır: bağlantı = {n}, '
        f'farklı port = {m} (aynı port bir kez sayılır)</div>'
        '<div class="k-cap" style="margin-top:6px">Temsili örnek: saatler ve portlar anlatım için seçildi.</div>',
        unsafe_allow_html=True)


def _sentetik_cizimi(gercek: float, toplam: float, gun: float | None):
    """5M setinin uretimi: kopyala, zamanda kaydir, sayilari oynat, is_synthetic = 1 damgala."""
    T = 12.0
    adimlar = [(.8, "1 · kopyala"), (2.8, "2 · zamanda kaydır"), (4.8, "3 · sayıları ~%1 oynat"),
               (6.8, "4 · damgala")]
    kay = int(round(gun)) if gun else 27
    ornek = [(1, 528, 531), (3, 132, 131), (5, 1470, 1458)]
    kf = []

    def doner(ad, an, once, sonra):
        """an saniyesinde eski deger yukari kayar, yenisi vurgulu gelir."""
        p = an / T * 100
        kf.append(f"@keyframes {ad}e {{ 0%,{p:.2f}% {{ opacity:1; transform:none; }} {p + 3:.2f}%,96% "
                  "{ opacity:0; transform:translateY(-12px); } 100% { opacity:1; } }")
        return (f'<span class="don"><span style="animation:{ad}e {T}s ease {BIR}">{once}</span>'
                f'<span class="y" style="{_belir(kf, ad + "y", an + .15, T)}">{sonra}</span></span>')

    govde = "".join(f'<tr><td>gerçek</td><td>{g}. gün</td><td>{b}</td><td>0</td></tr>' for g, b, _ in ornek)
    for i, (g, b, c) in enumerate(ornek):
        govde += (f'<tr class="kop" style="{_belir(kf, f"k-sk{i}", adimlar[0][0] + i * .25, T)}"><td>kopya</td>'
                  f'<td>{doner(f"k-sz{i}", adimlar[1][0] + i * .2, f"{g}. gün", f"{g + kay}. gün")}</td>'
                  f'<td>{doner(f"k-sb{i}", adimlar[2][0] + i * .2, b, c)}</td>'
                  f'<td>{doner(f"k-sd{i}", adimlar[3][0] + i * .2, 0, 1)}</td></tr>')
    rozet = ""
    for i, (an, ad) in enumerate(adimlar):
        p = an / T * 100
        kf.append(f"@keyframes k-sa{i} {{ 0%,{p:.2f}% {{ background:#F3F4F6; color:#6B7280; transform:none; }} "
                  f"{p + 2:.2f}% {{ background:{VURGU}; color:#FFFFFF; transform:scale(1.08); }} "
                  f"{p + 4:.2f}%,96% {{ background:{VURGU}; color:#FFFFFF; transform:none; }} "
                  "100% { background:#F3F4F6; color:#6B7280; } }")
        rozet += f'<span style="animation:k-sa{i} {T}s ease {BIR}">{ad}</span>'
    sentetik = toplam - gercek
    kopya = int(-(-toplam // gercek)) - 1
    pg = 100 * gercek / toplam
    p0 = 8.4 / T * 100
    kf.append(f"@keyframes k-scub {{ 0%,{p0:.2f}% {{ width:0; }} {p0 + 12:.2f}%,96% {{ width:{100 - pg:.1f}%; }} "
              "100% { width:0; } }")
    son = _belir(kf, "k-sson", 9.9, T)
    _oynat_md("sentetik", 
        f'<style>{"".join(kf)}</style><div class="k-adimlar">{rozet}</div>'
        '<table class="k-tbl k-sent"><tr><th></th><th>zaman</th><th>sbytes</th><th>is_synthetic</th></tr>'
        f'{govde}</table>'
        f'<div class="k-bes"><div class="g" style="width:{pg:.1f}%">gerçek {_n(gercek)}</div>'
        f'<div class="s" style="animation:k-scub {T}s ease-in-out {BIR}">sentetik {_n(sentetik)}</div></div>'
        f'<div class="k-win" style="{son}">{kopya} kopya = {_n(kopya * gercek)} satır üretildi, içinden '
        f'{_n(sentetik)} tanesi rastgele alındı → toplam {_n(toplam)}</div>'
        f'<div class="k-cap" style="margin-top:6px">Satır değerleri temsili; toplamlar gerçek. Zaman kaydırma adımı '
        f'verinin kendi süresi (≈{kay} gün).</div>',
        unsafe_allow_html=True)


def adim_temizlik(proje: Path, V: dict):
    raw = proje / "data" / "raw"
    once, sonra = _kal(V, "satir"), _kal(V, "satir", "sonra")
    tekrar, bos, hatali = _kal(V, "tekrar_eden_satir"), _kal(V, "eksik_hucre"), _kal(V, "hatali_tip")
    oran = 100 * tekrar / once if once and tekrar is not None else None
    _baslik("Veri temizliği: tekrarlar silindi, boş hücreler ve sınıf yazımları düzeltildi")
    _serit(("SORUN", f"Satırların %{_ekli(_g(oran, _d) or YOK)} birebir tekrar, {_g(bos, lambda x: _d(x / 1e6))} "
                     "milyon hücre boş, aynı sınıf farklı yazılmış."),
           ("NE YAPTIM", "Tekrarları sildim, boşlukları doldurdum, sınıf adlarını tek yazıma indirdim; her "
                         "kontrolü önce ve sonra ölçtüm."))
    sol, sag = _govde()
    with sol:
        t1, t2 = st.tabs(["Önce / sonra", "▶ Canlı: ham yazımlar"])
        with t1:
            kal = V["kal"]
            if kal is None:
                _yok("kalite_once_sonra.csv")
            else:
                if once and sonra is not None:
                    _oynat_md("huni", _huni(once, sonra, tekrar, bos, hatali))
                satirlar = [
                    ("Toplam satır", "4 ham dosya birlikte", "satir",
                     f"Tekrarlar silindi: {_n(once - sonra)} satır azaldı"),
                    ("Birebir aynı satır", "49 alanın hepsi aynı", "tekrar_eden_satir",
                     "Tek kopyası bırakıldı"),
                    ("Boş hücre", "HTTP / FTP alanları ve saldırı adı", "eksik_hucre",
                     "Satır silinmeden dolduruldu: port → -1 · sayı → 0 · saldırı adı → Normal"),
                    ("Tipine uymayan değer", "port alanında sayı olmayan yazı", "hatali_tip",
                     "<code>try_cast</code> ile bulundu, -1 yapıldı"),
                    ("NaN / sonsuz sayı", "ondalıklı sütunlarda", "nan_inf",
                     "Arandı, hiç yok"),
                    ("Etiket çelişkisi", "label = 0 ama saldırı adı var, ya da tersi", "etiket_tutarsiz",
                     "Arandı, hiç yok"),
                ]
                govde = "".join(
                    f'<tr><td>{ad}<span class="alt">{alt}</span></td><td class="num b">{_n(kal.loc[k, "once"])}</td>'
                    f'<td class="num g">{_n(kal.loc[k, "sonra"])}</td><td class="how">{ne}</td></tr>'
                    for ad, alt, k, ne in satirlar if k in kal.index)
                st.markdown('<table class="k-tbl kal"><tr><th>Kontrol</th><th style="text-align:right">Önce</th>'
                            '<th style="text-align:right">Sonra</th><th>Ne yapıldı</th></tr>' + govde + '</table>',
                            unsafe_allow_html=True)
        with t2:
            ham_dosyalar = tuple(str(raw / f"UNSW-NB15_{i}.csv") for i in range(1, 5))
            if not all(Path(p).exists() for p in ham_dosyalar):
                _yok("Ham CSV dosyaları")
            else:
                etiket = f"▶  4 ham dosyada attack_cat sütununu tara ({_n(once)} satır)" if once else \
                    "▶  4 ham dosyada attack_cat sütununu tara"
                if st.button(etiket, type="primary", key="k_tara"):
                    cubuk = st.progress(0.0)

                    def ilerleme(sira, okunan):
                        durum = (f"{sira + 1}. dosya okunuyor" if sira < len(ham_dosyalar) else "yazımlar sayılıyor")
                        cubuk.progress(sira / len(ham_dosyalar), text=f"{durum}… · okunan satır: {_n(okunan)}")

                    sonuc = _ham_attack_cat_say(ham_dosyalar, ilerleme)
                    cubuk.empty()
                    st.session_state["k_tarama"] = sonuc
                    st.session_state["k_tarama_no"] = st.session_state.get("k_tarama_no", 0) + 1
                if isinstance(st.session_state.get("k_tarama"), tuple) and \
                        not any(str(v).startswith("'") for v in st.session_state["k_tarama"][0].index):
                    ham, n, sure = st.session_state["k_tarama"]
                    no = st.session_state["k_tarama_no"]
                    st.markdown(f"<style>@keyframes k-tarandi{no} {{ from {{ background:#2E6F40; color:#FFFFFF; }} "
                                f"to {{ background:#F0FDF4; color:#111827; }} }}</style>"
                                f'<div style="font-size:21px;font-weight:700;border-radius:10px;padding:8px 14px;'
                                f'margin-bottom:10px;background:#F0FDF4;animation:k-tarandi{no} 1.8s ease">'
                                f'✓ {no}. tarama bitti: {_n(n)} satır · {_d(sure)} sn · {len(ham)} farklı yazım</div>',
                                unsafe_allow_html=True)
                    st.markdown(_esleme_html(ham, no), unsafe_allow_html=True)
                    with st.expander("Bütün ham değerler"):
                        tablo = pd.DataFrame({"ham değer": [f"'{v}'".replace(" ", "␣") if v else "(boş)"
                                                            for v in ham.index],
                                              "satır": ham.values,
                                              "temiz sınıf": [_yazim_temiz(v) for v in ham.index]})
                        st.dataframe(tablo, hide_index=True, width="stretch", height=(len(tablo) + 1) * 35 + 3)
    with sag:
        _neden("Tekrar eden satırları neden sildim?",
               "49 alanın zaman damgası dahil birebir aynı olması, aynı bağlantının iki kez kaydedildiğini gösterir. "
               "Silmeseydim aynı kayıt hem eğitim hem test verisine düşer, model başarısı yapay olarak yüksek çıkardı.")
        _kod(KOD_TEMIZLIK)
    _sayilar([
        ("Temiz satır", _g(sonra, _n), f"önce {_g(once, _n) or YOK}"),
        ("Silinen tekrar", _g(tekrar, _n), f"satırların %{_ekli(_g(oran, _d) or YOK)}"),
        ("Doldurulan boş hücre", _g(bos, _n), "sonra: 0"),
        ("Düzeltilen tip", _g(hatali, _n), "sonra: 0"),
        ("Spark: temizlik", _g(_olc(V, "temizlik_count"), _s), "temizle + count"),
    ], "kalite_once_sonra.csv · kubra_olcumler.csv")


def adim_dagilim(proje: Path, V: dict):
    dag = V["dag"]
    top, nrm = _normal(V)
    yuzde = 100 * nrm / top if top else None
    mn = dag.loc[dag["count"].idxmin()] if dag is not None else None
    sal_yuzde = 100 - yuzde if yuzde is not None else None
    _baslik(f"Sınıf dağılımı: %{_g(yuzde, _d, 2) or YOK} Normal, %{_g(sal_yuzde, _d, 2) or YOK} Saldırı")
    _serit(("SORUN", "2.059.414 temiz kaydın yalnızca 99.643 tanesi (%4,84) saldırı; Worms sınıfında sadece 171 kayıt var."),
           ("NE YAPTIM", '10 sınıfın dağılımını <code>groupBy("attack_cat").count()</code> ile çıkardım ve model bölümü için dengesizlik oranını (11.461 kat) raporladım.'))
    sol, sag = _govde()
    with sol:
        t0, t1 = st.tabs(["1.000 nokta görünümü", "Sınıf sayıları (grafik)"])
        with t0:
            if dag is None:
                _yok("sinif_dagilimi.csv")
            else:
                _oynat_md("igne", _igne_cizimi(dag))
        with t1:
            a, b, _ = st.columns([1, 1, 1.4])
            log = a.toggle("Logaritmik ölçek", value=False, key="k_log")
            normalsiz = b.toggle("Normal'i gizle", value=False, key="k_nrm")
    with sag:
        _neden("Neden sınıf dağılımına baktım?",
               f"Her kayda “normal” diyen bir model bile %{_g(yuzde, _d) or YOK} doğruluk alır ama tek bir saldırıyı "
               "yakalayamaz. Bu yüzden ekip accuracy yerine Precision, Recall ve F1 kullanıyor (Ali'nin bölümü).")
        _kod(KOD_DAGILIM)
    with t1:
        if dag is None:
            _yok("sinif_dagilimi.csv")
        else:
            veri = (dag if not normalsiz else dag[dag.attack_cat != "Normal"]).copy()
            veri["taban"] = 1
            veri["etiket"] = veri["count"].map(_n)
            veri["oran"] = veri["oran_%"].map(lambda v: f"%{_d(v, 2)}")
            ymax = float(veri["count"].max())
            eksen = alt.Axis(labelFontSize=16, titleFontSize=17, labelExpr=TR_EKSEN)
            y_enc = (alt.Y("count:Q", title="kayıt sayısı (log)", axis=eksen,
                           scale=alt.Scale(type="log", domain=[1, ymax * 3]))
                     if log else
                     alt.Y("count:Q", title="kayıt sayısı", axis=eksen, scale=alt.Scale(domain=[0, ymax * 1.15])))
            enc = dict(
                x=alt.X("attack_cat:N", sort=SINIF_SIRASI, title=None,
                        axis=alt.Axis(labelAngle=-25, labelFontSize=17, labelOverlap=False)),
                y=y_enc, color=_bar_renk("attack_cat"),
                tooltip=[alt.Tooltip("attack_cat", title="sınıf"), alt.Tooltip("etiket", title="kayıt"),
                         alt.Tooltip("oran", title="oran")])
            if log:
                enc["y2"] = alt.Y2("taban:Q")
            g = alt.Chart(veri).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(**enc)
            yazi = alt.Chart(veri).mark_text(dy=-9, fontSize=15, fontWeight="bold").encode(
                x=alt.X("attack_cat:N", sort=SINIF_SIRASI), y=y_enc, text="etiket:N")
            # "buraya bak" isaretleri: en nadir sinif ve Normal'in payi
            nadir = veri.loc[veri["count"].idxmin()]
            isaret = [{"attack_cat": nadir.attack_cat, "count": nadir["count"] * 12 if log else
                       nadir["count"] + ymax * 0.18, "t": "en nadir sınıf\n▼", "renk": "#111827"}]
            if not normalsiz and yuzde is not None:
                n_say = float(veri.loc[veri.attack_cat == "Normal", "count"].iloc[0])
                isaret.append({"attack_cat": "Normal", "count": n_say ** 0.5 if log else n_say / 2,
                               "t": f"%{_d(yuzde)}\nnormal", "renk": "#FFFFFF"})
            ok = alt.Chart(pd.DataFrame(isaret)).mark_text(fontSize=17, fontWeight="bold", lineBreak="\n",
                                                          baseline="bottom").encode(
                x=alt.X("attack_cat:N", sort=SINIF_SIRASI), y=y_enc, text="t:N",
                color=alt.Color("renk:N", scale=None))
            _grafik("k_grd_dag", (g + yazi + ok).properties(height=330).configure(background="#FFFFFF"), width="stretch")
    canli = None
    pq = proje / "data" / "parquet" / "unsw_nb15_clean"
    if pq.exists() and dag is not None:
        say, sure = _canli_sinif_say(str(pq))
        ayni = all(say.get(r.attack_cat) == r["count"] for _, r in dag.iterrows())
        canli = (_s(sure, 2), "CSV ile birebir aynı" if ayni else "CSV'deki sayılardan farklı!")
    _sayilar([
        ("Temiz satır", _g(top, _n), f"{len(dag) if dag is not None else YOK} sınıf"),
        ("Normal", _g(yuzde, lambda x: f"%{_d(x, 2)}"), f"{_g(nrm, _n) or YOK} kayıt"),
        ("Saldırı", _g(100 - yuzde if yuzde is not None else None, lambda x: f"%{_d(x, 2)}"),
         f"{_g(top - nrm if top else None, _n) or YOK} kayıt"),
        ("En nadir sınıf", mn.attack_cat if mn is not None else None,
         f"sadece {_n(mn['count'])} kayıt" if mn is not None else ""),
        ("Canlı sayım (Parquet)", canli[0] if canli else None, canli[1] if canli else ""),
    ], "sinif_dagilimi.csv · data/parquet/unsw_nb15_clean", vurgu=1)


def _sutun_cizimi(satir=6, sutun=14, secili=(3, 9)):
    """Temsili okuma animasyonu: CSV butun hucreleri sirayla okur, Parquet yalniz gereken iki sutunu.

    Sure olcumu degil, okunan veri miktarini gosterir. Bir kez CSS ile oynar; sayaclar @property ile sayar."""
    T, bas, adim_csv, adim_pq = 9.0, 0.5, 0.075, 0.16
    toplam, gerekli = satir * sutun, satir * len(secili)
    yuzde = lambda sn: sn / T * 100
    bit_csv, bit_pq = bas + toplam * adim_csv, bas + satir * adim_pq
    kf = []

    def hucre(ad, an, son):
        """an saniyesinde parlayip son rengine donen, dongu sonunda sonen hucre."""
        p0 = yuzde(an)
        kf.append(f"@keyframes {ad} {{ 0%,{p0:.2f}% {{ background:#F3F4F6; transform:none; }} "
                  f"{p0 + .6:.2f}% {{ background:#111827; transform:scale(1.28); }} "
                  f"{p0 + 3:.2f}%,95% {{ background:{son}; transform:none; }} 100% {{ background:#F3F4F6; }} }}")

    csv = ""
    for i in range(toplam):
        lazim = i % sutun in secili
        hucre(f"k-c{i}", bas + i * adim_csv, VURGU if lazim else GRI)
        csv += f'<div style="animation:k-c{i} {T}s linear {BIR}"></div>'
    for r in range(satir):
        hucre(f"k-p{r}", bas + r * adim_pq, VURGU)
    pq = "".join(f'<div style="animation:k-p{r} {T}s linear {BIR}"></div>' if j in secili else '<div class="atla"></div>'
                 for r in range(satir) for j in range(sutun))

    for ad, son, bit in (("csv", toplam, bit_csv), ("pq", gerekli, bit_pq)):
        kf.append(f"@keyframes k-say-{ad} {{ 0%,{yuzde(bas):.2f}% {{ --k-n:0; }} {yuzde(bit):.2f}%,95% {{ --k-n:{son}; }} "
                  "100% { --k-n:0; } }")
        p1 = yuzde(bit)
        kf.append(f"@keyframes k-bit-{ad} {{ 0%,{p1:.2f}% {{ opacity:0; transform:scale(.6); }} "
                  f"{p1 + 2:.2f}% {{ opacity:1; transform:scale(1.12); }} {p1 + 4:.2f}%,95% {{ opacity:1; transform:none; }} "
                  "100% { opacity:0; } }")

    kolon = f"grid-template-columns:repeat({sutun}, 1fr)"
    adlar = "".join(f'<span style="grid-column:{j + 1};grid-row:1">{ad}</span>'
                    for j, ad in zip(secili, ("attack_cat", "sbytes")))

    def panel(ad, baslik, hucreler, rozet, aciklama, renk):
        return (f'<div class="k-fmt"><div class="t" style="color:{renk}">{baslik}</div>'
                f'<div class="k-kolad" style="{kolon}">{adlar}</div>'
                f'<div class="k-grid" style="{kolon}">{hucreler}</div>'
                f'<div class="k-durum"><div class="say">okunan: <b style="animation:k-say-{ad} {T}s linear {BIR}">'
                f'</b> / {toplam} hücre</div><span class="rz {ad}" style="animation:k-bit-{ad} {T}s ease {BIR}">{rozet}'
                f'</span></div><div class="s">{aciklama}</div></div>')

    _oynat_md("sutun", 
        "<style>" + "".join(kf) + "</style>"
        '<div class="k-soru">Soruya <b>yalnız 2 sütun</b> lazım. İki format ne kadar veri okuyor?</div>'
        '<div class="k-iki">'
        + panel("csv", "CSV · satır satır saklar", csv, f"{toplam - gerekli} hücre boşa",
                "Her satır baştan sona okunur; 49 alanın hepsi metinden sayıya çevrilir.", "#111827")
        + panel("pq", "Parquet · sütun sütun saklar", pq, "✓ boşa okuma yok",
                "Yalnız istenen sütunlar okunur (<b>column pruning</b>); aynı tip değerler yan yana, iyi sıkışır.", VURGU)
        + '</div><div class="k-lej"><span style="background:#2E6F40;margin-left:0"></span>gereken veri'
          '<span style="background:#9CA3AF"></span>boşa okunan<span style="background:#111827"></span>şu an okunan</div>'
          '<div class="k-cap">Temsili çizim (6 satır, 14 sütun): okunan veri miktarını gösterir, süre ölçümü değildir.</div>',
        unsafe_allow_html=True)


def adim_format(proje: Path, V: dict):
    csv_yol = proje / "data" / "csv" / "unsw_nb15_clean_csv"
    pq_yol = proje / "data" / "parquet" / "unsw_nb15_clean"
    csv_mb, pq_mb = _fmt(V, "CSV", "disk_mb"), _fmt(V, "Parquet", "disk_mb")
    kat = csv_mb / pq_mb if csv_mb and pq_mb else None
    q_csv, q_pq = _fmt(V, "CSV", "iki_sutun_sorgu_sn"), _fmt(V, "Parquet", "iki_sutun_sorgu_sn")
    pq_hizli = q_csv is not None and q_pq is not None and q_pq < q_csv
    l_csv, l_pq = _disk(V, "linux_diski", "CSV"), _disk(V, "linux_diski", "Parquet")
    temiz = _pq(proje, "unsw_nb15_clean")
    _baslik("Format karşılaştırması: aynı 2.059.414 kayıt CSV ve Parquet olarak ölçüldü")
    _serit(("SORUN", f"Aynı temiz veri CSV'de {_g(csv_mb, _m, 0) or YOK}, Parquet'te {_g(pq_mb, _m, 0) or YOK} yer kaplıyor; "
                     "okuma süresi de formata ve diske göre değişiyor."),
           ("NE YAPTIM", "Temiz veriyi iki formatta yazdım; 3 senaryonun süresini Spark'ta 3 tekrarla, ayrıca Linux ve "
                         "Windows diskinde ölçtüm (Burhan ile ortak)."))
    sol, sag = _govde()
    with sol:
        t1, t2, t3 = st.tabs(["Nasıl saklar?", "▶ Canlı yarış", "Spark ölçümü"])
        with t1:
            _sutun_cizimi()
        with t2:
            st.markdown("Soru: *“Her saldırı türünde ortalama kaç bayt gönderiliyor?”* "
                        "49 sütundan sadece 2'si gerekli.")
            if not (csv_yol.exists() and pq_yol.exists()):
                _yok("data/csv ve data/parquet klasörleri")
            else:
                if st.button("▶  Yarışı başlat", type="primary", key="k_yaris"):
                    with st.spinner("Parquet okunuyor…"):
                        t_pq, n_pq, sonuc = _yaris(pq_yol, "parquet")
                    with st.spinner("CSV okunuyor…"):
                        t_csv, n_csv, _ = _yaris(csv_yol, "csv")
                    st.session_state["k_yaris_sonuc"] = (t_csv, n_csv, t_pq, n_pq, sonuc)
                    st.session_state["k_yaris_no"] = st.session_state.get("k_yaris_no", 0) + 1
                if "k_yaris_sonuc" in st.session_state:
                    t_csv, n_csv, t_pq, n_pq, sonuc = st.session_state["k_yaris_sonuc"]
                    st.markdown(_yaris_html(t_csv, t_pq, n_pq, st.session_state.get("k_yaris_no", 0)),
                                unsafe_allow_html=True)
        with t3:
            if V.get("disk") is not None:
                senler = [("Satır sayma", "count"), ("Tüm sütunları tarama", "tam_tarama"),
                          ("2 sütunlu sorgu", "iki_sutun_sorgu")]
                govde = ""
                for ad, sn in senler:
                    hucre = ""
                    for konum in ("linux_diski", "proje_diski"):
                        a, b = _disk(V, konum, "CSV", sn), _disk(V, konum, "Parquet", sn)
                        ka = "g" if a is not None and b is not None and a < b else ""
                        kb = "g" if a is not None and b is not None and b < a else ""
                        hucre += (f'<td class="num {ka}">{_g(a, _d, 2) or "—"}</td>'
                                  f'<td class="num {kb}">{_g(b, _d, 2) or "—"}</td>')
                    govde += f"<tr><td>{ad}</td>{hucre}</tr>"
                st.markdown('<div class="k-alt2" style="margin-top:0">Aynı ölçüm iki diskte (sn · 3 tekrar, medyan)</div>'
                            '<table class="k-tbl"><tr><th></th><th colspan="2" style="text-align:center">Linux diski</th>'
                            '<th colspan="2" style="text-align:center">Windows diski (/mnt/c)</th></tr>'
                            '<tr><th>Senaryo</th><th style="text-align:right">CSV</th><th style="text-align:right">Parquet</th>'
                            '<th style="text-align:right">CSV</th><th style="text-align:right">Parquet</th></tr>'
                            + govde + '</table><div class="k-cap" style="margin-top:6px">Aynı dosyalar, aynı kod. '
                            'Windows diskinden okumak iki formatı da 15–30 kat yavaşlatıyor; Linux diskinde Parquet '
                            'her senaryoda önde.</div>', unsafe_allow_html=True)
            f = V["fmt"]
            if f is None:
                _yok("csv_vs_parquet.csv")
            else:
                satirlar = [("Diskte boyut (MB)", "disk_mb", 2), ("Yazma (sn)", "yazma_sn", 1),
                            ("Satır sayma (sn)", "count_sn", 1), ("Tüm sütunları tarama (sn)", "tam_tarama_sn", 1),
                            ("2 sütunlu sorgu (sn)", "iki_sutun_sorgu_sn", 2),
                            ("inferSchema ile okuma (sn)", "inferSchema_okuma_sn", 1)]
                govde = ""
                for ad, k, h in satirlar:
                    a, b = _fmt(V, "CSV", k), _fmt(V, "Parquet", k)
                    ka = "g" if a is not None and b is not None and a < b else ""
                    kb = "g" if a is not None and b is not None and b < a else ""
                    govde += (f'<tr><td>{ad}</td><td class="num {ka}">{_g(a, _d, h) or "—"}</td>'
                              f'<td class="num {kb}">{_g(b, _d, h) or "—"}</td></tr>')
                st.markdown('<div class="k-alt2">İlk ölçüm · Windows diski (/mnt/c)</div>'
                            '<table class="k-tbl"><tr><th>Spark · 3 tekrar, medyan</th>'
                            '<th style="text-align:right">CSV</th><th style="text-align:right">Parquet</th></tr>'
                            + govde + '</table><div class="k-cap" style="margin-top:6px">Yeşil: o satırda daha '
                            'iyi olan format · “—”: ölçülmedi</div>', unsafe_allow_html=True)
    with sag:
        if l_csv and l_pq and l_pq < l_csv:
            metin = (f"Parquet sütun bazlı saklar; sorgu yalnız gereken sütunları okur ve veri diskte "
                     f"{_g(kat, _d) or YOK} kat az yer kaplar. Linux diskinde 2 sütunlu sorgu Parquet'te "
                     f"{_d(l_csv / l_pq)} kat hızlı. İlk ölçümde Parquet yavaş görünmüştü"
                     + (f" (CSV {_s(q_csv)}, Parquet {_s(q_pq)})" if q_csv is not None and q_pq is not None else "")
                     + "; sebep Windows diskinden (/mnt/c) okumaktı, orada her dosya erişimi yavaş ve dalgalı.")
        elif pq_hizli:
            metin = (f"Parquet sütun bazlı saklar; sorgu yalnız gereken sütunları okur ve veri diskte "
                     f"{_g(kat, _d) or YOK} kat az yer kaplar. Spark ölçümümüzde 2 sütunlu sorgu da Parquet'te "
                     f"{_d(q_csv / q_pq)} kat hızlı çıktı.")
        else:
            metin = (f"Parquet diskte {_g(kat, _d) or YOK} kat az yer kaplar ve şemayı içinde taşır, tip hatası "
                     "riski kalmaz. Tek makinedeki Spark ölçümünde ise 2 sütunlu sorgu CSV'de daha hızlıydı"
                     + (f" ({_s(q_csv)} ve {_s(q_pq)})" if q_csv is not None and q_pq is not None else "")
                     + "; bu yüzden kazancı hızda değil diskte ve güvenilirlikte görüyorum.")
        _neden("Neden Parquet?", metin)
        _kod(KOD_FORMAT)
    yaris = st.session_state.get("k_yaris_sonuc")
    _sayilar([
        ("Satır · sütun", f"{_n(temiz['satir'])} · {temiz['sutun']}" if temiz else None, "temiz veri"),
        ("CSV diskte", _g(csv_mb, _m, 0), "düz metin"),
        ("Parquet diskte", _g(pq_mb, _m, 0), f"{_g(kat, _d) or YOK} kat küçük"),
        ("Spark: 2 sütunlu sorgu", f"{_d(l_csv, 2)} · {_d(l_pq, 2)} sn", "CSV · Parquet · Linux diski")
        if l_csv and l_pq else
        ("Spark: 2 sütunlu sorgu", f"{_d(q_csv, 1)} · {_d(q_pq, 1)} sn" if q_csv and q_pq else None,
         "CSV · Parquet"),
        ("Canlı yarış (pyarrow)", f"{_d(yaris[0], 1)} · {_d(yaris[2], 1)} sn" if yaris else None,
         "CSV · Parquet" if yaris else ""),
    ], "csv_vs_parquet.csv · csv_vs_parquet_disk.csv · canlı ölçüm", vurgu=2)


def adim_boyut(proje: Path, V: dict):
    b = V["boy"]
    temiz_satir = _kal(V, "satir", "sonra")
    sent = float(b["sentetik"].sum()) if b is not None else None
    oranlar = (float(b["saldiri_%"].min()), float(b["saldiri_%"].max())) if b is not None else None
    oran_txt = (f"%{_d(oranlar[0], 2)}" if oranlar[0] == oranlar[1] else
                f"%{_d(oranlar[0], 2)} – %{_d(oranlar[1], 2)}") if oranlar else None
    _baslik("3 deney boyutu: 100 bin · 1 milyon · 5 milyon")
    _serit(("SORUN", f"Ekip, veri büyüdükçe süre ve belleğin nasıl değiştiğini ölçecek; temiz gerçek veri "
                     f"{_g(temiz_satir, _n) or YOK} satır, 5 milyona yetmiyor."),
           ("NE YAPTIM", "100k ve 1M'yi gerçek veriden <b>seed = 42</b> ile seçtim. 5M için gerçek veriyi zamanda "
                         "kaydırıp ±%1 gürültü ekledim."))
    sol, sag = _govde()
    with sol:
        if b is None:
            _yok("veri_boyutlari.csv")
        else:
            t0, t1, t2 = st.tabs(["5M nasıl üretildi?", "Gerçek / sentetik", "▶ Canlı: seti aç"])
            with t0:
                bes = b.loc[b["sentetik"] > 0]
                if bes.empty:
                    _yok("sentetik set (veri_boyutlari.csv)")
                else:
                    tp = _pq(proje, "unsw_nb15_clean", zaman=True)
                    gun = (tp["t1"] - tp["t0"]) / 86400 if tp and "t0" in tp else None
                    r = bes.iloc[0]
                    _sentetik_cizimi(float(r["gercek"]), float(r["gercek"] + r["sentetik"]), gun)
            with t1:
                uzun = b.melt(id_vars="set", value_vars=["gercek", "sentetik"], var_name="tür", value_name="kayıt")
                uzun["tür"] = uzun["tür"].map({"gercek": "gerçek", "sentetik": "sentetik"})
                uzun["etiket"] = uzun["kayıt"].map(_n)
                y_set = alt.Y("set:N", title=None, sort=list(b["set"]),
                              axis=alt.Axis(labelFontSize=18, labelExpr="replace(datum.value, '_SENTETIK', '')"))
                cubuk = alt.Chart(uzun).mark_bar().encode(
                    y=y_set,
                    x=alt.X("kayıt:Q", title="kayıt", axis=alt.Axis(labelFontSize=15, titleFontSize=16,
                                                                     labelExpr=TR_EKSEN)),
                    color=alt.Color("tür:N", scale=alt.Scale(domain=["gerçek", "sentetik"], range=[VURGU, "#D1D5DB"]),
                                    legend=alt.Legend(title=None, labelFontSize=17, orient="top")),
                    tooltip=["set", "tür", alt.Tooltip("etiket", title="kayıt")])
                # "buraya bak": kucuk setlerde cubugun sonunda, sentetik sette iki parcanin icinde yazi
                isaret = []
                for _, r in b.iterrows():
                    if r["sentetik"] > 0:
                        isaret.append({"set": r["set"], "x": r["gercek"] / 2, "t": f"gerçek {_n(r['gercek'])}",
                                       "renk": "#FFFFFF", "hiza": "center"})
                        isaret.append({"set": r["set"], "x": r["gercek"] + r["sentetik"] / 2,
                                       "t": f"sentetik {_n(r['sentetik'])} · is_synthetic = 1",
                                       "renk": "#111827", "hiza": "center"})
                    else:
                        isaret.append({"set": r["set"], "x": r["satir"], "t": f"  {_n(r['satir'])} · tamamı gerçek",
                                       "renk": "#111827", "hiza": "left"})
                isd = pd.DataFrame(isaret)
                katman = cubuk
                for (hiza, renk), p_ in isd.groupby(["hiza", "renk"]):
                    # renk sabit verilir: cubuklarin renk olcegiyle karismasin
                    katman += alt.Chart(p_).mark_text(fontSize=17, fontWeight="bold", align=hiza, color=renk).encode(
                        y=y_set, x=alt.X("x:Q", stack=None), text="t:N")
                _grafik("k_gry_boy", katman.properties(height=250).configure(background="#FFFFFF"), width="stretch")
                st.markdown('<div class="k-note"><b>Sınırlama ve sıkıştırma bulgusu:</b> 5M seti yalnız <b>süre ve bellek ölçeklenmesini</b> '
                            'ölçmek içindir; model doğruluğu gerçek veride değerlendirilir. Satır başına Parquet boyutu 1M gerçek sette '
                            '<b>111 bayt</b> iken 5M sentetik sette <b>129 bayt</b> (+%16): eklenen ±%1 gürültü ve zaman kaydırması tekrar '
                            'eden değer dizilerini bozduğu için sıkıştırma oranı düşer.</div>',
                            unsafe_allow_html=True)
            with t2:
                yollar = {r["set"].replace("_SENTETIK", " (sentetik)"): r["klasor"] for _, r in b.iterrows()}
                c1, c2 = st.columns([2, 1], vertical_alignment="center")
                secim = c1.radio("Set", list(yollar), horizontal=True, label_visibility="collapsed", key="k_set")
                yol = proje / yollar[secim]
                if not yol.exists():
                    _yok(yollar[secim])
                elif c2.button("▶  Oku", type="primary", key="k_oku", width="stretch"):
                    import pyarrow.dataset as ds
                    t0 = time.perf_counter()
                    d = ds.dataset(str(yol), format="parquet")
                    df = d.to_table(columns=["is_synthetic", "label"]).to_pandas()
                    sure = time.perf_counter() - t0
                    st.markdown(f'<div class="k-win">{_n(len(df))} satır · {_n((df.is_synthetic == 0).sum())} gerçek '
                                f'· {_n(df.is_synthetic.sum())} sentetik · {_d(sure, 2)} sn</div>',
                                unsafe_allow_html=True)
                    basliklar = {"srcip": "Kaynak IP", "dstip": "Hedef IP", "proto": "Protokol",
                                 "attack_cat": "Saldırı türü", "label": "Saldırı mı? (0/1)",
                                 "is_synthetic": "Sentetik mi? (0/1)"}
                    st.markdown(f'<div class="k-not">{_n(len(df))} satırın tamamı okundu · aşağıda yalnız ilk 4 '
                                'satır (örnek) · her satır bir ağ bağlantısı · 0 = hayır, 1 = evet</div>',
                                unsafe_allow_html=True)
                    ornek = d.head(4, columns=list(basliklar)).to_pandas().rename(columns=basliklar)
                    st.markdown(ornek.to_html(index=False, border=0, classes="k-ham"), unsafe_allow_html=True)
    with sag:
        _neden("5M'yi neden sentetik ürettim?",
               f"Temiz gerçek veri {_g(temiz_satir, _n) or YOK} satır; 5 milyonluk ölçek deneyine yetmiyordu. "
               "Sentetik satırları <code>is_synthetic = 1</code> ile işaretledim; 5M'yi yalnız süre ve bellek "
               "ölçümü için kullanıyoruz, model başarısı için değil.")
        _kod(KOD_BOYUT)
    ogeler = []
    if b is not None:
        for _, r in b.iterrows():
            ad = r["set"].replace("_SENTETIK", " (sentetik)")
            ogeler.append((ad, _m(r["disk_mb"], 1), f"yazma {_s(r['yazma_sn'])} · {_n(r['satir'])} satır"))
    else:
        ogeler = [("100k", None, ""), ("1M", None, ""), ("5M", None, "")]
    ogeler += [("Sentetik satır", _g(sent, _n), "is_synthetic = 1"),
               ("Saldırı oranı", oran_txt, "üç sette")]
    _sayilar(ogeler, "veri_boyutlari.csv", vurgu=len(ogeler) - 1)


def _ozellik_ipucu_css() -> str:
    """Ozellik dugmelerinin ustune imlec gelince aciklama balonu (secmeden once okunabilsin)."""
    kurallar = []
    for i, (ad, hesap, bakis) in enumerate(OZELLIK_TR.values(), 1):
        metin = f"{ad}: {bakis} Hesap: {hesap}".replace('"', "'")
        kurallar.append(f'.st-key-k_oz [role="radiogroup"] > div:nth-child({i}):hover::after {{ content:"{metin}"; }}')
    return ('<style>.st-key-k_oz [role="radiogroup"] > div { position:relative; }'
            '.st-key-k_oz [role="radiogroup"] > div:hover::after { position:absolute; left:0; top:calc(100% + 8px);'
            ' width:330px; z-index:1000; background:#111827; color:#FFFFFF; font-size:17px; line-height:1.4;'
            ' padding:10px 14px; border-radius:10px; pointer-events:none; }' + "".join(kurallar) + "</style>")


def _sutunlar_html(V: dict) -> str:
    """49 -> 61 -> 62 sütun envanteri ve her yeni sütunun veriden ölçülmüş kanıtı (yeni_sutunlar.csv)."""
    env, yeni = V.get("env"), V.get("yeni")
    if env is None or yeni is None:
        return (f'<div class="k-note"><b>sutun_envanteri.csv / yeni_sutunlar.csv</b> bu bilgisayarda bulunamadı; '
                f'bu kısım {YOK}. <code>01_veri_hazirlama.ipynb</code> Bölüm 12\'yi çalıştırın.</div>')
    ust = "".join(f'<tr><td>{html.escape(str(r["veri"]))}</td><td class="num b">{int(r["sutun"])}</td>'
                  f'<td class="num">{"+" + str(int(r["eklenen"])) if r["eklenen"] else "—"}</td></tr>'
                  for _, r in env.iterrows())
    govde = ""
    for _, r in yeni.iterrows():
        evet = str(r["modelde"]).startswith("evet")
        govde += (f'<tr><td><code>{html.escape(str(r["sutun"]))}</code></td><td>{html.escape(str(r["tur"]))}</td>'
                  f'<td>{html.escape(str(r["nasil"]))}</td><td>{html.escape(str(r["kanit"]))}</td>'
                  f'<td class="{"g" if evet else ""}">{html.escape(str(r["modelde"]))}</td></tr>')
    return ('<table class="k-tbl k-yeni"><tr><th>Veri sürümü</th><th style="text-align:right">Sütun</th>'
            '<th style="text-align:right">Eklenen</th></tr>' + ust + '</table>'
            '<div class="k-alt2">Eklenen 12 sütun: ne hesaplandı, veride ne ölçüldü, modele girdi mi?</div>'
            '<table class="k-tbl k-yeni"><tr><th>Sütun</th><th>Tür</th><th>Nasıl hesaplandı</th>'
            '<th>Veriden ölçülen</th><th>Modelde?</th></tr>' + govde + '</table>'
            '<div class="k-cap" style="margin-top:6px">Kaynak: sutun_envanteri.csv · yeni_sutunlar.csv (notebook Bölüm 12). '
            'Ortalama ve ortanca tüm 2.059.414 satır üzerinden.</div>')


def adim_ozellik(proje: Path, V: dict):
    oz, tablo = V["oz"], V["tablo"]
    ozpq = _pq(proje, "unsw_nb15_features")
    _baslik("12 yeni sütun: 4 zaman, 4 satır bazlı, 3 dakika penceresi, 1 takip")
    _serit(("SORUN", "49 ham sütun her bağlantıyı tek başına anlatıyor; aynı IP'nin o dakikadaki toplam davranışı "
                     "hiçbir sütunda yok."),
           ("NE YAPTIM", "Her kaynak IP için <b>1 dakikalık pencerede</b> bağlantı, farklı port ve farklı hedef sayısını "
                         "hesapladım; bayt/paket oranları ve port sınıfını ekledim. Her sütunun saldırı türlerine göre nasıl değiştiğini veriden ölçtüm."))
    if oz is None:
        return _yok("ozellik_sinif_ortalamalari.csv")
    secenek = list(OZELLIK_TR)
    sol, sag = _govde()
    with sol:
        tS, t0, t1, t2 = st.tabs(["Sütunlar: 49 → 61", "Nasıl hesaplanır?", "Sınıflara göre ortalama",
                                  "Normal ile karşılaştır"])
        with tS:
            st.markdown(_sutunlar_html(V), unsafe_allow_html=True)
        with t0:
            _pencere_cizimi()
        with t1:
            st.markdown(_ozellik_ipucu_css(), unsafe_allow_html=True)
            kol = st.radio("Özellik", secenek, horizontal=True, label_visibility="collapsed", key="k_oz")
            ad, hesap, bakis = OZELLIK_TR[kol]
            st.markdown(f'<div class="k-note"><b>{kol} · {ad}</b><br>{bakis}<br>'
                        f'<span class="k-hesap">Hesap: {hesap}</span></div>', unsafe_allow_html=True)
            nrm = float(oz.loc[oz.attack_cat == "Normal", kol].iloc[0])
            v = oz.assign(normale_gore=(oz[kol] / nrm).round(1))
            v["etiket"] = v[kol].map(lambda x: _d(x))
            ymax = float(v[kol].max())
            saldiri = v[v.attack_cat != "Normal"]
            ustte = int((saldiri[kol] > nrm).sum())
            enb = saldiri.loc[saldiri[kol].idxmax()]
            sira = list(v.sort_values(kol, ascending=False)["attack_cat"])
            x_enc = alt.X("attack_cat:N", sort=sira, title=None,
                          axis=alt.Axis(labelAngle=-25, labelFontSize=16, labelOverlap=False, labelLimit=240))
            y_enc = alt.Y(f"{kol}:Q", title=f"ortalama {kol}", scale=alt.Scale(domain=[0, ymax * 1.6]),
                          axis=alt.Axis(labelFontSize=15, titleFontSize=16, labelExpr=TR_EKSEN))
            g = alt.Chart(v).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
                x=x_enc, y=y_enc, color=_bar_renk("attack_cat"),
                tooltip=[alt.Tooltip("attack_cat", title="sınıf"), alt.Tooltip("etiket", title="ortalama"),
                         alt.Tooltip("normale_gore", title="Normal'in kaç katı"),
                         alt.Tooltip("n", title="kayıt", format=",")])
            # "buraya bak": Normal'den en cok ayrilan saldiri; hicbiri gecmiyorsa Normal'in kendisi
            if ustte:
                hedef, t = enb, f"Normal'in {_d(enb[kol] / nrm)} katı"
            else:
                hedef, t = v.loc[v.attack_cat == "Normal"].iloc[0], "Normal en yüksek"
            nokta = alt.Chart(pd.DataFrame([{"attack_cat": hedef.attack_cat, kol: hedef[kol] + ymax * 0.3, "t": t}]))
            # en soldaki cubukta yazi eksen sayilarina binmesin: saga dogru hizala
            solda = hedef.attack_cat == sira[0]
            yazi = nokta.mark_text(fontSize=17, fontWeight="bold", baseline="bottom", color="#111827", dy=-18,
                                   align="left" if solda else "center", dx=-8 if solda else 0)
            ok = (yazi.encode(x=x_enc, y=y_enc, text="t:N")
                  + nokta.mark_text(fontSize=17, baseline="bottom", color="#111827").encode(
                      x=x_enc, y=y_enc, text=alt.value("▼")))
            _grafik("k_grd_oz", (g + g.mark_text(dy=-9, fontSize=14, fontWeight="bold").encode(text="etiket:N") + ok)
                            .properties(height=320).configure(background="#FFFFFF"), width="stretch")
            tur = st.pills("Bir türe tıkla, açıklaması gelsin", [s for s in SINIF_SIRASI if s in set(v.attack_cat)],
                           key="k_tur")
            if tur:
                r = v.loc[v.attack_cat == tur].iloc[0]
                kiyas = "" if tur == "Normal" else f" · Normal'in {_d(r[kol] / nrm)} katı"
                st.markdown(f'<div class="k-note"><b>{tur} · {SINIF_TR[tur][0]}</b><br>{SINIF_TR[tur][1]}<br>'
                            f'<code>{kol}</code> ortalaması: <b>{_d(r[kol])}</b>{kiyas} · {_n(r["n"])} kayıt</div>',
                            unsafe_allow_html=True)
            if ustte == len(saldiri):
                st.markdown(f'<div class="k-win">{len(saldiri)} saldırı türünün hepsinde Normal\'den yüksek · en çok '
                            f'{enb.attack_cat}: Normal\'in {_d(enb[kol] / nrm)} katı</div>', unsafe_allow_html=True)
            elif ustte == 0:
                st.markdown(f'<div class="k-note"><b>Bulgu:</b> <code>{kol}</code> ortalaması Normal trafikte '
                            f'({_d(nrm)}) bütün saldırı türlerinden yüksek. Tek başına saldırıyı ayırmıyor; model '
                            'bunu diğer özelliklerle birlikte kullanacak.</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="k-note">{len(saldiri)} saldırı türünün <b>{ustte}</b> tanesinde ortalama '
                            f'Normal\'den yüksek · en çok {enb.attack_cat}: Normal\'in {_d(enb[kol] / nrm)} katı.</div>',
                            unsafe_allow_html=True)
        with t2:
            sinif = st.selectbox("Bir saldırı türü seç", [s for s in SINIF_SIRASI if s != "Normal"], index=6,
                                 key="k_sinif")
            yol = proje / "data" / "parquet" / "unsw_nb15_features"
            ortanca = _ortanca_oran(str(yol)) if yol.exists() else None
            st.markdown(_sonuc_html(oz, sinif, ortanca) + _kiyas_html(oz, sinif, ortanca), unsafe_allow_html=True)
            st.markdown('<div class="k-cap" style="margin-top:6px">Ortanca: kayıtlar sıralanınca ortadaki değer; '
                        'birkaç çok büyük değerden etkilenmez.</div>', unsafe_allow_html=True)
    with sag:
        _neden("Neden 1 dakikalık pencere?",
               "Veri 1.441 farklı dakikaya yayılıyor; her kaynak IP için aynı dakikadaki kayıtlar birlikte sayılıyor. "
               "UNSW-NB15'in kendi ct_* sayaçları ise 'son 100 bağlantı' penceresi kullanıyor. Pencere uzunluğu olarak "
               "yalnız 1 dakikayı denedim; 5 ve 10 dakikalık pencereleri ölçmedim.")
        if tablo is not None:
            t = tablo[tablo["ozellik"].str.strip() == st.session_state.get("k_oz", secenek[0])]
            if not t.empty:
                st.markdown(f'<div class="k-tanim"><b>{t.iloc[0]["ozellik"]}</b>: {t.iloc[0]["tanim"]}</div>',
                            unsafe_allow_html=True)
            # yalniz gorunum: iki sutunluk satiri belirt, sona takip sutununu ekle (veri dosyasi degismez)
            goster = tablo[["ozellik", "tanim"]].copy()
            goster["ozellik"] = goster["ozellik"].map(
                lambda o: f"{o} (2 ayrı sütun)" if "/" in o else o)
            goster.loc[len(goster)] = ["kaynak_dosya (+1 takip sütunu)",
                                       "Satırın hangi ham CSV dosyasından geldiği; özellik değil, takip için"]
            n_sutun = sum(len(o.split("/")) for o in tablo["ozellik"])
            with st.expander(f"Tüm yeni özellikler ({n_sutun + 1} sütun)"):
                st.markdown(f'<div class="k-cap">{n_sutun} özellik + 1 takip sütunu = {n_sutun + 1} yeni sütun</div>',
                            unsafe_allow_html=True)
                st.dataframe(goster.rename(columns={"ozellik": "özellik", "tanim": "tanım"}),
                             hide_index=True, width="stretch", height=(len(goster) + 1) * 35 + 3)
        _kod(KOD_OZELLIK)
    ek = _ek_sutun(proje, V)
    if ek:
        ham, eklenen, ozellik, takip = ek
        k_eklenen = (f"+{eklenen}", f"{ozellik} yeni özellik + {takip} kaynak_dosya")
        k_toplam = (f"{ham} → {ham + eklenen}", f"{ham} ham + {ozellik} özellik + {takip} takip")
    else:
        k_eklenen = k_toplam = (None, "")
    _sayilar([
        ("Eklenen sütun", *k_eklenen),
        ("Toplam sütun", *k_toplam),
        ("Satır", _g(ozpq["satir"] if ozpq else None, _n), "özellikli Parquet"),
        ("Özellikli Parquet", _g(_olc(V, "ozellik_parquet_yazma", "disk_mb"), _m), "diskte"),
        ("Spark: üret + yaz", _g(_olc(V, "ozellik_parquet_yazma"), _s), "pencere + join + Parquet"),
    ], "ozellik_sinif_ortalamalari.csv · kubra_olcumler.csv · data/parquet")


def adim_ozet(proje: Path, V: dict):
    fmt, b = V["fmt"], V["boy"]
    top, nrm = _normal(V)
    csv_mb, pq_mb = _fmt(V, "CSV", "disk_mb"), _fmt(V, "Parquet", "disk_mb")
    kat = csv_mb / pq_mb if csv_mb and pq_mb else None
    q_csv, q_pq = _fmt(V, "CSV", "iki_sutun_sorgu_sn"), _fmt(V, "Parquet", "iki_sutun_sorgu_sn")
    infer = _fmt(V, "CSV", "inferSchema_okuma_sn")
    ek = _ek_sutun(proje, V)
    teslim = []
    if fmt is not None:
        teslim.append(("Temiz veri · Parquet", "data/parquet/unsw_nb15_clean", pq_mb, "Burhan · format kıyası"))
        teslim.append(("Temiz veri · CSV", "data/csv/unsw_nb15_clean_csv", csv_mb, "Burhan · format kıyası"))
    oz_mb = _olc(V, "ozellik_parquet_yazma", "disk_mb")
    if oz_mb is not None:
        teslim.append(("Özellikli tam veri", "data/parquet/unsw_nb15_features", oz_mb, "Fetih · Spark analizi"))
    if b is not None:
        for _, r in b.iterrows():
            teslim.append((f"Deney seti · {r['set'].replace('_SENTETIK', ' (sentetik)')}", r["klasor"], r["disk_mb"],
                           "Ali · model · Burhan · ölçek"))
    _baslik("Özet: ham logdan ekibin kullandığı veriye")
    hiz = (f"Parquet diskte {_g(kat, _d) or YOK} kat az yer kaplıyor; açık şema inferSchema'nın fazladan "
           f"taramasını{' (' + _s(infer) + ')' if infer is not None else ''} kaldırıyor.")
    l_csv, l_pq = _disk(V, "linux_diski", "CSV"), _disk(V, "linux_diski", "Parquet")
    if l_csv and l_pq:
        hiz += (f" Linux diskinde 2 sütunlu sorgu Parquet'te {_d(l_csv / l_pq)} kat hızlı." if l_pq < l_csv
                else " Linux diskinde de sorgu hızında Parquet avantajı görülmedi.")
    elif q_csv is not None and q_pq is not None:
        hiz += (" Spark'ta 2 sütunlu sorgu da Parquet'te hızlı." if q_pq < q_csv
                else " Sorgu hızında Parquet avantajı ölçümümüzde görülmedi.")
    dog = ("480.633 birebir tekrar silindi; silinmeseydi aynı akışın kopyaları rastgele bölmede hem eğitime hem teste "
           "düşebilirdi. Saldırı oranı %4,84 olduğu için accuracy yerine Precision / Recall / F1 kullanılıyor.")
    _serit(("HIZ İÇİN", hiz), ("DOĞRULUK İÇİN", dog))
    sol, sag = _govde()
    with sol:
        st.markdown('<div class="k-alt">Baştan sona veri hattı</div>', unsafe_allow_html=True)
        _oynat_md("hat8", _hat_cizimi(V, ek))
        if teslim:
            govde = "".join(f'<tr><td><b>{ad}</b></td><td class="num">{_d(mb)} MB</td><td class="how">{kim}</td></tr>'
                            for ad, _yol, mb, kim in teslim)
            st.markdown('<table class="k-tbl"><tr><th>Ekibe teslim ettiğim veri</th><th style="text-align:right">'
                        'Boyut</th><th>Kim kullanıyor</th></tr>' + govde + '</table>', unsafe_allow_html=True)
        else:
            _yok("docs/results çıktıları")
    with sag:
        _neden("Neden temizliği tek yerde yaptım?",
               "Fetih, Ali ve Burhan aynı kayıtları okuyor: 61 sütunlu özellikli veri (2.059.414 satır) ve 62 sütunlu "
               "100k / 1M / 5M setleri. Temizlik bir kez yapıldığı için üç bölümün satır sayıları aynı.")
        with st.expander("Kaynakça (APA)"):
            st.markdown('Moustafa, N., & Slay, J. (2015). UNSW-NB15: A comprehensive data set for network intrusion '
                        'detection systems. *MilCIS*, IEEE.\n\nMoustafa, N., & Slay, J. (2016). The evaluation of '
                        'Network Anomaly Detection Systems: Statistical analysis of the UNSW-NB15 dataset and the '
                        'comparison with the KDD99 dataset. *Information Security Journal: A Global Perspective, 25*'
                        '(1–3), 18–31.\n\nApache Software Foundation. *Apache Spark Documentation*.')
        with st.expander("Klasör yolları"):
            for ad, yol, _mb, _k in teslim:
                st.markdown(f"**{ad}** · `{yol}`")
    _sayilar([
        ("Silinen tekrar", _g(_kal(V, "tekrar_eden_satir"), _n), "birebir aynı satır"),
        ("Temiz satır", _g(_kal(V, "satir", "sonra"), _n), "0 boş hücre"),
        ("Saldırı oranı", _g(100 * (1 - nrm / top) if top else None, lambda x: f"%{_d(x, 2)}"), "sınıf dengesizliği"),
        ("Parquet", _g(kat, lambda x: f"{_d(x)} kat küçük"), "CSV'ye göre disk"),
        ("Eklenen sütun", f"+{ek[1]} sütun" if ek else None, f"{ek[2]} özellik + {ek[3]} kaynak_dosya" if ek else ""),
    ], "docs/results/*.csv")


# features.csv'deki Ingilizce aciklamalarin Turkcesi (anahtar: kucuk harfli, bosluksuz alan adi)
SOZLUK_TR = {
    "srcip": "Kaynak IP adresi (bağlantıyı başlatan)",
    "sport": "Kaynak port numarası",
    "dstip": "Hedef IP adresi (bağlanılan)",
    "dsport": "Hedef port numarası",
    "proto": "İletişim protokolü (tcp, udp vb.)",
    "state": "Bağlantının durumu, protokole bağlıdır: ACC, CLO, CON, ECO, ECR, FIN, INT, MAS, PAR, REQ, RST, TST, TXD, URH, URN; kullanılmıyorsa (-)",
    "dur": "Kaydın toplam süresi",
    "sbytes": "Kaynaktan hedefe giden bayt sayısı",
    "dbytes": "Hedeften kaynağa gelen bayt sayısı",
    "sttl": "Kaynaktan hedefe paketlerin TTL (yaşam süresi) değeri",
    "dttl": "Hedeften kaynağa paketlerin TTL (yaşam süresi) değeri",
    "sloss": "Kaynağın yeniden gönderilen veya düşen paket sayısı",
    "dloss": "Hedefin yeniden gönderilen veya düşen paket sayısı",
    "service": "Hizmet: http, ftp, smtp, ssh, dns, ftp-data, irc; belirgin bir hizmet yoksa (-)",
    "sload": "Kaynağın saniyede gönderdiği bit",
    "dload": "Hedefin saniyede gönderdiği bit",
    "spkts": "Kaynaktan hedefe giden paket sayısı",
    "dpkts": "Hedeften kaynağa gelen paket sayısı",
    "swin": "Kaynağın TCP pencere boyutu (tek seferde kabul edebileceği veri)",
    "dwin": "Hedefin TCP pencere boyutu (tek seferde kabul edebileceği veri)",
    "stcpb": "Kaynağın TCP başlangıç sıra numarası",
    "dtcpb": "Hedefin TCP başlangıç sıra numarası",
    "smeansz": "Kaynağın gönderdiği paketlerin ortalama boyutu",
    "dmeansz": "Hedefin gönderdiği paketlerin ortalama boyutu",
    "trans_depth": "HTTP istek / yanıt işleminin bağlantı içindeki sıra derinliği",
    "res_bdy_len": "Sunucudan HTTP ile aktarılan içeriğin sıkıştırılmamış boyutu",
    "sjit": "Kaynak tarafında gecikme dalgalanması, jitter (milisaniye)",
    "djit": "Hedef tarafında gecikme dalgalanması, jitter (milisaniye)",
    "stime": "Kaydın başlangıç zamanı",
    "ltime": "Kaydın bitiş zamanı",
    "sintpkt": "Kaynağın art arda iki paketi arasındaki süre (milisaniye)",
    "dintpkt": "Hedefin art arda iki paketi arasındaki süre (milisaniye)",
    "tcprtt": "TCP bağlantı kurulumunun gidiş-dönüş süresi (synack + ackdat)",
    "synack": "TCP kurulumunda SYN ile SYN-ACK paketleri arasındaki süre",
    "ackdat": "TCP kurulumunda SYN-ACK ile ACK paketleri arasındaki süre",
    "is_sm_ips_ports": "Kaynak ve hedef IP adresleri aynı ve port numaraları da aynıysa 1, değilse 0",
    "ct_state_ttl": "Bağlantı durumunun (state), belirli TTL aralıklarına (sttl, dttl) göre sayısı",
    "ct_flw_http_mthd": "HTTP'de Get, Post gibi yöntem içeren akış sayısı",
    "is_ftp_login": "FTP oturumuna kullanıcı adı ve parola ile girildiyse 1, değilse 0",
    "ct_ftp_cmd": "FTP oturumunda komut içeren akış sayısı",
    "ct_srv_src": "Son 100 bağlantıda aynı hizmet ve aynı kaynak adresi olan bağlantı sayısı",
    "ct_srv_dst": "Son 100 bağlantıda aynı hizmet ve aynı hedef adresi olan bağlantı sayısı",
    "ct_dst_ltm": "Son 100 bağlantıda aynı hedef adresine ait bağlantı sayısı",
    "ct_src_ltm": "Son 100 bağlantıda aynı kaynak adresine ait bağlantı sayısı",
    "ct_src_dport_ltm": "Son 100 bağlantıda aynı kaynak adresi ve aynı hedef portu olan bağlantı sayısı",
    "ct_dst_sport_ltm": "Son 100 bağlantıda aynı hedef adresi ve aynı kaynak portu olan bağlantı sayısı",
    "ct_dst_src_ltm": "Son 100 bağlantıda aynı kaynak ve hedef adresi olan bağlantı sayısı",
    "attack_cat": "Saldırı türünün adı: Fuzzers, Analysis, Backdoors, DoS, Exploits, Generic, Reconnaissance, Shellcode, Worms",
    "label": "Etiket: normal kayıt 0, saldırı kaydı 1",
}
TIP_TR = {"nominal": "metin", "integer": "tam sayı", "float": "ondalıklı", "timestamp": "zaman", "binary": "0 / 1"}


def _kucuk(s: str) -> str:
    """Turkce arama icin kucuk harf: I/İ ayrimi kaybolmasin diye ikisi de i sayilir."""
    return s.replace("İ", "i").lower().replace("ı", "i")


def adim_sozluk(proje: Path, V: dict):
    _baslik("Ek: 49 sütunluk veri sözlüğü")
    f = V["sozluk"]
    if f is None:
        s = proje / "docs" / "veri_sozlugu.md"
        return st.markdown(s.read_text(encoding="utf-8")) if s.exists() else _yok("features.csv")
    ara = st.text_input("Ara", placeholder="Ara: ör. port, ttl, bayt, süre", key="k_ara", label_visibility="collapsed")
    aranan, govde, adet = _kucuk(ara.strip()), "", 0
    for sira, (ad, tip, ing) in enumerate(zip(f["Name"], f["Type"], f["Description"]), 1):
        ad, tip = str(ad).replace(" ", ""), str(tip).strip().lower()
        tr, tip = SOZLUK_TR.get(ad.lower(), str(ing)), TIP_TR.get(tip, tip)
        if aranan and aranan not in _kucuk(f"{ad} {tip} {tr} {ing}"):
            continue
        adet += 1
        govde += (f'<tr><td class="no">{sira}</td><td class="ad">{html.escape(ad)}</td><td class="tip">{tip}</td>'
                  f'<td>{html.escape(tr)}</td></tr>')
    if adet:
        st.markdown('<div class="k-soz"><table><tr><th>No</th><th>Alan adı</th><th>Tipi</th><th>Açıklama</th></tr>'
                    f'{govde}</table></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="k-cap">“{html.escape(ara.strip())}” için alan bulunamadı.</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="k-cap" style="margin-top:6px">{adet} alan gösteriliyor · açıklamalar veri setinin '
                'features.csv dosyasından Türkçeye çevrildi.</div>', unsafe_allow_html=True)
    tip = V["tipler"]
    _sayilar([("Sütun", _n(len(f)), "NUSW-NB15_features.csv")]
             + [(TIP_TR.get(k, k).capitalize(), _n(v), "alan tipi") for k, v in (tip.items() if tip is not None else [])],
             "NUSW-NB15_features.csv")


ADIM_FN = [adim_problem, adim_ham, adim_temizlik, adim_dagilim, adim_format,
           adim_boyut, adim_ozellik, adim_ozet, adim_sozluk]


# ---------------------------------------------------------------- giris
def render(proje: Path):
    st.markdown(CSS, unsafe_allow_html=True)
    V = _veriler(str(proje))

    if st.session_state.get("k_adim") not in ADIMLAR:
        st.session_state["k_adim"] = ADIMLAR[0]
    secim = st.segmented_control("Adım", ADIMLAR, key="k_adim", label_visibility="collapsed")
    if secim is None:
        secim = ADIMLAR[0]
    i = ADIMLAR.index(secim)
    numarali = len(ADIMLAR) - 1  # "Ek" sayilmaz

    # Sayfa iskeleti: yol + baslik · KPI kartlari · ana kart | sag panel
    ad = secim.split("·", 1)[1].strip()
    yer = f"Adım {i + 1} / {numarali}<span>›</span>{ad}" if i < numarali else f"Ek<span>›</span>{ad}"
    st.markdown(f'<div class="k-crumb"><b>VERİ HAZIRLAMA</b><span>›</span>{yer}</div>', unsafe_allow_html=True)
    _YER.baslik = st.container()
    _YER.terimler = set()
    _YER.sayilar = st.container()
    ana, yan = st.columns([2.6, 1], gap="large")
    with yan:
        _YER.yan = st.container()   # NEDEN karti ve kod ustte, adim listesi altta
        _adim_listesi(i, V)
    try:
        with ana:
            ADIM_FN[i](proje, V)
    finally:
        _YER.baslik = _YER.sayilar = _YER.yan = None

    def _git(d):
        st.session_state["k_adim"] = ADIMLAR[max(0, min(len(ADIMLAR) - 1, i + d))]

    c1, c2, c3 = st.columns([1, 3, 1], vertical_alignment="center")
    c1.button("◀  Önceki", on_click=_git, args=(-1,), disabled=i == 0, width="stretch", key="k_onceki")
    sira = f"Sıradaki: <b>{ADIMLAR[i + 1]}</b>  ·  " if i + 1 < len(ADIMLAR) else ""
    c2.markdown(f'<div class="k-sira">{sira}← → tuşlarıyla geçilir</div>', unsafe_allow_html=True)
    c3.button("Sonraki  ▶", on_click=_git, args=(1,), disabled=i == len(ADIMLAR) - 1, width="stretch",
              type="primary", key="k_sonraki")

    st.markdown('<div class="footer-bar"><span>Bölüm 1 · Veri ve Özellik Mühendisliği · UNSW-NB15</span>'
                '<span><b>Kübra Uzun - 233311053</b></span></div>', unsafe_allow_html=True)
    components.html(KLAVYE_JS, height=0)

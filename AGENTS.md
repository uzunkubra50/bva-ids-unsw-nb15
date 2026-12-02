# AGENTS.md — Proje 6: Siber Güvenlik Loglarında Saldırı Tespiti (UNSW-NB15)

Bu dosya, repoyu açan ekip üyeleri ve yapay zekâ asistanları (Antigravity, Cursor, Claude Code, Copilot vb.) için tek özet çalışma kılavuzudur.

## 1. Ortak Sunum Arayüzü (Streamlit) HAZIR

4 sekmeli ortak sunum arayüzü `app/dashboard.py` altında **kurulu ve hazırdır**. Yeni bir arayüz/uygulama başlatmayın; her ekip üyesi **yalnızca kendi sekme dosyasını** doldurur:

| Üye | Öğrenci No | Git Dalı | Notebook | Arayüz Sekme Dosyası |
|---|---|---|---|---|
| **Kübra Uzun** | 233311053 | `kubra-veri` | `notebooks/01_veri_hazirlama.ipynb` | `app/sections/sec1_veri_kubra.py` *(kodlandı)* |
| **Fetih Çakmak** | 233311050 | `fetih-spark` | `notebooks/02_spark_analiz.ipynb` | `app/sections/sec2_spark_fetih.py` *(yer tutucu — Fetih dolduracak)* |
| **Ali Hüseyinoğlu** | 233311068 | `ali-model` | `notebooks/03_model.ipynb` | `app/sections/sec3_model_ali.py` *(yer tutucu — Ali dolduracak)* |
| **Burhan Taş** | 223311046 | `burhan-mimari` | `notebooks/04_mimari_performans.ipynb` | `app/sections/sec4_mimari_burhan.py` *(yer tutucu — Burhan dolduracak)* |

### Arayüz Çalıştırma ve Tasarım Kuralları
- **Çalıştırma:** Proje kökünden `streamlit run app/dashboard.py`
- **Tema:** `.streamlit/config.toml` içinde açık tema (`#F8FAFC` arka plan, `#FFFFFF` kartlar, `#111827` yazı, `#2E6F40` vurgu) tanımlıdır. Koyu temaya geçmeyin (sınıf projeksiyonu / sunum kuralı).
- **Ortak CSS sınıfları (`app/dashboard.py` içinde hazır):** `.bva-card`, `.bva-kpi`, `.bva-kpi-head`, `.bva-kpi-val`, `.bva-kpi-sub`, `.pill-green`, `.pill-amber`, `.pill-red`, `.pill-purple`, `.pill-gray`, `.timeline-row`, `.footer-bar`.
- **Veri akışı:** Notebook çıktıları `docs/results/*.csv` ve `docs/figures/*.png` altına kaydedilir; arayüz sekmeleri bu dosyalardan gerçek değerleri okur (**uydurma/sahte veri yazmayın**).
- **Alt bilgi:** Her sekmenin altında hazırlayanın öğrenci numarası ve adı soyadı (`footer-bar`) yer alır.

## 2. Temel Proje Kuralları
- **Rol sınırı:** Kullanıcıya hangi rolde olduğunu doğrulayın ve yalnızca o rolün dosyalarında değişiklik yapın; başka üyenin notebook veya sekme dosyasına dokunmayın.
- **Veri dosyaları Git'e girmez:** `data/`, `*.csv` (veri setleri), `*.parquet` `.gitignore` kapsamındadır. Büyük veriler ortak Google Drive üzerinden paylaşılır.
- **Ölçekler ve tekrarlanabilirlik:** 100 bin / 1 milyon (gerçek) / 5 milyon (sentetik, `is_synthetic=1`). Sabit `SEED = 42` kullanın.
- **Yol uyumu:** Proje yolu Türkçe karaktersiz ve boşluksuz olmalıdır (ör. `C:\bva_proje\bva-ids-unsw-nb15` veya WSL2).

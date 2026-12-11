# Proje 6: Siber Güvenlik Loglarında Saldırı Tespiti (UNSW-NB15)

**Ders:** Büyük Veri Analitiği (2026–2027 Güz)  
**Bölüm:** Selçuk Üniversitesi, Teknoloji Fakültesi, Bilgisayar Mühendisliği  
**Öğretim Üyesi:** Doç. Dr. Ahmet Cevahir Çınar  

## Proje Özeti ve Araştırma Sorusu
Bu proje, milyonlarca ağ ve güvenlik logu içerisinden şüpheli davranışların (ağ saldırılarının) büyük veri araçlarıyla tespit edilmesini amaçlar. Çalışmada yalnızca çalışan bir sistem kurmak değil; veri formatı, veri ölçeği, model başarımı ve mimari seçiminin sonuçlara etkisini nicel ölçümlerle yorumlamak hedeflenmektedir.

> **Temel Araştırma Sorusu:** *Güvenlik analitiğinde hız mı, doğruluk mu daha kritik?*

---

## Ekip ve Görev Dağılımı

Grubumuz 4 kişiden oluşmaktadır (5. rol olan mimari/performans görevleri dengeli biçimde birleştirilmiştir). Her üye kendi dalında (`branch`) çalışır ve katkısı Git geçmişi ile bu README üzerinden takip edilir.

| Ad Soyad | Öğrenci No | Rol | Git Dalı (Branch) | Sorumlu Olduğu Dosyalar |
| :--- | :--- | :--- | :--- | :--- |
| **Kübra Uzun** | 233311053 | Veri ve Özellik Mühendisliği | `kubra-veri` | `notebooks/01_veri_hazirlama.ipynb`, `app/sections/sec1_veri_kubra.py` |
| **Fetih Çakmak** | 233311050 | Spark Analizi | `fetih-spark` | `notebooks/02_spark_analiz.ipynb`, `app/sections/sec2_spark_fetih.py`, `docs/` |
| **Ali Hüseyinoğlu** | 233311068 | Makine Öğrenmesi | `ali-model` | `notebooks/03_model.ipynb`, `app/sections/sec3_model_ali.py`, `requirements.txt` |
| **Burhan Taş** | 223311046 | Mimari ve Performans | `burhan-mimari` | `notebooks/04_mimari_performans.ipynb`, `app/sections/sec4_mimari_burhan.py`, `docs/` |

> **Ortak Sunum Arayüzü Hazır (`app/dashboard.py`):** 4 sekmeli açık tema Streamlit arayüzünün iskeleti hazır; 1. sekme (Kübra) 8 adımlı sunum modu + veri sözlüğü olarak tamamlandı. `main` dalını çektikten sonra yeni bir arayüz kurmayın; herkes kendi sonuçlarını (`docs/results/*.csv` ve `docs/figures/*.png`) yukarıdaki kendi `app/sections/secX_*.py` dosyasına eklesin. Çalıştırmak için: `streamlit run app/dashboard.py`. Yapay zekâ asistanları için ayrıntılı kurallar `AGENTS.md` dosyasındadır.

---

## Kişi Bazlı Görevler

> **Önemli Bağımlılık:** Diğer tüm aşamalar Kübra'nın hazırlayacağı temizlenmiş Parquet ve örneklem dosyalarına bağlıdır. İlk aşamada Kübra veri setini hazırlarken diğer ekip üyeleri ortam kurulumlarını ve iskelet dosyalarını tamamlar.

### 1. Kübra Uzun — Veri ve Özellik Mühendisliği (`01_veri_hazirlama.ipynb`)
- [x] UNSW-NB15 veri setini indirip ortak Google Drive'a yüklemek ve bağlantıyı ekiple paylaşmak.
- [x] Ham CSV dosyalarının yapısını incelemek (başlık satırı kontrolü) ve `UNSW-NB15_features.csv` dosyasından **explicit schema** tanımlamak.
- [x] Ham veri özetini raporlamak (`df.show(5)`, kayıt ve sütun sayısı).
- [x] Veri kalitesi temizliği (eksik değerler, `Infinity`/`NaN`, tekrar eden satırlar, hatalı tipler) ve temizlik öncesi/sonrası karşılaştırma tablosu hazırlamak.
- [x] Normal / saldırı sınıf dağılımını bar grafiğiyle göstermek (sınıf dengesizliğini raporlamak).
- [x] CSV → Parquet dönüşümünü yapmak; dosya boyutu ve okuma süresi karşılaştırma tablosunu üretmek *(Burhan ile ortak)*.
- [x] 3 ölçekli deney veri setini üretmek: **100 bin**, **1 milyon** ve **5 milyon** kayıt *(5M seti sentetik olarak üretilecek ve yöntem açıkça belgelenecek)*.
- [x] Güvenlik odaklı özellik çıkarımı yapmak (IP, port, protokol, zaman, olay türü — örn. bir IP'nin 1 dakikada bağlandığı farklı port sayısı) ve her özelliğin gerekçesini açıklamak.
- [ ] Çıktıları ortak Drive üzerinde `data/parquet/` ve `data/samples/` altında paylaşmak.

#### Kübra — Ölçülen Sonuçlar

Değerler `notebooks/01_veri_hazirlama.ipynb` çalıştırılarak üretildi; kaynak dosyalar `docs/results/` altındadır.

| Konu | Sonuç | Kaynak |
| :--- | :--- | :--- |
| Ham veri | 4 CSV, **2.540.047** satır (resmi açıklamada 2.540.044), 49 sütun, başlık satırı yok | `kalite_once_sonra.csv` |
| Temizlik | **480.633** birebir tekrar silindi, **6.426.676** boş hücre dolduruldu, **9** hatalı tip düzeltildi; `NaN`/`Infinity` ve etiket tutarsızlığı 0 | `kalite_once_sonra.csv` |
| Temiz veri | **2.059.414** satır (ham verinin %81,1'i) | `kalite_once_sonra.csv` |
| Sınıf dağılımı | %95,16 Normal, **%4,84 saldırı**; en büyük saldırı türü Exploits (27.599), en küçük Worms (171); saldırıların %75'i Exploits, Generic ve Fuzzers'ta | `sinif_dagilimi.csv` |
| CSV vs. Parquet (Spark, yerel) | Disk 486,75 MB → **202,92 MB** (2,4 kat küçük). Linux diskinde 2 sütunlu sorgu 0,64 sn → **0,34 sn** (1,9 kat), `count` 2,1 kat, tam tarama 1,07 kat hızlı. İlk ölçüm WSL2'de Windows diskinden (`/mnt/c`) okunduğu için yavaş ve dalgalıydı (2 sütunlu sorgu 9,8 sn → 18,2 sn); tekrar ve açıklama notebook Bölüm 9.1'de | `csv_vs_parquet.csv`, `csv_vs_parquet_disk.csv` |
| Deney setleri | 100k (11,8 MB) · 1M (106,2 MB) · 5M sentetik (2.059.414 gerçek + 2.940.586 sentetik satır, `is_synthetic=1`, 616,7 MB); saldırı oranı üçünde de ≈ %4,8 | `veri_boyutlari.csv` |
| Özellikler | **+12 sütun** (11 özellik + 1 `kaynak_dosya` takip sütunu), 49 → 61; 1 dakikalık pencerede IP başına bağlantı, farklı port ve farklı hedef sayısı; özellikli Parquet 213,6 MB | `ozellik_tablosu.csv`, `kubra_olcumler.csv` |
| Sınav soruları | 3 adet 5 şıklı soru | `docs/sinav_sorulari_kubra.md` |

Grafikler: `docs/figures/sinif_dagilimi.png`, `csv_vs_parquet.png`, `veri_boyutlari.png`, `port_tarama_gostergesi.png`. Alan açıklamaları: `docs/veri_sozlugu.md`.

### 2. Fetih Çakmak — Spark Analizi (`02_spark_analiz.ipynb`)
- [x] Kübra'nın ürettiği Parquet dosyalarını PySpark ile okumak.
- [x] IP, port, protokol ve zaman bazlı ileri analitik (`aggregation`) sorguları yazmak:
  - En çok bağlantı kuran ilk 10 IP
  - Saatlik trafik yoğunluğu
  - Protokol dağılımı
  - Saldırı türüne göre ortalama bayt ve paket sayıları
- [x] Saldırı örüntülerini (port tarama, DoS/Generic yoğunluğu vb.) analiz etmek ve `matplotlib` ile görselleştirmek.
- [x] *(İsteğe bağlı)* Spark `window` fonksiyonlarıyla zaman penceresi analizi yapmak.
- [x] **Kurulum Sorumlusu:** Ekibin karşılaştığı Spark / `winutils` / bellek sorunlarını çözmek ve kısa bir "Sorunlar ve Çözümleri" notunu `docs/` altına eklemek.
- [x] Dashboard görsellerinde Burhan'a destek vermek.

#### Fetih — Ölçülen Sonuçlar

Değerler `notebooks/02_spark_analiz.ipynb` çalıştırılarak üretildi (Windows, `local[*]`, 8 çekirdek); kaynak dosyalar `docs/results/fetih_*.csv`.

| Konu | Sonuç | Kaynak |
| :--- | :--- | :--- |
| Sütunlar | 61 = 49 ham + 11 Kübra'nın türettiği + `kaynak_dosya`; analizde türetilenlerden `saat`, `dakika`, `stime_ts` kullanıldı | `fetih_sutun_kullanimi.csv` |
| Column pruning | `explain()` → `ReadSchema: struct<sbytes,attack_cat>`: 61 sütundan 2'si okunuyor | notebook 2.1 |
| Kim? | İlk 10 IP'nin saldırı oranı %0; **99.643** saldırı bağlantısının tamamı `175.45.176.0/24` ağındaki 4 IP'den | `fetih_top10_ip.csv`, `fetih_alt_ag.csv` |
| Ne zaman? | İki kayıt oturumu: 22 Ocak (%1,4 saldırı) ve 18 Şubat (%8,2); 14–23 saatleri yalnızca 22 Ocak'ta | `fetih_kayit_oturumlari.csv` |
| Protokol | 135 protokol; normal trafik yalnızca 9'unda, kalan **126**'sı %100 saldırı (110'unda tam 46 bağlantı) | `fetih_protokol.csv` |
| Port tarama | IP-dakika başına farklı port: normal en fazla 104, saldırgan **197**; eşik 105 → 10 alarm, 0 yanlış | `fetih_port_tarama_dagilim.csv` |
| DoS | 18 Şubat'ta 5 dk pencerede medyan 25, 6 patlama (>150) ~120 dk arayla | `fetih_dos_patlamalari.csv` |
| Ölçek | 100k → 5M (50 kat): sorgu süresi 4 çalıştırmada **1,4–2,1 kat** arttı | `fetih_olcek_sureleri.csv` |
| Doğrulama | 6 Spark sonucu pandas ile yeniden hesaplandı: sayımlarda fark 0; yalnız `percentile_approx` %99 dilimi 32 (pandas 31,95) | `fetih_spark_pandas_dogrulama.csv` |

### 3. Ali Hüseyinoğlu — Makine Öğrenmesi (`03_model.ipynb`)
- [x] Ortak `requirements.txt` dosyasını oluşturmak ve metrik hesaplama fonksiyonlarının iskeletini erken aşamada hazırlamak.
- [x] Saldırı/normal sınıflandırma modeli geliştirmek (Spark ML ve/veya scikit-learn).
- [x] Sınıf dengesizliği nedeniyle yalnızca accuracy yerine **Precision, Recall, F1-Score** ve **Confusion Matrix** metriklerini raporlamak.
- [x] **Eğitim süresi vs. veri boyutu (100k / 1M / 5M)** grafiğini çıkarmak.
- [x] **Spark ML vs. scikit-learn** performans (süre, bellek) karşılaştırması yapmak.
- [x] Özellik önemliliklerini ve modelin nerede hata yaptığını yorumlamak.

#### Ali — Ölçülen Sonuçlar

Değerler `notebooks/03_model.ipynb` çalıştırılarak üretildi (macOS Apple Silicon, 10 çekirdek, 24 GB RAM, `SEED = 42`); kaynak dosyalar `docs/results/*.csv`.

| Konu | Sonuç | Kaynak |
| :--- | :--- | :--- |
| Accuracy tuzağı | Dummy (hep Normal) **%95,13** Accuracy, **0,000** Recall/F1; sınıf dengesizliği için `class_weight="balanced"` ve Spark `weightCol` (~10×) kullanıldı | `model_karsilastirma.csv` |
| En iyi modeller (1M gerçek) | `HistGradientBoosting`: F1 **0,8772**, Recall **%99,93**, PR-AUC **0,9892** (251k kayıt/sn); `Spark GBTClassifier`: F1 **0,8715**, Recall **%99,96**, PR-AUC **0,9818** (**523k kayıt/sn**) | `model_karsilastirma.csv` |
| Karar eşiği (0,50 → 0,90) | Eşik `0,90`'da F1 **0,9358**, Precision **%90,8**, yanlış alarm (FP) **%65 azaldı** (`2.718 → 951`), Recall **%96,5** | `esik_analizi.csv` |
| Ölçekleme & Spark vs. sklearn | `100k`: sklearn **3,6–4,2×** hızlı (JVM/DAG maliyeti); `5M_SENTETIK`: Spark ML eğitimde LR **10,8×** (`5,4` vs. `58,7 sn`), RF **1,55×** (`24,8` vs. `38,3 sn`) öne geçti | `spark_vs_sklearn_olcek.csv` |
| Özellik önemliliği & Ablasyon | İlk 10 özelliğin 4'ü Kübra'nın üretimi (toplam pay **%26,5**); ablasyonda PR-AUC `0,9869 → 0,9892` ve **-55 FP** | `ozellik_onemlileri.csv`, `ablasyon_ozellik.csv` |
| Hata analizi (`attack_cat`) | 9 saldırının 7'sinde **%100** yakalama, toplam **7 FN** (`5 Fuzzers`, `2 Exploits`); `2.718` FP'nin nedeni `sttl = 231` / `byte_orani = 159` ile saldırı profiliyle örtüşen normal kayıtlar | `hata_analizi_sinif.csv`, `hata_profil_ortalamalar.csv` |

### 4. Burhan Taş — Mimari ve Performans (`04_mimari_performans.ipynb` + `docs/`)
- [ ] **Batch vs. Streaming** mimarisini kurmak: Docker Compose ile **Apache Kafka + Spark Structured Streaming**.
- [ ] Throughput (kayıt/sn) ve işlem süresi/gecikme (latency) ölçümlerini yapmak.
- [ ] CSV vs. Parquet performans karşılaştırmasını ölçmek ve yorumlamak *(Kübra ile ortak)*.
- [ ] Sistemin uçtan uca **mimari şemasını** çizmek (`docs/`) ve genel sonuç dashboard'unu hazırlamak *(Fetih ile paylaşarak)*.
- [ ] Ali'nin model sonuçları ve kendi gecikme/throughput ölçümleri ışığında **"Hız mı, doğruluk mu daha kritik?"** araştırma sorusunu yanıtlamak.

---

## Veri Seti: UNSW-NB15

- **Resmi Kaynak:** https://research.unsw.edu.au/projects/unsw-nb15-dataset
- **Ortak Google Drive Linki:** https://drive.google.com/drive/folders/1AEaece31cCoITFyexqv1TKzSJMwZoU6X?usp=sharing
- **İçerik:** Toplam **2.540.044** kayıt (`UNSW-NB15_1.csv` … `UNSW-NB15_4.csv`), **49 özellik + etiket** (`UNSW-NB15_features.csv`).
- **Sınıflar:** Normal + 9 saldırı kategorisi (`Fuzzers`, `Analysis`, `Backdoors`, `DoS`, `Exploits`, `Generic`, `Reconnaissance`, `Shellcode`, `Worms`).
- **Deney Ölçekleri:** 100 bin / 1 milyon / 5 milyon kayıt *(5M kayıt seti gerçek veri üzerinden sentetik ölçekleme ile üretilir ve gerçek veriden ayrı tutulur)*.
- **Not:** Ham CSV dosyalarında başlık satırı olmayabilir; okuma sırasında `UNSW-NB15_features.csv` referans alınarak explicit schema tanımlanmalıdır. Veri dosyaları SharePoint bağlantısından elle indirilir ve **Git reposuna kesinlikle yüklenmez**.

---

## Repo Yapısı

```text
bva-ids-unsw-nb15/
├── data/                        # Git'e eklenmez (.gitignore), ortak Drive'da tutulur
│   ├── raw/                     # Ham CSV dosyaları
│   ├── parquet/                 # Temizlenmiş Parquet dosyaları
│   └── samples/                 # 100k / 1M / 5M deney setleri
├── notebooks/
│   ├── 01_veri_hazirlama.ipynb  # Kübra
│   ├── 02_spark_analiz.ipynb    # Fetih
│   ├── 03_model.ipynb           # Ali
│   └── 04_mimari_performans.ipynb # Burhan
├── docs/                        # Mimari şema, kurulum notları, teknik rapor
├── requirements.txt
├── README.md
└── .gitignore
```

---

## Kurulum ve Çalışma Ortamı

### Önerilen Ortam ve Ortak Sürümler
- **İşletim Sistemi:** Windows 10/11 — tercihen **WSL2 (Ubuntu)** (`winutils` sorunlarından kaçınmak için). Kafka için **Docker Desktop (WSL2 backend)**.
- **Python:** 3.11
- **Java:** JDK 17 (Eclipse Temurin)
- **Kütüphaneler:** `pyspark`, `pandas`, `pyarrow`, `matplotlib`, `scikit-learn`, `jupyterlab`
- **Klasör Yolu Kuralı:** Repo yolu kısa, boşluksuz, Türkçe karaktersiz ve OneDrive dışında olmalıdır (ör. `C:\bva_proje\bva-ids-unsw-nb15`).

### Kurulum Adımları
```bash
git clone https://github.com/uzunkubra50/bva-ids-unsw-nb15.git
cd bva-ids-unsw-nb15
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# WSL2 / Linux:
# source venv/bin/activate
pip install -r requirements.txt
```

### Standart Spark Oturumu ve Doğrulama Testi
Herkes kendi ortamında aşağıdaki doğrulama kodunu çalıştırmalıdır:

```python
import os, sys
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession

spark = (
    SparkSession.builder
    .master("local[*]")
    .appName("bva-ids")
    .config("spark.driver.memory", "4g")
    .getOrCreate()
)

df = spark.range(1_000_000)
df.write.mode("overwrite").parquet("test_parquet")
print("Kayıt sayısı:", spark.read.parquet("test_parquet").count())
```

### Sık Karşılaşılan Windows Sorunları
- **`NativeIO$Windows` / `winutils` hatası:** `C:\hadoop\bin` içine `winutils.exe` ve `hadoop.dll` eklenmeli, `HADOOP_HOME=C:\hadoop` tanımlanmalıdır (WSL2'de bu sorun oluşmaz).
- **`JAVA_HOME is not set`:** JDK 17 yolu ortam değişkenlerine eklenip terminal yeniden başlatılmalıdır.
- **`Python worker failed to connect back`:** Yukarıdaki `PYSPARK_PYTHON` ve `PYSPARK_DRIVER_PYTHON` ayarları yapılmalıdır.
- **`OutOfMemoryError`:** `spark.driver.memory` değerini sistem RAM'ine göre ayarlayın (8 GB RAM'de en fazla `3g`–`4g`). 5M deneyi için Google Colab yedek ortam olarak kullanılabilir.

---

## Git Çalışma Kuralları

1. Doğrudan `main` dalına push yapmayın; herkes kendi dalında (`kubra-veri`, `fetih-spark`, `ali-model`, `burhan-mimari`) çalışır.
2. İş tamamlandığında `main` dalına Pull Request ile birleştirilir.
3. Commit mesajları yapılan işi açıkça anlatmalıdır (ör. `feat: add explicit schema and CSV to Parquet conversion`).
4. Veri dosyaları (`data/`, `*.csv`, `*.parquet`) `.gitignore` kapsamındadır, kesinlikle commit edilmez.
5. Tekrarlanabilirlik için tüm deneylerde sabit `seed` kullanılır.

---

## Zorunlu Proje Kıstasları ve Teslimler

- [x] Gerçek ve açık veri seti (UNSW-NB15) + sentetik ölçekleme (5M)
- [ ] 3 farklı veri büyüklüğünde deney: **100 bin / 1 milyon / 5 milyon**
- [ ] Ölçeklenebilir teknoloji: **PySpark** (+ Kafka Structured Streaming)
- [ ] Veri formatı karşılaştırması: **CSV vs. Parquet**
- [ ] İleri analitik işlemler (aggregation, window, streaming)
- [ ] Performans ölçümleri (süre, bellek, throughput, latency, disk boyutu) ve görselleştirme
- [ ] Sonuçların teknik yorumlanması (*"Neden böyle çıktı?"*)
- [ ] **10 adet 5 şıklı çoktan seçmeli sınav sorusu** (ekip içi dağılım: `2 + 2 + 3 + 3`)
- [ ] Teknik rapor, mimari şema ve sunum

---

## Zaman Çizelgesi

| Dönem | Hedef |
| :--- | :--- |
| **Hafta 8 (13 Kasım)** | Kübra veri setini indirip ilk Parquet dosyasını hazırlar; ekip kurulumları tamamlar. |
| **Hafta 9–10** | Her üye kendi notebook'unu ve deneylerini tamamlar. |
| **Hafta 11–12** | Dalların `main` altında birleştirilmesi, README & rapor tamamlama, dashboard, sınav soruları ve sunum hazırlığı. |

---

## Kaynakça (APA)

- Moustafa, N., & Slay, J. (2015). UNSW-NB15: A comprehensive data set for network intrusion detection systems (UNSW-NB15 network data set). *Military Communications and Information Systems Conference (MilCIS)*, IEEE.
- Moustafa, N., & Slay, J. (2016). The evaluation of Network Anomaly Detection Systems: Statistical analysis of the UNSW-NB15 dataset and the comparison with the KDD99 dataset. *Information Security Journal: A Global Perspective*, 25(1–3), 18–31.
- Moustafa, N., Slay, J., & Creech, G. (2017). Novel geometric area analysis technique for anomaly detection using trapezoidal area estimation on large-scale networks. *IEEE Transactions on Big Data*.
- Moustafa, N., Creech, G., & Slay, J. (2017). Big data analytics for intrusion detection system: Statistical decision-making using finite Dirichlet mixture models. In *Data Analytics and Decision Support for Cybersecurity* (pp. 127–156). Springer.
- Sarhan, M., Layeghy, S., Moustafa, N., & Portmann, M. (2020). NetFlow datasets for machine learning-based network intrusion detection systems. *Big Data Technologies and Applications (BDTA 2020)*. Springer.
- Apache Software Foundation. *Apache Spark Documentation* & *Apache Kafka Documentation*.

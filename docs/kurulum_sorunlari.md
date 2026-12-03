# Kurulum Sorunları ve Çözümleri

**Hazırlayan:** Fetih Çakmak (233311050) · Kurulum sorumlusu · Dal: `fetih-spark`

Bu not, ekibin Windows üzerinde PySpark ortamını kurarken karşılaştığı **gerçek** sorunları ve çözümlerini toplar. Her madde şu sırayla yazılır: *belirti → neden → çözüm*.

## Kullanılan ortam

| Bileşen | Sürüm |
|---|---|
| İşletim sistemi | Windows 10 Pro |
| Java | OpenJDK 17 (Eclipse Temurin), `JAVA_HOME` tanımlı |
| Python | 3.13 |
| PySpark | 4.3.0 |
| Proje yolu | `D:\dev\bva-ids-unsw-nb15` (kısa, boşluksuz, Türkçe karaktersiz, OneDrive dışında) |

## Kurulum adımları (özet)

```powershell
git clone https://github.com/uzunkubra50/bva-ids-unsw-nb15.git
cd bva-ids-unsw-nb15
py -3.13 -m venv venv
.\venv\Scripts\Activate.ps1
pip install pyspark pandas pyarrow matplotlib jupyterlab ipykernel streamlit
```

Ham veri ortak Drive klasöründen indirilip `data/raw/` altına konur (Git'e girmez).

---

## 1. PySpark kurulumu çok uzun sürüyor

- **Belirti:** `pip install pyspark` dakikalarca bekliyor.
- **Neden:** PySpark, PyPI'da hazır wheel olarak değil **kaynak arşivi (sdist) olarak** yayımlanır ve içinde Spark'ın tüm Java kütüphaneleri vardır (~456 MB). pip önce indirir, sonra yerelde wheel'e paketler.
- **Çözüm:** Beklemek normal. Yavaş bağlantıda kurulumu bir kez yapıp aynı `venv`'i kullanmak yeterli.

## 2. `Failed to build installable wheels ... pyspark` (WinError 17)

- **Belirti:** Kurulum sonunda `failed-wheel-build-for-install`, günlükte:
  `OSError: [WinError 17] Sistem dosyayı farklı bir disk sürücüsüne taşıyamıyor`.
  pip bu hatada **hiçbir paketi kurmaz** (pandas, matplotlib de kurulmaz).
- **Neden:** Python **Microsoft Store** sürümüyle kurulmuş. Store uygulamaları `AppData\Local` altına yazılanları kendi sanal klasörüne yönlendirir. Uygulama başka bir diskte (D:) kurulu olunca pip'in önbellekteki dosya taşıma işlemi iki diske bölünür ve başarısız olur.
- **Çözüm:** pip önbelleğini ve geçici klasörü aynı, gerçek bir diske yönlendirmek:
  ```powershell
  $env:PIP_CACHE_DIR = "D:\tmp-pip\cache"
  $env:TEMP = "D:\tmp-pip"; $env:TMP = "D:\tmp-pip"
  pip install pyspark
  ```
  Alternatif: Python'u Store yerine python.org yükleyicisiyle kurmak.

## 3. C: diski dolu

- **Belirti:** Kurulum ya da Spark işleri yarıda kesiliyor, C: diskinde birkaç GB yer kalmış.
- **Neden:** Ham veri ~587 MB, Parquet / CSV çıktıları ve 5M sentetik set bunun birkaç katı yer tutar. Spark ayrıca geçici dosya yazar.
- **Çözüm:** Projeyi ve pip önbelleğini boş yeri olan diske (D:) almak.

## 4. `UNSW-NB15_1.csv` görünmez BOM karakteriyle başlıyor

- **Belirti:** İlk dosyanın ilk 3 baytı `EF BB BF` (UTF-8 BOM). Diğer 3 dosyada yok.
- **Risk:** İlk satırın `srcip` değeri `\ufeff59.166.0.0` gibi okunursa IP bazlı gruplamada "farklı" bir IP gibi görünür.
- **Kontrol sonucu:** Temiz Parquet'te `srcip` içinde BOM içeren satır sayısı **0**. Spark'ın CSV okuyucusu BOM'u atlıyor, ek işlem gerekmedi.

## 5. `NativeIO$Windows.access0` hatası (winutils / hadoop.dll yok)

- **Belirti:** `java.lang.UnsatisfiedLinkError: 'boolean org.apache.hadoop.io.nativeio.NativeIO$Windows.access0(...)'`
- **Doğrulama testinde görülen:**

  | İşlem | winutils olmadan |
  |---|---|
  | Spark oturumu, hesaplama (`count`, `groupBy`) | Çalışıyor |
  | **Tek** Parquet dosyasını okumak | Çalışıyor |
  | Parquet **klasörünü** okumak (`spark.read.parquet("klasor")`) | **Hata** |
  | Spark ile Parquet/CSV **yazmak** | **Hata** |
- **Neden:** Windows'ta Hadoop dosya sistemi klasör listeleme ve yazma için `hadoop.dll` içindeki yerel fonksiyonları çağırır.
- **Çözüm A (kullandığımız, ek dosya gerektirmez):** Klasör yerine parça dosyalarını liste olarak vermek, sonuçları pandas ile yazmak:
  ```python
  import glob
  parcalar = sorted(glob.glob("../data/parquet/unsw_nb15_features/part-*.parquet"))
  df = spark.read.parquet(*parcalar)
  sonuc_pdf = df.groupBy("proto").count().toPandas()   # kucuk sonuc
  sonuc_pdf.to_csv("../docs/results/....csv", index=False)
  ```
  Analiz defterleri için yeterli, çünkü büyük veri yazılmıyor, yalnızca küçük sonuç tabloları yazılıyor.
- **Çözüm B (Spark ile yazmak gerekiyorsa):** `winutils.exe` + `hadoop.dll` dosyalarını `C:\hadoop\bin` altına koymak, `HADOOP_HOME=C:\hadoop` tanımlamak ve `%HADOOP_HOME%\bin`'i PATH'e eklemek.
- **Çözüm C:** WSL2 (Ubuntu) kullanmak. Kübra'nın defteri WSL2'de çalıştırıldı, bu sorun orada oluşmaz.

## 6. `PySpark does not yet fully support pandas >= 3.0.0` uyarısı

- **Neden:** `pip install pandas` en son sürümü (3.x) kurar. PySpark 4.3 henüz pandas 3'ü tam desteklemiyor.
- **Çözüm:** `pip install "pandas<3"`

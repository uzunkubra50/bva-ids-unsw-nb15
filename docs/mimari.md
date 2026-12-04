# Sistem Mimarisi (Burhan Taş, 223311046)

Uçtan uca hat: ham ağ loglarından alarma kadar. Ölçümler `notebooks/04_mimari_performans.ipynb` içinde.

```mermaid
flowchart LR
    subgraph Kaynak["1 · Veri kaynağı"]
        A["Ağ trafiği<br/>(pcap, ~100 GB)"] --> B["Argus / Zeek<br/>akış kayıtları"]
        B --> C["UNSW-NB15 CSV<br/>2,54M akış · 49 sütun"]
    end

    subgraph Hazirlik["2 · Veri hazırlama (Kübra, 01)"]
        C --> D["Explicit schema<br/>+ temizlik"]
        D --> E[("Parquet<br/>temiz + özellikli")]
        E --> F[("Deney setleri<br/>100k · 1M · 5M sentetik")]
    end

    subgraph Batch["3a · Batch hattı"]
        F --> G["Spark batch işi<br/>periyodik (saat/gün)"]
        G --> H["Aggregation + örüntü analizi<br/>(Fetih, 02)"]
        G --> I["ML modeli<br/>Spark ML / sklearn (Ali, 03)"]
    end

    subgraph Stream["3b · Streaming hattı (Burhan, 04)"]
        F --> J["Log dosyaları<br/>(gerçek sistemde Kafka topic)"]
        J --> K["Spark Structured Streaming<br/>micro-batch · 1 sn trigger"]
        K --> L["1 dk event-time penceresi<br/>+ watermark · kural"]
    end

    H --> M["Rapor / dashboard"]
    I --> M
    L --> N["Anlık alarm"]
    M --> O(["SOC analisti"])
    N --> O
```

## Katmanlar

| Katman | Teknoloji | Görev | Ölçülen |
|---|---|---|---|
| Depolama | CSV → Parquet (sütun bazlı, Snappy) | Ham ve temiz veriyi saklamak | Disk boyutu, okuma süresi |
| Batch işleme | Spark SQL / DataFrame (local[*], 16 çekirdek) | Tüm geçmiş üzerinde analiz ve model eğitimi | Süre, throughput (100k / 1M / 5M) |
| Stream işleme | Spark Structured Streaming (file source) | Gelen loglarda anlık kural tespiti | Micro-batch süresi, throughput, uçtan uca gecikme |
| Sunum | Streamlit dashboard | Sonuçları gösterme | – |

## Neden Kafka yerine dosya kaynağı?

- Structured Streaming'de kaynak değişse de sorgu kodu aynı kalır. Kafka'ya geçmek için yalnızca
  `readStream.csv(...)` yerine `readStream.format("kafka").option("subscribe", "loglar")` yazılır.
- Kafka bir **taşıma ve tamponlama** katmanıdır (broker, topic, partition, offset), işlem motoru değildir.
  Ölçtüğümüz şey Spark'ın micro-batch davranışı olduğu için kurulum riski düşük dosya kaynağı seçildi.
- Gerçek bir SOC'ta Kafka şunları ekler: birden çok sensörden yazma, mesajların kalıcı saklanması,
  tüketicinin kaldığı yerden (offset) devam etmesi.

## Çalışma ortamı

`docker-compose.yml`: `quay.io/jupyter/pyspark-notebook:spark-4.2.1` imajı.
Windows'ta Spark'ın dosya yazması için resmî olmayan `winutils.exe` gerekir; Linux container bu sorunu ortadan kaldırır.
`data/` klasörü Docker volume'ünde tutulur, çünkü Windows klasöründen okumak süre ölçümlerini bozar.

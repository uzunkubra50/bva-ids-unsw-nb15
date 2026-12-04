# Sınav Soruları — Burhan Taş (223311046)

**Kapsam:** Batch vs streaming mimarisi, Spark Structured Streaming, throughput / gecikme (3/10 soru).
**Format:** Ders şablonuna uygun 5 şıklı çoktan seçmeli.

---

SORU: Bir güvenlik izleme sisteminde ağ logları her saat başı çalışan bir Spark batch işiyle analiz edilmektedir. İşin kendisi 10 saniye sürmektedir. Saatin rastgele bir anında başlayan bir saldırı için **ortalama tespit gecikmesi** yaklaşık ne kadardır?
A) 10 saniye
B) 1 saat 10 saniye
C) 30 dakika 10 saniye
D) 5 saniye
E) Batch sistemlerde gecikme yalnızca işlem süresine bağlıdır, bekleme süresi hesaba katılmaz
CEVAP: C

---

SORU: Spark Structured Streaming'de `maxFilesPerTrigger` değeri artırılarak her micro-batch'e daha fazla kayıt verildiğinde genellikle ne gözlenir?
A) Throughput düşer, micro-batch süresi kısalır
B) Throughput artar, ancak her micro-batch'in süresi uzadığı için bir kaydın alarma dönüşme gecikmesi artar
C) Throughput ve gecikme değişmez, çünkü Spark tüm veriyi zaten bellekte tutar
D) Sorgu otomatik olarak batch moduna geçer ve watermark devre dışı kalır
E) Her micro-batch için ayrı bir Spark kümesi başlatılır
CEVAP: B

---

SORU: Spark Structured Streaming ile 1 dakikalık olay zamanı (event time) pencerelerinde toplulaştırma (aggregation) yapılırken `withWatermark("olay_zamani", "2 minutes")` kullanılmasının temel amacı nedir?
A) Kafka topic'indeki mesajları 2 dakika boyunca diske yazmak
B) Her micro-batch'in en fazla 2 dakika sürmesini garanti etmek
C) 2 dakikadan daha geç gelen kayıtları beklemeyi bırakıp eski pencerelerin durum (state) bilgisini bellekten silebilmek
D) Olay zamanını işlem zamanına (processing time) çevirmek
E) Sorgunun 2 dakikada bir yeniden başlatılmasını sağlamak
CEVAP: C

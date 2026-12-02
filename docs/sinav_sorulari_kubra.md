# Sınav Soruları — Kübra Uzun (233311053)

**Kapsam:** Veri Hazırlama, Explicit Schema, Veri Kalitesi, CSV vs. Parquet ve Özellik Mühendisliği (3/10 soru).  
**Format:** Ders şablonuna uygun 5 şıklı çoktan seçmeli.

---

SORU: UNSW-NB15 gibi milyonlarca kayıt içeren ham CSV log dosyalarını PySpark ile okurken `inferSchema=True` yerine `explicit schema` (açık şema) tanımlamanın temel nedeni aşağıdakilerden hangisidir?
A) Spark'ın CSV dosyalarını yalnızca `explicit schema` ile okuyabilmesi
B) `inferSchema=True` seçeneğinin tüm veriyi fazladan tarayarak süreyi uzatması ve karma/hatalı değerlerde yanlış veri tipi çıkarabilmesi
C) `explicit schema` kullanıldığında disk üzerindeki CSV boyutunun otomatik olarak küçülmesi
D) `inferSchema=True` seçeneğinin yalnızca Parquet dosyalarında çalışması
E) `explicit schema` kullanmanın tekrar eden satırları otomatik olarak silmesi
CEVAP: B

---

SORU: Büyük veri analitiğinde milyonlarca ağ logu üzerinde yalnızca 2–3 sütun seçilerek yapılan sorgularda Apache Parquet formatının CSV'ye göre çok daha hızlı çalışmasını sağlayan temel mekanizma aşağıdakilerden hangisidir?
A) Satır bazlı (row-oriented) depolama sayesinde tüm satırın tek seferde belleğe alınması
B) Metin tabanlı (plain text) saklama ile insan tarafından kolay okunabilmesi
C) Sütun bazlı (columnar) depolama sayesinde yalnızca sorguda gereken sütunların diskten okunması (column pruning) ve sütun içi sıkıştırma
D) Dosya içindeki tüm eksik değerlerin okuma sırasında otomatik olarak silinmesi
E) Her sorguda şemanın sıfırdan yeniden tahmin edilmesi
CEVAP: C

---

SORU: Ağ güvenlik loglarında tek bir bağlantı kaydına bakılarak tespit edilemeyen **port tarama (port scanning)** davranışını yakalamak için özellik mühendisliği aşamasında aşağıdakilerden hangisinin hesaplanması en uygundur?
A) Dosyanın disk üzerindeki toplam bayt boyutu
B) Her satırın ham CSV dosyasındaki satır numarası
C) Bir kaynak IP adresinin 1 dakikalık zaman penceresinde bağlandığı farklı hedef port sayısı (`src_farkli_port_1dk`)
D) Veri setindeki toplam sütun sayısının ikiye bölünmesi
E) Tüm kaynak IP adreslerinin alfabetik olarak sıralanması
CEVAP: C

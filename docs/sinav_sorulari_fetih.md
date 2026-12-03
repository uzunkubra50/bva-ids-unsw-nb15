# Sınav Soruları — Fetih Çakmak (233311050)

**Kapsam:** Spark Analizi: tembel değerlendirme (lazy evaluation), gruplama ve pencere fonksiyonları (2/10 soru).  
**Format:** Ders şablonuna uygun 5 şıklı çoktan seçmeli.

---

SORU: PySpark'ta 2 milyon satırlık ağ logu üzerinde `df.filter(df.label == 1).groupBy("srcip").count()` satırı çalıştırıldığında hiçbir hesaplama yapılmadığı, işin ancak ardından `.show()` çağrılınca başladığı görülüyor. Bu davranışın nedeni aşağıdakilerden hangisidir?
A) `filter` ve `groupBy` işlemlerinin yalnızca Parquet dosyalarında çalışması
B) Spark'ın dönüşümleri (transformation) hemen çalıştırmayıp bir yürütme planı olarak biriktirmesi ve işi ancak bir aksiyon (action) geldiğinde başlatması (lazy evaluation)
C) `groupBy` işleminin sonucu her zaman diske yazmak zorunda olması
D) Spark'ın veriyi önce tamamen sürücü (driver) belleğine kopyalaması gerekmesi
E) `count()` fonksiyonunun Spark'ta hiçbir zaman çalışmaması
CEVAP: B

---

SORU: UNSW-NB15 verisinde "her saldırı türü (`attack_cat`) için en çok hedeflenen ilk 3 hedef portu" bulmak isteniyor. Her saldırı türünün kendi içinde portları sıralayıp ilk 3'ü seçmek için PySpark'ta en uygun yöntem aşağıdakilerden hangisidir?
A) Yalnızca `groupBy("attack_cat").count()` kullanmak
B) Tüm veriyi `collect()` ile sürücüye alıp Python döngüsüyle sıralamak
C) `groupBy("attack_cat", "dsport").count()` sonucuna `Window.partitionBy("attack_cat").orderBy(desc("count"))` üzerinden `row_number()` uygulayıp sıra numarası 3'ten küçük veya eşit olanları filtrelemek
D) `df.orderBy("dsport").limit(3)` ile tüm verideki ilk 3 portu almak
E) `dropDuplicates(["attack_cat"])` ile her saldırı türünden tek satır bırakmak
CEVAP: C

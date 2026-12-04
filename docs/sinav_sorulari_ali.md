# Sınav Soruları — Ali Hüseyinoğlu (233311068)

**Kapsam:** Sınıf Dengesizliği ve Değerlendirme Metrikleri, Spark ML vs. scikit-learn Ölçeklenebilirliği, Veri Sızıntısı (Data Leakage) ve Hata Analizi (3/10 soru).  
**Format:** Ders şablonuna uygun 5 şıklı çoktan seçmeli.

---

SORU: Temizlenmiş UNSW-NB15 veri setinde kayıtların yaklaşık %95,2'si Normal, %4,8'i ise Saldırı sınıfındadır. Bu kadar dengesiz bir siber güvenlik veri setinde model başarımını yalnızca **Accuracy (Doğruluk)** metriği ile değerlendirmenin temel sakıncası aşağıdakilerden hangisidir?
A) Accuracy metriğinin yalnızca regresyon problemlerinde tanımlı olması
B) Tüm kayıtlara "Normal" etiketi veren işlevsiz bir modelin dahi %95,2 doğruluk alıp hiçbir saldırıyı yakalayamaması (Recall = 0)
C) Accuracy hesaplamak için mutlaka GPU gerekmesi
D) Accuracy metriğinin sınıf sayısı 2 olduğunda her zaman 0,50 değerini vermesi
E) Accuracy değerinin Apache Parquet formatındaki verilerde hesaplanamaması
CEVAP: B

---

SORU: Siber güvenlik loglarında `100k`, `1M` ve `5M` ölçeklerinde **Spark ML** ile **scikit-learn** karşılaştırıldığında, küçük veri setlerinde (`100k`) genellikle scikit-learn'ün daha hızlı çıkıp çok büyük veri ölçeklerinde Spark ML'in öne çıkmasının temel nedeni aşağıdakilerden hangisidir?
A) scikit-learn'ün yalnızca kategorik sütunları işleyebilmesi
B) Spark ML'in her zaman tek CPU çekirdeği kullanması
C) Spark'ın küçük veride JVM başlatma, DAG planlama ve görev koordinasyon sabit maliyetine (overhead) sahip olması; ancak büyük veride dağıtık bölümlendirme (partitioning) sayesinde tek makine RAM sınırını aşabilmesi
D) scikit-learn'ün karar ağacı modellerini desteklememesi
E) Spark ML'in veri setindeki saldırı kayıtlarını eğitimden önce otomatik silmesi
CEVAP: C

---

SORU: UNSW-NB15 veri setinde ikili saldırı tespiti (`label`: 0/1) modeli eğitilirken `attack_cat`, `srcip`, `dstip` ve `is_synthetic` sütunlarının özellik (feature) olarak modele **verilmemesinin** temel nedeni aşağıdakilerden hangisidir?
A) PySpark `VectorAssembler` bileşeninin 20'den fazla sütunu kabul etmemesi
B) `attack_cat` sütununun doğrudan hedef sızıntısına (target leakage) yol açması, ham IP adreslerinin ise modelin saldırı davranışını öğrenmek yerine laboratuvar IP'lerini ezberlemesine neden olması
C) Bu sütunların yalnızca Pandas DataFrame içinde okunabilmesi
D) Sayısal olmayan tüm sütunların makine öğrenmesi modellerinde hiçbir şekilde kodlanamaması
E) Bu sütunları çıkarmanın modelin eğitim süresini her zaman %99 azaltması
CEVAP: B

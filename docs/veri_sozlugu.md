# UNSW-NB15 Veri Sözlüğü

> Kaynak: `NUSW-NB15_features.csv` (veri setiyle gelen resmi dosya, cp1252 kodlamalı). Bu tablo dosyadan **otomatik** üretilmiştir (`notebooks/01_veri_hazirlama.ipynb` aynı eşlemeyi kullanır).

**Sütun adı temizliği:** baş/son boşluk silindi, iç boşluk kaldırıldı (`ct_src_ ltm` → `ct_src_ltm`), tümü küçük harfe çevrildi (`Sload` → `sload`, `Label` → `label`).

**Tip eşlemesi:** nominal → String, integer → Long (`stcpb`/`dtcpb` 2³¹'i aşabildiği için Int değil Long), float → Double, timestamp → Long (Unix epoch), binary → Integer.

> [!NOTE]
> Ham CSV'lerde `sport`/`dsport` sayısal olmayan değerler (ör. `-` veya hex `0x...`) içerebilir. Bu yüzden ham veri önce String okunur, sonra kontrollü dönüştürülür ve hatalı tip sayısı raporlanır.

| No | Orijinal ad | Temiz ad | Grup | Resmi tip | Spark tipi | Açıklama |
|---:|---|---|---|---|---|---|
| 1 | `srcip` | `srcip` | Akış (flow) kimliği | nominal | StringType | Source IP address |
| 2 | `sport` | `sport` | Akış (flow) kimliği | integer | LongType | Source port number |
| 3 | `dstip` | `dstip` | Akış (flow) kimliği | nominal | StringType | Destination IP address |
| 4 | `dsport` | `dsport` | Akış (flow) kimliği | integer | LongType | Destination port number |
| 5 | `proto` | `proto` | Akış (flow) kimliği | nominal | StringType | Transaction protocol |
| 6 | `state` | `state` | Temel (basic) | nominal | StringType | Indicates to the state and its dependent protocol, e.g. ACC, CLO, CON, ECO, ECR, FIN, INT, MAS, PAR, REQ, RST, TST, TXD, URH, URN, and (-) (if not used state) |
| 7 | `dur` | `dur` | Temel (basic) | float | DoubleType | Record total duration |
| 8 | `sbytes` | `sbytes` | Temel (basic) | integer | LongType | Source to destination transaction bytes |
| 9 | `dbytes` | `dbytes` | Temel (basic) | integer | LongType | Destination to source transaction bytes |
| 10 | `sttl` | `sttl` | Temel (basic) | integer | LongType | Source to destination time to live value |
| 11 | `dttl` | `dttl` | Temel (basic) | integer | LongType | Destination to source time to live value |
| 12 | `sloss` | `sloss` | Temel (basic) | integer | LongType | Source packets retransmitted or dropped |
| 13 | `dloss` | `dloss` | Temel (basic) | integer | LongType | Destination packets retransmitted or dropped |
| 14 | `service` | `service` | Temel (basic) | nominal | StringType | http, ftp, smtp, ssh, dns, ftp-data ,irc  and (-) if not much used service |
| 15 | `Sload` | `sload` | Temel (basic) | float | DoubleType | Source bits per second |
| 16 | `Dload` | `dload` | Temel (basic) | float | DoubleType | Destination bits per second |
| 17 | `Spkts` | `spkts` | Temel (basic) | integer | LongType | Source to destination packet count |
| 18 | `Dpkts` | `dpkts` | Temel (basic) | integer | LongType | Destination to source packet count |
| 19 | `swin` | `swin` | İçerik (content) | integer | LongType | Source TCP window advertisement value |
| 20 | `dwin` | `dwin` | İçerik (content) | integer | LongType | Destination TCP window advertisement value |
| 21 | `stcpb` | `stcpb` | İçerik (content) | integer | LongType | Source TCP base sequence number |
| 22 | `dtcpb` | `dtcpb` | İçerik (content) | integer | LongType | Destination TCP base sequence number |
| 23 | `smeansz` | `smeansz` | İçerik (content) | integer | LongType | Mean of the flow packet size transmitted by the src |
| 24 | `dmeansz` | `dmeansz` | İçerik (content) | integer | LongType | Mean of the flow packet size transmitted by the dst |
| 25 | `trans_depth` | `trans_depth` | İçerik (content) | integer | LongType | Represents the pipelined depth into the connection of http request/response transaction |
| 26 | `res_bdy_len` | `res_bdy_len` | İçerik (content) | integer | LongType | Actual uncompressed content size of the data transferred from the server's http service. |
| 27 | `Sjit` | `sjit` | Zaman (time) | float | DoubleType | Source jitter (mSec) |
| 28 | `Djit` | `djit` | Zaman (time) | float | DoubleType | Destination jitter (mSec) |
| 29 | `Stime` | `stime` | Zaman (time) | timestamp | LongType (Unix epoch sn, UTC 2015) | record start time |
| 30 | `Ltime` | `ltime` | Zaman (time) | timestamp | LongType (Unix epoch sn, UTC 2015) | record last time |
| 31 | `Sintpkt` | `sintpkt` | Zaman (time) | float | DoubleType | Source interpacket arrival time (mSec) |
| 32 | `Dintpkt` | `dintpkt` | Zaman (time) | float | DoubleType | Destination interpacket arrival time (mSec) |
| 33 | `tcprtt` | `tcprtt` | Zaman (time) | float | DoubleType | TCP connection setup round-trip time, the sum of 'synack' and 'ackdat'. |
| 34 | `synack` | `synack` | Zaman (time) | float | DoubleType | TCP connection setup time, the time between the SYN and the SYN_ACK packets. |
| 35 | `ackdat` | `ackdat` | Zaman (time) | float | DoubleType | TCP connection setup time, the time between the SYN_ACK and the ACK packets. |
| 36 | `is_sm_ips_ports` | `is_sm_ips_ports` | Üretilmiş ek (additional generated) | binary | IntegerType | If source (1) and destination (3)IP addresses equal and port numbers (2)(4)  equal then, this variable takes value 1 else 0 |
| 37 | `ct_state_ttl` | `ct_state_ttl` | Üretilmiş ek (additional generated) | integer | LongType | No. for each state (6) according to specific range of values for source/destination time to live (10) (11). |
| 38 | `ct_flw_http_mthd` | `ct_flw_http_mthd` | Üretilmiş ek (additional generated) | integer | LongType | No. of flows that has methods such as Get and Post in http service. |
| 39 | `is_ftp_login` | `is_ftp_login` | Üretilmiş ek (additional generated) | binary | IntegerType | If the ftp session is accessed by user and password then 1 else 0. |
| 40 | `ct_ftp_cmd` | `ct_ftp_cmd` | Üretilmiş ek (additional generated) | integer | LongType | No of flows that has a command in ftp session. |
| 41 | `ct_srv_src` | `ct_srv_src` | Üretilmiş ek (additional generated) | integer | LongType | No. of connections that contain the same service (14) and source address (1) in 100 connections according to the last time (26). |
| 42 | `ct_srv_dst` | `ct_srv_dst` | Üretilmiş ek (additional generated) | integer | LongType | No. of connections that contain the same service (14) and destination address (3) in 100 connections according to the last time (26). |
| 43 | `ct_dst_ltm` | `ct_dst_ltm` | Üretilmiş ek (additional generated) | integer | LongType | No. of connections of the same destination address (3) in 100 connections according to the last time (26). |
| 44 | `ct_src_ ltm` | `ct_src_ltm` | Üretilmiş ek (additional generated) | integer | LongType | No. of connections of the same source address (1) in 100 connections according to the last time (26). |
| 45 | `ct_src_dport_ltm` | `ct_src_dport_ltm` | Üretilmiş ek (additional generated) | integer | LongType | No of connections of the same source address (1) and the destination port (4) in 100 connections according to the last time (26). |
| 46 | `ct_dst_sport_ltm` | `ct_dst_sport_ltm` | Üretilmiş ek (additional generated) | integer | LongType | No of connections of the same destination address (3) and the source port (2) in 100 connections according to the last time (26). |
| 47 | `ct_dst_src_ltm` | `ct_dst_src_ltm` | Üretilmiş ek (additional generated) | integer | LongType | No of connections of the same source (1) and the destination (3) address in in 100 connections according to the last time (26). |
| 48 | `attack_cat` | `attack_cat` | Etiket | nominal | StringType | The name of each attack category. In this data set , nine categories e.g. Fuzzers, Analysis, Backdoors, DoS Exploits, Generic, Reconnaissance, Shellcode and Worms |
| 49 | `Label` | `label` | Etiket | binary | IntegerType | 0 for normal and 1 for attack records |

**Etiketler:** `label` = 0 (normal) / 1 (saldırı); `attack_cat` = Normal + 9 saldırı türü (Fuzzers, Analysis, Backdoors, DoS, Exploits, Generic, Reconnaissance, Shellcode, Worms).

---

## Sütun Sayısı Özeti ve Sonradan Eklenen Sütunlar (49 → 61 → 62)

| Veri Sürümü | Klasör | Sütun Sayısı | Açıklama |
|---|---|---:|---|
| Ham CSV (`UNSW-NB15_1..4.csv`) | `data/raw/` | **49** | `NUSW-NB15_features.csv` içindeki orijinal alanlar (başlıksız) |
| Temiz Parquet / CSV | `data/parquet/unsw_nb15_clean` | **49** | Tip dönüşümü ve temizlik yapılmış 2.059.414 kayıt (`kaynak_dosya` düşürüldü) |
| Özellikli Parquet | `data/parquet/unsw_nb15_features` | **61** | 49 ham + **11 türetilmiş özellik** + **1 takip sütunu** (`kaynak_dosya`) |
| Deney setleri (100k / 1M / 5M) | `data/samples/` | **62** | 61 sütun + **1 sentetik bayrağı** (`is_synthetic`: 0 gerçek, 1 sentetik) |

### Sonradan Eklenen 13 Sütun

| No | Sütun | Tür | Hesaplama | Veri Üzerindeki Ölçüm / İşlevi |
|---:|---|---|---|---|
| 50 | `stime_ts` | Zaman | `timestamp_seconds(stime)` (UTC) | Kayıtların 3 günde (22.01, 23.01, 18.02.2015) toplandığını doğrular |
| 51 | `ltime_ts` | Zaman | `timestamp_seconds(ltime)` (UTC) | Akış bitiş zamanı |
| 52 | `dakika` | Zaman | `date_trunc('minute', stime_ts)` | 1.441 farklı dakika; 1 dakikalık pencere gruplama anahtarı |
| 53 | `saat` | Zaman | `hour(stime_ts)` (0–23 UTC) | Saatlik trafik analizi için; saldırılar yalnız 00–13 UTC'de olduğu için modele verilmez |
| 54 | `byte_orani` | Satır bazlı | `sbytes / (dbytes + 1)` | Normal ort. 8,7; 9 saldırı türünün hepsinde yüksek (89,3–738,5) |
| 55 | `paket_basi_byte` | Satır bazlı | `(sbytes + dbytes) / max(spkts + dpkts, 1)` | Normal ort. 254,1; Reconnaissance 74,0, Exploits 330,4 |
| 56 | `port_sinifi` | Satır bazlı | `well_known` / `registered` / `dynamic` / `yok` | Saldırıların %90,9'u `well_known` (0–1023) portlara gider |
| 57 | `iyi_bilinen_port` | Satır bazlı | `dsport` 0–1023 ise 1, değilse 0 | `1` iken saldırı oranı %8,96, `0` iken %0,87 |
| 58 | `src_farkli_port_1dk` | 1 dk pencere | `countDistinct(dsport)` (`srcip, dakika`) | Bu veride Normal ort. 58,1, saldırılar 8,7–9,8 |
| 59 | `src_farkli_hedef_1dk` | 1 dk pencere | `countDistinct(dstip)` (`srcip, dakika`) | Bu veride Normal ort. 9,8, saldırılar 7,8–8,2 |
| 60 | `src_baglanti_1dk` | 1 dk pencere | `count(*)` (`srcip, dakika`) | Normal ort. 135,5; Analysis 462,8, Backdoors 458,7, DoS 203,3 |
| 61 | `kaynak_dosya` | Takip | `_metadata.file_name` | Satırın geldiği ham CSV (1–4); özellik değil, izleme alanı |
| 62 | `is_synthetic` | Takip (`samples/`) | Gerçek = 0, sentetik = 1 | Yalnız 100k / 1M / 5M deney setlerinde gerçek-sentetik ayrımı için |

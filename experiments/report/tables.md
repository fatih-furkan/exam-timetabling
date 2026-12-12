# Deney sonuçları

`python3 -m experiments.analysis` ile üretildi.

## Senaryolar (main)

İyileşme: aynı başlangıç takvimine (Greedy) göre ceza azalması, 30 koşu ortalaması. En iyi değer kalın.

| Senaryo | Ders | Öğrenci | Greedy başarı | Greedy ceza | Hill Climbing iyileşme % | SA (varsayılan) iyileşme % | SA (yayılmış) iyileşme % | En iyi |
|---|---|---|---|---|---|---|---|---|
| Varsayılan | 144 | 1.847 | 3/3 | 5.579 | 41,4 | 42,2 | **44,6** | SA (yayılmış) |
| Küçük üniversite | 64 | 1.114 | 3/3 | 501 | 65,0 | **69,9** | 68,3 | SA (varsayılan) |
| Büyük üniversite | 288 | 3.638 | 3/3 | 10.934 | 28,7 | 29,3 | **30,8** | SA (yayılmış) |
| Az derslik | 144 | 1.847 | 3/3 | 6.957 | 43,2 | **45,5** | 41,2 | SA (varsayılan) |
| Az gözetmen | 144 | 1.768 | 3/3 | 6.052 | 44,2 | **44,6** | 43,5 | SA (varsayılan) |
| Cumartesi gerekli | 144 | 993 | 3/3 | 3.429 | 42,7 | **44,0** | 32,6 | SA (varsayılan) |
| Kalabalık sınıflar | 144 | 3.431 | 1/3 | 16.552 | 66,1 | **66,3** | 62,6 | SA (varsayılan) |
| Alttan ders %0 | 144 | 1.793 | 3/3 | 2.601 | 59,0 | **83,6** | 82,5 | SA (varsayılan) |
| Alttan ders %40 | 144 | 1.792 | 3/3 | 9.841 | 27,6 | **27,9** | 27,8 | SA (varsayılan) |
| Alttan ders %100 | 144 | 1.924 | 3/3 | 22.699 | **26,5** | 26,4 | 25,3 | Hill Climbing |

### Eşleştirilmiş karşılaştırma

Hücre: ilk algoritmanın daha iyi / (eşit) / daha kötü olduğu koşu yüzdesi; p: iki yönlü işaret testi. Koşular aynı örnek ve tohumla eşleşir; aynı örneği paylaşan koşular tam bağımsız değildir.

| Senaryo | SA (varsayılan) vs Hill Climbing | SA (yayılmış) vs Hill Climbing | SA (yayılmış) vs SA (varsayılan) |
|---|---|---|---|
| Varsayılan | 57 / 43 (p=0,585) | 73 / 27 (p=0,016) | 67 / 33 (p=0,099) |
| Küçük üniversite | 83 / 10 / 7 (p<0,001) | 80 / 3 / 17 (p<0,001) | 27 / 3 / 70 (p=0,024) |
| Büyük üniversite | 60 / 40 (p=0,362) | 77 / 23 (p=0,005) | 60 / 40 (p=0,362) |
| Az derslik | 70 / 30 (p=0,043) | 37 / 63 (p=0,200) | 33 / 67 (p=0,099) |
| Az gözetmen | 57 / 43 (p=0,585) | 43 / 57 (p=0,585) | 47 / 53 (p=0,856) |
| Cumartesi gerekli | 50 / 50 (p=1,000) | 10 / 90 (p<0,001) | 7 / 93 (p<0,001) |
| Kalabalık sınıflar | 60 / 40 (p=0,754) | 20 / 80 (p=0,109) | 10 / 90 (p=0,021) |
| Alttan ders %0 | 97 / 3 (p<0,001) | 100 / 0 (p<0,001) | 27 / 73 (p=0,016) |
| Alttan ders %40 | 63 / 37 (p=0,200) | 40 / 60 (p=0,362) | 47 / 53 (p=0,856) |
| Alttan ders %100 | 47 / 53 (p=0,856) | 30 / 70 (p=0,043) | 43 / 57 (p=0,585) |
| **Tümü** | 65 / 1 / 34 (p<0,001) | 53 / 0 / 46 (p=0,281) | 39 / 0 / 61 (p<0,001) |

### Takvim metrikleri (Greedy → SA varsayılan)

| Senaryo | Aynı gün sınavlı öğrenci | Arka arkaya sınavlı öğrenci | 24 saatte 3 sınavlı öğrenci | Hazırlığı eksik öğrenci | Ort. sınav aralığı (gün) | Bölünmüş sınav | Koltuk doluluğu % | Gözetmen tepe kullanımı % | Cumartesi sınavı |
|---|---|---|---|---|---|---|---|---|---|
| Varsayılan | 88 → 70 | 52 → 33 | 33 → 22 | 741 → 447 | 0,97 → 0,99 | 18,3 → 20,1 | 89,4 → 86,1 | 100 → 99 | 0,0 → 0,0 |
| Küçük üniversite | 12 → 0 | 9 → 0 | 2 → 0 | 64 → 38 | 1,57 → 1,81 | 1,7 → 1,3 | 89,9 → 83,1 | 83 → 82 | 0,0 → 0,0 |
| Büyük üniversite | 183 → 162 | 103 → 77 | 51 → 48 | 1.598 → 1.087 | 0,97 → 1,00 | 30,0 → 33,1 | 89,8 → 86,8 | 100 → 97 | 0,0 → 0,0 |
| Az derslik | 94 → 79 | 52 → 39 | 36 → 26 | 844 → 517 | 0,95 → 0,97 | 13,7 → 16,8 | 87,2 → 83,3 | 78 → 92 | 0,0 → 0,0 |
| Az gözetmen | 87 → 75 | 49 → 34 | 29 → 24 | 791 → 429 | 0,97 → 0,98 | 8,7 → 9,8 | 89,0 → 85,3 | 100 → 100 | 0,0 → 0,0 |
| Cumartesi gerekli | 57 → 28 | 23 → 13 | 23 → 10 | 344 → 153 | 0,97 → 1,00 | 9,0 → 7,4 | 73,1 → 72,0 | 92 → 96 | 7,0 → 7,3 |
| Kalabalık sınıflar | 339 → 84 | 290 → 41 | 238 → 21 | 927 → 330 | 1,08 → 1,10 | 134,0 → 127,7 | 95,1 → 93,1 | 100 → 100 | 26,0 → 24,2 |
| Alttan ders %0 | 0 → 0 | 0 → 0 | 0 → 0 | 621 → 103 | 0,98 → 1,04 | 6,0 → 3,9 | 89,8 → 85,7 | 100 → 100 | 0,0 → 0,0 |
| Alttan ders %40 | 252 → 222 | 137 → 103 | 76 → 65 | 957 → 690 | 0,90 → 0,91 | 25,7 → 26,7 | 89,9 → 85,5 | 100 → 99 | 0,0 → 0,0 |
| Alttan ders %100 | 653 → 602 | 353 → 276 | 205 → 220 | 1.488 → 1.237 | 0,74 → 0,74 | 47,7 → 52,8 | 92,0 → 89,5 | 100 → 100 | 0,0 → 0,0 |

### Gerçek hayat metrikleri (Greedy → SA varsayılan)

Objective'de olmayan, gerçek sınav dönemlerinde kullanılan ölçüler. Carter: 1–5 oturum aralıklı her sınav çifti 16/8/4/2/1, öğrenci başına (Toronto kıyas ölçüsü). Büyük sınav: kayıtça en büyük %10. Alternatif slot: diğer sınavlar sabitken sınavın taşınabileceği oturum.

| Senaryo | Carter yakınlık maliyeti | 4+ gün art arda sınavlı öğrenci | Ort. en uzun seri (gün) | Alttan dersli öğrenci cezası ort. | Diğer öğrenci cezası ort. | Büyük sınavlar 1. haftada % | Alternatif slotu olan sınav % | Ort. alternatif slot |
|---|---|---|---|---|---|---|---|---|
| Varsayılan | 6,74 → 8,15 | 126 → 206 | 2,53 → 2,51 | 13,6 → 10,1 | 1,67 → 0,65 | 58 → 52 | 100 → 100 | 18,0 → 18,7 |
| Küçük üniversite | 2,61 → 3,09 | 74 → 21 | 1,96 → 1,75 | 3,6 → 1,2 | 0,00 → 0,00 | 71 → 50 | 100 → 100 | 27,9 → 28,1 |
| Büyük üniversite | 6,85 → 7,84 | 376 → 337 | 2,45 → 2,40 | 14,5 → 12,4 | 1,53 → 0,79 | 56 → 52 | 100 → 100 | 21,5 → 22,3 |
| Az derslik | 8,09 → 8,48 | 268 → 195 | 2,75 → 2,59 | 14,4 → 11,2 | 2,40 → 0,89 | 56 → 54 | 100 → 97 | 8,4 → 7,2 |
| Az gözetmen | 8,21 → 8,23 | 304 → 254 | 2,73 → 2,62 | 14,5 → 11,0 | 2,01 → 0,72 | 60 → 60 | 100 → 99 | 10,4 → 8,5 |
| Cumartesi gerekli | 7,85 → 8,27 | 170 → 142 | 2,70 → 2,57 | 12,7 → 8,2 | 1,53 → 0,30 | 58 → 48 | 100 → 94 | 7,1 → 7,3 |
| Kalabalık sınıflar | 9,28 → 6,74 | 343 → 162 | 2,33 → 2,23 | 14,4 → 8,0 | 3,12 → 0,07 | 47 → 53 | 33 → 46 | 1,0 → 0,9 |
| Alttan ders %0 | 6,66 → 7,31 | 223 → 186 | 2,49 → 2,45 | 0,0 → 0,0 | 1,45 → 0,24 | 64 → 50 | 100 → 100 | 22,9 → 24,7 |
| Alttan ders %40 | 9,05 → 10,08 | 253 → 296 | 2,67 → 2,68 | 14,2 → 11,4 | 1,63 → 0,68 | 64 → 53 | 100 → 100 | 16,6 → 17,3 |
| Alttan ders %100 | 16,43 → 16,42 | 581 → 683 | 3,12 → 3,18 | 15,1 → 11,4 | 2,40 → 0,87 | 64 → 54 | 100 → 99 | 10,1 → 9,3 |

### Çalışma süresi

| Senaryo | Greedy (s) | Hill Climbing (s) | SA (varsayılan) (s) | SA (yayılmış) (s) |
|---|---|---|---|---|
| Varsayılan | 0,38 | 8,90 | 9,27 | 7,80 |
| Küçük üniversite | 0,14 | 7,03 | 8,30 | 6,70 |
| Büyük üniversite | 0,60 | 11,99 | 12,09 | 10,99 |
| Az derslik | 0,23 | 5,26 | 4,93 | 4,16 |
| Az gözetmen | 0,31 | 5,19 | 5,01 | 4,79 |
| Cumartesi gerekli | 1,78 | 3,67 | 4,13 | 4,01 |
| Kalabalık sınıflar | 4,12 | 5,02 | 4,68 | 4,31 |
| Alttan ders %0 | 0,19 | 4,09 | 4,39 | 3,73 |
| Alttan ders %40 | 0,39 | 12,08 | 11,26 | 10,06 |
| Alttan ders %100 | 0,42 | 9,95 | 10,36 | 8,12 |

## Uzun koşu (headline)

| Algoritma | Ceza | İyileşme % | Süre (s) | Reddedilen komşu % | Yakınsama iter. (medyan) | Aynı gün sınavlı öğrenci | Arka arkaya sınavlı öğrenci | 24 saatte 3 sınavlı öğrenci | Ort. sınav aralığı (gün) | Bölünmüş sınav | Öğrenci cezası ort. | p95 | maks. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Greedy | 5.579 | — | 0,2 | — | — | 88 | 52 | 33 | 0,97 | 18,3 | 3,00 | 12,7 | 51,7 |
| Hill Climbing | 2.848 | 48,2 | 91,7 | 48 | 78.500 | 64 | 33 | 20 | 0,98 | 18,2 | 1,53 | 7,3 | 42,9 |
| SA (varsayılan) | 2.761 | 49,7 | 85,8 | 47 | 94.500 | 62 | 31 | 19 | 0,98 | 15,8 | 1,48 | 7,5 | 40,6 |
| SA (yayılmış) | 2.291 | 59,2 | 72,1 | 55 | 326.000 | 60 | 28 | 21 | 0,99 | 21,4 | 1,22 | 7,0 | 44,9 |

### Gerçek hayat metrikleri

| Algoritma | Carter yakınlık maliyeti | 4+ gün art arda sınavlı öğrenci | Ort. en uzun seri (gün) | Alttan dersli öğrenci cezası ort. | Diğer öğrenci cezası ort. | Büyük sınavlar 1. haftada % | Alternatif slotu olan sınav % | Ort. alternatif slot |
|---|---|---|---|---|---|---|---|---|
| Greedy | 6,74 | 126 | 2,53 | 13,6 | 1,67 | 58 | 100 | 18,0 |
| Hill Climbing | 7,13 | 236 | 2,49 | 9,4 | 0,54 | 55 | 100 | 18,8 |
| SA (varsayılan) | 7,63 | 181 | 2,47 | 9,2 | 0,52 | 52 | 100 | 19,0 |
| SA (yayılmış) | 7,87 | 227 | 2,47 | 8,7 | 0,29 | 50 | 100 | 18,6 |

## Ağırlık duyarlılığı

Ham bileşenler SA (varsayılan) ortalamasıdır ve tüm takvimler varsayılan ağırlıklarla yeniden ölçülmüştür. Hedef değişim: varyantın hedeflediği bileşenin aynı senaryonun varsayılan ağırlıklı sonucuna göre değişimi.

| Senaryo | Ağırlık | Aynı gün kredi yükü | Eksik hazırlık günü | Bölünme² | Cumartesi sınavı | Hedef değişim % (Hill Climbing) | Hedef değişim % (SA (varsayılan)) | Hedef değişim % (SA (yayılmış)) |
|---|---|---|---|---|---|---|---|---|
| Varsayılan | default | 1.048 | 703 | 21 | 0 | — | — | — |
| Varsayılan | same_day_load_half | 1.231 | 624 | 21 | 0 | +23,6 | +17,4 | +11,1 |
| Varsayılan | same_day_load_double | 1.013 | 764 | 20 | 0 | −1,7 | −3,4 | −14,1 |
| Varsayılan | preparation_1 | 946 | 828 | 20 | 0 | +19,9 | +17,6 | +42,9 |
| Varsayılan | preparation_9 | 1.437 | 590 | 23 | 0 | −9,7 | −16,1 | −10,4 |
| Varsayılan | room_split_0 | 1.063 | 688 | 95 | 0 | +63,6 | +357,7 | +168,5 |
| Varsayılan | room_split_10 | 1.095 | 666 | 17 | 0 | −16,8 | −18,4 | −38,7 |
| Cumartesi gerekli | default | 394 | 255 | 7 | 7 | — | — | — |
| Cumartesi gerekli | saturday_10 | 261 | 236 | 4 | 14 | +111,8 | +97,7 | +65,4 |
| Cumartesi gerekli | saturday_1000 | 569 | 347 | 8 | 4 | −41,5 | −48,4 | −47,3 |

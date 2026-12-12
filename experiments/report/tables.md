# Deney sonuçları

`python3 -m experiments.analysis` ile üretildi. Değerler `ortalama ± standart sapma` biçimindedir; sapma, örnek (3) × algoritma tohumu (10) koşularını birlikte kapsar.

## Doğrulama ve başarı

- Koşu: 1.800, geçerli tam takvim: 1.798 (başarı %99,9).
- Son takvimler core doğrulayıcısıyla yeniden kontrol edildi; hard constraint ihlali: 0.
- Başarısız örnekler (Greedy başlangıç bulamadı, yerel arama başlatılamadı): Kalabalık sınıflar / seed 43, Kalabalık sınıflar / seed 44.

## Senaryolar (main)

İyileşme: aynı başlangıç takvimine (Greedy) göre ceza azalması, 30 koşu ortalaması. En iyi değer kalın.

| Senaryo | Ders | Öğrenci | Greedy başarı | Greedy ceza | Hill Climbing iyileşme % | SA (varsayılan) iyileşme % | SA (yayılmış) iyileşme % | En iyi |
|---|---|---|---|---|---|---|---|---|
| Varsayılan | 144 | 1.847 | 3/3 | 5.579 ± 1.316 | 41,4 ± 6,9 | 42,2 ± 6,5 | **44,6 ± 6,2** | SA (yayılmış) |
| Küçük üniversite | 64 | 1.114 | 3/3 | 501 ± 183 | 65,0 ± 9,7 | **69,9 ± 10,2** | 68,3 ± 10,7 | SA (varsayılan) |
| Büyük üniversite | 288 | 3.638 | 3/3 | 10.934 ± 3.579 | 28,7 ± 3,9 | 29,3 ± 4,3 | **30,8 ± 4,8** | SA (yayılmış) |
| Az derslik | 144 | 1.847 | 3/3 | 6.957 ± 1.459 | 43,2 ± 3,9 | **45,5 ± 4,6** | 41,2 ± 8,1 | SA (varsayılan) |
| Az gözetmen | 144 | 1.768 | 3/3 | 6.052 ± 1.625 | 44,2 ± 8,8 | **44,6 ± 6,9** | 43,5 ± 7,8 | SA (varsayılan) |
| Cumartesi gerekli | 144 | 993 | 3/3 | 3.429 ± 381 | 42,7 ± 8,6 | **44,0 ± 8,5** | 32,6 ± 9,4 | SA (varsayılan) |
| Kalabalık sınıflar | 144 | 3.431 | 1/3 | 16.552 ± 0 | 66,1 ± 1,9 | **66,3 ± 2,3** | 62,6 ± 2,3 | SA (varsayılan) |
| Alttan ders %0 | 144 | 1.793 | 3/3 | 2.601 ± 542 | 59,0 ± 11,4 | **83,6 ± 7,8** | 82,5 ± 9,1 | SA (varsayılan) |
| Alttan ders %40 | 144 | 1.792 | 3/3 | 9.841 ± 2.366 | 27,6 ± 3,5 | **27,9 ± 3,5** | 27,8 ± 4,8 | SA (varsayılan) |
| Alttan ders %100 | 144 | 1.924 | 3/3 | 22.699 ± 4.025 | **26,5 ± 5,0** | 26,4 ± 4,4 | 25,3 ± 6,6 | Hill Climbing |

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

| Senaryo | Aynı gün sınavlı öğrenci | Arka arkaya sınavlı öğrenci | 24 saatte 3 sınavlı öğrenci | Hazırlığı eksik öğrenci | Ort. sınav aralığı (gün) | Bölünmüş sınav | İlave derslik | Koltuk doluluğu % | Gözetmen tepe kullanımı % | Cumartesi sınavı |
|---|---|---|---|---|---|---|---|---|---|---|
| Varsayılan | 88 → 70 | 52 → 33 | 33 → 22 | 741 → 447 | 0,97 → 0,99 | 18,3 → 20,1 | 18,7 → 20,3 | 89,4 → 86,1 | 100 → 99 | 0,0 → 0,0 |
| Küçük üniversite | 12 → 0 | 9 → 0 | 2 → 0 | 64 → 38 | 1,57 → 1,81 | 1,7 → 1,3 | 1,7 → 1,3 | 89,9 → 83,1 | 83 → 82 | 0,0 → 0,0 |
| Büyük üniversite | 183 → 162 | 103 → 77 | 51 → 48 | 1.598 → 1.087 | 0,97 → 1,00 | 30,0 → 33,1 | 31,3 → 34,9 | 89,8 → 86,8 | 100 → 97 | 0,0 → 0,0 |
| Az derslik | 94 → 79 | 52 → 39 | 36 → 26 | 844 → 517 | 0,95 → 0,97 | 13,7 → 16,8 | 13,7 → 16,8 | 87,2 → 83,3 | 78 → 92 | 0,0 → 0,0 |
| Az gözetmen | 87 → 75 | 49 → 34 | 29 → 24 | 791 → 429 | 0,97 → 0,98 | 8,7 → 9,8 | 8,7 → 9,8 | 89,0 → 85,3 | 100 → 100 | 0,0 → 0,0 |
| Cumartesi gerekli | 57 → 28 | 23 → 13 | 23 → 10 | 344 → 153 | 0,97 → 1,00 | 9,0 → 7,4 | 9,0 → 7,4 | 73,1 → 72,0 | 92 → 96 | 7,0 → 7,3 |
| Kalabalık sınıflar | 339 → 84 | 290 → 41 | 238 → 21 | 927 → 330 | 1,08 → 1,10 | 134,0 → 127,7 | 160,0 → 158,9 | 95,1 → 93,1 | 100 → 100 | 26,0 → 24,2 |
| Alttan ders %0 | 0 → 0 | 0 → 0 | 0 → 0 | 621 → 103 | 0,98 → 1,04 | 6,0 → 3,9 | 6,0 → 3,9 | 89,8 → 85,7 | 100 → 100 | 0,0 → 0,0 |
| Alttan ders %40 | 252 → 222 | 137 → 103 | 76 → 65 | 957 → 690 | 0,90 → 0,91 | 25,7 → 26,7 | 26,3 → 27,3 | 89,9 → 85,5 | 100 → 99 | 0,0 → 0,0 |
| Alttan ders %100 | 653 → 602 | 353 → 276 | 205 → 220 | 1.488 → 1.237 | 0,74 → 0,74 | 47,7 → 52,8 | 50,7 → 56,1 | 92,0 → 89,5 | 100 → 100 | 0,0 → 0,0 |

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

### Bileşen bazlı ceza (ham değerler)

| Senaryo · algoritma | Aynı gün kredi yükü | Eksik hazırlık günü | Bölünme² | Cumartesi sınavı | Toplam (ağırlıklı) |
|---|---|---|---|---|---|
| Küçük üniversite · Greedy | 208 ± 79 | 97 ± 38 | 2 ± 3 | 0 ± 0 | 501 ± 183 |
| Az derslik · Greedy | 1.488 ± 136 | 1.818 ± 472 | 14 ± 8 | 0 ± 0 | 6.957 ± 1.459 |
| Varsayılan · Greedy | 1.446 ± 152 | 1.371 ± 453 | 19 ± 10 | 0 ± 0 | 5.579 ± 1.316 |
| Az gözetmen · Greedy | 1.447 ± 29 | 1.532 ± 542 | 9 ± 4 | 0 ± 0 | 6.052 ± 1.625 |
| Büyük üniversite · Greedy | 3.197 ± 383 | 2.568 ± 1.079 | 34 ± 17 | 0 ± 0 | 10.934 ± 3.579 |
| Cumartesi gerekli · Greedy | 850 ± 211 | 623 ± 261 | 9 ± 8 | 7 ± 7 | 3.429 ± 381 |
| Alttan ders %0 · Greedy | 0 ± 0 | 865 ± 180 | 6 ± 2 | 0 ± 0 | 2.601 ± 542 |
| Alttan ders %40 · Greedy | 4.131 ± 1.215 | 1.894 ± 379 | 28 ± 16 | 0 ± 0 | 9.841 ± 2.366 |
| Alttan ders %100 · Greedy | 10.870 ± 2.233 | 3.924 ± 596 | 57 ± 30 | 0 ± 0 | 22.699 ± 4.025 |
| Kalabalık sınıflar · Greedy | 9.753 ± 0 | 1.329 ± 0 | 212 ± 0 | 26 ± 0 | 16.552 ± 0 |
| Büyük üniversite · Hill Climbing | 2.701 ± 344 | 1.668 ± 528 | 37 ± 12 | 0 ± 0 | 7.742 ± 1.904 |
| Büyük üniversite · SA (varsayılan) | 2.707 ± 389 | 1.647 ± 525 | 39 ± 11 | 0 ± 0 | 7.686 ± 1.935 |
| Büyük üniversite · SA (yayılmış) | 3.019 ± 535 | 1.475 ± 470 | 68 ± 14 | 0 ± 0 | 7.511 ± 1.859 |
| Varsayılan · Hill Climbing | 1.078 ± 110 | 711 ± 155 | 20 ± 9 | 0 ± 0 | 3.230 ± 503 |
| Varsayılan · SA (varsayılan) | 1.048 ± 111 | 703 ± 144 | 21 ± 9 | 0 ± 0 | 3.180 ± 476 |
| Varsayılan · SA (yayılmış) | 1.182 ± 207 | 621 ± 169 | 36 ± 10 | 0 ± 0 | 3.080 ± 630 |
| Az derslik · Hill Climbing | 1.204 ± 167 | 916 ± 256 | 16 ± 7 | 0 ± 0 | 3.969 ± 822 |
| Az derslik · SA (varsayılan) | 1.219 ± 148 | 856 ± 237 | 17 ± 8 | 0 ± 0 | 3.802 ± 771 |
| Az derslik · SA (yayılmış) | 1.427 ± 227 | 901 ± 325 | 26 ± 7 | 0 ± 0 | 4.156 ± 1.141 |
| Az gözetmen · Hill Climbing | 1.126 ± 94 | 734 ± 227 | 9 ± 4 | 0 ± 0 | 3.335 ± 702 |
| Az gözetmen · SA (varsayılan) | 1.154 ± 130 | 721 ± 252 | 10 ± 4 | 0 ± 0 | 3.326 ± 743 |
| Az gözetmen · SA (yayılmış) | 1.269 ± 171 | 724 ± 325 | 20 ± 4 | 0 ± 0 | 3.461 ± 1.082 |
| Cumartesi gerekli · Hill Climbing | 394 ± 159 | 278 ± 136 | 7 ± 5 | 7 ± 5 | 1.943 ± 162 |
| Cumartesi gerekli · SA (varsayılan) | 394 ± 169 | 255 ± 116 | 7 ± 5 | 7 ± 6 | 1.895 ± 138 |
| Cumartesi gerekli · SA (yayılmış) | 483 ± 239 | 308 ± 166 | 11 ± 6 | 9 ± 7 | 2.285 ± 174 |
| Kalabalık sınıflar · Hill Climbing | 1.206 ± 155 | 578 ± 109 | 220 ± 7 | 24 ± 1 | 5.608 ± 308 |
| Kalabalık sınıflar · SA (varsayılan) | 1.230 ± 173 | 566 ± 104 | 223 ± 10 | 24 ± 1 | 5.573 ± 378 |
| Kalabalık sınıflar · SA (yayılmış) | 1.429 ± 271 | 673 ± 87 | 260 ± 8 | 25 ± 1 | 6.186 ± 384 |
| Alttan ders %0 · Hill Climbing | 0 ± 0 | 344 ± 79 | 7 ± 2 | 0 ± 0 | 1.039 ± 235 |
| Alttan ders %0 · SA (varsayılan) | 0 ± 0 | 141 ± 74 | 4 ± 3 | 0 ± 0 | 427 ± 221 |
| Alttan ders %0 · SA (yayılmış) | 0 ± 0 | 145 ± 79 | 18 ± 6 | 0 ± 0 | 453 ± 233 |
| Alttan ders %40 · Hill Climbing | 3.415 ± 781 | 1.244 ± 328 | 29 ± 15 | 0 ± 0 | 7.177 ± 1.731 |
| Alttan ders %40 · SA (varsayılan) | 3.337 ± 677 | 1.257 ± 338 | 28 ± 15 | 0 ± 0 | 7.137 ± 1.654 |
| Alttan ders %40 · SA (yayılmış) | 3.385 ± 803 | 1.247 ± 355 | 43 ± 18 | 0 ± 0 | 7.169 ± 1.835 |
| Alttan ders %100 · Hill Climbing | 8.319 ± 825 | 2.724 ± 321 | 62 ± 23 | 0 ± 0 | 16.553 ± 1.632 |
| Alttan ders %100 · SA (varsayılan) | 8.444 ± 957 | 2.692 ± 289 | 63 ± 23 | 0 ± 0 | 16.582 ± 1.648 |
| Alttan ders %100 · SA (yayılmış) | 8.424 ± 942 | 2.762 ± 235 | 78 ± 24 | 0 ± 0 | 16.789 ± 1.372 |
| Küçük üniversite · Hill Climbing | 3 ± 6 | 62 ± 37 | 1 ± 2 | 0 ± 0 | 189 ± 110 |
| Küçük üniversite · SA (varsayılan) | 0 ± 0 | 55 ± 36 | 1 ± 2 | 0 ± 0 | 165 ± 106 |
| Küçük üniversite · SA (yayılmış) | 0 ± 0 | 57 ± 37 | 2 ± 2 | 0 ± 0 | 174 ± 112 |

### Öğrenci başına normalize ceza

| Senaryo | Greedy | Hill Climbing | SA (varsayılan) | SA (yayılmış) |
|---|---|---|---|---|
| Varsayılan | 3,01 ± 0,61 | 1,74 ± 0,19 | 1,71 ± 0,18 | 1,66 ± 0,27 |
| Küçük üniversite | 0,45 ± 0,12 | 0,16 ± 0,08 | 0,14 ± 0,08 | 0,15 ± 0,09 |
| Büyük üniversite | 3,00 ± 0,92 | 2,12 ± 0,49 | 2,11 ± 0,50 | 2,06 ± 0,48 |
| Az derslik | 3,74 ± 0,52 | 2,13 ± 0,33 | 2,04 ± 0,32 | 2,22 ± 0,51 |
| Az gözetmen | 3,41 ± 0,86 | 1,89 ± 0,40 | 1,88 ± 0,41 | 1,96 ± 0,60 |
| Cumartesi gerekli | 3,46 ± 0,42 | 1,96 ± 0,17 | 1,91 ± 0,12 | 2,31 ± 0,20 |
| Kalabalık sınıflar | 5,19 ± 0,00 | 1,76 ± 0,10 | 1,75 ± 0,12 | 1,94 ± 0,12 |
| Alttan ders %0 | 1,45 ± 0,32 | 0,58 ± 0,14 | 0,24 ± 0,13 | 0,26 ± 0,14 |
| Alttan ders %40 | 5,46 ± 0,79 | 3,97 ± 0,64 | 3,95 ± 0,60 | 3,97 ± 0,72 |
| Alttan ders %100 | 11,74 ± 1,10 | 8,60 ± 0,54 | 8,61 ± 0,47 | 8,73 ± 0,58 |

### İncelenen aday çözüm sayısı

Greedy için denenen yerleştirmeler; yerel arama için hard constraint'leri geçip puanlanan komşular.

| Senaryo | Greedy | Hill Climbing | SA (varsayılan) | SA (yayılmış) |
|---|---|---|---|---|
| Varsayılan | 4.280 ± 130 | 24.978 ± 1.616 | 25.638 ± 1.928 | 22.381 ± 2.060 |
| Küçük üniversite | 2.137 ± 26 | 35.299 ± 1.441 | 37.444 ± 707 | 36.695 ± 898 |
| Büyük üniversite | 8.830 ± 157 | 28.620 ± 1.194 | 29.379 ± 1.173 | 27.401 ± 993 |
| Az derslik | 3.740 ± 191 | 12.464 ± 2.683 | 11.653 ± 2.762 | 8.298 ± 2.376 |
| Az gözetmen | 3.573 ± 105 | 13.865 ± 918 | 13.641 ± 1.043 | 13.188 ± 898 |
| Cumartesi gerekli | 48.453 ± 38.887 | 10.756 ± 1.725 | 11.016 ± 2.419 | 10.441 ± 3.131 |
| Kalabalık sınıflar | 71.505 ± 0 | 9.041 ± 189 | 8.527 ± 212 | 7.583 ± 168 |
| Alttan ders %0 | 4.870 ± 63 | 29.832 ± 2.095 | 33.573 ± 2.155 | 27.501 ± 1.563 |
| Alttan ders %40 | 4.104 ± 182 | 23.658 ± 2.891 | 24.600 ± 3.150 | 21.352 ± 3.283 |
| Alttan ders %100 | 3.729 ± 225 | 16.856 ± 3.036 | 16.594 ± 2.959 | 14.312 ± 2.344 |

### Çalışma süresi (s)

| Senaryo | Greedy | Hill Climbing | SA (varsayılan) | SA (yayılmış) |
|---|---|---|---|---|
| Varsayılan | 0,38 ± 0,01 | 8,90 ± 1,94 | 9,27 ± 1,68 | 7,80 ± 1,83 |
| Küçük üniversite | 0,14 ± 0,00 | 7,03 ± 1,86 | 8,30 ± 1,79 | 6,70 ± 1,68 |
| Büyük üniversite | 0,60 ± 0,18 | 11,99 ± 2,24 | 12,09 ± 2,62 | 10,99 ± 2,14 |
| Az derslik | 0,23 ± 0,07 | 5,26 ± 1,27 | 4,93 ± 1,23 | 4,16 ± 1,04 |
| Az gözetmen | 0,31 ± 0,02 | 5,19 ± 1,04 | 5,01 ± 1,21 | 4,79 ± 1,16 |
| Cumartesi gerekli | 1,78 ± 1,34 | 3,67 ± 1,02 | 4,13 ± 1,06 | 4,01 ± 1,21 |
| Kalabalık sınıflar | 4,12 ± 0,00 | 5,02 ± 1,26 | 4,68 ± 1,23 | 4,31 ± 1,16 |
| Alttan ders %0 | 0,19 ± 0,01 | 4,09 ± 1,03 | 4,39 ± 1,17 | 3,73 ± 0,99 |
| Alttan ders %40 | 0,39 ± 0,10 | 12,08 ± 2,41 | 11,26 ± 2,71 | 10,06 ± 2,78 |
| Alttan ders %100 | 0,42 ± 0,04 | 9,95 ± 2,66 | 10,36 ± 2,58 | 8,12 ± 2,22 |

## Problem büyüklüğü, çözüm uzayı ve karmaşıklık

Değerler senaryonun 3 örneğinin ortalamasıdır. S = 38 hafta içi oturum. µs/iter.: 50.000 iterasyonluk HC koşularında ölçülen ortalama süre.

| Senaryo | Sınav E | Öğrenci | Kayıt | Çakışma kenarı | Graf yoğunluğu % | Maks. derece | log10(S^E) | Move komşu | Swap komşu | HC µs/iter. | Greedy (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Varsayılan | 144 | 1.847 | 11.396 | 944 | 9,2 | 17 | 227 | 5.328 | 10.296 | 178 | 0,38 ± 0,01 |
| Küçük üniversite | 64 | 1.114 | 4.660 | 280 | 13,9 | 11 | 101 | 2.368 | 2.016 | 141 | 0,14 ± 0,00 |
| Büyük üniversite | 288 | 3.638 | 22.438 | 1.894 | 4,6 | 17 | 455 | 10.656 | 41.328 | 240 | 0,60 ± 0,18 |
| Az derslik | 144 | 1.847 | 11.396 | 944 | 9,2 | 17 | 227 | 5.328 | 10.296 | 105 | 0,23 ± 0,07 |
| Az gözetmen | 144 | 1.768 | 10.909 | 930 | 9,0 | 17 | 227 | 5.328 | 10.296 | 104 | 0,31 ± 0,02 |
| Cumartesi gerekli | 144 | 993 | 6.120 | 848 | 8,2 | 17 | 227 | 5.328 | 10.296 | 73 | 1,78 ± 1,34 |
| Kalabalık sınıflar | 144 | 3.431 | 21.157 | 1.006 | 9,8 | 17 | 227 | 5.328 | 10.296 | 100 | 4,12 ± 0,00 |
| Alttan ders %0 | 144 | 1.793 | 10.756 | 360 | 3,5 | 5 | 227 | 5.328 | 10.296 | 82 | 0,19 ± 0,01 |
| Alttan ders %40 | 144 | 1.792 | 11.574 | 1.006 | 9,8 | 17 | 227 | 5.328 | 10.296 | 242 | 0,39 ± 0,10 |
| Alttan ders %100 | 144 | 1.924 | 13.660 | 1.008 | 9,8 | 17 | 227 | 5.328 | 10.296 | 199 | 0,42 ± 0,04 |

- **Problem sınıfı:** Derslik ve kapasite kaldırılınca problem, çakışma grafının en fazla S renkle boyanmasına indirgenir (graf boyama, NP-tam). Derslik seçimi her oturumda kutulama (bin packing) benzeri bir alt problem ekler.
- **Çözüm uzayı:** Yalnızca oturum seçimi S^E aday verir (S = 38 hafta içi oturum). Derslik kombinasyonları bu sayıyı daha da büyütür; tablodaki log10(S^E) bir alt sınırdır.
- **Greedy:** En kötü durumda O(A · E · S · c_d); A deneme sayısı (en fazla 20 hafta içi, sonra cumartesi), c_d bir oturumda derslik seçeneği üretme maliyetidir.
- **HC ve SA:** Toplam O(N · c_i). Her iterasyon tek komşu üretir, yalnızca değişen oturumları doğrular ve cezayı yalnızca değişen derslerin kayıt gruplarında yeniden hesaplar; c_i bu yüzden E ile değil, etkilenen öğrenci gruplarıyla büyür. Komşuluk büyüklüğü Move için E·(S−1), Swap için E·(E−1)/2.
- **Bellek:** Üniversite indeksleri O(kayıt + çakışma kenarı), takvim O(E), geçmiş O(N / h) (h kayıt aralığı).
- **Sınırlılıklar:** Yerel arama yalnızca Greedy'nin bulduğu geçerli takvimden başlar; Greedy başarısızsa arama yapılamaz. Geçersiz komşular reddedildiği için dar kaynaklarda daha az aday incelenir. SA'nın T0 değeri varsayılan problemde ayarlandı ve küçük problemlerde fazla sıcaktır.

## Uzun koşu (headline)

| Algoritma | Ceza | Ceza / öğrenci | Ceza / sınav | İyileşme % | Süre (s) | İncelenen aday | Reddedilen komşu % | Yakınsama iter. (medyan) |
|---|---|---|---|---|---|---|---|---|
| Greedy | 5.579 ± 1.316 | 3,01 ± 0,61 | 38,7 ± 9,1 | — | 0,2 ± 0,0 | 4.280 ± 130 | — | — |
| Hill Climbing | 2.848 ± 422 | 1,54 ± 0,16 | 19,8 ± 2,9 | 48,2 ± 5,8 | 91,7 ± 19,2 | 259.649 ± 18.141 | 48 ± 4 | 78.500 |
| SA (varsayılan) | 2.761 ± 358 | 1,49 ± 0,12 | 19,2 ± 2,5 | 49,7 ± 6,0 | 85,8 ± 21,5 | 267.256 ± 22.450 | 47 ± 4 | 94.500 |
| SA (yayılmış) | 2.291 ± 528 | 1,23 ± 0,24 | 15,9 ± 3,7 | 59,2 ± 2,3 | 72,1 ± 18,8 | 226.387 ± 20.574 | 55 ± 4 | 326.000 |

### Bileşen bazlı ceza (ham değerler)

| Algoritma | Aynı gün kredi yükü | Eksik hazırlık günü | Bölünme² | Cumartesi sınavı | Toplam (ağırlıklı) |
|---|---|---|---|---|---|
| Greedy | 1.446 ± 152 | 1.371 ± 453 | 19 ± 10 | 0 ± 0 | 5.579 ± 1.316 |
| Hill Climbing | 955 ± 102 | 625 ± 119 | 19 ± 9 | 0 ± 0 | 2.848 ± 422 |
| SA (varsayılan) | 911 ± 89 | 611 ± 102 | 16 ± 8 | 0 ± 0 | 2.761 ± 358 |
| SA (yayılmış) | 838 ± 141 | 477 ± 136 | 22 ± 9 | 0 ± 0 | 2.291 ± 528 |

### Öğrenci ve kaynak metrikleri

| Algoritma | Aynı gün sınavlı öğrenci | Arka arkaya sınavlı öğrenci | 24 saatte 3 sınavlı öğrenci | Hazırlığı eksik öğrenci | Ort. sınav aralığı (gün) | Bölünmüş sınav | İlave derslik | Koltuk doluluğu % | Öğrenci cezası ort. | p95 | maks. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Greedy | 88 | 52 | 33 | 741 | 0,97 | 18,3 | 18,7 | 89,4 | 3,00 | 12,7 | 51,7 |
| Hill Climbing | 64 | 33 | 20 | 394 | 0,98 | 18,2 | 18,4 | 88,4 | 1,53 | 7,3 | 42,9 |
| SA (varsayılan) | 62 | 31 | 19 | 393 | 0,98 | 15,8 | 15,9 | 86,6 | 1,48 | 7,5 | 40,6 |
| SA (yayılmış) | 60 | 28 | 21 | 266 | 0,99 | 21,4 | 21,4 | 85,9 | 1,22 | 7,0 | 44,9 |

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

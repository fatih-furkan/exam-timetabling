# Deney sonuçları

`python3 -m experiments.analysis` ile üretildi.

## Senaryolar (main)

İyileşme: aynı başlangıç takvimine (Greedy) göre ceza azalması, 30 koşu ortalaması. En iyi değer kalın.

| Senaryo | Ders | Öğrenci | Greedy başarı | Greedy ceza | Hill Climbing iyileşme % | SA (varsayılan) iyileşme % | SA (yayılmış) iyileşme % | En iyi |
|---|---|---|---|---|---|---|---|---|
| Varsayılan | 144 | 1.847 | 3/3 | 23.793 | 17,9 | **18,8** | 16,9 | SA (varsayılan) |
| Küçük üniversite | 64 | 1.114 | 3/3 | 1.783 | 35,3 | 37,1 | **40,7** | SA (yayılmış) |
| Büyük üniversite | 288 | 3.638 | 3/3 | 47.875 | 12,6 | **13,8** | 12,9 | SA (varsayılan) |
| Az derslik | 144 | 1.847 | 3/3 | 26.720 | 16,9 | **17,7** | 15,5 | SA (varsayılan) |
| Az gözetmen | 144 | 1.768 | 3/3 | 24.729 | 18,8 | **20,0** | 18,6 | SA (varsayılan) |
| Cumartesi gerekli | 144 | 993 | 3/3 | 12.788 | 17,8 | **19,0** | 18,0 | SA (varsayılan) |
| Kalabalık sınıflar | 144 | 3.431 | 0/3 | — | — | — | — | arama başarısız |
| Alttan ders %0 | 144 | 1.793 | 3/3 | 20.016 | 22,3 | **28,8** | 27,4 | SA (varsayılan) |
| Alttan ders %40 | 144 | 1.792 | 3/3 | 30.098 | 16,1 | **17,0** | 15,4 | SA (varsayılan) |
| Alttan ders %100 | 144 | 1.924 | 3/3 | 47.408 | 12,1 | **12,8** | 12,3 | SA (varsayılan) |

### Eşleştirilmiş karşılaştırma

Hücre: ilk algoritmanın daha iyi / (eşit) / daha kötü olduğu koşu yüzdesi; p: iki yönlü işaret testi. Koşular aynı örnek ve tohumla eşleşir; aynı örneği paylaşan koşular tam bağımsız değildir.

| Senaryo | SA (varsayılan) vs Hill Climbing | SA (yayılmış) vs Hill Climbing | SA (yayılmış) vs SA (varsayılan) |
|---|---|---|---|
| Varsayılan | 67 / 33 (p=0,099) | 37 / 63 (p=0,200) | 17 / 83 (p<0,001) |
| Küçük üniversite | 73 / 27 (p=0,016) | 93 / 7 (p<0,001) | 80 / 3 / 17 (p<0,001) |
| Büyük üniversite | 73 / 27 (p=0,016) | 67 / 33 (p=0,099) | 47 / 53 (p=0,856) |
| Az derslik | 77 / 23 (p=0,005) | 23 / 77 (p=0,005) | 7 / 93 (p<0,001) |
| Az gözetmen | 73 / 27 (p=0,016) | 50 / 50 (p=1,000) | 33 / 67 (p=0,099) |
| Cumartesi gerekli | 67 / 33 (p=0,099) | 47 / 53 (p=0,856) | 40 / 60 (p=0,362) |
| Kalabalık sınıflar | — | — | — |
| Alttan ders %0 | 100 / 0 (p<0,001) | 90 / 10 (p<0,001) | 33 / 67 (p=0,099) |
| Alttan ders %40 | 77 / 23 (p=0,005) | 37 / 63 (p=0,200) | 23 / 77 (p=0,005) |
| Alttan ders %100 | 67 / 33 (p=0,099) | 53 / 47 (p=0,856) | 43 / 57 (p=0,585) |
| **Tümü** | 75 / 25 (p<0,001) | 55 / 45 (p=0,100) | 36 / 0 / 64 (p<0,001) |

### Takvim metrikleri (Greedy → SA varsayılan)

| Senaryo | Aynı gün sınavlı öğrenci | Hazırlığı eksik öğrenci | Ort. sınav aralığı (gün) | Bölünmüş sınav | Koltuk doluluğu % | Gözetmen tepe kullanımı % | Cumartesi sınavı |
|---|---|---|---|---|---|---|---|
| Varsayılan | 108 → 88 | 1.836 → 1.700 | 1,05 → 1,07 | 21,3 → 26,6 | 89,6 → 86,6 | 100 → 100 | 0,0 → 0,0 |
| Küçük üniversite | 24 → 7 | 214 → 125 | 2,09 → 2,08 | 2,0 → 1,7 | 90,2 → 82,7 | 92 → 85 | 0,0 → 0,0 |
| Büyük üniversite | 221 → 198 | 3.573 → 3.498 | 1,07 → 1,07 | 39,7 → 48,5 | 90,0 → 87,1 | 100 → 100 | 0,0 → 0,0 |
| Az derslik | 123 → 76 | 1.836 → 1.797 | 1,00 → 1,00 | 14,0 → 15,7 | 87,1 → 84,0 | 93 → 92 | 0,0 → 0,0 |
| Az gözetmen | 102 → 77 | 1.768 → 1.711 | 1,01 → 1,03 | 7,7 → 11,6 | 88,9 → 85,3 | 100 → 100 | 0,0 → 0,0 |
| Cumartesi gerekli | 39 → 25 | 972 → 934 | 1,10 → 1,11 | 6,3 → 6,1 | 73,5 → 71,9 | 92 → 93 | 15,7 → 14,7 |
| Kalabalık sınıflar | — | — | — | — | — | — | — |
| Alttan ders %0 | 0 → 0 | 1.734 → 1.619 | 1,14 → 1,15 | 18,7 → 19,8 | 89,9 → 86,1 | 100 → 100 | 0,0 → 0,0 |
| Alttan ders %40 | 283 → 226 | 1.792 → 1.741 | 0,96 → 0,96 | 27,7 → 29,4 | 89,8 → 85,9 | 100 → 100 | 0,0 → 0,0 |
| Alttan ders %100 | 640 → 606 | 1.885 → 1.885 | 0,77 → 0,77 | 46,7 → 52,8 | 91,8 → 89,8 | 100 → 100 | 0,0 → 0,0 |

### Çalışma süresi

| Senaryo | Greedy (s) | Hill Climbing (s) | SA (varsayılan) (s) | SA (yayılmış) (s) |
|---|---|---|---|---|
| Varsayılan | 0,49 | 8,83 | 7,73 | 6,64 |
| Küçük üniversite | 0,20 | 8,74 | 8,92 | 7,33 |
| Büyük üniversite | 1,80 | 14,16 | 12,09 | 10,47 |
| Az derslik | 0,20 | 5,14 | 4,96 | 3,82 |
| Az gözetmen | 0,29 | 5,00 | 4,97 | 4,31 |
| Cumartesi gerekli | 2,08 | 4,25 | 4,36 | 3,67 |
| Kalabalık sınıflar | — | — | — | — |
| Alttan ders %0 | 0,29 | 4,09 | 4,45 | 3,64 |
| Alttan ders %40 | 0,64 | 11,33 | 10,68 | 9,22 |
| Alttan ders %100 | 0,53 | 10,53 | 9,19 | 7,61 |

## Uzun koşu (headline)

| Algoritma | Ceza | İyileşme % | Süre (s) | Reddedilen komşu % | Yakınsama iter. (medyan) | Aynı gün sınavlı öğrenci | Ort. sınav aralığı (gün) | Bölünmüş sınav | Öğrenci cezası ort. | p95 | maks. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Greedy | 23.793 | — | 0,2 | — | — | 108 | 1,05 | 21,3 | 12,82 | 30,0 | 66,3 |
| Hill Climbing | 18.802 | 21,1 | 84,3 | 56 | 85.000 | 81 | 1,07 | 26,4 | 10,12 | 24,9 | 60,0 |
| SA (varsayılan) | 18.131 | 24,0 | 74,1 | 56 | 151.500 | 80 | 1,08 | 26,0 | 9,75 | 24,5 | 60,4 |
| SA (yayılmış) | 18.060 | 24,3 | 69,1 | 60 | 334.000 | 79 | 1,07 | 31,6 | 9,71 | 24,6 | 62,0 |

## Ağırlık duyarlılığı

Ham bileşenler SA (varsayılan) ortalamasıdır ve tüm takvimler varsayılan ağırlıklarla yeniden ölçülmüştür (kredi limiti varyantları da limit 6 ile). Hedef değişim: varyantın hedeflediği bileşenin aynı senaryonun varsayılan ağırlıklı sonucuna göre değişimi.

| Senaryo | Ağırlık | Aynı gün çifti | Fazla kredi | Eksik hazırlık günü | Bölünme² | Cumartesi sınavı | Hedef değişim % (Hill Climbing) | Hedef değişim % (SA (varsayılan)) | Hedef değişim % (SA (yayılmış)) |
|---|---|---|---|---|---|---|---|---|---|
| Varsayılan | default | 95 | 230 | 5.967 | 33 | 0 | — | — | — |
| Varsayılan | same_day_5 | 104 | 240 | 5.943 | 34 | 0 | +0,1 | +8,9 | +7,9 |
| Varsayılan | same_day_20 | 85 | 214 | 5.997 | 33 | 0 | −9,6 | −11,2 | −12,0 |
| Varsayılan | preparation_1 | 68 | 138 | 6.211 | 28 | 0 | +2,6 | +4,1 | +7,6 |
| Varsayılan | preparation_9 | 117 | 282 | 5.800 | 36 | 0 | −1,9 | −2,8 | −3,2 |
| Varsayılan | room_split_0 | 91 | 214 | 6.039 | 92 | 0 | +29,1 | +176,3 | +114,9 |
| Varsayılan | room_split_10 | 96 | 233 | 5.935 | 32 | 0 | −4,0 | −3,2 | −21,4 |
| Varsayılan | credit_limit_4 | 93 | 249 | 5.925 | 33 | 0 | +13,0 | +8,5 | +12,2 |
| Varsayılan | credit_limit_8 | 97 | 260 | 5.952 | 34 | 0 | +5,3 | +13,3 | +12,5 |
| Cumartesi gerekli | default | 26 | 52 | 2.842 | 6 | 15 | — | — | — |
| Cumartesi gerekli | saturday_10 | 23 | 42 | 2.758 | 5 | 18 | +19,7 | +23,8 | +16,6 |
| Cumartesi gerekli | saturday_1000 | 36 | 63 | 3.575 | 8 | 3 | −75,2 | −76,4 | −70,3 |

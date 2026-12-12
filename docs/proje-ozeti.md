# Üniversite Sınav Takvimi Planlama — Proje Özeti

Bu belge projeyi hiç bilmeyen birine amacından en son deney sonuçlarına kadar anlatır. Daha ayrıntılı teknik belgeler sonda listelenmiştir.

## 1. Proje ne yapıyor?

Bir üniversitenin final sınavlarını iki haftalık sınav dönemine yerleştiren bir yapay zekâ projesidir. Program her sınava bir **oturum** (gün ve saat) ve bir veya birden fazla **derslik** atar. Bunu yaparken iki tür kurala uyar:

- **Zorunlu kurallar (hard constraints):** Bir öğrencinin aynı anda iki sınavı olmaz, derslik kapasitesi yeterli olmalıdır, gözetmen sayısı aşılmaz. Bu kurallardan birini çiğneyen takvim **geçersizdir**.
- **Tercihler (soft constraints):** Öğrencinin aynı gün çok sınava girmemesi, zor dersler öncesinde boş gün kalması, sınavların az dersliğe bölünmesi, cumartesinin kullanılmaması. Bunlar bir **ceza puanıyla** ölçülür ve amaç cezayı en aza indirmektir.

Proje bir üniversite yapay zekâ dersi için dört kişilik bir ekip tarafından hazırlandı. Yalnızca çalışan bir program değil; problemin matematiksel modeli, üç arama algoritmasının karşılaştırması, interaktif görselleştirme ve deneysel değerlendirme hedeflendi.

Problem bilinen birkaç problem sınıfını birleştirir:

- **Graf boyama:** Dersler düğüm, ortak öğrencisi olan dersler kenardır. Oturumlar renklerdir. Komşu iki ders aynı renge (oturuma) boyanamaz. Graf boyama NP-tamdır.
- **Kısıt sağlama (CSP)** ve **kaynak tahsisi:** Derslik ve gözetmen sınırları.
- **Kombinatoryal optimizasyon:** Geçerli takvimler arasından en düşük cezalıyı bulmak.

## 2. Problem modeli

### Üniversite

- Üniversitede fakülteler, fakültelerde bölümler vardır. Her bölüm dört yıllıktır.
- Her sınıf seviyesinin zorunlu dersleri vardır. Her dersin bir kredisi (2–6) ve **tek bir final sınavı** vardır.
- Her öğrenci kendi sınıfının bütün derslerini alır. Belirli bir olasılıkla (varsayılan %15) bir alt sınıftan 1–2 ders de alabilir (**alttan ders**).
- Ders mevcutları ve öğrenci çakışmaları, öğrencilerin **bireysel kayıtlarından** hesaplanır. Böylece alttan ders alan bir öğrencinin iki sınavının çakışması da doğrudan engellenir.
- Derslikler bütün fakültelerin ortak havuzundadır. Her fakültenin kendi **gözetmen havuzu** vardır. Kullanılan her derslik bir gözetmen gerektirir.

### Sınav dönemi

- Pazartesi başlayan iki takvim haftası (gün 0–13).
- Günde dört oturum: 09–11, 11–13, 14–16, 16–18.
- Cuma 12–14 arası sınav yapılamadığı için cuma 11–13 oturumu kapalıdır. Pazar günleri de kapalıdır.
- Hafta içi toplam **38 oturum** vardır. Gerekirse cumartesi açılır ve **8 oturum** daha eklenir (toplam 46).

### Zorunlu kurallar

1. Her sınav tam olarak bir oturuma atanır.
2. Sınav yalnızca izin verilen bir oturumda yapılır.
3. Ortak öğrencisi olan iki sınav aynı oturumda olamaz.
4. Bir derslik aynı oturumda tek sınava verilir.
5. Her sınav en az bir dersliğe atanır.
6. Sınav birden fazla dersliğe bölünebilir, ancak bütün derslikler aynı oturumdadır.
7. Dersliklerin toplam kapasitesi sınavın mevcudunu karşılar.
8. Bir oturumda bir fakültenin kullandığı derslik sayısı o fakültenin gözetmen sayısını aşamaz.

### Ceza fonksiyonu

```
toplam = 1 × aynı_gün_kredi_yükü
       + 3 × eksik_hazırlık_günü
       + 1 × derslik_bölünmesi²
       + 100 × cumartesi_sınavı
```

| Bileşen | Nasıl hesaplanır |
| --- | --- |
| Aynı gün kredi yükü | Bir öğrencinin bir günde `n ≥ 2` sınavı varsa ceza `n × (o günkü toplam kredi)`. Örneğin 3+3 kredilik iki sınav 12 puan. |
| Eksik hazırlık günü | Kredisi yüksek dersten önce boş gün istenir: 2–3 kredi 0 gün, 4–5 kredi 1 gün, 6 kredi 2 gün. Eksik kalan her gün 3 puan. Hafta sonları boş gün sayılır. |
| Derslik bölünmesi | Her sınav için `(derslik sayısı − 1)²`. 2 derslik 1, 3 derslik 4 puan. |
| Cumartesi | Cumartesiye konan her sınav 100 puan. |

Bütün ağırlıklar değiştirilebilir parametrelerdir. Zorunlu kurallar cezaya hiç katılmaz: algoritmalar yalnızca geçerli takvimler arasında dolaşır.

## 3. Veri

- **Sentetik üretici:** Parametrelerden ve bir seed'den üniversite üretir. Varsayılan ayar 3 fakülte × 2 bölüm × 4 sınıf × 6 ders = **144 sınav** ve yaklaşık 1.800–2.000 öğrencidir. Derslik kapasiteleri 30, 30, 45, 45, 60, 80, 100, 120. Fakülte başına 3–5 gözetmen. Aynı seed her zaman aynı problemi üretir. Algoritmanın seed'i ayrıdır.
- **Galatasaray Üniversitesi senaryosu:** 2026–2027 güz dönemi resmî kataloğundan 12 lisans programının zorunlu dersleri (**211 sınav**), 63 gerçek oda ve personel rehberinden sayılan araştırma görevlisi sayıları kullanılır. Öğrenci kayıtları gerçek değildir, simüle edilir (sınıf başına 30–47 öğrenci).

## 4. Algoritmalar

Üç yöntem aynı kural ve ceza fonksiyonlarını kullanır. Her algoritma kuralları kendisi yeniden yazmaz, ortak çekirdeği çağırır.

### Greedy (açgözlü yapım)

1. Sınavlar zorluğa göre sıralanır: önce çok derslik gerektiren, sonra çok çakışması olan, sonra kalabalık olan.
2. Her sınav, çakışma olmayan ve dersliği bulunan oturumlar arasında **kısmi takvimin cezasını en az artıran** oturuma konur.
3. Başarısız olursa sıra hafifçe karıştırılarak yeniden denenir (20 deneme). Hafta içi yetmezse cumartesi açılır ve 20 deneme daha yapılır.
4. Başarısız arama "problem çözümsüzdür" anlamına gelmez, yalnızca arama başarısızlığı olarak raporlanır.

### Derslik tahsisi

Bir oturumdaki boş derslikler ve fakültenin kalan gözetmenleri ile sınavın sığabileceği derslik kombinasyonları üretilir. Önce az derslik, eşitlikte az boş koltuk tercih edilir. Gereksiz derslik içeren kombinasyonlar üretilmez.

### Komşuluk işlemleri (yerel arama için)

| İşlem | Ne yapar | Olasılık |
| --- | --- | --- |
| Move | Bir sınavı başka oturuma taşır | 0,5 |
| Swap | İki sınavın oturumlarını değiştirir | 0,3 |
| Reallocate | Sınavın dersliklerini değiştirir (bölme/birleştirme) | 0,2 |

Kural ihlal eden komşular reddedilir. Hız için yalnızca değişen oturumlar doğrulanır ve ceza yalnızca etkilenen öğrenci grupları için yeniden hesaplanır. Testler bu kısmi hesabın tam hesapla aynı sonucu verdiğini doğrular.

### Hill Climbing

Greedy takviminden başlar. Rastgele bir komşu çeker ve yalnızca cezayı **kesin olarak azaltıyorsa** kabul eder.

### Simulated Annealing (SA)

Greedy takviminden başlar. Daha iyi veya eşit komşuyu her zaman kabul eder. Daha kötü komşuyu `exp(−delta / T)` olasılığıyla kabul eder. Sıcaklık `T` her adımda geometrik olarak düşer. Deneylerde iki ayar karşılaştırıldı:

- **SA (varsayılan):** T 100'den başlar, 0,99 oranıyla yaklaşık 900 adımda 0,01'e iner. Sonrasında pratikte yalnızca iyileşen veya cezayı değiştirmeyen ("yan") hareketleri kabul eder.
- **SA (yayılmış soğuma):** T 468'den başlar ve bütçenin tam sonunda 0,2'ye iner. Ders kitaplarındaki klasik SA davranışıdır.

Adil karşılaştırma için Hill Climbing ve iki SA ayarı **aynı Greedy takviminden**, aynı iterasyon bütçesi ve aynı 10 seed ile çalıştırılır.

## 5. Yazılım mimarisi

| Klasör | İçerik |
| --- | --- |
| `core/` | Veri modelleri, üretici, çakışma indeksleri, kural doğrulayıcı, ceza fonksiyonu. Yalnızca Python standart kütüphanesi. |
| `algorithms/` | Derslik tahsisi, Greedy, komşuluk, Hill Climbing, SA ve hepsini çağıran `solve(university, config)`. |
| `ui/`, `app.py` | Streamlit arayüzü (Fransızca). |
| `experiments/` | Deney senaryoları, paralel koşu, metrikler, tablo ve grafik üretimi. |
| `tests/` | Otomatik testler. |

### Arayüz

`streamlit run app.py` ile açılır. Kenar çubuğundan hazır senaryo, üniversite parametreleri, algoritma ve ceza ağırlıkları seçilir. Sekmeler:

- **Calendrier:** Gün × oturum ızgarasında takvim, bölüm/sınıf görünümü, CSV dışa aktarma.
- **Graphe de conflits:** Çakışma grafı ve en büyük klik.
- **Optimisation:** Ceza ve sıcaklık eğrileri, ceza bileşenleri, ara takvimlerin tekrar oynatılması.
- **À vous de jouer:** Kullanıcı yerel aramanın yerine geçer. Bir sınav seçer, taşınabileceği oturumları, hangilerinin neden yasak olduğunu ve her hamlenin cezayı ne kadar değiştirdiğini görür.
- **Ressources:** Derslik doluluğu, fakülte bazında gözetmen kullanımı, bölünen sınavlar.
- **Comparaison:** Aynı Greedy başlangıcından üç algoritmanın karşılaştırması.
- **Règles du problème:** Kuralların ve ceza fonksiyonunun açıklaması.

### Testler

`python -m pytest -q` ile çalışır. Son çalıştırmada **1.341 test geçti, 1 test atlandı**. Testler şunları kapsar:

- Şartnameden doğrudan yazılmış, çekirdeğin indekslerini kullanmayan **bağımsız referans** doğrulayıcı ve ceza hesabı. Çekirdek bu referansla karşılaştırılır.
- **Metamorfik testler:** Girdi dönüştürülünce (ör. oturumlar kaydırılınca, derslik eklenince) sonucun nasıl değişmesi gerektiği.
- Üreticinin özellik testleri, derslik tahsisi için kaba kuvvet karşılaştırması, bilerek çözümsüz üretilmiş problemler, sınır durumları.
- Solver sözleşmesi, deney ve analiz kodu, arayüzün tarayıcısız çalıştırılması.

## 6. Deney düzeni

| Deney | İçerik | Bütçe |
| --- | --- | --- |
| `main` | 10 senaryo × 3 problem örneği × 10 seed | 50.000 iterasyon |
| `weights` | Ceza ağırlığı varyantları, aynı örnekler ve seed'ler | 50.000 iterasyon |
| `headline` | Varsayılan senaryo, 3 örnek × 10 seed | 500.000 iterasyon |

Senaryolar her seferinde varsayılan üniversitenin tek bir özelliğini değiştirir:

- **Büyüklük:** Küçük (64 sınav), varsayılan (144), büyük (288).
- **Kaynak yoğunluğu:** Az derslik, az gözetmen, cumartesi gerektiren (dar derslikler), kalabalık sınıflar (100–200 öğrenci).
- **Alttan ders oranı:** %0, %15 (varsayılan), %40, %100.

Toplam **1.800 koşu** yapıldı. Değerler 30 koşunun (3 örnek × 10 seed) ortalaması ± standart sapmasıdır. Algoritmalar ayrıca eşleştirilmiş işaret testiyle karşılaştırıldı.

## 7. Sonuçlar

### Geçerlilik

- 1.800 koşunun 1.798'i geçerli tam takvim üretti (%99,9).
- Bütün nihai takvimler doğrulayıcıyla yeniden kontrol edildi: **sıfır kural ihlali**.
- İki başarısızlık "kalabalık sınıflar" senaryosundadır. Greedy bu iki örnekte başlangıç takvimi bulamadı, dolayısıyla yerel arama başlatılamadı.

### Uzun koşu: varsayılan senaryo, 500.000 iterasyon

| Algoritma | Ceza | Greedy'ye göre iyileşme | Öğrenci başına ceza | Süre |
| --- | --- | --- | --- | --- |
| Greedy | 5.579 ± 1.316 | — | 3,01 | 0,2 sn |
| Hill Climbing | 2.848 ± 422 | %48,2 | 1,54 | ~92 sn |
| SA (varsayılan) | 2.761 ± 358 | %49,7 | 1,49 | ~86 sn |
| **SA (yayılmış)** | **2.291 ± 528** | **%59,2** | **1,23** | ~72 sn |

- Greedy saniyenin altında geçerli bir takvim kurar. Yerel arama cezayı yaklaşık yarıya indirir.
- Uzun bütçede **yayılmış soğumalı SA açık ara en iyisidir**. Hill Climbing'e göre yaklaşık %20 daha düşük ceza bulur.
- Somut etkisi: hazırlık süresi eksik kalan öğrenci sayısı Greedy'de 741, Hill Climbing'de 394, yayılmış SA'da 266. Aynı gün birden fazla sınava giren öğrenci sayısı 88'den 60'a iner.
- Üretilen komşuların yaklaşık %50'si zorunlu kuralları çiğnediği için reddedilir.
- Hill Climbing medyan 78.500. iterasyonda, yayılmış SA ise 326.000. iterasyonda son iyileşmesini bulur. Yayılmış SA bütçenin tamamını kullanır.

### Senaryolar: 50.000 iterasyon

| Senaryo | Greedy ceza | Hill Climbing | SA (varsayılan) | SA (yayılmış) |
| --- | --- | --- | --- | --- |
| Varsayılan | 5.579 | %41,4 | %42,2 | **%44,6** |
| Küçük üniversite | 501 | %65,0 | **%69,9** | %68,3 |
| Büyük üniversite | 10.934 | %28,7 | %29,3 | **%30,8** |
| Az derslik | 6.957 | %43,2 | **%45,5** | %41,2 |
| Az gözetmen | 6.052 | %44,2 | **%44,6** | %43,5 |
| Cumartesi gerekli | 3.429 | %42,7 | **%44,0** | %32,6 |
| Kalabalık sınıflar | 16.552 | %66,1 | **%66,3** | %62,6 |
| Alttan ders %0 | 2.601 | %59,0 | **%83,6** | %82,5 |
| Alttan ders %40 | 9.841 | %27,6 | **%27,9** | %27,8 |
| Alttan ders %100 | 22.699 | **%26,5** | %26,4 | %25,3 |

Sütunlar Greedy'ye göre ortalama ceza azalmasıdır. Kalın değer en iyisidir.

- **SA (varsayılan)** 10 senaryonun 7'sinde en iyidir. Bütün koşular birlikte alındığında Hill Climbing'i koşuların %65'inde geçer (p < 0,001). Avantajı büyük ölçüde cezayı değiştirmeyen "yan" hareketleri kabul etmesinden gelir: Hill Climbing bu hareketleri reddettiği için düz bölgelerde takılır.
- **Yayılmış SA** kısa bütçede yalnızca büyük ve varsayılan problemlerde öndedir. Diğerlerinde yüksek sıcaklık aşaması Greedy'nin kurduğu yapıyı bozar ve 50.000 iterasyon toparlanmaya yetmez. Bütçe 500.000'e çıkınca bu dezavantaj kaybolur ve en iyi yönteme dönüşür.
- **Alttan ders oranı** en belirleyici etkendir. Alttan ders yokken sınıflar arası çakışma kalmaz. Aynı gün yükü sıfıra iner ve SA cezayı %84 azaltır. Oran %100'e çıkınca ceza 9 kat büyür ve bütün yöntemler yalnızca %26 iyileştirebilir.
- Büyük problemde iyileşme oranı düşer (%29–31). Aynı bütçe iki kat sınava yayılır.
- Kaynak darlığında (az derslik, az gözetmen) daha çok komşu reddedilir, aynı bütçede yaklaşık yarı sayıda aday incelenir.

### Ağırlık duyarlılığı

Ağırlıklar beklenen yönde etki eder:

- Derslik bölünmesi cezası 0 yapılınca bölünmüş sınav cezası yaklaşık 4,5 katına çıkar (21 → 95).
- Cumartesi cezası 100'den 10'a inince cumartesi sınavı sayısı iki katına çıkar (7 → 14). 1.000'e çıkınca 4'e iner, ama aynı gün yükü ve hazırlık cezaları artar.
- Hazırlık ağırlığı 9'a çıkınca eksik hazırlık azalır, aynı gün yükü artar.

Bu sonuç bileşenler arasında gerçek bir ödünleşim olduğunu gösterir. Ağırlıklar bilimsel sabitler değil, kurumun tercihlerini ifade eden ayarlardır.

### Objective dışındaki gerçek hayat metrikleri

Ceza fonksiyonunda olmayan bazı ölçüler de raporlandı:

- Öğrenci başına cezanın dağılımı adilleşir. Alttan ders almayan öğrencilerin ortalama cezası 1,67'den 0,29'a iner. Alttan ders alanlarınki 13,6'dan 8,7'ye iner. Alttan ders alanlar yine de en çok yükü taşır.
- Literatürde kullanılan **Carter yakınlık maliyeti** (aynı gün ve yakın oturumlardaki sınav çiftlerini cezalandırır) optimizasyondan sonra biraz kötüleşir (6,7 → 7,6–7,9). 4 gün veya daha uzun süre art arda sınava giren öğrenci sayısı da artar. Bizim ceza fonksiyonumuz gün bazında çalışır ve günler arası art arda sınavları ayrıca cezalandırmaz. Optimizasyon tam olarak verilen hedefi iyileştirir. Başka bir tanım istenirse ceza fonksiyonuna eklenmesi gerekir.

### Karmaşıklık

- Yalnızca oturum seçimi için çözüm uzayı 38^144 ≈ 10^227 takvimdir. Derslik seçimleri bu sayıyı daha da büyütür.
- Greedy en kötü durumda O(deneme × sınav × oturum × derslik seçeneği) zaman alır.
- Yerel aramada her iterasyonun maliyeti toplam sınav sayısıyla değil, değişen sınavdan etkilenen öğrenci gruplarıyla büyür. Bir iterasyon yaklaşık 100–250 mikrosaniye sürer.

## 8. Sınırlılıklar ve açık noktalar

- Yerel arama yalnızca Greedy'nin bulduğu geçerli takvimden başlar. Greedy başarısızsa (kalabalık sınıflarda 3 örnekten 2'si) arama yapılamaz.
- Yayılmış SA'nın başlangıç sıcaklığı (468) varsayılan problemde ayarlandı ve bütün senaryolarda aynı kullanıldı. Küçük problemler için fazla yüksektir.
- 500.000 iterasyonda da cezalar hâlâ iyileşiyordu, tam yakınsama gözlenmedi.
- Aynı problem örneğini paylaşan koşular tam bağımsız değildir. Bu, istatistiksel testlerin yorumunu sınırlar.
- Literatürde SA ile iyi sonuç veren çalışmalar çoğunlukla **Kempe zinciri** komşuluğu kullanır: çakışan sınav grupları iki oturum arasında birlikte yer değiştirir. Bu komşuluk denenmedi ve reddedilen komşu oranını düşürebilir.
- Bilinçli sadeleştirmeler: seçmeli dersler, bölümler arası kayıt, gözetmen kimlikleri ve iş yükleri, öğretim üyesi müsaitliği, değişken sınav süreleri kapsam dışıdır.

## 9. Sonuç

- Problem; graf boyama, kısıt sağlama ve kaynak tahsisini birleştiren bir optimizasyon problemi olarak modellendi.
- Greedy hızlı ve güvenilir bir başlangıç verir: 1.800 koşunun %99,9'unda geçerli takvim bulundu ve hiçbir nihai takvimde kural ihlali yok.
- Yerel arama cezayı yaklaşık yarıya indirir. Kısa bütçede yan hareketleri kabul eden varsayılan SA, uzun bütçede ise yayılmış soğumalı SA en iyi yöntemdir.
- Sonucu en çok etkileyen problem özelliği alttan ders oranıdır, çünkü sınıflar arası çakışmaları bu kayıtlar oluşturur.

## Ek: Çalıştırma ve kaynaklar

```sh
python -m pip install -r requirements.txt
python -m pytest -q                                          # testler
streamlit run app.py                                         # arayüz
python -m experiments.run --suite main weights headline --workers 12
python -m experiments.analysis                               # tabloları ve grafikleri üretir
```

- [Proje şartnamesi](project-specification.md)
- [Core API sözleşmesi](core-api.md)
- [Algoritmalar ve SA ölçümleri](algorithms.md). Buradaki SA ayar ölçümleri ceza fonksiyonunun önceki bir sürümüyle yapılmıştır. Güncel karşılaştırma aşağıdaki tablolardadır.
- [Galatasaray Üniversitesi senaryosu](gsu-scenario.md)
- [Bütün deney tabloları](../experiments/report/tables.md) ve grafikler: `experiments/report/convergence.svg`, `improvement_by_scenario.svg`, `weight_sensitivity.svg`

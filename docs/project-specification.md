# University Exam Timetabling — Project Specification

## 1. Projenin amacı

Üniversite final sınavı takvimini çeşitli zorunlu kısıtlar altında oluşturan ve sezgisel arama algoritmalarıyla optimize eden bir yapay zekâ projesi geliştiriyoruz.

Bu bir üniversite AI dersi projesidir. Temel amaç yalnızca çalışan bir uygulama geliştirmek değil; problemi matematiksel olarak modellemek, uygun soyutlamalar yapmak, farklı AI algoritmalarını karşılaştırmak, çalışma süreçlerini interaktif olarak görselleştirmek ve deneysel olarak değerlendirmektir.

Problem, Graph Coloring, Constraint Satisfaction, Resource Allocation ve Combinatorial Optimization problemlerinin özelliklerini taşımaktadır.

Dört kişilik bir ekibiz ve geliştirmeyi yaklaşık iki günde tamamlamayı hedefliyoruz. Gereksiz mimari karmaşıklıktan kaçın ancak doğruluktan ödün verme.

## 2. Teknolojiler

- Python: Problem modellemesi ve algoritmalar.
- Python dataclasses ve type hints: Veri modelleri.
- Streamlit: İnteraktif arayüz.
- Plotly: Grafikler ve görselleştirme.
- NetworkX: Gerektiğinde conflict graph görselleştirmesi.
- Pandas: Deneysel sonuçların analizi.
- Pytest: Testler.
- JSON: Gerektiğinde veri setlerinin ve sonuçların saklanması.

Ayrı bir backend, veritabanı veya frontend framework kullanılmayacak. Core modülü arayüz ve görselleştirme kütüphanelerinden bağımsız olmalı.

## 3. Üniversite modeli

- Üniversitede belirli sayıda fakülte bulunur.
- Her fakültenin belirli sayıda bölümü vardır.
- Bütün bölümler dört yıllıktır.
- Her sınıf seviyesinin belirli sayıda zorunlu dersi vardır.
- Her dersin bir kredisi ve tam olarak bir final sınavı vardır.
- Her öğrencinin kayıtlı olduğu dersler bireysel olarak bilinir.
- Her öğrenci kendi sınıfının bütün zorunlu derslerini alır.
- Öğrenciler belirli bir olasılıkla bir önceki sınıftan 1–2 ders alabilir.
- Öğrenciler farklı bölümlerden, üst sınıflardan veya bir yıldan daha eski sınıflardan ders alamaz.
- Derslerin öğrenci sayıları bireysel ders kayıtlarından türetilir; bağımsız olarak üretilmez.
- Derslikler farklı kapasitelere sahiptir ve bütün fakülteler tarafından kullanılabilir.
- Her fakültenin kendisine ait gözetmen havuzu bulunur.
- Gözetmenlerin kimlikleri değil, yalnızca sayıları modellenir.
- Her kullanılan derslik için tam olarak bir gözetmen gerekir.

## 4. Sınav dönemi

Sınav dönemi pazartesi günü başlayan iki takvim haftasından oluşur.

Sabit iki saatlik sınav oturumları:

- 09.00–11.00
- 11.00–13.00
- 14.00–16.00
- 16.00–18.00

Cuma günü 12.00–14.00 arasında sınav yapılamaz. Bu nedenle cuma günleri 11.00–13.00 oturumu kullanılamaz.

İki haftada toplam 38 hafta içi oturumu bulunur.

Cumartesi günlerinde aynı dört oturum gerektiğinde kullanılabilir. Böylece 8 ek oturum ile toplam 46 oturum elde edilir.

Pazar günlerinde sınav yapılamaz.

Günler 0–13 arasındaki gerçek takvim günü indeksleriyle temsil edilmeli. Hazırlık süresi hesaplanırken hafta sonları da dikkate alınmalı.

Core bütün geçerli oturumları tanımlamalı. Cumartesi oturumlarının ne zaman kullanılabilir hâle geleceğine solver karar vermeli.

## 5. Hard Constraints

Aşağıdaki kurallardan herhangi birini ihlal eden nihai takvim geçersizdir:

1. Her dersin sınavı tam olarak bir oturuma atanmalıdır.
2. Sınav yalnızca izin verilen bir oturumda gerçekleştirilebilir.
3. Aynı öğrencinin iki farklı sınavı aynı oturumda gerçekleştirilemez.
4. Bir derslik aynı oturumda yalnızca bir sınav için kullanılabilir.
5. Her sınav en az bir dersliğe atanmalıdır.
6. Bir sınav birden fazla dersliğe bölünebilir. Bütün dersliklerde sınav eş zamanlı gerçekleştirilmelidir.
7. Atanan dersliklerin toplam kapasitesi sınava kayıtlı öğrenci sayısını karşılamalıdır.
8. Her kullanılan derslik tam olarak bir gözetmen gerektirir.
9. Her fakülte yalnızca kendi gözetmen havuzunu kullanabilir.
10. Bir oturumda bir fakültenin kullandığı toplam derslik sayısı, o fakültenin gözetmen sayısını aşamaz.

Ardışık sınıfların sınavlarının çakışmaması için ayrı bir kısıt bulunmayacak. Alttan ders alan öğrencilerin gerçek çakışmaları bireysel ders kayıtları üzerinden zaten engellenecek.

Greedy algoritması için kısmi takvimlerin de doğrulanabilmesi gerekir. Kısmi takvimlerde henüz atanmamış dersler hata sayılmaz. Tam takvim doğrulamasında ise bütün dersler atanmış olmalıdır.

Geçersiz ID'ler, boş derslik atamaları ve izin verilmeyen oturumlar da kontrol edilmelidir.

## 6. Soft Constraints ve Objective Function

Hard constraint'ler ceza fonksiyonuna dahil edilmez. Optimizasyon algoritmaları yalnızca geçerli tam takvimler arasında hareket eder.

Bütün ağırlıklar ve ilgili eşikler değiştirilebilir konfigürasyon parametreleri olmalıdır.

### 6.1. Aynı gün sınav yükü

Her öğrenci için her takvim günündeki sınav sayısı ve toplam sınav kredisi hesaplanır.

- n: Öğrencinin o günkü sınav sayısı.
- K: Öğrencinin o günkü sınavlarının toplam kredisi.
- L: Tercih edilen günlük maksimum kredi.

Ceza:

`10 * n * (n - 1) / 2 + 2 * max(0, K - L)`

Varsayılan olarak L = 6.

Sınav çifti başına ceza verilmesi, aynı gün üç veya dört sınav yapılmasını daha güçlü şekilde cezalandırır.

Bütün öğrencilerin bütün günlerdeki cezaları toplanır.

Örneğin bir öğrencinin aynı gün:

- 2 + 2 kredilik sınavları varsa: 10 puan.
- 4 + 4 kredilik sınavları varsa: 14 puan.
- 6 + 6 kredilik sınavları varsa: 22 puan.
- 4 + 4 + 4 kredilik sınavları varsa: 42 puan.

Sınav çifti ve günlük kredi aşımı cezaları ayrı ayrı raporlanmalıdır.

### 6.2. Krediye bağlı hazırlık süresi

Ders kredisinin gereken hazırlık süresinin yaklaşık bir göstergesi olduğu varsayılır.

Tercih edilen tamamen boş gün sayısı:

- 2–3 kredi: 1 gün.
- 4–5 kredi: 2 gün.
- 6 kredi: 3 gün.

Her öğrencinin sınavları kronolojik olarak sıralanır. Birbirini takip eden sınavlar arasındaki tamamen boş takvim günü sayısı hesaplanır:

`actual_gap = max(0, next_exam_day - previous_exam_day - 1)`

Sonraki sınavın kredisine göre:

`penalty = 3 * max(0, required_gap - actual_gap)`

Bu hesaplama her öğrencinin ardışık sınav çiftleri için yapılır.

- Aynı gün gerçekleşen sınavlar arasındaki boş gün sayısı sıfırdır.
- Hafta sonları hazırlık süresine dahildir.
- İlk sınav öncesinde yeterli hazırlık süresi bulunduğu varsayılır ve ceza verilmez.
- Ayrı bir ardışık gün cezası bulunmayacaktır.
- Aynı gün sınav cezasıyla hazırlık süresi cezasının birlikte uygulanması bilinçli bir tercihtir.

### 6.3. Derslik bölünme cezası

Sınavların tek derslikte gerçekleştirilmesi tercih edilir ancak bu düşük öncelikli bir hedeftir. Öğrencilerin sınav takvimi kalitesi daha önemlidir.

Derslik sayısı arttıkça organizasyon zorluğunun orantısız şekilde arttığı varsayılır. Bu nedenle doğrusal değil, karesel ceza kullanılacaktır.

Her sınav için:

`penalty = (number_of_rooms - 1) ** 2`

- 1 derslik: 0
- 2 derslik: 1
- 3 derslik: 4
- 4 derslik: 9
- 5 derslik: 16

Varsayılan ağırlık 1'dir.

En büyük dersliğin kapasitesinden fazla öğrenciye sahip sınavlar da bu fonksiyona dahildir. Sınavların bölünebilmesi kesinlikle desteklenmelidir.

### 6.4. Cumartesi sınavları

Varsayılan ceza cumartesiye yerleştirilen her sınav için 100 puandır.

Cumartesi başlangıçta kullanıma kapalıdır. Hafta içi oturumlarıyla belirli sayıda başarısız arama denemesinden sonra açılır.

Hafta içi çözüm bulunmasının matematiksel olarak imkânsız olduğunu kanıtlamamız gerekmiyor.

Cumartesi açıldıktan sonra optimizasyon algoritmaları cumartesi sınavlarını tekrar hafta içine taşımaya çalışabilir. 100 puanlık ağırlık mutlak bir öncelik garantisi değil, değiştirilebilir bir tercihtir.

### 6.5. Derslik kapasitesi verimliliği

Boş koltuk sayısı genel objective function'a dahil edilmeyecek.

Derslik seçimi sırasında aynı sayıda derslik kullanan seçenekler arasında daha az boş koltuk bırakan seçenek tercih edilebilir. Bu yalnızca bir tie-breaker'dır.

Derslik kullanım verimliliği deneysel bir metrik olarak ayrıca ölçülmelidir.

### 6.6. Toplam ceza

Varsayılan objective function:

`total = 10 * same_day_pairs + 2 * excess_daily_credits + 3 * missing_preparation_days + 1 * squared_room_split + 100 * saturday_exams`

Bütün terimler negatif olmayan değerlerdir. Amaç toplam cezayı minimize etmektir.

Bu ağırlıklar bilimsel olarak doğrulanmış sabitler değil, deneysel olarak değiştirilebilir başlangıç tercihleridir.

Ham ceza değerleri ve ağırlıklı ceza değerleri ayrı ayrı erişilebilir olmalıdır.

## 7. Sentetik veri üretimi

Parametrik ve seed kontrollü bir üniversite generator'ı geliştirilecek.

Önerilen varsayılan değerler:

- Fakülte sayısı: 3
- Fakülte başına bölüm: 2
- Bölüm başına sınıf seviyesi: 4
- Sınıf seviyesi başına zorunlu ders: 6
- Toplam sınav: 144
- Sınıf başına öğrenci: 25–120
- Alttan ders alma olasılığı: %15
- Alttan alınan ders sayısı: 1–2
- Ders kredileri: 2–6
- Derslik kapasiteleri: 30, 30, 45, 45, 60, 80, 100, 120
- Fakülte başına gözetmen: 3–5

Öğrenci sayısı, ders kredileri, gözetmen sayıları ve alttan alınan dersler seed kontrollü olarak üretilmelidir.

Öğrencilerin kendi sınıflarındaki derslere kayıtları oluşturulduktan sonra alttan ders kayıtları eklenmelidir.

Aynı parametreler ve aynı seed aynı problem instance'ını üretmelidir. Algoritmaların rastlantısallığı için ayrı seed kullanılacaktır.

Generator farklı büyüklükte ve farklı kaynak yoğunluğunda üniversiteler oluşturabilmeli.

Her üretilen instance'ın çözülebilir olduğu varsayılmamalı. Basit gerekli fizibilite koşulları kontrol edilebilir ancak bunlar çözüm garantisi olarak sunulmamalıdır.

Test senaryolarında en büyük dersliğin kapasitesini aşan sınavlar ve bilerek çözümsüz oluşturulmuş problemler bulunmalıdır.

## 8. Ortak veri modelleri

Sabit problem verileri ve değiştirilebilir çözüm durumu birbirinden ayrılmalıdır.

Temel modeller:

- Faculty: id, name, invigilator_count
- Department: id, name, faculty_id
- Course: id, name, department_id, year, credits
- Student: id, department_id, year, course_ids
- Room: id, name, capacity
- TimeSlot: id, day, start_hour, end_hour
- University: Bütün problem verilerini ve türetilmiş indeksleri içeren model.
- UniversityConfig: Sentetik veri üretim parametreleri.
- ExamAssignment: timeslot_id, room_ids
- Schedule: course_id → ExamAssignment mapping
- PenaltyWeights: Ceza ağırlıkları, kredi sınırı ve hazırlık süresi parametreleri.
- PenaltyBreakdown: Ham ve ağırlıklı ceza bileşenleri, toplam ceza.
- ValidationResult: Geçerlilik durumu ve tespit edilen ihlaller.
- SolverConfig: Algoritma seçimi, seed, iterasyon bütçesi, Greedy deneme sayısı ve Simulated Annealing parametreleri.
- OptimizationResult: Nihai takvim, başlangıç ve sonuç cezaları, başarı durumu, çalışma süresi, incelenen çözüm sayısı ve optimizasyon geçmişi.

Her dersin tek bir final sınavı olduğu için ayrı bir Exam modeli zorunlu değildir.

Sabit modeller mümkün olduğunca immutable olmalıdır. Schedule kopyalama ve değiştirme işlemleri mevcut veya en iyi çözümün yanlışlıkla değiştirilmesine neden olmamalıdır.

## 9. Conflict Graph ve yardımcı indeksler

Her ders bir node olarak temsil edilir.

İki dersin ortak öğrencisi varsa aralarında edge bulunur. Edge ağırlığı ortak öğrenci sayısıdır.

Öğrencilerin kayıtlı oldukları derslerin ikili kombinasyonları üzerinden graph oluşturulur.

Algoritmaların tekrar tekrar bütün öğrenci listesini taramaması için aşağıdaki indeksler önceden hesaplanmalıdır:

- students_by_course
- student_count_by_course
- faculty_by_course
- conflicts_by_course
- conflict_weights

Bu indeksler problem verilerinden türetilmeli ve veri tutarsızlığı oluşturacak şekilde bağımsız değiştirilmemelidir.

Conflict graph'ın temel implementasyonu harici bir graph kütüphanesine bağımlı olmak zorunda değildir.

## 10. AI algoritmaları — Sonraki geliştirme aşaması

Üç yöntem karşılaştırılacaktır.

### Greedy Search

- Yerleştirilmesi en zor sınavlardan başlanır.
- Conflict degree, öğrenci sayısı ve derslik gereksinimleri heuristic olarak kullanılabilir.
- Geçerli oturum ve derslik kombinasyonları değerlendirilir.
- Kısmi takvimin cezasına göre uygun atamalar seçilir.
- Başarısız olunursa farklı sıralamalar ve tie-breaking kararlarıyla yeniden denenir.
- Hafta içi arama bütçesi tükenirse cumartesi oturumları açılır.
- Başarısız arama, problemin çözümsüz olduğunun kanıtı değildir.

### Hill Climbing

Greedy ile oluşturulan geçerli takvimden başlar. Yalnızca ceza puanını azaltan geçerli komşu çözümleri kabul eder.

### Simulated Annealing

Greedy ile oluşturulan geçerli takvimden başlar.

Daha iyi çözümleri kabul eder. Daha kötü çözümleri `exp(-delta / temperature)` olasılığıyla kabul edebilir.

Sıcaklık zamanla azaltılır. Şimdiye kadar bulunan en iyi çözüm ayrıca saklanır.

### Ortak komşuluk işlemleri

- Move: Bir sınavı başka bir oturuma taşıma.
- Swap: İki sınavın oturumlarını değiştirme.
- Reallocate: Bir sınavın derslik kombinasyonunu değiştirme; bölme veya birleştirme dahil.

Hard constraint ihlal eden aday çözümler reddedilir.

Hill Climbing ve Simulated Annealing aynı komşuluk mekanizmasını, hard constraint kontrollerini ve objective function'ı kullanmalıdır.

### Derslik tahsisi

Mevcut oturumdaki boş dersliklerden kapasitesi yeterli ve gözetmen sayısını aşmayan kombinasyonlar oluşturulur.

Tek derslik öncelikli bir adaydır ancak çoklu derslik alternatifleri tamamen göz ardı edilmemelidir.

Derslik kombinasyonlarının sayısı üstel olarak büyüyebileceğinden gereksiz kombinasyonlardan kaçınılmalıdır. Gözetmen sınırı arama uzayını daraltmak için kullanılabilir.

## 11. İnteraktif arayüz — Sonraki geliştirme aşaması

Arayüz yalnızca nihai takvimi göstermemeli, algoritmanın çalışma sürecini de açıklamalıdır.

- Üniversite parametrelerinin değiştirilmesi.
- Algoritma seçimi.
- Ceza ağırlıklarının ve algoritma parametrelerinin değiştirilmesi.
- Bölüm ve sınıf seviyesine göre sınav takviminin görüntülenmesi.
- Sınavların derslik dağılımının gösterilmesi.
- Derslik ve fakülte bazlı gözetmen kullanımının gösterilmesi.
- Hard constraint kontrol sonuçlarının gösterilmesi.
- Toplam ceza ve ayrı ceza bileşenlerinin gösterilmesi.
- Optimizasyon sürecinin grafiklerle ve belirli aralıklarla alınmış schedule snapshot'larıyla görselleştirilmesi.
- Algoritma sonuçlarının karşılaştırılması.

Bütün iterasyonların tam takvimini bellekte saklamak gerekmez.

## 12. Deneysel değerlendirme — Sonraki geliştirme aşaması

Farklı problem büyüklüklerinde, kaynak yoğunluklarında ve alttan ders alma oranlarında deneyler gerçekleştirilecek.

Ölçülecek metrikler:

- Hard constraint ihlalleri.
- Geçerli çözüm bulma başarı oranı.
- Toplam ve bileşen bazlı ceza.
- Öğrenci ve sınav başına normalize edilmiş cezalar.
- Çalışma süresi.
- İncelenen aday çözüm sayısı.
- Aynı gün birden fazla sınava giren öğrenci sayısı.
- Günlük sınav kredisi aşımı.
- Ortalama sınav aralığı ve hazırlık süresi eksikliği.
- Bölünen sınav ve kullanılan ilave derslik sayısı.
- Derslik kapasitesi kullanım oranı.
- Cumartesi sınav sayısı.

Greedy, Hill Climbing ve Simulated Annealing aynı problem instance'ları üzerinde karşılaştırılmalıdır.

Hill Climbing ve Simulated Annealing için aynı başlangıç çözümü, aynı objective function ve karşılaştırılabilir arama bütçesi kullanılmalıdır.

Rastlantısal algoritmalar farklı seed'lerle tekrarlanmalı; ortalama ve standart sapma raporlanmalıdır.

Sınav bölmeye izin verilen ve verilmeyen senaryolar da karşılaştırılabilir.

Zaman ve alan karmaşıklığı, çözüm uzayının büyüklüğü ve algoritmaların sınırlamaları akademik olarak tartışılacaktır.

## 13. Bilinçli sadeleştirmeler

Aşağıdakiler kapsam dışındadır:

- Seçmeli dersler.
- Bölümler arası ders kayıtları.
- Üstten ders alma.
- Bir yıldan daha eski sınıflardan ders alma.
- Gözetmen kimlikleri, bireysel atamaları ve iş yükleri.
- Öğretim üyelerinin bireysel müsaitliği.
- Değişken sınav süreleri.
- Kampüsler arası ulaşım.
- Özel sınav düzenlemeleri.
- Öğrencilerin hangi dersliğe bireysel olarak atanacağı.
- Ayrı ardışık gün cezası.
- Ayrı öğrenci fairness cezası.
- İki haftaya dengeli dağılım için ayrı ceza.
- Machine learning veya neural network kullanımı.
- CP-SAT veya başka bir exact solver kullanımı zorunlu değildir.

## 14. Proje mimarisi ve iş bölümü

Önerilen klasör yapısı:

```
exam-timetabling/
    AGENTS.md
    README.md
    requirements.txt
    core/
        __init__.py
        models.py
        config.py
        generator.py
        conflicts.py
        constraints.py
        objective.py
        results.py
    algorithms/
    ui/
    experiments/
    docs/
    tests/
    app.py
```

İş bölümü:

- Kişi 1: Ortak proje altyapısı ve core.
- Kişi 2: Derslik tahsisi ve bütün AI algoritmaları.
- Kişi 3: İnteraktif arayüz ve görselleştirme.
- Kişi 4: Bağımsız testler, deneysel değerlendirme, rapor ve sunum.

Core, algorithms veya UI modüllerine bağımlı olmamalıdır.

Constraints bir çözümün nasıl üretildiğini bilmemeli, yalnızca geçerliliğini kontrol etmelidir. Objective yalnızca ceza hesaplamalı, optimizasyon yapmamalıdır.

Bütün algoritmalar ortak core fonksiyonlarını kullanmalı, kuralları yeniden implemente etmemelidir.

Ortak fonksiyon sözleşmeleri:

```python
generate_university(config, seed) -> University

validate_schedule(
    university,
    schedule,
    *,
    require_complete,
    allowed_timeslot_ids
) -> ValidationResult

evaluate_schedule(
    university,
    schedule,
    weights
) -> PenaltyBreakdown

solve(university, config) -> OptimizationResult
```

Kısmi takvimlerde ceza hesabı yalnızca atanmış sınavlar üzerinden yapılabilmeli. Bu değer nihai çözüm kalitesi olarak sunulmamalıdır.

Fonksiyon sözleşmelerini ve veri modellerini tutarlı şekilde kesinleştir ve dokümante et. Diğer ekip üyeleri bu sözleşmelere bağımlı olacağından sonraki aşamalarda izinsiz değiştirilmemelidir.

## 15. Şu an yapılacak işler

Bu aşamada yalnızca Kişi 1'in sorumluluklarını gerçekleştiriyoruz.

1. Mevcut repository'yi incele.
2. Ortak proje iskeletini oluştur.
3. Bu spesifikasyonu `docs/` altında sakla.
4. `AGENTS.md` içerisinde ortak proje kurallarını, mimariyi, modül sınırlarını ve kesinleşen modelleme kararlarını tanımla.
5. Ortak veri modellerini, config ve result modellerini oluştur.
6. Sentetik üniversite generator'ını implemente et.
7. Conflict graph ve yardımcı indeksleri implemente et.
8. Tam ve kısmi takvim hard constraint kontrollerini implemente et.
9. Bütün ceza fonksiyonlarını implemente et.
10. Diğer modüllerin kullanacağı fonksiyon sözleşmelerini dokümante et.
11. Arayüz geliştirmesinde ve testlerde kullanılabilecek küçük, deterministik bir örnek üniversite ve örnek takvim oluştur.
12. Pytest ile kapsamlı birim testleri yaz ve çalıştır.
13. README içerisinde kurulum, test çalıştırma ve core kullanım örneklerini açıkla.

Özellikle aşağıdaki durumları test et:

- Öğrenci sınav çakışması.
- Alttan alınan derslerin çakışması.
- Derslik çakışması.
- Kapasite yetersizliği.
- Birden fazla dersliğe geçerli sınav ataması.
- Fakülte bazlı gözetmen limitinin aşılması.
- Cuma ve pazar günü kısıtları.
- Cumartesinin açık veya kapalı olması.
- Eksik takvimin kısmi ve tam doğrulamadaki farklı davranışları.
- Aynı gün sınav sayısı ve kredi cezası.
- Krediye bağlı hazırlık süresi.
- Hafta sonlarının hazırlık süresine etkisi.
- İlk sınavdan ceza alınmaması.
- Karesel derslik bölünme cezası.
- Cumartesi cezası.
- Değiştirilen ceza ağırlıkları.
- Seed determinism.
- Geçersiz ve çözümsüz problem instance'ları.

Şimdilik Greedy, Hill Climbing, Simulated Annealing, derslik tahsis algoritması, gerçek UI veya deney altyapısını implemente etme. Bunlar diğer ekip üyelerinin sorumluluğunda olacak.

Çalışmayan sahte implementasyonlar veya doğrulanmamış performans sonuçları oluşturma.

Gereksiz abstraction, design pattern veya bağımlılık ekleme. Basit, okunabilir, modüler ve test edilebilir bir Python projesi geliştir.

Performans optimizasyonlarını ölçüm yapmadan gereksiz yere karmaşıklaştırma ancak algoritmaların sık kullanacağı türetilmiş verileri önceden hesapla.

Bir tasarım kararı gerekiyorsa mevcut spesifikasyona bağlı kal. Belirtilmemiş önemli bir karar alman gerekirse bunu açıkça belirt.

İş tamamlandığında oluşturulan dosyaları, ortak API'leri, test sonuçlarını ve varsa kalan problemleri raporla.

## 16. Akademik teslim gereklilikleri

- Teslim tarihi: 16 Aralık.
- Rapor: En fazla 5 sayfa.
- Sunum: 10–12 dakika.
- Bütün grup üyeleri sunuma katılmalı ve projenin tamamını anlayabilmeli.

Değerlendirme:

- Problem analizi: 15 puan.
- Matematiksel formülasyon ve soyutlama: 20 puan.
- AI tekniklerinin seçimi ve gerekçelendirilmesi: 15 puan.
- Implementasyon ve doğruluk: 15 puan.
- İnteraktif görselleştirme: 15 puan.
- Deneysel değerlendirme ve tartışma: 20 puan.

Projenin geliştirilmesinde bu değerlendirme kriterleri öncelikli olmalıdır.
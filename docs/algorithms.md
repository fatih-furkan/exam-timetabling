# Algoritmalar modülü (Kişi 2)

Bu belge `algorithms/` modülüne eklenen derslik tahsisini, Greedy, Hill Climbing ve Simulated Annealing algoritmalarını ve bunları koordine eden `solve` fonksiyonunu açıklar. `core/` içinde hiçbir dosya değiştirilmedi. Modül yalnızca [core API sözleşmesindeki](core-api.md) fonksiyonları ve modelleri kullanır, yeni bir hard constraint veya ceza kuralı tanımlamaz.

## Kullanım

```python
from algorithms import solve
from core import SolverConfig, UniversityConfig, generate_university

university = generate_university(UniversityConfig(), seed=42)

# 1. Greedy ile başlangıç takvimi
greedy = solve(university, SolverConfig(algorithm="greedy", seed=0))

# 2. Aynı başlangıç takvimiyle Hill Climbing ve Simulated Annealing
hc = solve(university, SolverConfig(
    algorithm="hill_climbing", seed=0, iterations=5000,
    initial_schedule=greedy.schedule,
))
sa = solve(university, SolverConfig(
    algorithm="simulated_annealing", seed=0, iterations=5000,
    initial_schedule=greedy.schedule,
))

print(hc.initial_penalty.total, "->", hc.final_penalty.total)
```

Arayüz için ara takvim kopyaları gerekiyorsa `snapshot_interval` pozitif verilir (örneğin `snapshot_interval=25`). Ceza geçmişi her durumda `result.history` içindedir.

## Eklenen dosyalar

| Dosya | Sorumluluk |
| --- | --- |
| `algorithms/__init__.py` | Dışa açılan tek fonksiyon: `solve`. |
| `algorithms/solver.py` | `solve(university, config) -> OptimizationResult`. Algoritma seçimi, cumartesi kararı, başlangıç takviminin doğrulanması ve sonuç nesnesinin oluşturulması. |
| `algorithms/room_allocator.py` | Bir sınav için bir oturumda uygun derslik kombinasyonlarının bulunması. |
| `algorithms/greedy.py` | Tek bir Greedy yapım denemesi ve sınav sıralaması. |
| `algorithms/neighbors.py` | Move, Swap ve Reallocate komşuluk işlemleri. |
| `algorithms/local_search.py` | Hill Climbing ve Simulated Annealing'in ortak arama döngüsü. |
| `algorithms/hill_climbing.py` | Hill Climbing kabul kuralı. |
| `algorithms/simulated_annealing.py` | Simulated Annealing kabul kuralı ve sıcaklık hesabı. |
| `algorithms/common.py` | Core doğrulama ve ceza fonksiyonlarını takvimin yalnızca değişen kısmına uygulayan yardımcılar. |
| `tests/test_algorithms.py` | 23 yeni test. |

`common.py` ve `local_search.py` iş bölümü listesinde yoktu. İlki, her adımda bütün takvimi doğrulamadan core kurallarını kullanmayı sağlar. İkincisi, iki yerel arama algoritmasının aynı döngüyü, komşuluğu, doğrulamayı ve objective'i kullanmasını garanti eder.

## Bileşenler

### Derslik tahsisi (`room_allocator.py`)

- `slot_resources`: Bir oturumda boş kalan derslikleri ve sınavın fakültesinin o oturumda kalan gözetmen sayısını mevcut takvimden çıkarır.
- `room_options`: Kapasitesi kayıtlı öğrenci sayısını karşılayan ve kalan gözetmen sayısını aşmayan derslik kombinasyonlarını döndürür.
  - Sıralama: önce derslik sayısı, sonra boş koltuk sayısı. Boş koltuk yalnızca eşitlik bozucudur, objective'e girmez.
  - Her derslik sayısı için en fazla `per_size` seçenek tutulur. Böylece tek derslik öncelikli olur ama bölünmüş alternatifler de kaybolmaz.
  - Gereksiz derslik içeren kombinasyonlar üretilmez: herhangi bir derslik çıkarılırsa kapasite yetmez.
  - Arama, derslikler kapasiteye göre azalan sırada dolaşılarak budanır. Çok büyük derslik havuzları için ziyaret edilen düğüm sayısı `SEARCH_NODE_LIMIT` ile sınırlanır. Varsayılan 8 derslikte bu sınıra yaklaşılmaz.
- `min_room_count`: Boş bir oturumda sınavın sığabileceği en az derslik sayısı.
- `unplaceable_courses`: Boş bir oturumda bile hiçbir derslik kombinasyonuna sığmayan veya fakültesinin gözetmen sayısından fazla derslik gerektiren dersler. Bu yalnızca var olan kuralların gerekli bir sonucudur, yeni bir kural değildir.

Tahsis edicinin önerdiği her atama yine de `core.validate_schedule` ile doğrulanır.

### Değişen kısmın doğrulanması ve puanlanması (`common.py`)

İki gözleme dayanır ve iki fonksiyon da core fonksiyonlarını çağırır:

- **Doğrulama (`is_valid_change`)**: Hard constraint'ler yalnızca aynı oturumdaki sınavları birbirine bağlar. Takvimin geri kalanı geçerliyse, değişen sınavların bulunduğu oturumlardaki atamaları `validate_schedule(..., require_complete=False)` ile doğrulamak bütün aday takvimin geçerliliğine karar verir.
- **Ceza farkı (`penalty_delta`)**: Her ceza bileşeni ya tek bir sınava ya da bir öğrenci grubuna aittir. Değişen bir sınavı içeren grubun bütün sınavları o sınavla ortak öğrenciye sahiptir. Bu nedenle değişen sınavlar ve onlarla çakışan sınavlar üzerinde `evaluate_schedule` çağırıp önceki ve sonraki değeri çıkarmak, toplam cezadaki değişimi tam olarak verir.

Testler bu iki yöntemin tam doğrulama ve tam ceza hesabıyla aynı sonucu verdiğini kontrol eder.

### Greedy (`greedy.py`)

1. **Sıralama (`exam_order`)**: En zor sınav önce. Zorluk sırasıyla gereken en az derslik sayısı, çakışma derecesi (`conflicts_by_course`) ve öğrenci sayısıdır.
2. **Yerleştirme (`construct_schedule`)**: Her sınav için izin verilen ve çakışan sınav içermeyen her oturumda en iyi derslik kombinasyonu alınır. Kısmi takvim cezasını en az artıran oturum seçilir. Eşitlikte daha az derslik, daha az boş koltuk, sonra erken oturum (ilk denemede) veya rastgele oturum (sonraki denemelerde) tercih edilir.
3. Seçilen atama core doğrulamasından geçmezse bir sonraki aday denenir. Hiçbir aday yoksa deneme başarısız olur ve yerleştirilemeyen ders kaydedilir.
4. **Yeniden denemeler**: İlk deneme deterministiktir. Sonraki denemelerde her sınavın sırası, sınav sayısının onda biri kadar bir pencere içinde rastgele kaydırılır ve oturum eşitlikleri rastgele bozulur.

### Komşuluk işlemleri (`neighbors.py`)

| İşlem | Açıklama | Seçilme olasılığı |
| --- | --- | --- |
| Move | Bir sınavı başka bir oturuma taşır. Derslikler yeni oturumda yeniden seçilir. | 0,5 |
| Swap | Farklı oturumlardaki iki sınavın oturumlarını değiştirir. İkisinin derslikleri yeniden seçilir. | 0,3 |
| Reallocate | Sınav aynı oturumda kalır, farklı bir derslik kombinasyonuna geçer (bölme veya birleştirme dahil). | 0,2 |

- İşlemler girdi takvimini değiştirmez; her zaman yeni bir sözlük döndürür.
- `random_neighbor` hard constraint ihlal eden adayı reddeder ve `None` döndürür.

### Hill Climbing ve Simulated Annealing (`local_search.py`, `hill_climbing.py`, `simulated_annealing.py`)

Ortak döngü her iterasyonda bir rastgele komşu çeker, geçersizse reddeder, geçerliyse ceza farkını hesaplar ve kabul kuralına sorar. Şimdiye kadarki en iyi takvim ayrıca saklanır.

- **Hill Climbing**: Yalnızca cezayı kesin olarak azaltan komşuyu kabul eder (`delta < 0`).
- **Simulated Annealing**: `delta <= 0` ise kabul eder. Daha kötü komşuyu `exp(-delta / T)` olasılığıyla kabul eder. Sıcaklık:

  ```
  T(k) = max(minimum_temperature, initial_temperature × cooling_rate^(k-1))
  ```

### Solver (`solver.py`)

- `algorithm="greedy"`: Greedy önce yalnızca hafta içi oturumlarla `greedy_attempts` kez dener. Hepsi başarısız olursa cumartesi açılır ve aynı sayıda deneme daha yapılır. Bulunan takvim tam olarak doğrulanır.
- `algorithm="hill_climbing"` veya `"simulated_annealing"`:
  - `initial_schedule` verilmişse bütün yasal oturumlara göre tam olarak doğrulanır. Geçersizse `success=False` ve ihlal kodlarını içeren bir mesaj döner.
  - `initial_schedule` verilmemişse önce Greedy çalışır.
  - Arama bittikten sonra en iyi takvim tekrar tam olarak doğrulanır.
- Greedy hiçbir aday derslik kombinasyonu bulunamayan bir ders tespit ederse deneme yapmadan başarısızlık bildirir.

## Verilen tasarım kararları

1. **Cumartesi kararı solver'dadır.** Greedy önce hafta içi bütçesini tüketir, sonra cumartesiyi açar. Hill Climbing ve Simulated Annealing cumartesi oturumlarını yalnızca başlangıç takviminde zaten cumartesi sınavı varsa kullanabilir. Bu durumda cumartesi sınavlarını hafta içine geri taşıyabilirler, ama kendileri cumartesiyi açmazlar.
2. **Simulated Annealing `minimum_temperature`'a ulaşınca durmaz.** Sıcaklık bu değerde sabit kalır ve arama `iterations` bitene kadar sürer. Sıcaklık geometrik soğumayla hiçbir zaman sıfır olmaz; klasik yaklaşımda arama bu eşiğin altında durdurulur. Varsayılan değerlerle (100, 0,99, 0,01) eşiğe yaklaşık 917. iterasyonda ulaşılır. O noktada `exp(-1 / 0.01) ≈ 3,7 × 10⁻⁴⁴` olduğu için algoritma fiilen yalnızca iyileştiren veya cezayı değiştirmeyen komşuları kabul eder. Arama devam ettiği için Hill Climbing ile aynı iterasyon bütçesi kullanılır ve karşılaştırma adil kalır.
3. **İterasyon tanımı**: Bir iterasyon bir komşu denemesidir; reddedilen adaylar da bütçeden düşer.
4. **`evaluated_solutions`**: Yalnızca hard constraint'leri geçen ve cezası hesaplanan adayları sayar. Greedy'de her (sınav, oturum) adayı sayılır. Local search sonucu Greedy'nin saydıklarını da içerir (başlangıç takvimi verilmediyse).
5. **`history`**:
   - Greedy'de başarılı denemenin her yerleştirmesi bir adımdır (`iteration` = yerleştirilen sınav sayısı, ceza = kısmi takvim cezası). Bu değerler nihai kalite olarak yorumlanmamalıdır.
   - Yerel aramada 0. adım başlangıç takvimi, sonraki her iterasyon bir adımdır.
   - Takvim kopyası yalnızca `snapshot_interval` katı olan iterasyonlarda saklanır.
6. **Başarısız arama**: `success=False`, `schedule=None`, cezalar `None` olur. Mesaj yerleştirilemeyen dersleri listeler ve bunun problemin çözümsüz olduğunu kanıtlamadığını belirtir.
7. **Seed**: `SolverConfig.seed` yalnızca algoritmanın rastlantısallığını belirler. Üniversite üretim seed'inden bağımsızdır. Aynı seed ve aynı parametrelerle aynı sonuç elde edilir.

## Testler

Proje kökünde:

```sh
python -m pytest -q
```

Son çalıştırma: **97 test geçti** (core testleri 74, algoritma testleri 23).

Yeni testlerin kapsadığı durumlar:

- Tek dersliğe sığmayan sınavın bölünmesi ve gözetmen sınırının bölmeyi engellemesi.
- Derslik seçeneklerinin sıralaması ve gereksiz derslik içermemesi.
- Hiçbir kombinasyona sığmayan derslerin tespiti.
- Değişen kısmın cezasının ve doğrulamasının tam hesapla aynı sonucu vermesi.
- Komşuluk işlemlerinin girdi takvimini değiştirmemesi ve yalnızca ilgili sınavları değiştirmesi.
- Rastgele komşuların her zaman geçerli olması.
- Greedy'nin tam ve geçerli hafta içi takvim üretmesi.
- Aynı seed ile aynı sonucun elde edilmesi, farklı seed ile farklı Greedy denemeleri.
- Hafta içi yetmediğinde cumartesinin açılması, yettiğinde açılmaması.
- Çözümsüz örneklerde başarısızlığın raporlanması.
- Hill Climbing'in cezayı hiç artırmaması, Simulated Annealing'in daha kötü çözümleri kabul edebilmesi.
- Geçersiz başlangıç takviminin raporlanması ve başlangıç takviminin değiştirilmemesi.
- Snapshot aralığı.
- Yerel aramanın cumartesiyi yalnızca başlangıç takvimi kullanıyorsa kullanması.

## Örnek ölçüm

Varsayılan `UniversityConfig` (144 sınav, 1988 öğrenci), üretim seed'i 42, algoritma seed'i 0, 5000 iterasyon:

| Algoritma | Süre | Toplam ceza |
| --- | --- | --- |
| Greedy | ~0,7 sn | 26112 |
| Hill Climbing | ~1,3 sn | 26112 → 24573 |
| Simulated Annealing | ~1,2 sn | 26112 → 24552 |

Bu ölçüm tek bir örnek ve tek bir seed üzerindedir. Algoritmaların karşılaştırması için birden fazla seed ile ortalama ve standart sapma raporlanmalıdır. Örnekte cezanın büyük kısmı eksik hazırlık günlerinden gelir.

## Açık noktalar

### `iterations` deneylerde ve arayüzde büyütülmelidir

Varsayılan `iterations=1000` bu problem için çok küçüktür. Yukarıdaki örnekte Hill Climbing 1000 iterasyonda yalnızca 0,17 sn çalışır ve cezayı %2 azaltır (26112 → 25593). 50.000 iterasyon yaklaşık 8 sn sürer ve aşağıdaki ölçümde belirgin şekilde daha iyi sonuç verir. Hill Climbing ile Simulated Annealing'e aynı `iterations` değeri ve aynı `initial_schedule` verilmelidir.

### Simulated Annealing sıcaklık parametreleri varsayılan kalabilir

`SolverConfig` içindeki varsayılan sıcaklık değerleri (`initial_temperature=100`, `cooling_rate=0.99`, `minimum_temperature=0.01`) ile sıcaklık yaklaşık 917. iterasyonda en düşük değere iner ve arama bütçe bitene kadar o sıcaklıkta sürer (bkz. tasarım kararı 2). Bu belgenin önceki sürümü, soğuma oranının bütçeye göre `rate = (T_min / T0) ** (1 / (iterations - 1))` ile hesaplanmasını öneriyordu. Aşağıdaki ölçüm bu öneriyi desteklemediği için öneri geri çekildi.

Ölçüm: yukarıdaki örnek problem ve aynı Greedy başlangıç takvimi (ceza 26112), algoritma seed'leri 0, 1, 2. Bütçeye yayılmış soğuma, hesaplanan oran `SolverConfig.cooling_rate` ile verilerek denendi; kodda değişiklik yapılmadı. Değerler son cezanın ortalaması ± standart sapmasıdır (düşük olan daha iyi).

| Varyant | 5.000 iterasyon | 50.000 iterasyon |
| --- | --- | --- |
| Hill Climbing | 24012 ± 801 | 21271 ± 180 |
| **Simulated Annealing, varsayılan değerler** | 24543 ± 564 | **20634 ± 240** |
| SA, bütçeye yayılmış soğuma, T0=10 | 24481 ± 333 | 21160 ± 552 |
| SA, bütçeye yayılmış soğuma, T0=100 | 24759 ± 776 | 21971 ± 379 |
| SA, bütçeye yayılmış soğuma, T0=500 | 24750 ± 261 | 21694 ± 193 |

- 5.000 iterasyonda farklar standart sapmaların içindedir; bu bütçede net bir kazanan yoktur.
- 50.000 iterasyonda varsayılan değerlerle Simulated Annealing en iyi sonucu verir ve Hill Climbing'den yaklaşık %3 daha düşük ceza bulur. Bütçeye yayılmış soğuma her başlangıç sıcaklığında daha kötüdür; T0=100 ve T0=500'de Hill Climbing'in de gerisinde kalır.
- Olası açıklama: Bütçeye yayılmış soğumada sıcaklık bütçenin yarısında hâlâ yaklaşık `√(T0 × T_min)` düzeyindedir (T0=100 için 1). Küçük kötüleşmeler uzun süre kabul edilir ve arama bütçe bitmeden iyi bir noktaya yerleşemez. Varsayılan değerlerle ise kısa bir keşif aşamasından sonra uzun bir iyileştirme aşaması gelir.
- **Varsayılan değerlerle SA, Hill Climbing'e benzer ama aynı değildir.** En düşük sıcaklıkta kötüleşmeleri fiilen reddeder, ancak cezayı değiştirmeyen komşuları (`delta = 0`) kabul eder. Bunlar ders notlarındaki "yan hareketler"dir. Hill Climbing ise yalnızca `delta < 0` olan komşuları kabul eder. 50.000 iterasyondaki farkın nedeni bu olabilir; bu hipotez test edilmedi.
- Sınırlılıklar: tek problem örneği, tek başlangıç takvimi, 3 seed ve 2 bütçe. Çok daha büyük bütçelerde (örneğin 500.000 iterasyon) bütçeye yayılmış soğuma farklı sonuç verebilir; denenmedi.

Sıcaklık parametreleri yine de `SolverConfig` üzerinden değiştirilebilir. Deneylerde parametre duyarlılığı incelenecekse yukarıdaki tablo bir başlangıç noktası olarak kullanılabilir.

### Diğer

- Yukarıdaki ölçümde üretilen komşuların yaklaşık %52'si hard constraint ihlali nedeniyle reddedilmiştir. Bu oran deney metriği olarak raporlanabilir.

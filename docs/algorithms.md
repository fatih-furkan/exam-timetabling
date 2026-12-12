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

Karşılaştırmalı deneylerde verilecek parametreler, örnek kod ve okunacak metrikler [Deneyler için kılavuz (Kişi 4)](#deneyler-için-kılavuz-kişi-4) bölümündedir. Yukarıdaki `iterations=5000` yalnızca kısa bir örnektir; deneyler için yeterli değildir.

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
  - Yalnızca en iyi tahsis istendiğinde ve yeterince az farklı kapasite olduğunda, her kapasite kombinasyonu bir kez değerlendirilir. Aynı kapasiteli odalarda mevcut kimlik sırası korunur.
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

Algoritma testleri `tests/test_algorithms.py` ve `tests/test_solver_contract.py` içindedir. Bütün proje testleri aynı komutla çalışır.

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
| Greedy | ~0,2 sn | 5430 |
| Hill Climbing | ~0,5 sn | 5430 → 4331 |
| Simulated Annealing | ~0,5 sn | 5430 → 4996 |

Bu ölçüm tek bir örnek ve tek bir seed üzerindedir. Algoritmaların karşılaştırması için birden fazla seed ile ortalama ve standart sapma raporlanmalıdır. Örnekte Greedy cezasının büyük kısmı eksik hazırlık günlerinden (3780) ve aynı gün kredi yükünden (1620) gelir. Güncel çok seed'li sonuçlar [deney tablolarındadır](../experiments/report/tables.md).

## Deneyler için kılavuz (Kişi 4)

Bu bölüm Greedy, Hill Climbing ve Simulated Annealing'i karşılaştırmalı deneylerde nasıl çalıştıracağınızı anlatır. Bütün algoritmalar tek bir fonksiyonla çalışır: `solve(university, config)`. Hangi algoritmanın çalışacağını `config` içindeki `algorithm` alanı belirler.

### Çalıştırma

1. Deney kodunu `experiments/` klasörüne bir dosya olarak yazın, örneğin `experiments/karsilastirma.py`.
2. Proje kökünde şu komutu çalıştırın:

   ```sh
   python -m experiments.karsilastirma
   ```

   Komutu proje kökünden `-m` ile çalıştırmak, `core` ve `algorithms` paketlerinin bulunmasını sağlar.

Python 3.10 veya üzeri gerekir. Algoritmalar yalnızca standart kütüphaneyi kullanır. Analiz için Pandas veya Plotly kullanırsanız bunları `requirements.txt` dosyasına ekleyin.

### Deneyin adımları

1. **Problem örneğini üretin:** `generate_university(UniversityConfig(...), seed=...)`.
2. **Başlangıç takvimini üretin:** Greedy'yi bir kez çalıştırın.
3. **Yerel aramaları çalıştırın:** Hill Climbing ve Simulated Annealing'i aynı başlangıç takvimi, aynı `iterations` değeri ve aynı 10 algoritma seed'iyle (0–9) çalıştırın.
4. **Raporlayın:** Her algoritma için ortalama ± standart sapma verin.

Farklı problem örnekleri için 1–4. adımları farklı üretim seed'leriyle veya farklı `UniversityConfig` değerleriyle tekrarlayın.

### Verilecek parametreler

**`generate_university(config, seed)`**

| Parametre | Önerilen değer | Açıklama |
| --- | --- | --- |
| `seed` (üretim seed'i) | 42. Farklı problem örnekleri için 43, 44, … | Problem verisini belirler. Algoritma seed'inden ayrı tutun. |
| `config` | `UniversityConfig()` | Varsayılan değerlerle 144 sınav ve yaklaşık 2000 öğrenci üretir. Senaryo parametreleri aşağıdaki tabloda. |

**`UniversityConfig`: senaryo parametreleri**

Sınav sayısı = `faculty_count × departments_per_faculty × courses_per_year × 4`. Her bölümün 4 sınıfı vardır.

| Senaryo | Alan | Varsayılan |
| --- | --- | --- |
| Problem büyüklüğü | `faculty_count`, `departments_per_faculty`, `courses_per_year` | 3, 2, 6 |
| Öğrenci sayısı | `students_per_year`: her sınıf için alt ve üst sınır | (25, 120) |
| Derslik yoğunluğu | `room_capacities`: her dersliğin kapasitesi | (30, 30, 45, 45, 60, 80, 100, 120) |
| Gözetmen yoğunluğu | `invigilators_per_faculty`: fakülte başına alt ve üst sınır | (3, 5) |
| Alttan ders alma oranı | `carryover_probability` | 0.15 |
| Alttan alınan ders sayısı | `carryover_course_count` | (1, 2) |

Kaynaklar azaldıkça Greedy geçerli bir takvim bulamayabilir. Bu durumda `success=False` döner. Bu sonuç başarı oranı metriğine girer.

**`SolverConfig`**

| Parametre | Greedy | Hill Climbing | Simulated Annealing | Açıklama |
| --- | --- | --- | --- | --- |
| `algorithm` | `"greedy"` | `"hill_climbing"` | `"simulated_annealing"` | |
| `seed` | 0 | 0–9 | 0–9 | Algoritma seed'i. Aynı seed ve parametrelerle sonuç aynıdır. |
| `iterations` | — | 500.000 | 500.000 | Ana deney değeri. Hızlı deneme için 50.000. Varsayılan 1000 çok küçüktür, kullanmayın. |
| `initial_schedule` | — | `greedy.schedule` | `greedy.schedule` | İki yöntem de aynı takvimle başlamalıdır. Verilmezse her çalıştırma kendi Greedy takvimini üretir ve karşılaştırma bozulur. |
| `initial_temperature`, `minimum_temperature`, `cooling_rate` | — | — | Aşağıdaki tablo | |
| `weights` | Varsayılan | Varsayılan | Varsayılan | Ağırlık deneyi yapacaksanız bütün algoritmalara aynı ağırlıkları verin. |
| `snapshot_interval` | 0 | 0 | 0 | Takvim kopyalarını yalnızca arayüz kullanır. Deneylerde kapalı kalması belleği korur. |
| `greedy_attempts` | Varsayılan (20) | — | — | Cumartesi açılmadan önceki hafta içi deneme sayısı. |

**Simulated Annealing için iki ayar.** İkisini de ayrı birer algoritma olarak raporlamanızı öneririz. `N`, `iterations` değeridir.

| Ayar | `initial_temperature` | `minimum_temperature` | `cooling_rate` |
| --- | --- | --- | --- |
| SA, varsayılan | 100 (varsayılan) | 0.01 (varsayılan) | 0.99 (varsayılan) |
| SA, yayılmış soğuma | 468 | 0.2 | `(0.2 / 468) ** (1 / (N - 1))` |

- **Varsayılan ayar:** Sıcaklık yaklaşık 918. iterasyonda en düşük değere iner. Kalan iterasyonlarda SA, cezayı değiştirmeyen komşuları da kabul eden bir Hill Climbing gibi davranır.
- **Yayılmış soğuma:** Sıcaklık bütçenin sonunda en düşük değere iner. Ders kitaplarında anlatılan SA davranışı budur.
- 468 değeri varsayılan problem (üretim seed'i 42) için seçildi. Başka problem örneklerinde aynı değeri kullanın ve bunu raporda sınırlılık olarak belirtin.
- Gerekçeler için [Simulated Annealing ölçümleri](#simulated-annealing-ölçümleri) bölümüne bakın.

### Neden 500.000 iterasyon

Aşağıdaki gözlemler önceki ceza modeliyle yapılmıştır. Güncel deneylerde senaryo karşılaştırması (`main`) 50.000, uzun koşu (`headline`) 500.000 iterasyon kullanır.


- **50.000'den 500.000'e geçmenin etkisi:** Bütün yerel arama yöntemleri 1100–1250 puan daha iyileşir. Yöntemler arasındaki farklar ise 200 puanın altında kalır.
- **Yöntemler 500.000'de de durmuyor:** Cezalar hâlâ iyileşmektedir.
- **Daha küçük bütçeler yanıltır:** Yöntem farkları yerine bütçe etkisi ölçülür.

Bir koşunun süresi:
- 50.000 iterasyon tek süreçte yaklaşık 8 sn sürer.
- 500.000 iterasyon, 8 koşu paralel çalışırken yaklaşık 155 sn sürmüştür. Tek süreçteki süresi ölçülmedi; yaklaşık 80 sn tahmin ediyoruz.
- 3 yerel arama ayarı × 10 seed = 30 koşu, tek süreçte yaklaşık 40 dakika sürer.

Önce 50.000 iterasyonla kodunuzun çalıştığını doğrulayın.

### Örnek kod

```python
from statistics import mean, stdev

from algorithms import solve
from core import SolverConfig, UniversityConfig, generate_university

N = 500_000                # hızlı deneme için 50_000
SEEDS = range(10)          # algoritma seed'leri

university = generate_university(UniversityConfig(), seed=42)    # üretim seed'i

greedy = solve(university, SolverConfig(algorithm="greedy", seed=0))
if not greedy.success:
    raise SystemExit(greedy.message)    # arama başarısızlığı; ceza raporlanmaz
start = greedy.schedule

configs = {
    "Hill Climbing": lambda s: SolverConfig(
        algorithm="hill_climbing", seed=s, iterations=N, initial_schedule=start),
    "SA (varsayılan)": lambda s: SolverConfig(
        algorithm="simulated_annealing", seed=s, iterations=N, initial_schedule=start),
    "SA (yayılmış soğuma)": lambda s: SolverConfig(
        algorithm="simulated_annealing", seed=s, iterations=N, initial_schedule=start,
        initial_temperature=468, minimum_temperature=0.2,
        cooling_rate=(0.2 / 468) ** (1 / (N - 1))),
}

rows = [{
    "algoritma": "Greedy", "seed": 0, "basarili": True,
    "ceza": greedy.final_penalty.total, "sure_sn": greedy.elapsed_seconds,
    "incelenen_aday": greedy.evaluated_solutions, "reddedilen_oran": None,
}]
for name, make_config in configs.items():
    for seed in SEEDS:
        result = solve(university, make_config(seed))
        rows.append({
            "algoritma": name,
            "seed": seed,
            "basarili": result.success,
            "ceza": result.final_penalty.total if result.success else None,
            "sure_sn": result.elapsed_seconds,
            "incelenen_aday": result.evaluated_solutions,
            "reddedilen_oran": 1 - result.evaluated_solutions / N,
        })
    cezalar = [r["ceza"] for r in rows if r["algoritma"] == name and r["basarili"]]
    print(f"{name}: {mean(cezalar):.0f} ± {stdev(cezalar):.0f}")
```

`rows` listesi doğrudan `pandas.DataFrame(rows)` ile tabloya çevrilebilir.

### Sonuçtan okunacak metrikler

`solve` bir `OptimizationResult` döndürür. Alanların tam tanımı [core API sözleşmesindedir](core-api.md).

| Metrik | Nasıl okunur |
| --- | --- |
| Başarı | `result.success`. `False` ise takvim ve ceza yoktur. Arama başarısızlığı olarak sayın. Bu sonuç, problemin çözümsüz olduğunu göstermez. |
| Toplam ceza | `result.final_penalty.total` |
| Başlangıç cezası | `result.initial_penalty.total` |
| Bileşen cezaları | Ağırlıklı değerler `result.final_penalty.weighted.<bileşen>`, ağırlıksız sayımlar `result.final_penalty.raw.<bileşen>` |
| Çalışma süresi | `result.elapsed_seconds` |
| İncelenen aday sayısı | `result.evaluated_solutions`. Yalnızca hard constraint'leri geçen ve cezası hesaplanan adayları sayar. |
| Reddedilen komşu oranı | `1 - result.evaluated_solutions / iterations`. Yalnızca `initial_schedule` verildiğinde doğrudur; verilmezse Greedy'nin adayları da sayıya girer. |
| Yakınsama grafiği | `result.history`. Her adımda `iteration`, `current_penalty` ve `best_penalty` vardır. 0. adım başlangıç takvimidir. |
| Öğrenci ve sınav başına ceza | `total / len(university.students)` ve `total / len(university.courses)` |
| Cumartesi sınav sayısı | `result.final_penalty.raw.saturday_exams` |
| Bölünen sınav sayısı | `sum(len(a.room_ids) > 1 for a in result.schedule.values())` |
| İlave derslik sayısı | `sum(len(a.room_ids) - 1 for a in result.schedule.values())` |
| Kapasite kullanım oranı | Öğrenci toplamı `sum(university.student_count_by_course[c] for c in result.schedule)`, kapasite toplamı `sum(university.rooms_by_id[r].capacity for a in result.schedule.values() for r in a.room_ids)`. Oran = öğrenci toplamı / kapasite toplamı. |

Ağırlıksız bileşenlerin anlamı:

| Bileşen | Ağırlıksız değer |
| --- | --- |
| `same_day_credit_load` | Aynı gün en az iki sınava giren her öğrenci için sınav sayısı × toplam sınav kredisi. Tek sınavlı günler sıfır katkı yapar. |
| `missing_preparation_days` | Krediye göre istenen hazırlık süresinden eksik kalan günler, bütün öğrenciler üzerinden toplanmış. Güncel varsayılan 2–3 kredi için 0, 4–5 kredi için 1, 6 ve üzeri kredi için 2 boş gündür. |
| `squared_room_split` | Her sınav için (derslik sayısı − 1)², bütün sınavlar üzerinden toplanmış. |
| `saturday_exams` | Cumartesi yapılan sınav sayısı. |

Şartnamedeki diğer metrikler `result.schedule` ve `university` üzerinden hesaplanmalıdır. Bunlar aynı gün birden fazla sınava giren öğrenci sayısı ve ortalama sınav aralığıdır. Model alanları [core API sözleşmesindedir](core-api.md).

### Adil karşılaştırma kuralları

- Karşılaştırılan algoritmalara aynı problem örneğini, aynı başlangıç takvimini, aynı `iterations` değerini, aynı seed listesini ve aynı ağırlıkları verin.
- Güncel ceza modelinin koşuları `experiments/results-credit-load/` altına yazılır. Farklı ceza ayarlarıyla üretilmiş sonuçların bulunduğu klasöre yazmak reddedilir.
- Ortalamayı ve örneklem standart sapmasını (`statistics.stdev`) raporlayın.
- Başarısız koşuları ceza ortalamasına katmayın. Bunları başarı oranı olarak ayrıca raporlayın.
- Greedy'nin ilk denemesi deterministiktir. İlk deneme başarılı olursa sonuç algoritma seed'inden etkilenmez. Greedy'nin değişkenliği ancak farklı problem örnekleriyle görülür.
- Greedy'nin cezası nihai kalite olarak raporlanabilir. Greedy'nin `history` alanındaki ara değerler ise kısmi takvim cezasıdır ve nihai kalite değildir.

## Simulated Annealing ölçümleri

Bu bölüm Simulated Annealing'in sıcaklık ayarlarının etkisini ölçen dört deneyi ve sonuçlarını özetler.

> **Not:** Bu ölçümler ceza fonksiyonunun önceki bir sürümüyle (aynı gün kredi yükü cezasından önce, 1/2/3 günlük hazırlık eşikleriyle) yapılmıştır. Mutlak ceza değerleri güncel modelle karşılaştırılamaz. Bu bölüm iki SA ayarının seçilme gerekçesini belgeler. Güncel modelde 500.000 iterasyonda yayılmış soğumalı SA, Hill Climbing ve varsayılan SA'dan belirgin biçimde daha iyidir (2.291 ± 528, 2.848 ± 422 ve 2.761 ± 358). Güncel sonuçlar için [deney tablolarına](../experiments/report/tables.md) bakın.

### Kavramlar

- **Delta:** Bir komşu takvime geçince toplam cezada oluşacak değişim. Negatifse ceza azalır, sıfırsa değişmez, pozitifse artar.
- **Yan hareket:** Cezayı değiştirmeyen (delta = 0) bir komşuya geçmek.
- **T0, T_min, soğuma oranı:** Başlangıç sıcaklığı (`initial_temperature`), en düşük sıcaklık (`minimum_temperature`) ve her iterasyonda sıcaklığın çarpıldığı oran (`cooling_rate`). Sıcaklık T iken cezayı artıran bir komşu `exp(-delta / T)` olasılığıyla kabul edilir.
- **Standart hata:** İki ortalama arasındaki farkın ne kadar güvenilir olduğunu gösterir. Fark, standart hatanın yaklaşık 2 katından büyükse anlamlı kabul edilir.

### Özet

- Varsayılan ayarlarla SA'nın Hill Climbing'e üstünlüğü büyük ölçüde **yan hareketlerden** gelir, kötüleşmelerin kabul edilmesinden gelmez.
- T0'ı ceza farklarının ölçeğine göre seçmek veya T_min'i yükseltmek, 50.000 iterasyonda sonucu iyileştirmez.
- Soğuma bütün bütçeye yayıldığında SA ders kitabındaki gibi davranır: önce yüksek sıcaklıkta serbestçe dolaşır, sonra yavaşça soğur. Ancak 500.000 iterasyonda yan hareketleri kabul eden Hill Climbing'i geçmez.
- Bu sonuç bir uygulama hatasına işaret etmez. Gerekçesi aşağıdaki [Yorum](#yorum) bölümündedir.

### Ölçüm düzeni

- **Problem:** Varsayılan `UniversityConfig` (144 sınav), üretim seed'i 42.
- **Başlangıç takvimi:** Bütün koşularda aynı Greedy takvimi (algoritma seed'i 0, ceza 26112).
- **Seed'ler:** Algoritma seed'leri 0–9.
- **Değerler:** Bulunan en iyi cezanın ortalaması ± örneklem standart sapması. Düşük değer daha iyidir.
- **Yeniden üretme:** Bütün SA varyantları, `SolverConfig` içindeki sıcaklık parametreleri değiştirilerek `solve()` ile yeniden üretilebilir.
- **"HC, yan hareketli" varyantı projede bulunmaz.** Hill Climbing'in kabul kuralı, cezayı değiştirmeyen komşuları da (`delta <= 0`) kabul edecek şekilde değiştirilerek ölçüldü. Bu varyant yalnızca SA'nın davranışını açıklamak için ölçüldü ve `solve()` ile çalıştırılamaz. Projedeki Hill Climbing yalnızca cezayı azaltan komşuları (`delta < 0`) kabul eder.

### 1. Yan hareketlerin etkisi (50.000 iterasyon)

**Yöntem:** Projedeki Hill Climbing, yan hareketli Hill Climbing ve varsayılan ayarlı SA karşılaştırıldı. SA'nın kabul ettiği adımlar türlerine göre sayıldı.

| Varyant | 5.000 iterasyon | 50.000 iterasyon |
| --- | --- | --- |
| Hill Climbing (`delta < 0`, projedeki) | 24010 ± 611 | 21372 ± 281 |
| HC, yan hareketli (`delta <= 0`) | 24003 ± 514 | 21068 ± 378 |
| SA, varsayılan ayarlar | 24373 ± 396 | 20992 ± 401 |

**Sonuç:**
- 50.000 iterasyonda SA, Hill Climbing'den 380 puan (%1,8) daha iyidir. Bu farkın yaklaşık 300 puanı yalnızca yan hareketlerden gelir (yaklaşık 2 standart hata).
- Yan hareketli HC ile SA arasındaki 76 puanlık fark anlamlı değildir (yaklaşık 0,4 standart hata).
- SA bir koşuda ortalama yalnızca 31 kötüleşme kabul eder ve bunların hepsi ilk 918 iterasyondadır. Sonraki iterasyonlarda kabul edilen 2191 adımın tamamı yan harekettir.

### 2. Ceza farklarının dağılımı ve T0 seçimi

**Yöntem:** Başlangıç takviminin 5000 geçerli rastgele komşusu üretildi ve her birinin deltası hesaplandı. Ardından cezayı artıran komşuların ortalama %80'ini ve %50'sini kabul ettiren sıcaklıklar bulundu. Literatürde başlangıç sıcaklığı için bu aralık önerilir.

**Dağılım:**
- Komşu denemelerinin yalnızca %48,6'sı hard constraint'leri geçti.
- Geçerli komşuların %2,1'i cezayı azaltır, %7,2'si değiştirmez, %90,7'si artırır.
- Cezayı artıran komşuların deltaları iki uca ayrılır: ya çok küçük (1–4 puan) ya da yüzlerce puan.

| | %10'luk dilim | %25'lik dilim | Medyan | Ortalama | %90'lık dilim | En büyük |
| --- | --- | --- | --- | --- | --- | --- |
| Pozitif delta | 1 | 4 | 354 | 743 | 2074 | 5121 |

Arama ilerledikçe dağılım benzer kalır. Yan hareketli HC'nin 50.000 iterasyon sonundaki takviminde iyileştiren komşu oranı %0,18'e düşer ve pozitif deltaların medyanı 532'dir.

**Sıcaklıklar:**
- T0 = 100'de cezayı artıran komşuların ortalama %35'i kabul edilir. Bunların neredeyse tamamı 1–4 puanlık küçük kötüleşmelerdir.
- T = 0,01'de en küçük kötüleşme (delta = 1) bile fiilen reddedilir.
- %80 kabul için T0 = 2772, %50 kabul için T0 = 468 gerekir.

**T0 = 2772 ile 50.000 iterasyon:**

| Varyant | 5.000 iterasyon | 50.000 iterasyon |
| --- | --- | --- |
| SA, T0=2772, oran 0,99, T_min=0,01 | 25425 ± 243 | 21405 ± 363 |
| SA, T0=2772 → 0,01, soğuma bütçeye yayılmış | 26112 ± 0 | 21918 ± 464 |

**Sonuç:** Yüksek T0 iki varyantta da sonucu kötüleştirir. Yayılmış soğumada arama ilk 5000 iterasyonda başlangıç cezasının altına hiç inemez.

### 3. En düşük sıcaklığın etkisi (50.000 iterasyon)

**Yöntem:** T0 = 100 ve oran 0,99 sabit tutuldu, T_min değiştirildi. Daha yüksek T_min, küçük kötüleşmelerin arama boyunca kabul edilmesini sağlar.

| Varyant | Sıcaklığın T_min'e indiği iterasyon | 5.000 iterasyon | 50.000 iterasyon |
| --- | --- | --- | --- |
| T_min=0,01 (varsayılan, 1. ölçümden) | 918 | 24373 ± 396 | 20992 ± 401 |
| T_min=0,5 | 529 | 24314 ± 443 | 21176 ± 289 |
| T_min=1 | 460 | 24358 ± 301 | 21157 ± 440 |
| T_min=2 | 391 | 24582 ± 387 | 21484 ± 475 |
| T_min=5 | 300 | 24202 ± 300 | 21483 ± 575 |
| Sabit T=1 (T0 = T_min = 1) | 1 | 24414 ± 278 | 21142 ± 340 |

**Sonuç:**
- Hiçbir T_min değeri varsayılandan iyi değildir. T_min 2–5 iken sonuç Hill Climbing düzeyine geriler.
- T_min=1'de bir koşuda yaklaşık 660 küçük kötüleşme kabul edilir. Ancak arama sonundaki ceza, bulunan en iyi cezayla neredeyse aynıdır (21161 ve 21157). Arama aynı yerel optimumun çevresinde inip çıkar, oradan uzaklaşamaz.
- Sabit T=1 ile soğuyan SA aynı sonucu verir. Başlangıçtaki yüksek sıcaklık aşamasının görünür bir katkısı yoktur.

### 4. Bütçeye yayılmış soğuma (500.000 iterasyon)

**Yöntem:** Soğuma oranı, sıcaklık tam olarak bütçenin sonunda T_son'a inecek şekilde hesaplandı: `cooling_rate = (T_son / T0) ** (1 / (N - 1))`. T_son = 0,2 seçildi; bu sıcaklıkta delta = 1 olan bir kötüleşmenin kabul olasılığı yaklaşık %0,7'dir. Yayılmış soğumalı varyantlarda ara sütunlar ayrı bir bütçenin sonucu değil, aynı koşunun ara durumudur.

| Varyant | 50.000 | 100.000 | 250.000 | 500.000 |
| --- | --- | --- | --- | --- |
| HC, yan hareketli | 21068 ± 378 | 20367 ± 326 | 19950 ± 184 | **19817 ± 181** |
| SA, varsayılan ayarlar | 20992 ± 401 | 20406 ± 248 | 20088 ± 283 | 19946 ± 286 |
| SA, T0=2772 → 0,2, yayılmış | 26112 ± 0 | 26112 ± 0 | 21585 ± 313 | 20008 ± 138 |
| SA, T0=468 → 0,2, yayılmış | 26112 ± 0 | 25579 ± 282 | 20653 ± 248 | 19922 ± 184 |

**Sonuç:**
- Yayılmış soğumada mevcut ceza önce yükselir: T0=2772'de 58.000'e, T0=468'de 36.000'e kadar çıkar. Sonra sıcaklık düştükçe iner. Son iyileşmeler ortalama 495.000. iterasyon civarında, T ≈ 0,22'de bulunur.
- Arama, başlangıç cezasına T0=468'de yaklaşık 100.000. iterasyonda, T0=2772'de 175.000–200.000. iterasyonlar arasında geri döner. Yüksek sıcaklık aşaması Greedy'nin kurduğu yapıyı bozar ve bütçenin önemli bir kısmını tüketir.
- 500.000 iterasyonda T0=468 ile SA, yan hareketli HC'den 105 puan geridedir. Bu fark anlamlı değildir (yaklaşık 1,3 standart hata).
- T0=2772 ile fark 191 puandır ve anlamlıdır (yaklaşık 2,6 standart hata). Bu durumda HC daha iyidir.
- Bütün yöntemler 50.000'den 500.000'e geçerken 1100–1250 puan iyileşir. Bu etki, yöntemler arasındaki farklardan çok daha büyüktür.

### Yorum

- **Uygulama hatası belirtisi yok.** SA'nın sınırlı bir bütçede Hill Climbing'i geçmemesi beklenebilir bir durumdur. SA'nın en iyi çözümü bulma garantisi yalnızca çok uzun aramalar ve çok yavaş soğuma için geçerlidir. Ölçümlerde SA, düşük sıcaklıkta yan hareketli HC ile aynı düzeye iner ve son iyileşmeler beklendiği gibi en düşük sıcaklığa yakın bulunur.
- **Ceza farklarının iki uca ayrılması, iki tür sıcaklığı da etkisiz bırakır.** Yüzlerce puanlık kötüleşmeleri kabul edecek kadar yüksek bir sıcaklık, aramayı rastgele yürüyüşe çevirir. Yalnızca 1–4 puanlık kötüleşmeleri kabul eden düşük bir sıcaklık ise yerel optimumdan çıkmaya yetmez.
- **Yan hareketler etkilidir.** Geçerli komşuların yaklaşık %7–8'i cezayı değiştirmez. Bu komşular üzerinden ilerlemek, aramanın yerel optimumdan çıkmasını sağlar.

### Sınırlılıklar

- Tek problem örneği ve tek başlangıç takvimi kullanıldı.
- 500.000 iterasyonda bütün yöntemler hâlâ iyileşiyordu; yakınsama gözlenmedi.

## Açık noktalar

- **Komşuluk yapısı (test edilmemiş hipotez):** SA'nın sonucunu sınırlayan etken kabul kuralı değil, komşuluk yapısı olabilir. Sınav takvimi literatüründe SA'nın iyi sonuç verdiği çalışmalar genellikle Kempe zinciri komşuluğu kullanır (örneğin Thompson ve Dowsland, 1998). Bu komşulukta iki oturum arasında, çakışma grafiğinde birbirine bağlı bir sınav grubu birlikte yer değiştirir ve öğrenci çakışması oluşmaz.
- **Denenmemiş ayar:** T0 = 10–100 ile bütçeye yayılmış soğuma 500.000 iterasyonda denenmedi. Daha önceki 3 seed'lik bir ölçümde T0=10 ile yayılmış soğuma, 50.000 iterasyonda 21160 ± 552 vermişti.
- **Ölçülmemiş yöntem:** Projedeki Hill Climbing (`delta < 0`) 500.000 iterasyonda ölçülmedi. Kılavuzdaki ana deney bu boşluğu kapatır.
- **Reddedilen komşular:** Üretilen komşuların yaklaşık %51–52'si hard constraint ihlali nedeniyle reddedilir. Bu oran deney metriği olarak raporlanabilir.

# University Exam Timetabling

Üniversite final sınavlarını öğrenci çakışmaları, derslik kapasitesi ve fakülte bazlı gözetmen sınırları altında planlamak için ortak Python çekirdeği. Çekirdek sentetik problem üretir, tam ve kısmi takvimleri doğrular ve takvimlerin ceza bileşenlerini hesaplar.

## Kurulum ve test

Python 3.10 veya üzeri kullanın. Proje kökünde aşağıdaki komutları çalıştırın. PyCharm kullanıyorsanız proje yorumlayıcısı olarak mevcut sanal ortamı seçebilirsiniz.

```sh
python -m pip install -r requirements.txt
python -m pytest -q
```

Çekirdek yalnızca Python standart kütüphanesini kullanır. `requirements.txt` test bağımlılığını ve yalnızca arayüzün kullandığı `streamlit`, `plotly`, `pandas`, `numpy`, `networkx` ve `altair` paketlerini içerir.

## Arayüz

Proje kökünde çalıştırın. Tarayıcıda `http://localhost:8501` açılır.

```sh
streamlit run app.py
```

Görsel kimlik ("cahier Seyès" teması) `.streamlit/config.toml` ve `ui/theme.py` içindedir. Fontlar `static/fonts` klasöründen sunulur, demo internetsiz de çalışır.

Sekmeler: **Calendrier** (gün × oturum ızgarası, promosyon görünümü, sınav detayı, CSV), **Graphe de conflits** (bölüm/yıl yerleşimli çakışma grafı, en büyük klik), **Optimisation** (ceza ve sıcaklık eğrileri, ceza kalemleri, anlık görüntülerle tekrar oynatma), **À vous de jouer** (kullanıcı yerel aramanın yerine geçer: sınav taşır, yasak hamlelerin nedenini ve ceza değişimini görür), **Ressources** (derslik doluluğu, fakülte gözetmen kullanımı, bölünen sınavlar), **Comparaison** (aynı greedy başlangıcından üç algoritma) ve **Règles du problème**. Kenar çubuğundaki hazır senaryolar formu doldurur.

Kenar çubuğundaki parametreler « Lancer » düğmesine basılana kadar çözücüyü çalıştırmaz. Son sonuç oturum boyunca saklanır ve yalnızca açık sekmenin içeriği hazırlanır. Bu davranış için Streamlit 1.55 veya üzeri gerekir. `tests/test_app.py` uygulamayı tarayıcısız olarak çalıştırır. Streamlit kurulu olmadığında bu testler atlanır.

## Deneyler

Karşılaştırmalı deneyler `experiments/` altındadır ve yalnızca standart kütüphaneyi kullanır. Koşular paralel
çalışır, sonuçlar `experiments/results-credit-load/` altına JSONL olarak yazılır. Yarıda kalan bir koşu aynı komutla
kaldığı yerden devam eder. Farklı ceza ayarlarıyla üretilmiş sonuçların bulunduğu klasöre yazmak reddedilir.

```sh
python -m experiments.run --suite quick --workers 4          # ~1 dk, duman testi
python -m experiments.run --suite main weights headline --workers 12   # 12 çekirdekte ~30 dk
python -m experiments.analysis                               # ~30 sn
```

| Suite | İçerik |
| --- | --- |
| `main` | 10 senaryo (büyüklük, kaynak yoğunluğu, alttan ders oranı) × 3 örnek × 10 tohum, 50.000 iterasyon |
| `weights` | Ceza ağırlığı varyantları, aynı örnekler ve tohumlar, 50.000 iterasyon |
| `headline` | Varsayılan senaryo, 500.000 iterasyon |

Greedy her örnekte bir kez çalışır. Hill Climbing ve iki Simulated Annealing ayarı aynı Greedy başlangıcından
başlar. Analiz `experiments/report/` altına `tables.md` (ortalama ± standart sapma, eşleştirilmiş işaret testi,
bileşen bazlı ceza, takvim ve gerçek hayat metrikleri, problem büyüklüğü ve karmaşıklık) ve SVG grafikler üretir.
Metrik tanımları `experiments/metrics.py` içindedir.

## Core kullanımı

Arayüzde **Université Galatasaray — automne 2026–2027** senaryosu da seçilebilir.
Senaryo, resmî katalogdan alınan zorunlu dersleri simüle edilmiş öğrenci kayıtlarıyla
birleştirir. [GSÜ verilerinin kaynakları ve modelleme kararları](docs/gsu-scenario.md)


```python
from core import (
    PenaltyWeights,
    UniversityConfig,
    evaluate_schedule,
    generate_university,
    make_example,
    validate_schedule,
)

# 144 sınavlı sentetik problem. Seed, üniversite verisini belirler.
synthetic = generate_university(UniversityConfig(), seed=42)
print(len(synthetic.courses), len(synthetic.students))

# UI ve testler için dört sınavlık hazır problem ve geçerli takvim.
university, schedule = make_example()
validation = validate_schedule(
    university,
    schedule,
    require_complete=True,
    allowed_timeslot_ids=university.weekday_timeslot_ids,
)
assert validation.is_valid, validation.violations

penalty = evaluate_schedule(university, schedule, PenaltyWeights())
print(penalty.raw, penalty.weighted, penalty.total)

# Kısmi takvimde henüz atanmamış sınavlar serbesttir.
partial = {0: schedule[0]}
assert validate_schedule(
    university,
    partial,
    require_complete=False,
    allowed_timeslot_ids=university.weekday_timeslot_ids,
).is_valid
```

- [Proje özeti: amaçtan son sonuçlara](docs/proje-ozeti.md)
- [Proje şartnamesi](docs/project-specification.md)
- [Ortak modeller ve API sözleşmeleri](docs/core-api.md)
- [Ekip ve modül kuralları](AGENTS.md)

# University Exam Timetabling

Üniversite final sınavlarını öğrenci çakışmaları, derslik kapasitesi ve fakülte bazlı gözetmen sınırları altında planlamak için ortak Python çekirdeği. Çekirdek sentetik problem üretir, tam ve kısmi takvimleri doğrular ve takvimlerin ceza bileşenlerini hesaplar.

## Kurulum ve test

Python 3.10 veya üzeri kullanın. Proje kökünde aşağıdaki komutları çalıştırın. PyCharm kullanıyorsanız proje yorumlayıcısı olarak mevcut sanal ortamı seçebilirsiniz.

```sh
python -m pip install -r requirements.txt
python -m pytest -q
```

Çekirdek yalnızca Python standart kütüphanesini kullanır. `requirements.txt` bu aşamanın test bağımlılığını içerir.

## Core kullanımı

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

- [Proje şartnamesi](docs/project-specification.md)
- [Ortak modeller ve API sözleşmeleri](docs/core-api.md)
- [Ekip ve modül kuralları](AGENTS.md)

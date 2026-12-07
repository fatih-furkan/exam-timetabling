# Ortak core API

`core` paketi aşağıdaki veri modellerini ve fonksiyonları dışa açar. Algoritmalar, arayüz, deneyler ve testler ortak giriş noktalarını kullanır.

```python
generate_university(config: UniversityConfig, seed: int) -> University

validate_schedule(
    university: University,
    schedule: Mapping[int, ExamAssignment],
    *,
    require_complete: bool,
    allowed_timeslot_ids: Collection[int],
) -> ValidationResult

evaluate_schedule(
    university: University,
    schedule: Mapping[int, ExamAssignment],
    weights: PenaltyWeights,
) -> PenaltyBreakdown

make_example() -> tuple[University, Schedule]
```

## Problem ve takvim

| Model | Alanlar |
| --- | --- |
| `Faculty` | `id`, `name`, `invigilator_count` |
| `Department` | `id`, `name`, `faculty_id` |
| `Course` | `id`, `name`, `department_id`, `year`, `credits` |
| `Student` | `id`, `department_id`, `year`, `course_ids` |
| `Room` | `id`, `name`, `capacity` |
| `TimeSlot` | `id`, `day`, `start_hour`, `end_hour`, türetilmiş `is_saturday` |
| `University` | `faculties`, `departments`, `courses`, `students`, `rooms`, türetilmiş `timeslots` ve indeksler |
| `ExamAssignment` | `timeslot_id`, `room_ids` |
| `Schedule` | `dict[int, ExamAssignment]` |

Kimlikler tamsayıdır ve kendi model koleksiyonlarında benzersizdir. Üretilen fakülte, bölüm, ders, öğrenci ve derslik kimlikleri sıfırdan başlar. Kayıt ve atama dizileri `tuple` olarak saklanır. Bir aday oluşturmak için `schedule.copy()` kullanın. Atama değerleri değişmez olduğu için sözlüğü kopyalamak yeterlidir.

`University` verileri tuple, arama indeksleri salt okunur mapping olarak sunar. Tekrarlanan kimlikler, tutarsız fakülte ve bölüm referansları ve geçersiz öğrenci kayıtları `ValueError` üretir.

| İndeks | Değer |
| --- | --- |
| `faculties_by_id`, `departments_by_id`, `courses_by_id`, `rooms_by_id`, `timeslots_by_id` | Kimlikten model nesnesine erişim |
| `students_by_course[course_id]` | Kayıtlı öğrenci kimlikleri |
| `student_count_by_course[course_id]` | Kayıtlı öğrenci sayısı |
| `faculty_by_course[course_id]` | Fakülte kimliği |
| `conflicts_by_course[course_id]` | Ortak öğrencisi olan derslerin kimlikleri (`frozenset`) |
| `conflict_weights[min_id, max_id]` | Ortak öğrenci sayısı. Pozitif ağırlıklar saklanır. |
| `weekday_timeslot_ids`, `all_timeslot_ids` | Sırasıyla 38 hafta içi ve cumartesilerle beraber 46 yasal oturum (`frozenset`) |

Oturum kimliği `day * 4 + index` formülünü kullanır. `index` sırasıyla 09.00, 11.00, 14.00 ve 16.00 başlangıçlarına karşılık gelir. Kapalı oturumlar kimlik dizisinde boşluk bırakır.

## Üretim

`UniversityConfig` alanları `faculty_count`, `departments_per_faculty`, `courses_per_year`, `students_per_year`, `carryover_probability`, `carryover_course_count`, `course_credits`, `room_capacities` ve `invigilators_per_faculty` değerleridir. Alt ve üst sınırlar dahil edilir. Dört sınıf seviyesi sabittir. Bir önceki yılda yeterli ders yoksa alttan ders sayısı mevcut ders sayısıyla sınırlanır.

Aynı parametrelerle aynı seed aynı veriyi üretir. Kaynakların yetersiz kalabildiği örnekler için boş derslik havuzu ve sıfır gözetmen kabul edilir. Üretim sırasında çözüm aranmaz. `make_example()` her çağrıda dört dersli ve iki öğrencili bir üniversite ile yeni bir takvim sözlüğü döndürür. Örnekte bir öğrenci alttan ders alır ve bir sınav iki dersliğe bölünür.

## Doğrulama

`ValidationResult.is_valid` ihlal listesi boş olduğunda `True` döndürür. `violations` değişmez bir `Violation` dizisidir. Bir ihlal `code` ve `message`, ilgiliyse `course_ids`, `timeslot_id`, `room_id` ve `faculty_id` taşır.

| Kod | Anlam |
| --- | --- |
| `unknown_course` | Ders kimliği üniversitede bulunmuyor. |
| `missing_course` | Tam doğrulamada bir ders atanmadı. |
| `disallowed_timeslot` | Oturum kimliği yasal takvimde veya çağrının izin kümesinde bulunmuyor. |
| `student_conflict` | İki dersin ortak öğrencisi var ve sınavları aynı oturumda. |
| `no_rooms`, `unknown_room`, `duplicate_room` | Derslik listesi boş, kayıt dışı kimlik içeriyor veya bir kimlik tekrar ediyor. |
| `room_conflict` | Bir derslik aynı oturumda birden fazla sınava tahsis edilmiş. |
| `insufficient_capacity` | Benzersiz ve bilinen dersliklerin kapasitesi kayıt sayısını karşılamıyor. |
| `invigilator_limit` | Fakültenin ilgili oturumda kullandığı derslikler kendi gözetmen havuzunu aşıyor. |

`require_complete=False` yalnızca eksik ders bildirimini kapatır. `allowed_timeslot_ids` her çağrıda açıkça verilir. Cumartesi için arama açıldığında `all_timeslot_ids` kullanılabilir. Fonksiyon çağrının izin kümesini yasal takvime göre sınırlar.

## Ceza hesabı

`evaluate_schedule` daha önce doğrulanmış takvim üzerinde çalışır. Hesap kısmi bir takvimde yalnızca atanmış sınavları kapsar. `PenaltyBreakdown.raw` ve `PenaltyBreakdown.weighted` aynı bileşenlere sahiptir. `total` ağırlıklı bileşenlerin toplamıdır.

| Bileşen | Varsayılan ağırlık |
| --- | --- |
| `same_day_pairs` | 10 |
| `excess_daily_credits` | 2 |
| `missing_preparation_days` | 3 |
| `squared_room_split` | 1 |
| `saturday_exams` | 100 |

`PenaltyWeights.daily_credit_limit` varsayılan olarak 6’dır. `preparation_days_by_credit` sırasıyla 2–6 kredilik derslerin istediği 1, 1, 2, 2 ve 3 boş günü içerir. Boş günler gerçek takvim günlerinden hesaplanır. Bir öğrencinin ilk sınavı için hazırlık cezası sıfırdır.

## Solver sözleşmesi

Çözücü ekibinin giriş noktası `solve(university: University, config: SolverConfig) -> OptimizationResult` olacaktır. `SolverConfig` alanları `algorithm` (`greedy`, `hill_climbing`, `simulated_annealing`), `seed`, `iterations`, `greedy_attempts`, `initial_temperature`, `cooling_rate`, `minimum_temperature`, `snapshot_interval` ve `weights` değerleridir. `greedy_attempts` cumartesi açılmadan önceki hafta içi deneme bütçesidir. `snapshot_interval=0` takvim kopyalarının kaydını kapatır.

`OptimizationResult` alanları `success`, `elapsed_seconds`, `evaluated_solutions`, `schedule`, `initial_penalty`, `final_penalty`, `history` ve `message` değerleridir. Başarı durumunda `schedule` geçerli tam takvimdir. Başlangıç takvimi bulunamazsa `schedule` ve cezalar `None` olur. `history` içerisindeki `OptimizationStep` değerleri `iteration`, `current_penalty`, `best_penalty` ve isteğe bağlı `schedule` taşır. Sonuç ve geçmişteki takvimler bağımsız, salt okunur kopyalardır. Yeni bir aday oluşturmak için `dict(result.schedule)` kullanılabilir.

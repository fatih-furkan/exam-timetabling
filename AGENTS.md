# Sınav takvimi projesi

[Proje şartnamesi](docs/project-specification.md) kapsamı, [core API sözleşmesi](docs/core-api.md) ortak modelleri ve davranışları tanımlar. Bu dosyaları bir değişikliğe başlamadan önce okuyun. Ortak API ve model alanlarını değiştirmeden önce ekip onayı alın.

## Modül sınırları

- `core/` problem, konfigürasyon, sonuç modelleri, sentetik üretim, çakışma indeksleri, hard constraint doğrulaması ve ceza hesabını içerir. Yalnızca standart kütüphaneyi kullanır.
- `algorithms/` derslik tahsisini, Greedy, Hill Climbing, Simulated Annealing ve ortak komşuluk işlemlerini içerir. Ortak core fonksiyonlarını kullanın. Her algoritmada ayrı kural setleri oluşturmaktan kaçının.
- `ui/` ve `app.py` arayüz ve görselleştirme giriş noktalarıdır. `experiments/` karşılaştırmalı değerlendirmeye ayrılmıştır.
- `tests/` davranışları ortak API üzerinden doğrular. Değişiklikleri göndermeden önce proje kökünde `python -m pytest -q` çalıştırın.

## Modelleme kuralları

- Her ders bir final sınavını temsil eder. `University` sabit problem verilerini ve bunlardan yeniden oluşturulan salt okunur indeksleri taşır. `Schedule` ders kimliğinden `ExamAssignment` değerine giden değiştirilebilir bir sözlüktür. Aday takvim için sözlüğü kopyalayın ve atamayı yeni bir değerle değiştirin.
- Öğrenci çakışması ve ders öğrenci sayısı bireysel kayıtlardan türetilir. Öğrenci kendi sınıfının bütün zorunlu derslerini ve aynı bölümde bir alt sınıftan en fazla iki dersi alabilir.
- Günler iki haftalık gerçek takvimde 0–13 arasındadır. Cuma 11.00 oturumu ve pazar günleri kapalıdır. Algoritma hafta içi kümesiyle başlar ve kendi deneme bütçesi dolunca cumartesiye izin verebilir.
- Aday oturumları `weekday_timeslot_ids` veya `all_timeslot_ids` üzerinden seçin. Kronolojik gösterimde `University.timeslots` dizisini kullanın. Kapalı oturumlar kimlik dizisinde boşluk oluşturur.
- Derslikler ortak havuzdadır ve aynı oturumda tek sınava ayrılır. Her kullanılan derslik sınavın fakültesinin havuzundan bir gözetmen tüketir. Bölünmüş sınavın bütün derslikleri tek oturumu paylaşır.
- Doğrulayıcı aynı kuralları tam ve kısmi takvimlere uygular. Eksik dersler yalnızca tam doğrulamada ihlaldir. Objective hard constraint doğrulamasından bağımsızdır ve validasyonu geçmiş tam veya kısmi takvime uygulanır.
- Kısmi takvim cezası arama sırasında bir puandır. Nihai kaliteyi tam ve geçerli takvim üzerinde raporlayın. Boş koltuk sayısı derslik seçimi ve deney metriklerinde kullanılabilir.
- Üniversite üretiminin seed’i ile algoritma seed’ini ayrı tutun. Başarısız aramanın sonucunu arama başarısızlığı olarak raporlayın.
- Hill Climbing ile Simulated Annealing karşılaştırmasında aynı başlangıç takvimini `SolverConfig.initial_schedule` üzerinden verin. Arayüz takvim snapshot’ları gerektiğinde pozitif bir `snapshot_interval` seçebilir.

# Galatasaray Üniversitesi güz senaryosu

Arayüzde **Université Galatasaray — automne 2026–2027** seçilerek çalıştırılır. Uygulama veriyi `core/data/gsu_fall_2026.json` dosyasından yükler. Dosya, 10 Aralık 2026’da alınan 2026–2027 güz dönemi katalog kesitidir. Beş fakülte ve 12 lisans programının 1, 3, 5 ve 7. yarıyıl tablolarındaki zorunlu derslere dayanır. Her programın katalog bağlantısı ve her fakültenin sayım bağlantısı veri dosyasında saklanır. [GSÜ AKTS Bilgilendirme Sistemi](https://ects.gsu.edu.tr/tr)

| Fakülte | Araştırma görevlisi sayısı |
| --- | ---: |
| Mühendislik ve Teknoloji | 14 |
| İktisadi ve İdari Bilimler | 15 |
| Fen-Edebiyat | 12 |
| Hukuk | 14 |
| İletişim | 11 |

Gözetmen havuzları, kurumun Personel Rehberi’nde araştırma görevlisi unvanıyla ilgili fakülteye bağlı görünen kayıtların sayısıdır. Senaryo her listelenen araştırma görevlisinin sınav oturumunda gözetmen olabileceğini varsayar. [GSÜ Personel Rehberi](https://gsu.edu.tr/tr/iletisim/iletisim-rehberi)

- Aynı programdaki A/B şubeleri bir sınava birleştirilir. Ortak ders kodları, modelde her programa ayrı sınav olarak atanır.
- Stajlar ve bitirme ödevleri veya projeleri salon sınavı varsayımına uymadığı için çıkarılmıştır. Seçimlik dersler kapsam dışıdır. Bu kurallarla 211 sınav oluşur.
- Her program ve sınıf yılı için seed ile 30–47 öğrenci oluşturulur. Arayüzden bu aralık, alttan ders oranı ve seed ayarlanabilir. Gerçek kayıt verisi kullanılmaz.
- Son iki hanesi 16–20 olan I116–I120 ve I216–I220 odaları çıkarıldı. Havuzda 63 oda kaldı. H400, H401 ve I100 için kapasite 50, diğer odalar için 20–25’tir. Oda kapasiteleri senaryo varsayımıdır.
- Aynı güne birden fazla sınav düştüğünde yük hesabında katalogdaki AKTS değerleri kullanılır. 6 AKTS ve üzeri dersler varsayılan hazırlık hesabında aynı 2 boş gün eşiğini kullanır.

Arayüzde varsayılan üniversite seed’i 61’dir. Aynı örneği koddan üretmek için `from core.gsu import make_gsu` ve `make_gsu(seed=61)` kullanın.

# V20 — 27 maddelik kabul raporu / motor ve panel denetimi
Üretim kapalı. Orijinal ZIP ve V18 deposu değiştirilmedi. Bu paket tam onarım değildir; canlı veri ve yayın onayı yoktur.

| No | Madde | Durum | Kanıt / kalan |
|---|---|---|---|
| 1 | Dünya Veri Merkezi | Kısmi | v20_kabul.py yerel denetimi; 11.809 yalnız tarihli kayıt ayrı, canlı toplama onarımı açık. |
| 2 | Bağlanmayan ligler | Kısmi | 281 adayın kaynak ve geçmiş tablosu; canlı bağlantılar doğrulanmadı. |
| 3 | Takım eşleşmeleri | Kısmi | Tam eşleşme normalizasyonu ve çelişki karantinası; alias/kimlik eşleştirme açık. |
| 4 | Alternatif kaynaklar | Açık | Canlı erişim ve kullanım koşulları doğrulanmadı. |
| 5 | Ortak veri bankası | Kısmi | 5.327 kesin saatli geçmiş kayıt; mevcut motorlar henüz bağlanmadı. |
| 6 | Matematik denetimi | Kısmi | Olympus 6 model ve Mersin 5 olasılık motoru geçmiş veriyle test edildi; tüm V18/V19/Aslan motorları dahil değil. |
| 7 | Motor bağımsızlığı | Kısmi | 150 günlük testte karşılaştırılan 55 motor çiftinde birebir aynı olasılık dizisi yok; CHAOS/MATRIX/MERSIN tasarım gereği birleşik. |
| 8 | 90/150/180 gün | Kısmi | 90/150/180 günlük pencere ile 60 hedefin 47 tanesi uygun; 48 saat ambargo, zamanında veri erişimi kanıtlanmadı. |
| 9 | 1.5 kaçışı | Kısmi | Replay ve liste yardımcıları 1.5 seçmiyor; canlı üretime bağlı değil. |
| 10 | 3.5–6.5 | Kısmi | Yüksek çizgi önceliği mevcut, 150 günlük örnekte uygun skorla 3.5+ çıkmadı; eşik düşürülmedi. |
| 11 | Skor tutarlılığı | Kısmi | Olympus modal skor çelişkisi riskliye düşürülür; Mersin skorsuz, canlı entegrasyon yok. |
| 12 | Kilit güvenliği | Kısmi | Yerel kilit/liste fonksiyonları testli; kalıcı canlı işlem ve eşzamanlılık açık. |
| 13 | TOP5/10/20 | Kısmi | UTC günlük TOP5/10, haftalık TOP20 sabit örnek ve tekrar koruması; canlı kayıt ve tam kapasite testleri açık. |
| 14 | Hazır paketler | Kısmi | 4/8/12/15 paket aday fonksiyonları; kapasite eksikse doldurulmaz, canlı üretim yok. |
| 15 | Yıldız/Fırsat/Keşif | Kısmi | Yıldız/Fırsat/Keşif liste fonksiyonları; canlı motor bağlantısı açık. |
| 16 | Aslan | Açık | Aslan mevcut sürümü V18 çıktısını kullanır; bağımsız matematik ve V20 bağlantısı açık. |
| 17 | Olympus | Kısmi | 6 model replay ile çalıştı; mevcut matematik dosyaları değişmedi, canlı çalışma zinciri açık. |
| 18 | Mersin Lab | Kısmi | 5 olasılık motoru test edildi, RADAR sapma metriği; skor ve canlı üretim açık. |
| 19 | Power X | Kısmi | Motor başına tek aday, tekrarsız maç, eksik motor bildirimi; gerçek kupon arşivi yok. |
| 20 | Mitoloji Ligi | Kısmi | Panel motor skor doğruluğunu ayrı gösterir; canlı Mitoloji Ligi arşivi yok. |
| 21 | Performans | Kısmi | D/Y ve skor D/Y, UTC günlük/haftalık/aylık yardımcıları; gerçek doğrulanmış sonuç bağlantısı açık. |
| 22 | V18/V20 arşivleri | Kısmi | V20 gerçek kilit boş; replay ayrı; eski panel v18_reference.html olarak korundu; canlı yollar tamamlanmadı. |
| 23 | V20 panel | Kısmi | Yeni index.html denetim paneli, motor ve maç arama, pencere seçimi; tam canlı panel değil. |
| 24 | Mobil uyumluluk | Kısmi | Chromium DOM testinde 390/768/1440 piksel, taşma yok; HTTP navigasyonu engelli, gerçek cihaz/yayın açık. |
| 25 | Tek manuel Action | Kısmi | Manuel salt okunur workflow replay raporu üretir; canlı Action çalışmadı. |
| 26 | GitHub Pages | Açık | GitHub Pages yayını yapılmadı. |
| 27 | Genel kabul | Açık | 299 ana + 8 Mersin + 13 V19 = 320 birim testi, 3 yerel DOM testi; üretim kabulü yok. |

Yerel yeniden üretim: `python v20_kabul.py`, `python -m unittest discover -v`, `cd mersin_lab && python -m unittest -v test_lab`, kökte `PYTHONPATH=v19_motor python -m unittest discover -s v19_motor/tests -v`.

Not: Kesin zamanlı kayıtların farklı kaynaklarda farklı takım isimleriyle yinelenmesi mümkün; yalnız birebir normalleştirilmiş kimlikler birleştirildi. DVM tarih-only kayıtları saat uydurulmadan ayrı tutuldu. 281 adayın hiçbiri bu raporla canlı doğrulanmış sayılmaz. Yüksek çizgi seçim eşiği geçici %65; başarı iddiası değildir. Yeni kilit yardımcısı mevcut üretim motorlarına bağlı değildir. V18 referans paneli ve verileri saklandı. Yayın iş akışları pasif kalmalı.

## Yeni test sonuçları
- `python v20_replay.py --limit 60`: 60 hedef, 47 uygun (her pencere); 150 gün için 44 simülasyon seçimi, hepsi 2.5 ÜST, 34 doğru; aynı maç farklı motorlarda olabilir. Canlı başarı değildir.
- `python -m unittest discover -v`: 299; Mersin 8; V19 13.
- `node --check v20_panel.js`: başarılı. Chromium DOM testinde yerel JSON enjekte edildi, HTTP navigasyonu sistem tarafından engellendi. Bu nedenle gerçek site testi sayılmaz.
- 150/180 günlük örnekte aynı kapsama/sonuç görüldü. Geçmiş sonuçların gerçek yayın zamanları kanıtlanmadı.
- Yeni liste fonksiyonlarında UTC gün/hafta ve geçici %65 eşik kullanıldı. Yetersiz adayla hedef sayı tamamlanmış sayılmaz; Power X sıralı tekrarsız seçimdir, küresel optimum değildir.
- Eski Olympus ve Mersin matematikleri değiştirilmedi. Tüm üretim workflowları pasif.

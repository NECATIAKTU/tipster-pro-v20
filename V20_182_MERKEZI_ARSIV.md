# Aşama 182 — Merkezi arşiv
- Mobil menüde Arşiv bağlantısı merkezi arşive yönlenir. Motor, laboratuvar, ortak maç analizi ve günlük kupon sayfalarında merkezi arşiv bağlantıları var.
- Tarih filtresi UTC: bugün, dün, son 7, son 30, özel aralık veya tümü. Maç arşivinde maç başlangıcı, kupon arşivinde kupon tarihi esas alınır. Mobilde ayrıntılı filtreler açılır ve sayfalama dört kayıt gösterir.
- Kaynak/ motor/ açık gol marketi/ sonuç/ takım-lig filtreleri birlikte çalışır. Model olasılığı açık market seçimi değildir. Model kayıtları gerçek V20 tahmin başarı hesabına alınmaz.
- V20 kilitli doğru, yanlış, bekleyen ve doğrulanmamış seçimler; Mersin deneysel doğru/yanlış ve model arşivi ayrı sayaçlardır. Olympus model arşivi gerçek tahmin başarısı sayılmaz.
- Günün Bankoları, Power X ve FOR YOU kayıtları tarih ve sistem bazında tek kupon olarak açılır. Kaynak arşivde olmayan kupon yeniden üretilmez. Geçersiz, tekrarlı veya dönem dışı kayıtta grup toplamı hesaplanmaz. Gerçek sonuç için kanıtı bulunan kilit ile tam seçim/olasılık eşleşmesi aranır.
- Mevcut 181 ZIP ile: 15.480 kaynak kaydı; 1.887 farklı maç; 11.750 model kaydı; Mersin deneysel sonuç 2.293 doğru, 662 yanlış, 775 deneysel sonuç yok. Bunlar bağımsız V20 performansı veya yayımlanmış tahmin sayısı değildir.
- Doğrulanmış V20 kilit/sonuç arşivi ve üç günlük kupon arşivi boş. Bu aşama salt okunur arşiv arayüzüdür; canlı kaynağa veya arşiv yazma Action'ına bağlanmış sayılmaz.
- 9 yeni test (8 veri, 1 UI etkileşim simülasyonu), önceki 7 maç analiz testi dahil 16/16 başarılı. HTML bağımlılık/ID ve JS sözdizimi kontrolü başarılı. Gerçek cihaz ve tarayıcı görsel testleri yapılamadı.
- Eski arşiv ve laboratuvar/motor kaynak dosyaları aynen korunmuştur. Büyük Action çalıştırılmamıştır.

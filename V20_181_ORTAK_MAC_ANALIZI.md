# V20 — Aşama 181: Ortak maç analizi
- Mobil ana menüden Ortak Maç Analizi, maç araması, canlı / arşiv filtresi.
- Motorlar, yüzdelik analiz, günlük bankolar, Power X, FOR YOU, performans, laboratuvar arşivleri, TOP/paket listeleri ve canlı merkezden maç ayrıntısı bağlantıları.
- Aynı lig, aynı ev/deplasman takımları ve aynı açık saat dilimli başlama zamanı: aynı maç. Lig/takım adı benzerliğine göre eşleştirme yapılmaz; canlı kayıtlar ayrı. Kaynak kimliği çakışırsa doğrudan bağlantı çözülmez.
- Motor sonuçları kaynak etiketiyle ayrılır. Araştırma çıktısı, laboratuvar modeli, kaynak TOP seçimi, arşiv seçimi ve V20 kilitli seçim aynı kabul edilmez. Tahmini skor gösterilmez. Market olasılıkları ayrı açılır; gerçek skorlar yalnızca mevcut kaynak kayıtlarına göre gösterilir. Radar olasılık üretmez.
- Mevcut verilerle 1.906 maç grubu, 1.892 çok motorlu grup (deneysel kayıtlar dahil), 0 belirsiz kaynak kimliği. Bunlar veri kapsama istatistiğidir, yayınlanabilir tahmin veya başarı sayısı değildir.
- Node veri testleri: 7/7. HTML bağımlılık ve JS sözdizimi kontrolü tamam. Mobil tarayıcı testi için eklenen bağımsız smoke script bu ortamda Chromium çalıştırılamadığı için tamamlanamadı.
- Canlı sağlayıcı bağlı değildir. Doğrulanmış V20 kilit/sonuç kayıtları boştur. Yeni tahmin/sonuç uydurulmadı. Büyük Action çalıştırılmadı.
- Olympus, Mersin ve mevcut motor kodları / kaynak verileri değiştirilmedi. Sadece V20 panel dosyaları değişti.

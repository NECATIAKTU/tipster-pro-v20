# Aşama 2 — Yazılım ve dosya temizliği
- 256 Python dosyası AST ile, 8 JavaScript dosyası node --check ile, 319 JSON dosyası ayrıştırıcıyla kontrol edildi. Statik HTML göreli dosya bağlantılarında eksik hedef bulunmadı. Bu tarama dinamik bağlantıları ve tüm iş mantığını doğrulamaz.
- 90/150/180 günlük geçmiş test örnekleri ayrı üretiliyor; panel seçimi hem motor hem maç tablosunu değiştiriyor. Eski rapor uyumluluğu için 150 günlük examples alanı korunuyor.
- İleri tarihli günlerin performans dönemlerine karışması engellendi. Aynı gün henüz başlamamış maçlar bekleyen olarak kalabilir.
- Skorsuz 2.5+ seçim kilidi reddediliyor; verilen skor listesi kopyalanıyor. Kalıcı ve eşzamanlı kilit güvenliği sonraki aşamada.
- Üç eski test logu kaldırıldı, geçici Python dosyaları için gitignore eklendi. Eski motorlar, yedekler ve arşivler silinmedi. 13 korunan arşiv doğrulandı.
- 309 ana + 8 Mersin + 13 V19 = 330 test geçti; dört yeni regresyon testi dahil. 60 maçlık geçmiş test üç pencerede yeniden çalıştı, her birinde 47 uygun maç. Canlı üretim başarısı değildir.
- Dinamik motor bağlantıları, POWER X aday ataması, liste kilitleme politikası, kalıcı kilit, canlı veri ve tarayıcıda güncel panel etkileşimi henüz tam kabul edilmedi. Üretim kapalı.

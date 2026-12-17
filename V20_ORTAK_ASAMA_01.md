# Ortak entegrasyon — Aşama 1
- Manifest SHA-256 sabitlendi; boşaltılmış/değiştirilmiş manifest ve arşiv sembolik bağlantıları reddedilir.
- Tek çevrimdışı kabul giriş noktası: v20_acceptance_runner.py. Her adım öncesi ve sonrası depo, workflow ve arşiv denetimi; hata zinciri durdurur.
- 337 ana + 8 Mersin + 13 V19 = 358 test başarılı. Gerçek yerel kabul zinciri çıkış kodu 0; 836 yerel eşleşme. 13 arşiv doğrulandı.
- Bu koruma kabul zinciri içindir, eski betiklerin doğrudan çalıştırılmasını önlemez. Manifest ve güvenlik kodunu beraber değiştirebilen kişiye karşı imza değildir. GitHub canlı kurulumu ve üretim onayı yok. Karantina/kimlik/panel entegrasyonu sonraki aşamalarda ele alınacak.

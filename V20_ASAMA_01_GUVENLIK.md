# Aşama 1 — Sistem güvenliği
- Kaynak ZIP'ler salt okunur olarak kullanıldı; GitHub depolarına yazılmadı.
- Kaynak ZIP'lerde adı arşiv/sonuç/performans içeren 13 JSON dosyasının SHA-256 özeti V20 kopyasıyla eşleşti. Manifest eklendi, değişiklik veya eksik dosya durumunda kabul işlemi durur.
- Manuel salt okunur kabul workflow'u yalnız necatiaktu/tipster-pro-v20 deposunda çalışacak şekilde sınırlandı. Bu depo adı varsayımdır; GitHub kurulumu yapılmadı.
- Eski üretim workflow'ları pasif; güvenlik denetimi başka aktif workflow varsa durur. Bu kontrol yalnız mevcut kabul zincirine bağlıdır; gelecekteki üretim girişlerine de eklenmelidir.
- Orijinal Mersin Lab canlı durumu ve bağımsız GitHub kurulumu doğrulanmadı. Üretim onayı yok.

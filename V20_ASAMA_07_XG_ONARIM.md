# V20 Aşama 07 — xG ve güvenlik onarımı

Girdi: 908 ZIP dosyası. 3 mevcut dosya güncellendi, 3 yeni dosya eklendi.
- Üç manuel araştırma Action dosyası SHA-256 ile sabitlendi; beklenmeyen Action reddedilir.
- OpenPlay Action yalnız V20 deposunda çalışır; checkout kimlik bilgileri saklanmaz; xG ve shadow testleri eklendi.
- xG shadow karşılaştırması 1.5–6.5 ÜST için eşleştirilmiş Brier skorlarını hesaplar; varsayılan ağırlık 0.25 deneysel, üretime terfi yoktur. Yalnız doğrulanmış kanonik girdiler, dondurulmuş temel tahmin ve önceki günlere ait veri kullanılır.
- Gerçek OpenPlay verisi indirilmedi: yerel paket kaynağında openplay 0.1.0 bulunamadı. GitHub Action çalıştırılmadı. Gerçek eşleştirme, motor entegrasyonu ve saha başarısı açık.
- 540 V20 birim testi başarılı; genel unittest discover başarılı.
- V18 deposuna, Olympus/Mersin matematiklerine ve kilitli tahminlere yazılmadı.

Sonraki adım: V20 deposunda manuel V20 OpenPlay xG Research Action çalıştırıp araştırma artifact'ını denetlemek.

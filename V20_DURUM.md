# TIPSTER PRO V20 — Aşama 1 / çevrimdışı entegrasyon
Bu paket üretim sürümü değildir. Yeni, ayrı `tipster-pro-v20` deposu için hazırlanmıştır. V18 veya eski Mersin deposuna yüklemeyin.

## Doğrulananlar
- İki orijinal ZIP bütünlük testi geçti; kaynak ZIP dosyaları değiştirilmedi.
- Mersin Lab kaynakları ve verileri `mersin_lab/` altında birleşti.
- Mersin veri bağlantısı yerel V18 biçimli arşive yöneldi (4243 geçmiş kayıt, test anında 259 gelecekteki kayıt; canlı kaynak doğrulaması değildir).
- Olympus geçmiş köprüsü yerel Mersin arşivinden boş başlangıçta 4242 kayıt kabul etti, 1 reddetti.
- FOR YOU yerel Mersin arşivini okur; panel bağlantıları yerelleştirildi.
- Python derleme, Mersin 8 birim testi, FOR YOU 13 birim testi ve iki yeni YAML sözdizimi kontrolü geçti.
- Eski workflow'lar `legacy_workflows/` altında pasif. Yeni entegrasyon/yayın taslağı da pasif. Sadece manuel, salt okunur çevrimdışı test workflow'u etkin.

## Açık kabul maddeleri
- [ ] Tüm liglerin ve takım eşleşmelerinin canlı kaynak kontrolü; eksik lig raporu, kupa ve ulusal takım kapsamı.
- [ ] Veri kaynaklarının güncellik, kullanım koşulları, kota, hata ve yedekleme doğrulaması.
- [ ] Ortak veri şeması, maç kimliği, UTC başlangıç ve veri sızıntısı denetimi.
- [ ] V18 geçmiş tahmin arşivlerinin salt referans olarak ayrılması; V20 yeni kilit ve performans başlangıcı. Bu paket mevcut arşivleri taşır; V20 başarısı olarak sayılmamalı.
- [ ] Ana motor, Aslan, Olympus, Mersin, V19 ve diğer modüllerin bağımsız tahminleri ve kalibrasyonu; 90/150/180 günlük karşılaştırma.
- [ ] 1.5 kaçış kontrolü, 2.5+ ve 3.5–6.5 çizgileri, riskli durum, skor tutarlılığı, maç öncesi değişmez kilit.
- [ ] TOP5/10/20, 4/8/12/15 paketler, yıldız/fırsat/gol keşif, Power X, Mitoloji Ligi ve D/Y arşivleri.
- [ ] Tek manuel çalıştırma zinciri; Olympus üretimi, git eşzamanlılık ve arşiv güvenliği, tekrar çalıştırma, kesinti kurtarma.
- [ ] Yeni panel, mobil görünüm, tüm sayfa ve JSON bağlantıları; eski veriyi yeni tahmin olarak sunmama.
- [ ] Tam test paketi, canlı GitHub Actions ve Pages, ücretsiz kullanım kotası, gerçek sonuç takibi ve V18/V20 eş zamanlı karşılaştırma.

Üretim yayını bu maddeler bitmeden açılmamalıdır. Dosya adlarında V18 ifadelerinin bir kısmı uyumluluk için korunmuştur.

# Aşama 186 — İzole uçtan uca prova
- Sağlayıcı yalnızca sentetik test yanıtları üretir; gerçek motor fonksiyonları, bağımsız hesaplama doğrulaması, takım/maç kimlik kontrolü, kilit defteri, kupon saklama ve sonuç modülleri kullanılır.
- Yedi ana motorun ülke grubu ve iki mevcut ortak motor için seçim/sonuç zinciri sınanır. MATRIX X, ZEUS X ve ATHENA X'in ülkeleri mevcut geçmiş inceleme izin listesinde yoktur; hesaplama çıktısı üretilse bile bu aşamada onlar için kilitli seçim başarısı iddia edilmez.
- Sentetik kilit, skor ve kuponlar yalnızca geçici dizine yazılır; rapor sadece adetleri içerir. Gerçek tarihî arşivlerin üzerine yazılmaz.
- Test, fiziksel telefon tarayıcısı izlemesi değil, panelin gerçek JavaScript veri sözleşmelerinin Node üzerinden kontrolüdür.
- Çalıştırma: `python v20_e2e186.py --report` ve `node --test test_v20_*.js`. Büyük Action içinde de aynı kontroller yer alır.
- Gerçek canlı kaynak doğrulaması, güncel fixtür makbuzu ve yayın izni halen gerekli; hiçbir canlı tahmin veya başarı oranı garanti edilmez.

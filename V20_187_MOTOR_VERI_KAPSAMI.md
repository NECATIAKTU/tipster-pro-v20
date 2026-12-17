# Aşama 187 — Motor veri kapsamı
- 21 mevcut katalog/arşiv lig kodu, yalnızca doğrulama ve inceleme hattına eklenmiştir. MATRIX X 5, ZEUS X 9, ATHENA X 7.
- Varsayılan 10 liglik ağ, Mersin Lab veri çekme kapsamı, motor sahipliği ve matematik değişmedi. Önceki 21 izinli inceleme ligine 21 aday eklendi; 42 inceleme rotası. Bu, canlı veri bağlantılarının tamamının çalıştığı anlamına gelmez.
- Büyük Action: `owner_review_scope` boşsa eski kapsam geçerli; `matrix`, `zeus`, `athena`, `all` veya listedeki tek lig kodu yazılabilir. Seçilen kapsam için `fixture_staging` ve `history_staging` açılır. Uygun önkoşullarla `current_offline_execution` ve `fixture_binding_rehearsal` açılabilir; `expanded_leagues` kapalı kalır. Bir kaynak başarısız olursa yalnız o seçilen kapsamı uygun tek lig koduyla tekrar dene. Raporlar üretim yetkisi vermez.
- Önceki geçmiş korunur; kod, takım, saat, kimlik, sonuç, arşiv, yeniden hesaplama ve yayın engeli kontrolleri devam eder.
- Prova: `python v20_e2e187.py --report` ile sentetik kaynak üzerinden tüm 21 rota aktarımı ve 10 ana motorun hesaplama → geçici kayıt → kupon → sonuç → panel zinciri. Sentetik skorlar gerçek arşivlere yazılmaz.

- Geçmiş sonuçların tarih aralığı isteği başarısızsa günlük sorgu alternatifi devreye girer; tüm günler, doğru lig ve tarih doğrulanmadan aktarım yapılmaz. İsteğe bağlı gerçek kaynak sayım denemesi: `python v20_owner_probe187.py` (örnek üç lig), `--owner-review matrix` veya tek kod. Gerçek deneme sadece adetleri kaydeder.

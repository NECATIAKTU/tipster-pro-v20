# Aşama 188 — Günlük kaynak ve kimlik onarımı
- 21 hedef ligde gerçek, salt okunur günlük örnek denetimi. İlk tarama tarihi, hafta sonu ve son mevcut arşiv günü örneklenir; tam yedi günlük veri kapsamı iddia edilmez.
- ESPN özetinde gerçek header.league.slug biçimi ile önceki header.leagues[].slug biçimi desteklenir. İki alan çelişirse, tam lig/maç/takım/saat kimliği uyuşmazsa reddedilir.
- Gerçek sağlayıcı STATUS_FULL_TIME, completed:true, normal süre biçimini de kullanır. Eski STATUS_FINAL korunur. Uzatma, penaltı, iptal, yarıda kalma veya normal süre dışında sonuç kabul edilmez.
- ESPN günlük sorgu takvimi için gerçek 3 çapraz tarih örneğine dayalı America/New_York kuralı eklendi. Sorgu günleri zaman dilimine göre seçilir; maçların UTC başlangıç saati aynen korunur. Bir günlük kaynak hatası tamamlanmış pencere gibi kabul edilmez.
- Gerçek skorlar veya fikstürler bu denetimde ana veri bankasına, kilit defterine, kupon arşivlerine yazılmaz. Yalnızca rapor sayımları ve doğrulama durumları saklanır.
- Tekrar: python v20_daily_source188.py (istersen --owner-review matrix veya bir lig kodu). Özet tekrar kontrolü --recheck, geçmiş ve önceki tarih arızaları --history-recheck. Bu üç işlem salt okunur denetimdir. Önceden oluşturulmuş raporu yenilemeden önce kopyasını saklayın.
- V18, Olympus ve Mersin motorları, arşivleri, ülke sahipliği ve matematikleri değişmedi. Bu aşama yayın izni vermez.

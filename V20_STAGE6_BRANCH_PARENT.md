# Kalıcı veri dalı: hesaplama sürümü sabitleme

Restore adımı okunan Git commit kimliğini iş çıktısı olarak persist-state işine aktarır. Bootstrap dışındaki CLI yayın işlemi bu kimliği zorunlu tutar. Dal hesaplama başladıktan sonra değişmişse yazma reddedilir; Git force-with-lease son yazma yarışını ayrıca engeller. Testte yanlış parent reddedilmiş ve uzak dal değişmemiştir. 15 hedefli test geçti; 13 eski arşiv doğrulandı. GitHub canlı çalışması ve genel regresyon bu turda yapılmadı. Canlı yayın kapalıdır.

# Gerçek GIS veri çalışması — 8 Aralık 2026

Bu belge, Berre'nin gönderdiği *orijinal* belediye ve AFAD dosyalarının yerel analizinin bulgularını kaydeder. **Orijinal AFAD Excel bu açık depoya yüklenmemiştir. Üsküdar belediyesinin GeoJSON'u ULASAV lisansı ve kaynak atfıyla, ayrıca hesaplanmış nüfus yoğunluğu CSV'si bu depoda paylaşıldı.** Özel çalışma çıktıları öğrenciye yerel paket olarak verilmiştir.

## Üsküdar (belediye GeoJSON + nüfus CSV)
- 33 mahalle poligonu, tamamı geçerli ve boş olmayan geometri.
- 33 mahalle adı ve kimlik numarası benzersiz.
- Üsküdar Belediyesi GeoJSON'daki 33 nüfus değeri ile belediyenin ayrı `mahalle_nufus.csv` dosyasındaki 33 kayıt **birebir eşleşti**. Toplam: **514.294**.
- Belediyenin kaynak listesi, mahalle GeoJSON nüfus alanları için **TÜİK 2025** ifadesini kullanıyor: https://acikveri.uskudar.bel.tr/dataset .
- `YUZOLCUM_km2` alanı, EPSG:5254 (TUREF / TM30) alan hesabıyla yüksek doğrulukta uyuşuyor. Nüfus yoğunluğu `NUFUS_MIKTARI / YUZOLCUM_km2` yöntemiyle **kişi/km²** olarak yeniden hesaplandı.
- Kaynaktaki `NUFUS_YOGUNLUGU_m2` alanının ölçeği / birimi belirsiz: örnek Ahmediye'de değer yaklaşık 36,31 iken nüfus/alan sonucu yaklaşık 36.310 kişi/km². Bu alan doğrudan yeniden etiketlenmedi.
- **Yedi komşu poligon çiftinde 1 m² üzerinde örtüşme bulundu** (iki büyük örnekte yaklaşık 1.178 m² ve 1.209 m²). Kaynak geometrisini otomatik düzeltmedik: QGIS ve belediye ile kontrol edilmeli.
- **Kaynak**: Üsküdar Belediyesi, https://acikveri.uskudar.bel.tr/dataset/uskudar-mahalle-bilgi-hairtasi ve https://acikveri.uskudar.bel.tr/dataset/uskudar-da-mahalle-nufuslari . Lisans: Üsküdar Açık Veri Lisansı (ULASAV); tam yeniden yayımlama koşulları doğrulanmadan kaynak dosyaların tamamı bu açık depoda çoğaltılmadı.

## AFAD TDTH (öğrencinin kendi Excel indirmesi)
- `TDTH_PARAMETRE_VERILERI.xlsx`: 14.036 koordinat satırı, Türkiye ölçekli 0,1° enlem/boylam noktaları. Değerlerin tanımları Excel'deki üçüncü satırdan alınmıştır: `Boylam`, `Enlem`, PGA için 50 yılda aşılma olasılıkları %2, %10, %50, %68 vb.
- DD-2 ile ilişkilendirilen `PGA / 50 yılda %10 aşılma` sütunu kullanılarak **yalnızca özel yerel araştırma** için Üsküdar'daki mahallelerin iç temsil noktalarına en yakın resmî kaynak ızgara düğümü belirlendi; başka PGA değeri uydurulmadı.
- Önemli sonuç: **33 mahallenin 33'ü de aynı AFAD ızgara düğümüne** (29,05 boylam; 41,05 enlem; 0,33198151 g) bağlanıyor. Temsil noktası–ızgara düğümü mesafesi yaklaşık **0,642–5,646 km**.
- **Bu yöntemin mahalleler arasında deprem tehlikesi farklılığı gösterme kapasitesi yok.** 0,33198151 g değerini 33 mahalle için “AFAD'ın o mahalleye özel resmî PGA ölçümü” diye sunmak yanlış olur. Seçili bir ekranda görülen farklı PGA değeri, Excel'deki bu ızgara düğümüyle doğrudan karşılaştırılmamalıdır.
- Yüksek doğruluklu mahalle tehlikesi için AFAD'dan koordinat bazlı özgün değerlerin uygun yöntemle alınması veya lisans/izin doğrulanmış resmi daha ayrıntılı katman gerekir. Bu olmadıkça **mahallenin deprem risk sıralaması üretilmeyecek**.
- AFAD kullanım uyarısı: https://tdth.afad.gov.tr/TDTH/loginControl.xhtml ; veri dağıtımı/yeniden yayımlanması için koşullar doğrulanmalı, yazılı izin gerekliliği dikkate alınmalı.

## Kadıköy
- Belediyenin `mahalle_sinir.shp` dosyasında **21 poligon** var, ancak yanında `.dbf`, `.shx`, `.prj` olmadığı için isim/id ve orijinal CRS kesinleştirilemiyor. Koordinatları görüp CRS tahmin etmek **resmî doğrulama yerine geçmez**.
- Kadıköy 2025 mahalle nüfusu dosyasında 21 mahalle var; **6** satırda erkek + kadın nüfusu resmî `Toplam` hücresine eşit değil. Hatalar geçmiş `dataset_intake_audit_2026-12-08.md` belgesinde listelendi. **Toplam satırı çapraz kontrolü:** 21 mahallede erkek toplamı **205.924** (kaynak TOPLAM satırında **205.934**, fark −10); kadın toplamı **245.167** (kaynak TOPLAM **252.639**, fark −7.472); mahallelerin "Toplam" sütunu toplamı **458.573** (kaynak genel toplamıyla eşit). Bu tutarsızlıklar nedeniyle erkek/kadın dağılımı doğrulanmadan kullanılmamalıdır. Ham veriler değiştirilmedi.
- Belediye veri setleri: https://acikveri.kadikoy.bel.tr/tr/dataset/kadikoy-ilcesindeki-mahalle-sinirlari ve https://acikveri.kadikoy.bel.tr/tr/dataset/mahalle-nufuslarinin-cinsiyete-gore-dagilimi ; CC BY 4.0 atıf koşulları belirtiliyor.

## Sıradaki bağımlılıklar
1. Kadıköy poligonları için güvenilir **resmî mahalle adları + EPSG/CRS** içeren tam dosya/servis; 2025 nüfus değerlerinin yayıncı doğrulaması.
2. İki ilçe için aynı döneme ait **resmî bina, yol ve acil durum tesisi verisi** veya OSM kaynaklı eksikliği açıkça belirtilen yardımcı katmanlar.
3. AFAD'ın izin koşulları karşılanmış yüksek mekânsal çözünürlüklü değerleri veya mevcut ızgaranın genel tehlike düzeyine ilişkin kısıtlı kullanımı; **riski veya bina dayanıklılığını taklit eden keyfî puanlama yapılmamalı**.
4. Tuba ile stabil `ilce + mahalle_kimlik_no` anahtarına dayalı çıktı şeması mutabakatı. Ceren'e bu kısıtları belirten harita katmanı aktarımı.

**Ne yapılmadı?** Test edilmemiş bina yoğunluğu/erişilebilirlik ve “0–100 deprem risk puanı” türetilmedi; gerçek afet hasarı veya bina çökme tahmini yoktur.

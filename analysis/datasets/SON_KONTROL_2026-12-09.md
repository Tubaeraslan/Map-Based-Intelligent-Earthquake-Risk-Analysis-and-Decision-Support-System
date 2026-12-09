# BERRE — GIS son teslim kontrolü (2026-12-09)

## Kontrol edilen gerçek çıktılar
- **Kadıköy 21 + Üsküdar 33 = 54 mahalle**. 54 benzersiz mahalle ID.
- **2025 nüfus toplamı 972.867** (Kadıköy 458.573; Üsküdar 514.294).
- **46.837** benzersiz mahalleye atanmış OpenStreetMap bina izi: eksik veya hatalı haritalanmış binalar olabilir, resmî tam envanter değildir.
- **53/54 mahallede** OSM yönlü araç yol ağına göre en yakın hastane/itfaiye **yaklaşık yol mesafesi** mevcut. **Üsküdar Selimiye** için null; sahte sıfır verilmedi.
- **Kadıköy Belediyesi/İBB sağlık tesisleri**: orijinal 2.188 kayıttan hastane kategorisinde koordinatlı 32 kayıt; acil servis açık/kapalı durumu doğrulanmadı.
- **15 sentetik Python unit testi** çalışma ortamında başarılı (9 Aralık 2026). Testler kamuya ait ham veriyi doğrulamaz, matematik ve hata guardrail kurallarını kontrol eder.

### GitHub'da backend'e doğrudan verilecekler
- [54 mahalle bina yoğunluğu ve yaklaşık erişim CSV](mahalle_54_2026_osm_building_and_access_VERIFIED.csv)
- [54 mahalle kimlik/nüfus CSV](mahalle_population_54_handoff.csv)
- [Kadıköy 21 gerçek OSM mahalle poligonu](kadikoy_21_mahalle_osm_tuik_2026.geojson)
- [Üsküdar 33 gerçek belediye poligonu](uskudar_mahalle_bilgi_original.geojson)
- [Son kaynak/method ve entegrasyon açıklaması](REAL_DATA_DELIVERY_2026-12-09.md)
- [Bütün analiz ve test kodları](../README.md)

Öğrenciye ayrıca **Excel XLSX ve tek arşivde tüm özgün araştırma kaynakları** kullanıcıya indirme bağlantısı olarak verildi. Orijinal AFAD Excel yeniden dağıtım koşulları nedeniyle herkese açık GitHub depoya yüklenmedi.

## Bilimsel ve dış veri kaynaklarına bağlı kalan işler (uydurulmadı)
1. **AFAD'ın mahalleye özgü doğrulanmış PGA ve/veya deprem tehlikesi değerleri**: Ulusal 0.1° Excel ızgarası mahalleler arası gerçek ayrımı sağlamıyor. Yeni özgün AFAD veri/izin olmadan resmî mahalle risk skoru yok.
2. **Bina depreme dayanıklılığı**: OSM bina poligonundan bina yaşı, taşıyıcı sistem, malzeme veya göçme olasılığı hesaplanamaz. Resmî yapısal veri gerekir.
3. **Gerçek acil müdahale süresi**: OSM yol mesafesi =/= ambulans/itfaiye gerçek süresi; ulaşım giriş kapısı, trafik, güzergâh kapanması doğrulanmalı.
4. **Coğrafi sınırların resmiyeti / geometri QA**: Kadıköy belediye SHP'nin .shx/.dbf/.prj ekleri eksik olduğundan **OSM alternatifi** kullanıldı. Üsküdar poligonlarında küçük örtüşmeler var; kaynak korunmuş. Kadıköy kadın/erkek 2025 nüfus sütunlarındaki 6 tutarsızlık için yalnız toplam nüfus kullanıldı.
5. **Ekip entegrasyonu**: Tuba'nın PostgreSQL/PostGIS/FastAPI veritabanı ve Ceren'in React/Leaflet arayüzü üzerinde uçtan uca import/API/map testi henüz bu GIS tesliminin bir parçası değil.

**İstenen mevcut GIS hazırlığı kullanıcıdan yeni dosya beklemiyor.** Liste 1–4 dış veri veya resmî doğrulamaya, 5 ekip koduna bağlı. Tamamlanmadan 0–100 resmî 'deprem risk' raporu üretilmemeli.

PR: https://github.com/Tubaeraslan/Map-Based-Intelligent-Earthquake-Risk-Analysis-and-Decision-Support-System/pull/1

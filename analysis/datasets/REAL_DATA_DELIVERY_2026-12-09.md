# Berre — Son gerçek GIS veri teslimi / 9 Aralık 2026

**Tuba backend / Ceren frontend için kullanılması gereken dosya:**
`analysis/datasets/mahalle_54_2026_osm_building_and_access_PARTIAL.csv`

**Önemli:** Bu dosyanın başlığındaki PARTIAL sözcüğünü kaldırmayın; Kadıköy yol ağı hesabı ve mahalle düzeyi AFAD tehlike değerleri henüz tamamlanmadı. Eksik metrikler **boş** bırakılmıştır, sıfır değildir.

## 1. Gerçekten tamamlanan ve GitHub'da bulunan veriler

| Katman | Ölçülen kapsam | Kaynak ve tarih | Dosya |
|---|---|---|---|
| Kadıköy mahalle poligonları | 21 mahalle | © OSM / Topografya v2026.12.0, 1 Aralık 2026 | `kadikoy_21_mahalle_osm_tuik_2026.geojson` |
| Üsküdar mahalle poligonları | 33 mahalle | Üsküdar Belediyesi / ULASAV | `uskudar_mahalle_bilgi_original.geojson` |
| TÜİK/Belediye nüfusları | 54 mahalle, toplam **972.867 kişi** | 2025 | `mahalle_population_54_handoff.csv` |
| Kadıköy OSM bina izi sayımı | kaynakta **20.120** poligon, **20.113** mahalleye tekil atanabilen | OSM, 9 Aralık 2026 | `kadikoy_2026_osm_building_density.csv` |
| Üsküdar OSM bina izi sayımı | kaynakta **26.730** poligon, **26.724** mahalleye tekil atanabilen | OSM, 9 Aralık 2026 | `uskudar_2026_osm_building_and_access.csv` |
| Üsküdar yol ağı erişimi | 33 mahallenin **32'sinde** hastane ve itfaiye için sürüş yolu **mesafe vekili** | OSM drive network, 9 Aralık 2026 | `uskudar_2026_osm_building_and_access.csv` |
| Kadıköy resmî sağlık tesisleri | 2.188 kaynak kaydından filtrelenmiş **32 coğrafi koordinatlı hastane kaydı** | Kadıköy Belediyesi; 11 Nisan 2025; CC BY 4.0 | `official_healthcare/kadikoy_official_hospitals.geojson` |
| İBB itfaiye istasyonları | **4 resmî adres**, bunların **3'ü** OSM POI koordinatıyla eşleşti; bir adres belirsiz | İBB resmî adres + OSM Nominatim yardımcı kaynak | `ibb_fire_stations_4_osm_geocode_QA.csv` |

Kadıköy için **7**, Üsküdar için **6** OSM bina izi mevcut mahalle poligonlarına atanamadı; bunları bir mahalleye zorla eklemedik. Kadıköy poligonları belediyenin eksik SHP'sinden değil, **OSM kaynaklı alternatif sınır katmanından** elde edildi. Üsküdar poligonlarında önceki kontrollerde 7 küçük sınır örtüşmesi görülmüştü.

## 2. Açık kaynaklı büyük coğrafi dosyalar (GitHub Actions ZIP)

Ham OSM geometrileri büyük olduğu için `analysis/datasets` içine yerleştirilmedi; çalışma akışının **Artifacts** bölümündedir:

- **Üsküdar OSM** (26.730 bina poligonu, 46.540 drivable yönlü yol kenarı, 18.961 yol düğümü, 91 hastane ögesi, 12 itfaiye ögesi): https://github.com/Tubaeraslan/Map-Based-Intelligent-Earthquake-Risk-Analysis-and-Decision-Support-System/actions/runs/48293250412
- **Kadıköy OSM** (20.120 bina poligonu, 82 hastane ögesi, 6 itfaiye ögesi; o ilk sorguda yol ağı 502 hatası verdi): https://github.com/Tubaeraslan/Map-Based-Intelligent-Earthquake-Risk-Analysis-and-Decision-Support-System/actions/runs/48293504628
- **Kadıköy resmî sağlık CSV / hastane GeoJSON**: https://github.com/Tubaeraslan/Map-Based-Intelligent-Earthquake-Risk-Analysis-and-Decision-Support-System/actions/runs/48294052106
- **Kadıköy yol grafı tekrar denemesi**: `.github/workflows/berre-kadikoy-road-retry.yml` (sonuç başarılı olmadan erişim verisi 'tamamlandı' sayılmaz).

Kaynaklar: © OpenStreetMap contributors, ODbL 1.0, otomatik sorgu 9 Aralık 2026; Kadıköy Belediyesi ve İBB kaynakları kendi lisans koşullarına tabidir. Artifakt dosyalarının süreli saklandığı unutulmamalıdır.

## 3. Backend alanları

Birincil teslim tablosu 54 mahallede şu alanları içerir: `id`, `ilce`, `mahalle_adi`, `nufus_2025`, `area_km2_geometry`, `people_per_km2_geometry`, `osm_building_count_unique`, `osm_buildings_per_km2`, `hospital_road_proxy_km`, `fire_station_road_proxy_km`, `road_status`, `building_data_source`, `geometry_source`, `afad_hazard_status`.

- `road_status=distance_computed` yalnızca drivable ağ üzerinden yaklaşık **mesafe** hesabı yapıldığında verilir. **Zaman veya cankurtaran/itfaiye gerçek müdahale süresi değildir.**
- `road_status=not_available_kadikoy_network_pending` hiçbir yol mesafesi raporlanmadığını gösterir.
- `road_status=not_reachable_or_snap_limit` Üsküdar'da kaynağa bağlı yol grafı / snapping sınırlılığını ifade eder.
- `afad_hazard_status=not_computed_official_mahalle_level`: mahalle bazında AFAD parametresi **yoktur**; bu alanın boşluğu gizlenmemelidir.

PostGIS alan geometrisini hazırlamak için `python analysis/prepare_backend_mahalle.py --out data/processed` (local-only birleşik 54 mahalle GeoJSON/CSV üretir).

## 4. Bilimsel sınırlar ve nihai olarak eksik kalanlar

1. **Kadıköy araç-yol ağı sonuçları** ancak indirildiğinde hastane/itfaiye yol mesafesi hesaplanabilir.
2. **AFAD TDTH** özgün Excel'i 14.036 ulusal ızgara noktası içerir. Üsküdar'ın 33 mahalle temsil noktası aynı kaba PGA düğümüne düşüyor; bundan mahalleler arası tehlike / yıkılma / risk sırası **hesaplanamaz**. Orijinal AFAD Excel kamuya açık GitHub'a yüklenmedi (paylaşım izni kontrolü gerekir).
3. **Bina yaşı, kat sayısı, mühendislik durumu** için 2026 resmi bina bazlı veri sağlanmadı. Tarihî İBB 2016–2017 verisi 2026 mevcut durum yerine kullanılamaz; veri portalı bağlantısına erişim zaman aşımına uğradı.
4. **İtfaiye istasyonu yerleşkesi / hastane acil kapısı** doğrulanmış araç girişi yoktur. Nominatim kaynaklı üç itfaiye koordinatı İBB'nin resmî koordinatı olarak gösterilmeyecek.
5. Nihai **0–100 göreli mahalle öncelik endeksi** üretmeye gerek duyulursa bütün girdiler, kaynak doğrulaması ve bilimsel gerekçeli ağırlıklar gerekir. Eksik veri uydurulmayacak; `relative_priority_score_guarded.py` bu durumda hesaplamayı reddeder.

## 5. Yazılım testleri

Bu dosyalarla gerçekleştirilen **15 sentetik Python birim testi başarılı**; gerçek Üsküdar 33 mahalle için OSM geometrisi, yönlü yol grafı ve nüfus yoğunluğu ile çıktı da elde edildi. Bununla birlikte Tuba'nın veritabanına aktarımı / Ceren'in frontend bağlantıları henüz uçtan uca test edilmedi.

**Ana PR:** https://github.com/Tubaeraslan/Map-Based-Intelligent-Earthquake-Risk-Analysis-and-Decision-Support-System/pull/1 (taslak, `main`e birleştirilmemiş).

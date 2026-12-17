# Berre — GIS veri teslimi (9 Aralık 2026, son durum)

**Tuba'nın backend'e alacağı birincil veri:** `analysis/datasets/mahalle_54_2026_osm_building_and_access_VERIFIED.csv`.

Bu, yalnızca **gerçek veri kaynaklarından hesaplanmış mahalle göstergeleridir**; AFAD'ın resmî mahalle risk raporu değildir. Başlıktaki VERIFIED, orijinal veriye dayalı hesaplamalar ve kaynak/doğrulama kontrolleri anlamındadır; bina dayanıklılığı veya acil müdahale zamanı onayı anlamına gelmez.

## Mevcut çıktılar

| Çıktı | Kadıköy | Üsküdar | Kaynak |
|---|---:|---:|---|
| Mahalle sınırları | 21 OSM/Topografya poligonu | 33 belediye poligonu | 2026-12-01 Topografya/OSM; Üsküdar Belediyesi ULASAV |
| 2025 nüfus kayıtları | 458.573 | 514.294 | Kadıköy/Üsküdar Belediye + TÜİK ADNKS |
| Tekil mahalleye atanan OSM bina izi | 20.113 | 26.724 | OSM, 2026-12-09 |
| Atanamayan bina izi | 7 | 6 | OSM/mahalle geometrisi karşılaştırması |
| Gerçek araç-yol ağından hesaplanan mesafe vekili | 21/21 | 32/33 | OSMnx OSM drive network, 2026-12-09 |

**TOPLAM:** 54 mahalle, 972.867 kişi, 46.837 tekil mahalleye atanmış OSM bina izi, **53/54** mahalle için yaklaşık hastane/itfaiye yol mesafesi. **Üsküdar Selimiye Mah.** mahalle temsil noktasından yönlü grafikte uygun bağlantı bulunamadığı/snap limiti aşıldığı için her iki mesafe alanı boş bırakılmıştır. Bu bir sıfır uzaklık veya gerçekten erişimin imkânsız olduğunun kanıtı değildir.

Yol mesafesi hesabı: mahalle çokgeni **iç temsil noktası** ve OSM hastane/itfaiye ögesi temsili koordinatları, yol grafında yakın düğümlere (maksimum 1 km snap) bağlanır. Yönlü sürüş yolu grafında en kısa **mesafe** hesaplanır. Gerçek sevk/sürüş süresi, hastane acil servis kullanılabilirliği, kapalı sokak, ambulans istasyonu ve itfaiye garaj girişi doğrulanmış değildir.

**Çok önemli:** `mahalle_54_2026_osm_building_and_access_VERIFIED.csv` içindeki `afad_hazard_status` alanı her mahallede resmi mahalle tehlike değeri hesaplanamadığını belirtir. **Hiçbir AFAD PGA değeri, deprem risk puanı veya bina hasar tahmini uydurulmamıştır.**

## Doğrudan GitHub kaynakları

- `analysis/datasets/kadikoy_21_mahalle_osm_tuik_2026.geojson`: 21 Kadıköy gerçek OSM poligonu; resmî Kadıköy Belediyesi SHP değildir.
- `analysis/datasets/uskudar_mahalle_bilgi_original.geojson`: 33 Üsküdar Belediyesi poligonu.
- `analysis/datasets/mahalle_population_54_handoff.csv`: 54 nüfus kaydı, birincil anahtar ilçe + kaynak_kodu, kod sistemleri farklıdır.
- `analysis/datasets/kadikoy_2026_osm_building_and_access.csv`: Kadıköy 21 yoğunluk + OSM yol mesafesi.
- `analysis/datasets/uskudar_2026_osm_building_and_access.csv`: Üsküdar 33 yoğunluk + OSM yol mesafesi.
- `analysis/datasets/mahalle_54_2026_osm_building_and_access_VERIFIED.csv`: Tuba'nın 54 satırlı birleşik tablosu.
- `analysis/datasets/official_healthcare/kadikoy_official_hospitals.geojson`: 2025 Kadıköy belediye CSV'sinden **32 kategori etiketi hastane** kaydı, gerçek enlem/boylam.
- `analysis/datasets/official_healthcare/kadikoy_saglik_tesisleri_original_2025.csv`: 2.188 kaynak satırlı orijinal resmî sağlık kuruluşu CSV; veteriner, poliklinik ve diğer kategorileri filtrelemeden hastane saymayın.
- `analysis/datasets/ibb_itfaiye_resmi_adresler_kadikoy_uskudar.csv`: 4 İBB istasyon adı/adresi.
- `analysis/datasets/ibb_fire_stations_4_osm_geocode_QA.csv`: resmî adreslerin 3'ü OSM istasyon ögesiyle tekil eşleşti, 1'i belirsiz. Bu **İBB resmî koordinatı değildir**.

## Ham OSM veri dosyalarının GitHub Actions ZIP bağlantıları

Github'da `Actions` → ilgili çalışmanın `Artifacts` bölümünde coğrafi GeoJSON dosyaları (boyutları GitHub'a doğrudan koymak için büyük) bulunur. Kullanıcıya verilen özel ZIP'te de bulunmaktadır.

- **Üsküdar**: https://github.com/Tubaeraslan/Map-Based-Intelligent-Earthquake-Risk-Analysis-and-Decision-Support-System/actions/runs/48293250412 (26.730 bina, 18.961 araç-yol düğümü, 46.540 yönlü yol kenarı, 91 OSM hastane, 12 OSM itfaiye).
- **Kadıköy bina/hastane/itfaiye**: https://github.com/Tubaeraslan/Map-Based-Intelligent-Earthquake-Risk-Analysis-and-Decision-Support-System/actions/runs/48293504628 (20.120 bina, 82 OSM hastane, 6 OSM itfaiye).
- **Kadıköy gerçek yol ağı**: https://github.com/Tubaeraslan/Map-Based-Intelligent-Earthquake-Risk-Analysis-and-Decision-Support-System/actions/runs/48295095957 (**8.507 düğüm, 20.382 yönlü yol kenarı**, OSMnx, 2 km buffer, Overpass failover `overpass.kumi.systems`).
- Kadıköy resmî sağlık indirme https://github.com/Tubaeraslan/Map-Based-Intelligent-Earthquake-Risk-Analysis-and-Decision-Support-System/actions/runs/48294052106 .

## Kodların yeniden çalıştırılması

```bash
python -m pip install -r analysis/requirements.txt
python -m pytest analysis/tests -q

# Kaynaktaki mahalle poligonlarını/nüfusu yerel birleştirmek:
python analysis/prepare_backend_mahalle.py --out data/processed

# OSM kaynağından sıfırdan bina/sağlık/itfaiye ve yol grafı çekmek:
python analysis/download_osm_by_actual_boundaries.py --district all
# Kadıköy yolu ilk Overpass servisinde meşgul olursa:
python analysis/download_kadikoy_roads_retry.py
```

`analysis/compute_osm_access_and_density.py` ile orijinal OSM GeoJSON bina/yol düğüm/yol kenarı ve hastane/itfaiye kaynaklarından sayım ve mesafe yeniden hesaplanabilir. Kod yalnızca özgün kaynakları işler, eksik veya belirsiz mesafeleri uydurmaz.

## Backend API ve arayüz için veri şeması

`id` (ilçe:mahalle_kodu), `ilce`, `mahalle_adi`, `nufus_2025`, `area_km2_geometry`, `people_per_km2_geometry`, `osm_building_count_unique`, `osm_buildings_per_km2`, `hospital_road_proxy_km`, `fire_station_road_proxy_km`, `road_status`, `building_data_source`, `geometry_source`, `afad_hazard_status`.

PostGIS için anahtar `id` veya benzersiz `(ilce, mahalle_kodu)`. Tuba ayrı dosyadan `analysis/prepare_backend_mahalle.py` ile yerel 54 geometrili GeoJSON oluşturabilir. Üsküdar'ın bir geometrisi MultiPolygon'dur; PostGIS'te `ST_Multi` kullanın. Ceren kart başlığında "Yaklaşık OSM sürüş yolu mesafesi (km)" ve "OSM bina izi/km²" ifadelerini kullansın.

## Tamamlanması mümkün olmayan, kaynak/otorite onayı isteyen noktalar

1. **AFAD mahalle tehlike değerleri**: kullanıcıdan gelen orijinal AFAD TDTH Excel (14.036 koordinat, yaklaşık 0,1° ızgara) Üsküdar 33 mahalle için aynı en yakın PGA noktası veriyor. İki ilçeye güvenilir, mahalle ölçekli resmî tehlike/risk puanı vermek için AFAD'ın onaylı daha ayrıntılı konum bazlı çıktısı veya yeterli çözünürlüklü, izinli katmanı gerekir. Bu veri **GitHub'a yüklenmemiştir**.
2. **Gerçek bina kırılganlığı**: bina yaşı, kat sayısı, taşıyıcı sistem ve mühendislik güvenliği hakkında doğrulanmış kayıt yok. OSM bina sayısı binanın hasar olasılığı değildir.
3. **Hastane/itfaiye gerçek müdahale süresi**: sağlık tesislerinin acil servis/kabul durumu ve tesis girişleri ile trafik/erişim uygunluğu doğrulanmadı. Çıktılar yalnızca en kısa OSM yol ağı **mesafe vekilidir**.
4. **Kadıköy belediye orijinal SHP**: eksik .dbf/.shx/.prj yayımlanmadığından yerine alternatif **OSM** kaynak gösterilerek kullanıldı; Kadıköy 2025 cinsiyet sütunlarında altı aritmetik tutarsızlık sürüyor (toplam nüfuslar OSM/TÜİK ile eşleşti).
5. **Üsküdar Selimiye**: OSM yönlü graf veya düğüme bağlama kısıtından ötürü hastane/itfaiye uzaklıkları boş. Geometri poligonlarında önceki kontrollerde 7 küçük örtüşme var.

**Doğrulanmış öncelik puanlama yolu:** `analysis/relative_priority_score_guarded.py` ancak tüm 54 mahallenin özgün, doğrulanmış AFAD mahalle girdileri, diğer ölçütler ve yazılı gerekçeli ağırlıklar verilirse 0–100 göreli alan önceliği hesaplar; yokken skor üretmez. Arayüzdeki deneysel endeks bu korumalı analizden ayrıdır; mevcut senaryo, yoğunluk ve yol mesafesi proxy'lerini kullanır, AFAD verisi içermez, eksik Selimiye değerlerini doldurmaz ve deprem risk skoru değildir. Ayrıntı: `docs/relative-priority-index.md`.

İBB'nin 2016–17 tarihli yapı verisine erişim GitHub Actions'da da `data.ibb.gov.tr` bağlantı zaman aşımı verdi; güncel bina güvenliği envanteri diye kullanılmadı.

## Kaynak ve lisans atıfları
- © OpenStreetMap contributors, ODbL 1.0 (OSM 9 Aralık 2026) https://www.openstreetmap.org/copyright
- Topografya v2026.12.0, OSM/Kadıköy: https://github.com/topografya/veri/tree/yayin/mahalle/34
- Kadıköy Belediyesi 2025 nüfus, CC BY 4.0: https://acikveri.kadikoy.bel.tr/tr/dataset/mahalle-nufuslarinin-cinsiyete-gore-dagilimi
- Kadıköy Belediyesi sağlık tesisleri 2025, CC BY 4.0: https://acikveri.kadikoy.bel.tr/tr/dataset/kadikoy-ilcesi-saglik-kurum-ve-kuruluslarina-iliskin-bilgiler
- Üsküdar Belediyesi GeoJSON, ULASAV: https://acikveri.uskudar.bel.tr/dataset/uskudar-mahalle-bilgi-hairtasi
- İstanbul İtfaiyesi resmi istasyon listesi: https://itfaiye.ibb.gov.tr/m/tr/istasyonlar.html
- AFAD TDTH haritası: https://tdth.afad.gov.tr/

**Takım PR:** https://github.com/Tubaeraslan/Map-Based-Intelligent-Earthquake-Risk-Analysis-and-Decision-Support-System/pull/1 — taslak; `main`e birleştirilmedi.


## YENİ 54 mahalle deprem senaryo hasar/kayıp katmanı — 2026-12-09
- İBB–Kandilli **2019 Mw=7,5 gece senaryosu** verileri **54 mahallede** hazır. CSV: `analysis/datasets/ibb_mw75_54_mahalle_senaryo_2019_public_mirror_crosschecked.csv`.
- **İBB resmî çalışma, AFAD-RED resmî sonucu değildir.** Kamuya açık İBB veri setini yeniden yayımlayan üçüncü taraf kopyasından `(ilce, UAVT kodu)` üzerinden 54/54 doğrulanarak oluşturuldu; Üsküdar İBB kitapçığı 146 çok ağır + 493 ağır hasar toplamıyla çapraz doğrulandı.
- Kaynak/tarih ve yöntemi açıklayan belge: `analysis/datasets/AFAD_VE_IBB_MAHALLE_SENARYO_2026-12-09.md`.
- Kadıköy: 713; Üsküdar: 639 **ağır+çok ağır bina hasarı senaryo tahmini**. Gece senaryosu can kaybı sırasıyla **190 ve 95**. 2019 model sonuçları 2025 nüfusunu güncellemek için yeniden hesaplanmadı.
- **Tuba**, mevcut `(ilce, mahalle_kaynak_kodu)` anahtarına CSV'yi eklesin. **Ceren**, katman başlığını `İBB 2019 Gece Deprem Senaryosu` yapıp 2026 gerçek risk veya AFAD puanı olmadığını ekranda göstersin.
- Bir önceki AFAD bilgi eksikliği kısmen *farklı kurumun, açık kaynaklı senaryo kayıp modelini ekleyerek* giderildi; AFAD'ın kamuya açık olmayan mahalle puanı erişilmiş gibi gösterilmemelidir.

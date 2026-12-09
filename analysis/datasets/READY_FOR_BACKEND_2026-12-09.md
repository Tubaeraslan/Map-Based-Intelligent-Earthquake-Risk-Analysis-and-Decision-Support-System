# Tuba + Ceren — gerçek veri teslimi / 2026-12-09

**Tüm aşağıdaki dosyalar `berre` branch'inde.** `main` henüz birleştirilmedi; PR #1 taslak olarak açık.

## Direkt kullanılabilen veriler

| Dosya | Kapsam | Geometri | Kaynak |
|---|---|---|---|
| `kadikoy_21_mahalle_osm_tuik_2026.geojson` | Kadıköy, 21 mahalle | 21 OSM Polygon | © OpenStreetMap contributors / Topografya v2026.12.0, 2026-12-01 |
| `uskudar_mahalle_bilgi_original.geojson` | Üsküdar, 33 mahalle | 33 belediye Polygon/MultiPolygon | Üsküdar Belediyesi / ULASAV |
| `kadikoy_population_2025_joined_osm.csv` | Kadıköy, 21 mahalle | Tablo | Kadıköy Belediyesi toplam nüfus; OSM kaynaklı mahalle alanı |
| `uskudar_population_2025_checked.csv` | Üsküdar, 33 mahalle | Tablo | Üsküdar Belediyesi / TÜİK 2025 |
| `mahalle_population_54_handoff.csv` | Kadıköy + Üsküdar, 54 mahalle | Tablo | Yukarıdaki kaynaklar; ilçeye göre farklı kimlik şemaları |
| `ibb_itfaiye_resmi_adresler_kadikoy_uskudar.csv` | İBB listesi, 4 istasyon | **Adres**; koordinat yok | İBB İstanbul İtfaiyesi |

## Veri kontrolü

- Kadıköy belediye nüfus CSV'sinin 21 mahalleye ait **Toplam** değerleri, OSM/TÜİK tablosundaki 21 kayıtla isim ve sayı bazında **21/21 eşleşti**. 2025 nüfus toplamı **458.573**.
- Ancak Kadıköy belediyesinin **erkek/kadın sütunlarında hâlâ altı satır tutarsızlığı var**; bunları kullanmıyoruz. Tek tek veri düzeltmesi uydurulmadı.
- Üsküdar 33 resmi GeoJSON ve nüfus tablosu eşleşti; **514.294** kişi. Mahalle kaynak geometrileri arasında yedi küçük örtüşme tespit edildi.
- Toplam iki ilçe **972.867 kişi**, **54 mahalle** (aynı kaynak yılına ait nüfuslar, geometriler farklı kaynak/tarih).
- Kadıköy polygonları **resmî Kadıköy belediyesi SHP'si değil**, bunun yerine 1 Aralık 2026 OSM snapshot'ı kullanılıyor. Kaynakta `k` kod alanı Topografya TÜİK eşleştirme kodudur; belediye kimlik numarasıyla aynı sistem varsayılmamalı.
- Geometri kaynaklarından biri ODbL, diğeri Üsküdar Açık Veri Lisansı: uygulama içinde ayrı katmanları/atıfları koruyun.

## Kullanım

Tuba öncelikle iki GeoJSON'u **ayrı** içe aktarsın. GeoJSON varsayılan koordinat sistemi EPSG:4326. Üsküdar dosyasında tek bir MultiPolygon da var. Mahallelerin anahtarı tek başına `mahalle_adi` değil, **`ilce + kaynak_kodu`** olsun.

Ayrıca tek bir uygun yerel GeoJSON/CSV çıktı üretmek için:

```bash
python analysis/prepare_backend_mahalle.py --out data/processed
```

Bu komut 54 mahallenin gerçek geometri/nüfus verisiyle yerel backend dosyası üretir. Çıktı GitHub'daki `data/processed` ignore kuralı altında kalır; karma lisans şartları kontrol edilmeden birleştirilmiş veritabanı kamuya yayımlanmaz.

## Bina ve acil erişim aşaması

```bash
python analysis/download_osm_by_actual_boundaries.py --district all
```

Bu yeni kod, mahalle sınırları üzerinden gerçek OSM bina poligonlarını, araç yolu ağını ve **ilçe dışından 3 km çevreyi de kapsayan** hastane/itfaiye noktalarını indirir. **Bu dosyalar henüz burada yoktur:** çalışma ortamında Overpass API'ye ağ erişimi engellenmiştir. Çıktı adları `data/raw/osm/<ilce>/...` altında yerel dosyalardır.

İlk hızlı demo için ayrıca `samples/Kadikoy_OSM_thirdparty_partial_sample_2026.xlsx` bulunmaktadır. Bu dosya başka bir açık kaynak araştırma projesinden alınmış, yaklaşık Nisan 2026 tarihli, **yalnızca 6.665 konut yapısı + 154 toplanma alanı** içeren **eksik OSM altkümesidir**, mahalle genelindeki bütün binaların kaydı değildir. Bu örneği kesin bina yoğunluğu, sağlık erişimi veya risk analizi olarak kullanmayın.

## AFAD için doğru sınır

Orijinal AFAD TDTH Excel dosyasının ülke geneli **14.036 noktalı kaba ızgarası** hâlâ yalnızca kişisel araştırma dosyasıdır. Üsküdar'ın 33 mahalle temsil noktasının tamamı aynı en yakın PGA düğümüne düşüyor. Bu veriden mahalle düzeyinde bağımsız resmî tehlike değerleri veya 0–100 risk sıralaması **üretilemez**. AFAD'ın izinli, daha ayrıntılı nokta/alan değerleri ve uygun bilimsel yöntem olmadan bunu yapmayın.

## Kaynak ve lisans

- Kadıköy 2025 nüfus: https://acikveri.kadikoy.bel.tr/tr/dataset/mahalle-nufuslarinin-cinsiyete-gore-dagilimi (CC BY 4.0)
- Kadıköy belediye SHP (eksik yan dosyalar): https://acikveri.kadikoy.bel.tr/tr/dataset/kadikoy-ilcesindeki-mahalle-sinirlari
- Kadıköy OSM sınır + TÜİK eşleştirme: https://github.com/topografya/veri/blob/yayin/mahalle/34/1276548.geojson (ODbL 1.0; Topografya v2026.12.0)
- Üsküdar belediye sınır/nüfus: https://acikveri.uskudar.bel.tr/dataset/uskudar-mahalle-bilgi-hairtasi (ULASAV)
- Kadıköy konut örneği: https://github.com/istanbul-sdss/istanbul-sdss/tree/main/data/samples (OSM/ODbL, kaynakta örnek olarak etiketli)
- İBB itfaiye adresleri: https://itfaiye.ibb.gov.tr/m/tr/istasyonlar.html
- Kadıköy sağlık CSV: https://acikveri.kadikoy.bel.tr/tr/dataset/kadikoy-ilcesi-saglik-kurum-ve-kuruluslarina-iliskin-bilgiler (kaynak bulundu ama gerçek byte'lar doğrulanamadı)
- AFAD: https://tdth.afad.gov.tr/ (orijinal ızgara herkese açık depoda değil)

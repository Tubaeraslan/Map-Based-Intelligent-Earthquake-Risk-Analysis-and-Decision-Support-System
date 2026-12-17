# Deprem Atlası — Kullanıcı Kılavuzu

## Uygulamayı başlatma

İlk kurulum, Docker/PostGIS, backend ve frontend komutları için proje kökündeki [README](../README.md) adımlarını izleyin. Uygulama açılmıyorsa önce Docker veritabanının çalıştığını, sonra API'nin `http://127.0.0.1:8000/health` adresinde yanıt verdiğini kontrol edin.

## Sayfaları kullanma

1. **Etkileşimli harita:** Mahalleleri haritada seçin. İlçe filtresi ve arama ile görünümü daraltın; harita katmanlarından OSM binaları, hastaneler, itfaiye ve yolları açıp kapatın. Mahalle ayrıntısında nüfus, kaynak metrikleri ve varsa 2019 senaryo verisi görüntülenir.
2. **Risk analizi:** Gösterge envanteri bina, nüfus ve yol mesafesi proxy değerlerini listeler. Üstteki deneysel göreceli öncelik endeksi bölümünde ağırlık profili seçin. Tablodaki 0–1 bileşen değerleri her mahallenin endeks girdilerinin göreli düzeyini; profil sıraları ve sıra aralığı ise ağırlık varsayımlarının sonucu nasıl değiştirdiğini gösterir. Normalizasyon ve sıralama iki ilçenin tamamındaki veriyle yapılır; ilçe filtresi puanları değiştirmez. Mahalle adına tıklamak haritada o mahalleyi açar.
3. **Senaryo analizi:** 2019 İBB–KRDAE Mw 7.5 gece senaryosunun tarihsel tahminlerini gösterir; bunlar gözlenmiş güncel hasar değildir.
4. **Mahalleler:** 54 mahallenin envanterini ve temel göstergelerini inceleyin.
5. **OSM katmanları:** Harita görünüm alanındaki OpenStreetMap bina, tesis ve yol geometrilerini görüntüleyin.
6. **Raporlar:** Özet, senaryo sıralaması ve endeksin ilk 10 mahallesi ile alternatif ağırlık profillerindeki sıraları gösterilir. **PDF olarak oluştur** tarayıcının yazdırma penceresini açar; PDF kaydetmek için yazıcı/hedef olarak “PDF olarak kaydet” seçin.

## Endeksi doğru yorumlama

Endeks; 2019 senaryo etkisini, nüfus ve OSM bina yoğunluğu maruziyetini, hastane/itfaiye yol mesafesi erişim açığını karşılaştırır. Dengeli profil üç boyuta eşit ağırlık verir; üç alternatif profilde bir boyutun ağırlığı artırılır. Başlangıç ve alternatif ağırlıklar uzmanlarca doğrulanmış nihai akademik ağırlıklar değildir.

Şu an 54 mahallenin 53'ü puanlanabilir. Üsküdar Selimiye'nin hastane ve itfaiye yol mesafeleri eksik olduğu için puanı üretilmez; bu değerler sıfır veya ortalama ile doldurulmaz. AFAD'ın mahalle ayrıntısında sorgulanan `PGA_475` değeri tek temsil noktasına aittir ve endekse katılmaz.

Bu gösterge **resmî deprem risk skoru, deprem olasılığı, bina güvenliği notu veya hasar tahmini değildir**. 2019 senaryo verisi ile daha yeni nüfus/OSM göstergeleri farklı veri yıllarına aittir. Formül ve sınırlamaların tamamı [endeks yöntem belgesindedir](./relative-priority-index.md).

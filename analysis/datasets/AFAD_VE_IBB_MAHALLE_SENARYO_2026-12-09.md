# Mahalle bazlı deprem kayıp SENARYOSU — doğrulanabilir veri teslimi
**Tarih:** 2026-12-09 • **Bölgeler:** Kadıköy 21 + Üsküdar 33 = 54 mahalle

## 1. Resmî AFAD ile İBB'nin farklı görevleri

- **AFAD TDTH / Türkiye Deprem Tehlike Haritası**, belirlenmiş aşılma olasılıklarında zemin hareketi/tehlike parametrelerini verir. Orijinal öğrenci Excel'indeki 0,1° ulusal ızgaranın Üsküdar temsil noktaları tek düğüme düştüğünden **bu gridin en yakın düğümüyle mahalleleri sıralamadık**.
- **AFAD-RED**, olay sonrası veya senaryo için **mahalle seviyesinde hasar/kayıp tahminleri üretebilen resmî AFAD sistemidir**. AFAD kurumlar arası paylaşımı AYDES üzerinden tanımlıyor. **Bu proje adına indirilebilir, onaylanmış AFAD-RED mahalle sonuçları bulunmamaktadır.** AFAD-RED kaydına erişmiş veya AFAD'ın nihai mahalle risk skorunu üretmiş gibi gösterilemez.
- **İBB–Boğaziçi Üniversitesi KRDAE, “İstanbul İli Olası Deprem Kayıp Tahminlerinin Güncellenmesi Projesi (2019)”**: 2020 ilçe kitapçıklarında yayımlanan **Mw=7,5 gece senaryosu için mahalle bazında model hasar ve kayıp TAHMİNİ**. Bu veri, uygulamada bağımsız ve atıflı **“İBB 2019 Mw7,5 Gece Senaryosu Hasar/Kayıp”** katmanı olarak kullanılabilir. **AFAD puanı olarak sunulamaz.**

İBB açık veri sayfası: https://data.ibb.gov.tr/dataset/deprem-senaryosu-analiz-sonuclari
İBB veri kimliği: https://data.ibb.gov.tr/dataset/deprem-senaryosu-analiz-sonuclari/resource/9c3ac492-de4b-4245-b418-7ad3df67a193
İBB kitapçıklar: https://depremzemin.ibb.istanbul/tr/olasi-deprem-kayip-tahminleri-ilce-kitapciklari
Üsküdar resmî PDF Tablo 5-1: https://depremzemin.ibb.istanbul/uploads/prefix-uskudar-666ad6f564edf.pdf#page=42
Kadıköy resmî PDF: https://depremzemin.ibb.istanbul/uploads/prefix-kadikoy-666ad5d8d1e4c.pdf
AFAD-RED resmî tanıtım: https://afad.gov.tr/on-hasar-ve-kayip-tahmin-sistemi
AFAD TDTH: https://tdth.afad.gov.tr/

## 2. Gerçek 54 mahalle model çıktısı (kamuya açık İBB veri setinden aktaran üçüncü taraf kopya)

CSV dosyası: [ibb_mw75_54_mahalle_senaryo_2019_public_mirror_crosschecked.csv](ibb_mw75_54_mahalle_senaryo_2019_public_mirror_crosschecked.csv)

| İlçe | Mahalle | Çok ağır hasarlı bina (senaryo) | Ağır hasarlı bina (senaryo) | İkisi toplamı | Gece senaryosu can kaybı tahmini |
|---|---:|---:|---:|---:|---:|
| Kadıköy | 21 | 208 | 505 | **713** | **190** |
| Üsküdar | 33 | 146 | 493 | **639** | **95** |
| İki ilçe | **54** | **354** | **998** | **1352** | **285** |

Bunlar **2019 modeli** sonuçlarıdır; 2025 nüfus dosyasına eklenmeleri kayıp tahminlerinin 2025 veya 2026 güncellendiği anlamına gelmez. İBB, küçük mahallelerde belirsizliğin arttığını ve bina bazında deprem performansını açıklamadığını özellikle belirtiyor.

**İzlenebilirlik ve kontrol:**
- Üçüncü taraf kaynak: https://github.com/alicangnll/deprem-simulasyonu/blob/main/iller/istanbul/deprem.json
- Üçüncü taraf dosyanın doğrulama sırasındaki Git blob SHA: `b9a6760479d4d44e6046a1ea7ab9d490aeb7ff2f`.
- İBB'nin 959 mahallelik açık veri setinden oluşturulan kamuya açık kopyadaki Kadıköy 21 + Üsküdar 33 kayıt, yerel gerçek 2025 mahalle tablolarıyla **ilçe ve orijinal UAVT mahalle kodu üzerinden 54/54 birebir eşleştirildi**. Rastgele mahalle adı benzetimi yapılmadı.
- Üsküdar **146 çok ağır + 493 ağır** model toplamı İBB Üsküdar kitapçığı Tablo 5-1 ile karşılaştırılarak **birebir doğrulandı**.
- Kadıköy için bu teslimde doğrudan resmî PDF tablo hücreleri tek tek ikinci kez karşılaştırılamadı; bu kayıtlar İBB açık veri çıktısını çoğaltan üçüncü taraf veri kopyasına dayanıyor. Bu nedenle CSV adı ve kaynak statüsü bunu gizlemiyor.
- Orijinal İBB CKAN dışa aktarımını ayrıca indirmeyi deneyen `analysis/prepare_ibb_official_scenario_54.py` kodu ve GitHub Action eklendi; **9 Aralık 2026 çalışma denemesi İBB sunucusuna erişimde zaman aşımıyla başarısız oldu**. Dolayısıyla özgün CKAN byte'ları doğrulanmış sayılmaz. Hazır CSV, açıkça etiketlendiği gibi, açık kaynaktaki İBB verisi kopyasıdır; Üsküdar kitapçığı toplamları ve 54 UAVT kodu ile çapraz kontrol edilmiştir.
- GitHub Actions'ın `berre-ibb-qa.yml` kalite kontrolü `analysis/check_ibb_54_scenario_mirror.py` dosyasını kullanır. İBB sitesi erişilemediğinde önceki yayımlanan kopyanın niteliğini gizleyerek resmi 'doğrudan indirildi' denmeyecektir.

## 3. Tuba ve Ceren için kullanım

**Backend/PostGIS:**
- CSV'yi `(ilce, mahalle_kaynak_kodu)` anahtarı üzerinden mevcut 54 mahalle geometri/nüfus tablosuna **LEFT JOIN** ile bağla.
- `ibb_senaryo_2019_agir_ve_cok_agir_toplam` -> **2019 Mw7,5 gece senaryosunda çok ağır + ağır hasarlı bina sayısı tahmini**. `ibb_senaryo_2019_can_kaybi_gece` -> **2019 gecesi senaryo can kaybı tahmini**.
- İlçe/mahalle bazında doğrudan bu model tahminlerini sun. Farklı yılların yapı sayılarını/paydasını kullanarak göçme ihtimali, güncel risk oranı veya gerçek zamanlı afet tahmini çıkarma.
- Ham AFAD TDTH grid verisini 2020 İBB hasar/kayıp modelinin doğrudan girdisiymiş gibi birleştirme.

**Frontend/Leaflet:**
- Katman adı: **“İBB 2019 — Mw 7,5 Gece Senaryosu Tahmini”**.
- Katman lejantında **“Senaryo model hasar/kayıp tahmini • resmî AFAD risk skoru değil • tekil bina güvenlik değerlendirmesi değildir”** uyarısını görünür göster.
- Can kaybı, ağır/çok ağır hasarlı bina sayısı ve diğer tahminler ayrı gösterilebilir. Bunlar **olası bir depremde kesin olacak sayılar değil**, modelin koşullu ortalama tahminleridir.

**Nihai durum:** 54 mahalle için kaynaklı, tarihli model **senaryo kayıp katmanı** hazır. *AFAD kaynaklı resmî mahalle zarar puanı* ve *güncel bina bazında güvenilirlik* hâlâ ayrı, halka açık olmayan/eksik resmî veri gerektiriyor. Kaynak bilgisi değiştirilmeyecek.

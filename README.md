# Map-Based Intelligent Earthquake Risk Analysis and Decision Support System

Harita tabanlı, mahalleleri deprem tehlikesi ve erişilebilirlik gibi ölçütlerle karşılaştıran bir karar destek uygulaması.

## Proje kapsamı

İlk sürüm Kadıköy ve Üsküdar ilçelerine odaklanır. Kullanılabilir veri durumuna göre mahalle bazında bina yoğunluğu, nüfus, deprem tehlikesi ve hastane/itfaiye erişilebilirliği incelenecektir.

Uygulamanın ürettiği puan mahalleler arasında **göreceli bir alan öncelik endeksidir**. Binaların depremde yıkılıp yıkılacağını tahmin etmez ve resmî mühendislik risk raporu değildir. Güvenilir veri bulunmayan ölçütler tahmin edilerek doldurulmayacaktır.

## Klasör yapısı

```text
.
├── analysis/          # Coğrafi verilerin hazırlanması ve analiz çalışmaları (Berre)
├── backend/           # FastAPI uygulaması ve veritabanı bağlantısı (Tuba)
├── data/
│   ├── processed/     # İşlenmiş veri dosyaları; ekibe özel, Git'e eklenmez
│   └── raw/           # İndirilen kaynak veriler; Git'e eklenmez
├── docs/              # Ortak teknik kararlar, veri kaynakları ve yöntem notları
├── frontend/          # React arayüzü ve interaktif harita (Ceren)
├── .gitignore
└── README.md
```

Klasörler başlangıçta boş tutulmuştur. İlgili teknoloji iskeletleri, ekip ilk çalışan örneği birlikte kararlaştırdıktan sonra kendi klasörlerinde oluşturulacaktır.

## Teknoloji planı

- **Backend ve veritabanı:** Python, FastAPI, PostgreSQL, PostGIS
- **Coğrafi veri ve analiz:** QGIS, Python, GeoPandas, Pandas, Shapely, OSMnx
- **Frontend ve harita:** React, Leaflet veya React-Leaflet

## Ekip sorumlulukları

- **Tuba:** `backend/` — API ve veritabanı
- **Berre:** `analysis/` — coğrafi veri toplama, temizleme ve analiz
- **Ceren:** `frontend/` — kullanıcı arayüzü ve interaktif harita
- **Herkes:** `docs/` — ortak kararlar ve proje dokümantasyonu

Bu sorumluluklar iletişim sınırı değildir: API'nin beklediği veri biçimi ve alan adları, entegrasyondan önce ekipçe kararlaştırılmalıdır.

## GitHub çalışma düzeni

Başlangıç yapısı `main` dalına eklendikten sonra herkes kendi dalında çalışabilir:

```bash
git switch main
git pull origin main
git switch -c tuba  # Berre: berre, Ceren: ceren
git push -u origin tuba
```

Değişiklikleri kendi dalınıza gönderin ve GitHub üzerinden `main` dalına bir Pull Request açın. `main` dalına doğrudan günlük çalışma göndermeyin. Dalınız geride kalırsa, kendi dalınızdayken güncel `main` değişikliklerini alın:

```bash
git fetch origin
git merge origin/main
```

Pull Request açmadan önce değişikliklerinizi kontrol edin ve ne yaptığınızı kısaca açıklayın. Aynı dosyada çakışma bekliyorsanız önce ekip arkadaşınızla haberleşin.

## Veriler ve gizli bilgiler

Ham ve işlenmiş veri dosyaları başlangıçta `.gitignore` ile Git dışında tutulur. Bir veri dosyasını depoya eklemeden önce kaynağını, kullanım lisansını, boyutunu ve paylaşılabilirliğini ekipçe kontrol edin. Büyük dosyalar için depoya eklemek yerine uygun bir paylaşım yöntemi belirleyin.

Parolaları, erişim anahtarlarını ve `.env` dosyalarını GitHub'a göndermeyin. Gerekli ortam değişkenleri oluştuğunda örnek bir `.env.example` dosyası ekleyin; içine gerçek gizli değerler koymayın.

## Kurulum ve çalıştırma

Backend ve frontend henüz başlatılmadı. Her klasörün kurulum ve çalıştırma komutları, ilgili uygulama iskeleti eklendiğinde bu bölüme yazılacaktır.

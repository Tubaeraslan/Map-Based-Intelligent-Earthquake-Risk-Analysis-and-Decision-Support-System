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

GitHub'da kişisel dallar hazır: Tuba `tuba`, Berre `berre`, Ceren `ceren` dalında çalışır. Herkes yalnızca kendi dalına commit ve push gönderir; `main` dalına değişiklikler Pull Request ile alınır.

### İlk kez projeyi alırken

Projeyi bilgisayarınıza henüz indirmediyseniz:

```bash
git clone https://github.com/Tubaeraslan/Map-Based-Intelligent-Earthquake-Risk-Analysis-and-Decision-Support-System.git
cd Map-Based-Intelligent-Earthquake-Risk-Analysis-and-Decision-Support-System
```

Kendi GitHub dalınıza geçin. Örnekteki `ceren` yerine `tuba` veya `berre` yazın:

```bash
git fetch origin
git switch --track origin/ceren
```

Dalınız bilgisayarınızda zaten varsa, `git switch ceren` komutuyla ona geçebilirsiniz.

### Değişiklikleri commit edip GitHub'a gönderirken

Önce doğru dalda olduğunuzu kontrol edin:

```bash
git branch --show-current
```

Çıktı sizin dal adınız olmalı. Çalışmanızı kaydetmek ve göndermek için:

```bash
git status
git add <degistirdiginiz-dosya-veya-klasor>
git commit -m "Yapilan isi kisaca acikla"
git push origin ceren
```

Son komutta `ceren` yerine kendi dal adınızı yazın. `git add` komutunda yalnızca bu commit'e ait dosyaları ekleyin; gizli bilgileri ve veri dosyalarını eklemediğinizi kontrol edin.

### Pull Request açarken

Push işleminden sonra GitHub deposunda **Compare & pull request** seçeneğine tıklayın. Hedef (base) dal olarak `main`, karşılaştırılacak (compare) dal olarak kendi dalınızı seçin. Başlık ve açıklamada ne yaptığınızı yazıp Pull Request açın. Ekipten biri değişiklikleri kontrol ettikten sonra Pull Request `main` dalına birleştirilir. `main` dalına doğrudan push yapmayın.

### Dalınızı güncel tutarken

`main` dalına yeni değişiklikler birleştirildiyse, kendi dalınıza geçip `main`'i alın:

```bash
git switch ceren
git fetch origin
git merge origin/main
```

Buradaki `ceren` yerine kendi dal adınızı kullanın. Aynı dosyalarda çalışıyorsanız değişiklikleri birleştirmeden önce ekip arkadaşlarınızla haberleşin.

## Veriler ve gizli bilgiler

Ham ve işlenmiş veri dosyaları başlangıçta `.gitignore` ile Git dışında tutulur. Bir veri dosyasını depoya eklemeden önce kaynağını, kullanım lisansını, boyutunu ve paylaşılabilirliğini ekipçe kontrol edin. Büyük dosyalar için depoya eklemek yerine uygun bir paylaşım yöntemi belirleyin.

Parolaları, erişim anahtarlarını ve `.env` dosyalarını GitHub'a göndermeyin. Gerekli ortam değişkenleri oluştuğunda örnek bir `.env.example` dosyası ekleyin; içine gerçek gizli değerler koymayın.

## Kurulum ve çalıştırma

Backend ve frontend henüz başlatılmadı. Her klasörün kurulum ve çalıştırma komutları, ilgili uygulama iskeleti eklendiğinde bu bölüme yazılacaktır.

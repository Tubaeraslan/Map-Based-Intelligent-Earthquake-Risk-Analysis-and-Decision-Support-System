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

### Yerel PostgreSQL/PostGIS veritabanı

PostgreSQL/PostGIS'i yerel geliştirme için Docker ile çalıştırmak üzere Docker Desktop'ı kurup açın. Proje kökünde `.env.example` dosyasını `.env` olarak kopyalayın ve `POSTGRES_PASSWORD` değerini yerel bir parola ile değiştirin. `.env` dosyasını Git'e eklemeyin.

```bash
cp .env.example .env
docker compose up -d
docker compose ps
docker compose exec db psql -U tuba -d earthquake_risk -c "SELECT PostGIS_Full_Version();"
```

Bağlantı bilgileri: host `localhost`, port `5432`, veritabanı `earthquake_risk`, kullanıcı `tuba`; parola `.env` dosyasındadır. İlk kurulumda `database/init/001-enable-postgis.sql` PostGIS eklentisini etkinleştirir. Veriler Docker'ın `postgis_data` kalıcı volume'unda saklanır; `docker compose down` konteyneri durdurur ama bu volume'u silmez. `docker compose down -v` volume'daki veritabanı verilerini de siler.

PostGIS sürüm sorgusu başarılı olduktan sonra mahalle tablosunu oluşturun. Bu adım henüz veri yüklemez:

```bash
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U tuba -d earthquake_risk < database/schema/001_neighborhoods.sql
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U tuba -d earthquake_risk < database/schema/002_analysis_data.sql
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U tuba -d earthquake_risk < database/schema/003_osm_layers.sql
```

54 mahalle GeoJSON'unu, OSM ölçümlerini ve tarihsel İBB senaryo verisini doğrulayıp içe aktarmak için:

```bash
python -m pip install -r database/requirements.txt
python database/import_data.py
python database/import_data.py --apply
```

İlk komut yalnızca veri dosyalarını doğrular; `--apply` olmadan veritabanına yazmaz. İçe aktarma işlemi transaction kullanır ve aynı veriyle tekrar çalıştırıldığında mevcut satırları günceller. Veritabanında mahalleler, OSM ölçümleri ve 2019 İBB senaryo sonuçları ayrı tablolardadır. Eksik yol mesafeleri SQL `NULL` olarak kalır; senaryo tahminleri AFAD skoru veya güncel hasar gözlemi olarak sunulmaz.

`003_osm_layers.sql`, Berre'nin mevcut OSM teslimlerinin kaynak/artefact kayıtlarını ve bina, tesis, yol düğümü, yönlü yol kenarı tablolarını oluşturur. `database/import_osm_layers.py` bu tablolara ham katman satırlarını yükler. Yerel OSM dosyaları `data/raw/osm/berre_2026-12-09/` altındadır ve `.gitignore` nedeniyle Git'e eklenmez. Kadıköy bina/tesis artefact'ı kısmi olarak işaretlidir; yol ağı ayrı başarılı artefact'tan gelir. OSM verisini yeniden dağıtırken ODbL atfını koruyun; ham katman tablolarını elle doldurmayın.

Ham OSM katmanlarını doğrulayıp içe aktarmak için proje kökünde sanal ortamı etkinleştirin. İlk komut yalnızca dosyaları doğrular; veritabanına yazmaz:

```bash
source .venv/bin/activate
python database/import_osm_layers.py
```

Dry-run beklenen kaynak/kayıt sayılarını gösterirse ve PostGIS çalışıyorsa gerçek importu çalıştırın:

```bash
python database/import_osm_layers.py --apply
```

Import tek transaction kullanır; tekrar çalıştırıldığında yalnızca bu üç OSM kaynak grubunu yeniler. Mevcut mahalle, metrik ve 2019 senaryo tablolarına yazmaz. Toplam doğrulama beklentileri 46.850 bina, 173 hastane, 18 itfaiye, 27.468 yol düğümü ve 66.922 yönlü yol kenarıdır. Mahalle metriklerindeki 46.837 bina sayısı mahallelere atanabilen izleri sayar; ham OSM toplamıyla aynı ölçüm değildir.

### Backend API

Veritabanı dolduktan sonra FastAPI'yi kurup proje kökünden çalıştırın:

```bash
python -m pip install -r backend/requirements.txt
python -m pytest backend/tests -q
uvicorn app.main:app --reload --app-dir backend
```

API belgeleri `http://127.0.0.1:8000/docs` adresindedir. `GET /health` veritabanı bağlantısını, `GET /api/v1/neighborhoods` GeoJSON mahalle listesini (isteğe bağlı `district=Kadıköy` veya `district=Üsküdar` filtresiyle), `GET /api/v1/neighborhoods/{id}` ise tek mahalleyi döndürür. OSM ham katmanları için `GET /api/v1/layers/buildings`, `GET /api/v1/layers/facilities?facility_type=hospital` (veya `fire_station`) ve `GET /api/v1/layers/roads` endpoint'leri vardır. Hepsi `bbox=west,south,east,north` biçiminde EPSG:4326 görünüm alanı ister; `limit` varsayılanı 1.000, üst sınırı 5.000'dir. Yanıttaki `metadata.truncated`, sonuçların limite takılıp takılmadığını belirtir; dönen geometriler bbox'a göre kesilmez. Katman özellikleri OSM etiketlerini `attributes` alanında ve kaynak batch kimliğini içerir. OSM ölçümleri ve tarihsel 2019 İBB senaryosu ayrı alanlarda ve sınırlama notlarıyla sunulur; API resmî risk puanı üretmez.

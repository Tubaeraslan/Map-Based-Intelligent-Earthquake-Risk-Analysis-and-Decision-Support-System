# Map-Based Intelligent Earthquake Risk Analysis and Decision Support System

Harita tabanlı, mahalleleri deprem tehlikesi ve erişilebilirlik gibi ölçütlerle karşılaştıran bir karar destek uygulaması.

## Proje kapsamı

İlk sürüm Kadıköy ve Üsküdar ilçelerine odaklanır. Kullanılabilir veri durumuna göre mahalle bazında bina yoğunluğu, nüfus, deprem tehlikesi ve hastane/itfaiye erişilebilirliği incelenecektir.

Uygulamanın ürettiği puan mahalleler arasında **göreceli bir alan öncelik endeksidir**. Binaların depremde yıkılıp yıkılacağını tahmin etmez ve resmî mühendislik risk raporu değildir. Güvenilir veri bulunmayan ölçütler tahmin edilerek doldurulmayacaktır.

Analiz sayfasındaki deneysel endeks; 2019 İBB–KRDAE senaryo çıktısı, nüfus/bina yoğunluğu ve OSM yol mesafesi proxy'lerini kullanır. Resmî veya doğrulanmış deprem risk skoru, hasar olasılığı ya da bina güvenliği değerlendirmesi değildir. Eksik girdiler tahmin edilerek doldurulmaz; yöntem ve ağırlık duyarlılığı [endeks açıklamasında](./docs/relative-priority-index.md) verilmiştir.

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

Depoda FastAPI/PostGIS backend'i, React/Vite frontend'i, coğrafi analiz kodları ve yerel veri kurulum betikleri bulunur. Bu bileşenlerin yerel olarak başlatılması aşağıda açıklanmıştır.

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

Backend ve frontend yerel geliştirme için hazırdır. Önce veritabanı ve veri kurulumunu, ardından backend ve frontend'i ayrı terminal pencerelerinde başlatın.

### İlk yerel kurulum (PostGIS ve veriler)

Docker Desktop ve Python 3 kurulu olsun. Proje kökünden tek komutla ilk kurulumu başlatın:

```bash
./scripts/setup_local.sh
```

Komut sanal ortamı ve gerekli backend/veritabanı Python paketlerini hazırlar; `.env` yoksa yerel kullanım için rastgele parola üretir; Git'te tutulan, SHA-256 ile doğrulanan veri arşivlerini `data/raw/` altına açar; PostGIS'i başlatır; 001–003 şemalarını uygular ve mahalle metriklerini, tarihsel İBB senaryosunu ve OSM katmanlarını içe aktarır. `.env` Git'e gönderilmez. Var olan `.env` içindeki `POSTGRES_PASSWORD` boş veya örnek parola ise önce yerel bir parola belirleyin.

Geliştirme arayüzü için varsayılan CORS origin'leri `http://localhost:5173` ve `http://127.0.0.1:5173`'tür. Frontend farklı bir origin/portta veya production'da çalışırsa `.env` içindeki `CORS_ORIGINS` değerini virgülle ayrılmış tam origin listesiyle güncelleyin (ör. `https://harita.example.edu`). Wildcard origin kullanılmaz.

Arşivler `data/bootstrap/` altında tutulur; OSM GeoJSON'ların açılmış kopyaları `data/raw/` altında kalır ve Git'e eklenmez. Arşiv SHA-256 ve kaynak/lisans bilgileri `analysis/datasets/DATA_SOURCES.md` içinde kayıtlıdır. İçeri aktarma transaction kullanır ve aynı verilerle tekrar çalıştırılabilir. Mahalle, metrik ve senaryo tabloları ayrı tutulur; eksik mesafeler `NULL` kalır ve senaryo tahminleri AFAD skoru veya güncel hasar gözlemi olarak sunulmaz.

Bağlantı bilgileri: host `localhost`, port `5432`, veritabanı `earthquake_risk`, kullanıcı `tuba`; parola yerel `.env` dosyasındadır. Veritabanı Docker'ın `postgis_data` volume'unda kalıcıdır. `docker compose down` veriyi korur; `docker compose down -v` volume'u ve veritabanını siler. Kurulum komutu Docker servislerini başlatır ancak API sunucusunu başlatmaz.

OSM katman importer'ını tek başına doğrulamak için `source .venv/bin/activate` sonrasında `python database/import_osm_layers.py` çalıştırın (dry-run); `--apply` doğrulanan katmanları PostGIS'e yazar. Beklenen OSM toplamları 46.850 bina, 173 hastane, 18 itfaiye, 27.468 yol düğümü ve 66.922 yönlü yol kenarıdır. Mahalle metriklerindeki 46.837 bina sayısı mahallelere atanabilen izleri sayar; ham OSM toplamıyla aynı ölçüm değildir.

### Backend API

İlk kurulumdan sonra API'yi proje kökünden başlatın. Bağımlılıklar `setup_local.sh` tarafından kurulmuştur:

```bash
source .venv/bin/activate
uvicorn app.main:app --reload --app-dir backend
```

API belgeleri `http://127.0.0.1:8000/docs` adresindedir. İsteğe bağlı test komutu: `python -m pytest backend/tests database/tests analysis/tests -q`. `GET /health` veritabanı bağlantısını, `GET /api/v1/neighborhoods` GeoJSON mahalle listesini (isteğe bağlı `district=Kadıköy` veya `district=Üsküdar` filtresiyle), `GET /api/v1/neighborhoods/{id}` ise tek mahalleyi döndürür. Seçili mahalle ayrıntısındaki AFAD düğmesi `GET /api/v1/neighborhoods/{id}/afad-point` endpoint'ini kullanıcı tıklayınca çağırır: mahalle geometrisinin içindeki tek bir temsil noktasını AFAD TDTH `PGA_475` parametresiyle sorgular. Bu sonuç mahalle ortalaması/skoru değildir, veritabanına kaydedilmez ve AFAD'ın mevcut `/api/info` endpoint'ine bağlı deneysel bir özelliktir. AFAD hizmeti veya ağ bağlantısı yoksa hata açıkça gösterilir. Tezde yayımlamadan/dağıtmadan önce AFAD'ın güncel kullanım ve atıf koşullarını doğrulayın.

`GET /api/v1/priority-index` analiz sayfasının 0–100 deneysel endeksini ve dört ağırlık profilindeki sıra duyarlılığını döndürür. Yol mesafesi verisi 53/54 mahallede bulunduğundan Selimiye puanlanmaz; eksik değer doldurulmaz. AFAD'ın tek nokta PGA sorgusu endekse katılmaz.

OSM ham katmanları için `GET /api/v1/layers/buildings`, `GET /api/v1/layers/facilities?facility_type=hospital` (veya `fire_station`) ve `GET /api/v1/layers/roads` endpoint'leri vardır. Hepsi `bbox=west,south,east,north` biçiminde EPSG:4326 görünüm alanı ister; `limit` varsayılanı 1.000, üst sınırı 5.000'dir. Yanıttaki `metadata.truncated`, sonuçların limite takılıp takılmadığını belirtir; dönen geometriler bbox'a göre kesilmez. Katman özellikleri OSM etiketlerini `attributes` alanında ve kaynak batch kimliğini içerir. OSM ölçümleri ve tarihsel 2019 İBB senaryosu ayrı alanlarda ve sınırlama notlarıyla sunulur; API resmî veya doğrulanmış deprem risk puanı üretmez.

### Frontend

Arayüzü kullanma adımları ve endeksin nasıl yorumlanacağı için [kullanıcı kılavuzuna](./docs/user-guide.md) bakın.

Backend çalışırken ikinci bir terminalde frontend'i başlatın:

```bash
cd frontend
npm ci
cp .env.example .env.local
npm run dev
```

`.env.local` dosyası daha önce oluşturulduysa örnek dosyayı tekrar kopyalamayın. Vite varsayılan olarak `/api/*` ve `/health` isteklerini `http://127.0.0.1:8000` adresindeki backend'e yönlendirir. Site genellikle `http://localhost:5173` adresinde açılır.

Frontend kontrolleri `cd frontend` sonrasında `npm run build`, `npm run lint` ve etkileşim testleri için `npm test` komutlarıyla çalıştırılır.

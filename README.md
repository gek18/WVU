# YurtTakip — Öğrenci Yurdu Arıza ve Oda Yönetimi

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=flat&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-222D32?style=flat&logo=flask&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-336791?style=flat&logo=postgresql&logoColor=white)
![Render](https://img.shields.io/badge/Render-202124?style=flat&logo=render&logoColor=white)

**Siirt Üniversitesi · Bilgisayar Mühendisliği · WEB VERİTABANI UYGULAMALARI**

[Canlı uygulamayı aç](https://yurttakip-structacode.onrender.com/) · [Yerel kurulum](#yerel-kurulum) · [Veritabanı](#veritabanı) · [REST API](#rest-api)

YurtTakip, öğrenci yurtlarında oda atamalarını ve bakım taleplerini yönetir. Öğrenci odasındaki arızayı bildirir, yönetici uygun teknisyeni görevlendirir, teknisyen de yaptığı işlemi kaydeder. Öğrenci oda değiştirse bile arıza, bildirildiği odanın geçmişinde kalır.

![Öğrenci panelinde oda bilgileri, son talepler ve yeni bakım talebi oluşturma düğmesi](docs/images/ogrenci-paneli.png)

## Kullanıcılar ve yetkiler

| Rol | Yapabildiği işlemler |
| --- | --- |
| Öğrenci | Hesap açar, kendisine atanan odayı görür ve fotoğraf ekleyerek talep oluşturabilir. Yalnızca kendi taleplerini izler. Henüz atanmamış açık talebini düzenleyebilir veya silebilir. |
| Yönetici | Odaları, yerleşimleri, öğrenci ve teknisyen hesaplarını yönetir. Oda geçmişini inceler, uzmanlığa göre teknisyen atar ve iş yükü raporlarını görüntüler. |
| Teknisyen | Kendisine atanan talepleri ve fotoğrafları görür, onarımı başlatır, işlem notu ekler ve talebi kapatır. |

[Öğrenci kaydı](https://yurttakip-structacode.onrender.com/register) herkese açıktır. Yönetici ve teknisyen hesaplarını yönetici oluşturur. [Giriş ekranında](https://yurttakip-structacode.onrender.com/login) hesabın rolüne uygun seçenek kullanılır.

### Öğrenci yönetimi

Yönetici **Öğrenciler** ekranında ad veya e-posta ile arama yapar. **Düzenle** bölümünden iletişim bilgilerini güncelleyebilir, oda atayabilir veya öğrenciyi taşıyabilir. Yeni odada yer yoksa mevcut atama korunur. Taşınma sırasında önceki arızalar eski odada kalır.

**Devre dışı bırak** öğrencinin oturumlarını ve etkin oda atamasını sonlandırır. Öğrenci bekleme listesinden çıkar, geçmiş kayıtları korunur. **Etkinleştir** işleminden sonra öğrenci yeniden giriş yapabilir ve oda bekleme listesine döner. Yalnızca geçmiş kaydı olmayan hesaplar açık onayla silinebilir.

### Şifre yönetimi

Her kullanıcı **Şifremi Değiştir** ekranında mevcut şifresini doğrulayarak yeni bir şifre belirleyebilir. Diğer cihazlardaki oturumlar geçersiz olur.

Yönetici, **Öğrenciler** veya **Odalar ve Ekip** ekranında ilgili hesabın düzenleme bölümünden **Şifreyi Sıfırla** seçeneğini açar. Kendi yönetici şifresini doğrular ve belirlediği geçici şifreyi hesap sahibine özel olarak iletir. Kullanıcının eski oturumları kapanır. Kullanıcı yeni şifresini belirleyene kadar uygulama sayfalarına ve API verilerine erişemez. Yönetici hesapları bu yöntemle sıfırlanamaz.

## Bakım talebi nasıl işlenir?

1. **Oda ataması.** Yönetici öğrenciyi boş yeri olan bir odaya yerleştirir. Öğrenci aynı anda yalnızca bir odada kalabilir.
2. **Bildirim.** Öğrenci başlık ve açıklama girer. İsterse JPG, PNG veya WebP fotoğraf ekler. Talep, öğrencinin etkin oda kaydına bağlanır.
3. **Görevlendirme.** Yönetici teknisyeni seçer. Bir uzmanlık belirtilmişse uygulama bu uzmanlığın teknisyende kayıtlı olduğunu doğrular.
4. **Onarım.** Görevli teknisyen işi başlatır ve tamamladığında kapatır. Durum geçmişi her değişikliğin zamanını ve işlemi yapan kişiyi gösterir.
5. **Geri bildirim.** Talep sahibi, kapanan iş için bir kez 1–5 yıldız verebilir ve yorum yazabilir.

### Talep ayrıntıları

Örnek kayıtta öğrenci masa lambasının yanmadığını bildirmiştir. Durum çizelgesinde görevlendirme, onarım ve kapanış saatleri birlikte görülebilir.

![Masa lambası arızasının durum geçmişi, teknisyen notları ve öğrenci puanı](docs/images/ariza-detayi.png)

### Teknisyen raporu

Çözüm süresi, bildirimin açılması ile kapanması arasındaki süredir. Örnekte 09.10’da açılıp 09.45’te kapanan talebin çözüm süresi 35 dakikadır. Raporda bu değer bir ondalık basamakla 0,6 saat olarak görünür. Açık talepler süre ortalamasına katılmaz.

![Yönetici raporunda atanan ve kapatılan talepler, ortalama çözüm süresi ve öğrenci puanı](docs/images/teknisyen-raporu.png)

Ekran görüntülerinde örnek veriler kullanılmıştır. Arayüz Türkçe, İngilizce ve Arapçayı destekler. Arapçada sayfa yönü sağdan sola döner. Kullanıcı açık ve koyu tema arasında geçiş yapabilir.

## Teknolojiler

| Katman | Kullanılan araçlar |
| --- | --- |
| Web uygulaması | Python 3.12, Flask, Jinja, Bootstrap, CSS ve JavaScript |
| Kimlik ve oturum | Flask-Login, Flask-WTF ve Werkzeug |
| Veri erişimi | PostgreSQL, SQLAlchemy, psycopg, Flask-Migrate ve Alembic |
| Barındırma | Render üzerinde Gunicorn, Supabase üzerinde PostgreSQL ve özel dosya depolama |

## Veritabanı

[Örnek PostgreSQL verileri](docs/yurttakip_demo.sql) sekiz tabloyu, aralarındaki ilişkileri ve 17 Aralık 2026 tarihli 33 kaydı içerir. Dosyayı incelemek için boş bir yerel veritabanında `psql -v ON_ERROR_STOP=1 -d postgres_demo -f docs/yurttakip_demo.sql` komutunu çalıştırın. Önce `postgres_demo` veritabanını oluşturun veya komutta kendi test veritabanınızın adını kullanın.

Betik ayrı bir `yurttakip_demo` şeması oluşturur. Bu şema zaten varsa işlem durur. Kullanıcıların parola özetleri ve fotoğraf dosyaları örneğe dahil değildir. E-posta adresleri örnek alan adları kullanır. Bu kopyadaki hesaplarla oturum açılamaz.

Sekiz tablo kullanıcıları, oda yerleşimlerini ve bakım kayıtlarını birbirine bağlar. Diyagramdaki ilişki adları, iki tabloyu bağlayan yabancı anahtarları gösterir.

```mermaid
erDiagram
    users ||--o{ room_assignments : student_id
    users o|--o{ room_assignments : assigned_by_id
    rooms ||--o{ room_assignments : room_id
    rooms ||--o{ issues : room_id
    users ||--o{ issues : student_id
    users o|--o{ issues : technician_id
    users ||--o{ technician_skills : technician_id
    maintenance_skills ||--o{ technician_skills : skill_id
    issues ||--o{ issue_status_history : issue_id
    users o|--o{ issue_status_history : changed_by_id
    issues ||--o| issue_ratings : issue_id
    users ||--o{ issue_ratings : technician_id
```

- **Oda doluluğu.** Kısmi benzersiz indeks, öğrenci başına tek etkin atamaya izin verir. Yönetici yerleştirme yaparken uygulama oda satırını kilitler ve kapasiteyi aynı işlem içinde denetler.
- **Uzmanlıklar.** Bir teknisyenin birden fazla uzmanlığı olabilir. Aynı uzmanlık birden fazla teknisyene bağlanabilir. `technician_skills` tablosundaki birleşik anahtar aynı eşleşmenin tekrarlanmasını önler.
- **Kayıt geçmişi.** Geçmiş ataması veya arıza kaydı bulunan bir oda silinemez. `issue_ratings.issue_id` birincil anahtarı, aynı talebe ikinci bir puan verilmesini engeller.

[Tablo alanları ve normalleştirme gerekçeleri](docs/database-design.md) · [SQLAlchemy modelleri](app/models.py)

## Güvenlik ve dosya erişimi

- Werkzeug parolaların özetini üretir. Flask-Login oturumu yönetir. Canlı ortamda oturum çerezi `Secure`, `HttpOnly` ve `SameSite=Lax` ayarlarını kullanır.
- Sunucu her talep ve fotoğraf isteğinde rolü ve kullanıcının kayıtla ilişkisini denetler. Arayüzde bir bağlantının gizlenmesi tek başına erişim izni sağlamaz.
- SQLAlchemy sorgu değerlerini parametre olarak bağlar. Jinja, HTML şablonlarında kullanıcı metinlerini otomatik olarak kaçış dizilerine dönüştürür. Flask-WTF, veri değiştiren isteklerde CSRF belirtecini doğrular.
- Fotoğraf boyutu tarayıcıda ve sunucuda en fazla 5 MB ile sınırlıdır. Sunucu form alanları için ayrıca 64 KiB ayırır, dosya uzantısını ve imzasını denetler. Canlı ortamda fotoğraflar Supabase Storage içindeki özel `issue-photos` alanında, yerel kurulumda `instance/uploads/` dizininde saklanır.

## Yerel kurulum

Python 3.12, Git ve çalışan bir PostgreSQL sunucusu gerekir. Aşağıdaki komutlar Windows PowerShell içindir.

### 1. Kaynak kodunu ve bağımlılıkları hazırlayın

```powershell
git clone https://github.com/gek18/WVU.git
cd WVU
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

### 2. PostgreSQL bağlantısını ayarlayın

PostgreSQL’de uygulamaya özel bir kullanıcı ve bu kullanıcının sahibi olduğu boş bir `dorm_maintenance` veritabanı oluşturun. Kullanıcının şema içinde tablo ve indeks oluşturabilmesi gerekir.

[.env.example](.env.example) dosyasındaki örnek değerleri yerel `.env` dosyanızda değiştirin.

| Değişken | Açıklama |
| --- | --- |
| `SECRET_KEY` | Oturum imzası için rastgele bir değer. Üretmek için `py -3.12 -c "import secrets; print(secrets.token_hex(32))"` çalıştırın. |
| `DATABASE_URL` | Uygulama bağlantısı. Örnekteki kullanıcı, parola, sunucu, port ve veritabanını kendi kurulumunuza göre düzenleyin. Paroladaki özel karakterleri URL biçiminde kodlayın. |
| `TEST_DATABASE_URL` | Yalnızca testler için gereklidir. Ayrı bir kullanıcıyla erişilen, adı `_test` ile biten farklı bir PostgreSQL veritabanı kullanın. |

`.env` dosyasını, bağlantı bilgilerini, yüklenen fotoğrafları ve veritabanı yedeklerini kaynak koduyla paylaşmayın.

### 3. Tabloları oluşturun ve uygulamayı başlatın

```powershell
.\.venv\Scripts\python.exe -m flask --app run db upgrade
.\.venv\Scripts\python.exe -m flask --app run create-manager
.\.venv\Scripts\python.exe -m flask --app run run
```

`create-manager` komutunu ilk yönetici hesabını oluştururken bir kez çalıştırın. Sonraki açılışlarda yalnızca son komut yeterlidir.

[Yerel giriş ekranını](http://127.0.0.1:5000/login) açın. Yönetici hesabıyla bir oda ve teknisyen oluşturun. Öğrenci kaydından sonra **Odalar ve Ekip** ekranından öğrenciye oda atayın. Öğrenci artık bakım talebi açabilir.

### Testler

`TEST_DATABASE_URL` için örneğin `dorm_maintenance_test` adlı ayrı bir veritabanı oluşturun. Test kullanıcısına yalnızca test veritabanında şema oluşturma ve silme yetkisi verin.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

Testler geçici şemalarda çalışır. Kapsamda rol denetimleri, oda kapasitesi, fotoğraf erişimi, durum geçişleri, API yanıtları ve CSRF koruması bulunur.

## REST API

API, web arayüzüyle aynı oturumu ve yetki kurallarını kullanır. JSON biçimindeki POST ve PATCH isteklerinde `Content-Type: application/json` başlığını ve sayfadaki `meta[name="csrf-token"]` değerini taşıyan `X-CSRFToken` başlığını gönderin.

| Yöntem | Yol | Kullanım |
| --- | --- | --- |
| GET | `/api/issues` | Oturum açan kullanıcının görebildiği talepleri listeler. |
| GET | `/api/issues/{id}` | Talep sahibine, görevli teknisyene veya yöneticiye ayrıntıları döndürür. |
| POST | `/api/issues` | Etkin oda ataması olan öğrencinin başlık ve açıklamayla talep açmasını sağlar. |
| PATCH | `/api/issues/{id}/status` | Atanan teknisyen durumu önce `in_progress`, ardından `closed` olarak günceller. |
| GET | `/api/reports/technicians` | Yöneticiye teknisyen bazında atanan ve kapanan talep sayılarını ve dakika cinsinden ortalama çözüm süresini döndürür. |

## Canlı ortam

[Render yapılandırması](render.yaml), Gunicorn ile Flask uygulamasını başlatır. [Başlangıç betiği](prepare_render.py) Supabase üzerinde `yurttakip` şemasını, özel fotoğraf alanını ve ilk yönetici hesabını hazırlar. Yerel kayıtlar kendiliğinden aktarılmaz.

Render ortam değişkenlerinde `DATABASE_URL` için Supabase **Session pooler** bağlantısını (5432), `SUPABASE_SECRET_KEY` için yalnızca sunucuda kullanılacak gizli anahtarı tanımlayın. İlk yönetici için `MANAGER_EMAIL` ve 12–128 karakterlik `MANAGER_PASSWORD` gerekir. Render, `SECRET_KEY` değerini otomatik üretir.

Ücretsiz barındırmada uzun süre kullanılmayan uygulamanın ilk açılışı gecikebilir. Supabase projesi duraklatılırsa bağlantının yeniden kurulabilmesi için projenin Supabase panelinden etkinleştirilmesi gerekir.

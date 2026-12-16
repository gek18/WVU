# YurtTakip — Öğrenci Yurdu Oda ve Bakım Talebi Yönetimi

Web Programlama ve Veritabanı Sistemleri dersi için hazırlanmış çok dilli bir web uygulaması. Öğrenci, teknisyen ve yönetici rolleri; oda yönetimi; bakım talepleri; teknisyen ataması; durum geçmişi; öğrenci geri bildirimi ve performans raporlarını içerir. Arayüz Türkçe, İngilizce ve Arapça kullanılabilir; dil seçimi üst menüden yapılır ve Arapça görünüm RTL düzenine geçer. Üniversite logosu [Siirt Üniversitesi kurumsal kimlik sayfasındaki](https://siirt.edu.tr/detay/kurumsal-kimlik/578254.html) resim kaynağını kullanır.

## Gereksinimler

- Python 3.9 veya üzeri
- PostgreSQL 18 ve psycopg 3
- Bootstrap ve DM Sans için internet bağlantısı

## Windows'ta çalıştırma (PowerShell)

Bu bilgisayardaki özel kurulumda PostgreSQL yalnızca 127.0.0.1:55432 üzerinde dinler. Bilgisayarı yeniden başlattıktan sonra proje klasöründe:

```powershell
.\.venv\Scripts\python.exe start_local.py
```

Diğer kurulumlarda PostgreSQL sunucusunda ayrı sahipleri olan `dorm_maintenance` ve `dorm_maintenance_test` veritabanlarını oluşturun. Test rolüne yalnızca test veritabanına erişim verin. Aşağıdaki kurulumda .env dosyasına kendi bağlantı adreslerinizi ve rastgele bir SECRET_KEY yazın.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
flask --app run.py db upgrade
flask --app run.py create-manager
flask --app run.py run --debug
```

`http://127.0.0.1:5000` adresini açın. Yönetici hesabıyla oturum açıp odaları ve teknisyenleri ekleyin. Sonra bir öğrenci hesabı oluşturup odaya atayın.

PowerShell sanal ortamı etkinleştirmeyi engellerse yalnızca mevcut terminal oturumu için şu komutu çalıştırıp etkinleştirme adımını tekrarlayın:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Roller ve işlevler

- **Öğrenci:** Hesap oluşturur, kendisine atanan odayı görür, fotoğraflı bakım talebi gönderir, yalnızca kendi taleplerini takip eder. Atanmamış açık talebi düzenleyebilir veya silebilir.
- **Yönetici:** Oda ekler, düzenler, siler (yalnızca geçmiş kaydı yoksa), öğrencilere oda atar, atamayı sonlandırır, teknisyen/yönetici hesapları açar, teknisyen bilgilerini düzenler, bakım kaydı olmayan teknisyenleri siler, oda bazında arıza geçmişini görüntüler, talepleri teknisyenlere yönlendirir ve raporları inceler.
- **Teknisyen:** Yalnızca kendisine atanan talepleri görüntüler; onarıma başlatır ve talebi kapatır.

Giriş sayfası `/login` üzerinden öğrenci, teknisyen veya yönetici giriş ekranlarından biri seçilir. Doğrudan yollar `/login/student`, `/login/technician` ve `/login/manager` şeklindedir; her ekran yalnızca kendi rolündeki hesabı kabul eder. Öğrenci, kendisine ait ve teknisyen tarafından kapatılmış talep başına 1–5 yıldız ve isteğe bağlı yorum gönderebilir.

Durum akışı: `open` → `assigned` → `in_progress` → `closed`. Her geçişte kullanıcı, zaman, önceki ve yeni durum kaydedilir. Görseller JPG/PNG/WEBP olmalı ve 5 MB sınırını aşmamalıdır.

## Veritabanı ve geçişler

Şema sekiz ilişkili tablo içerir: `users`, `rooms`, `room_assignments`, `maintenance_skills`, `technician_skills`, `issues`, `issue_status_history` ve `issue_ratings`. ER diyagramı ve 3NF gerekçesi [`docs/database-design.md`](docs/database-design.md) dosyasında; rubrik bazlı mevcut ilerleme değerlendirmesi [`docs/rubric-progress.md`](docs/rubric-progress.md) dosyasındadır.

Şema modelinde değişiklik yaptıktan sonra:

```powershell
flask --app run.py db migrate -m "describe schema change"
flask --app run.py db upgrade
```

Mevcut kurulumlarda bu sürüme geçerken `flask --app run.py db upgrade` komutunu çalıştırarak `issue_ratings` tablosunu oluşturun.

## REST API

API aynı oturum ve rol denetimlerini kullanır. CSRF koruması açıktır. Tarayıcı tabanlı JSON POST/PATCH istekleri `X-CSRFToken` başlığında HTML içindeki `<meta name="csrf-token">` değerini göndermelidir.

| Yöntem | Yol | Yetki |
|---|---|---|
| GET | `/api/issues` | Oturum açmış kullanıcı; sonuçlar role göre süzülür |
| GET | `/api/issues/<id>` | Talebin sahibi öğrenci, atanmış teknisyen veya yönetici |
| POST | `/api/issues` | Etkin oda ataması bulunan öğrenci |
| PATCH | `/api/issues/<id>/status` | Yalnızca o talebe atanmış teknisyen |
| GET | `/api/reports/technicians` | Yönetici |

POST örneği: `{"title":"Su sızıntısı","description":"Lavabonun altında bu sabahtan beri su sızıyor."}`. PATCH örneği: `{"status":"in_progress"}`. API JSON hata metinleri oturum diline göre çevrilir; makine tarafından kullanılan alan adları, durum kodları ve durum değerleri sabit kalır.

## PostgreSQL

Tüm ortamlarda PostgreSQL kullanılır. DATABASE_URL uygulamaya, TEST_DATABASE_URL ise adı _test ile biten ayrı test veritabanına bağlanır. Her test kendi geçici şemasında çalışır. Bağlantı adresleri için .env.example dosyasına bakın. Bu bilgisayarda .env ve DATABASE_URL yoksa ayarlar %LOCALAPPDATA%/YurtTakip/pg18/local.env dosyasından okunur.

Boş veritabanında `flask --app run.py db upgrade` mevcut geçişleri uygular. `deliverables/dorm_maintenance.sql` kişisel veri içermeyen şema örneğidir. Bu örneği ayrı bir boş veritabanında psql ile inceleyebilirsiniz. Aynı veritabanına hem SQL örneğini hem de geçişleri uygulamayın. Yedek alırken PostgreSQL verilerinin yanı sıra instance/uploads dizinini de koruyun.

## Dağıtım notları

- Dağıtım ortamında `SECRET_KEY` değerini uzun ve rastgele bir ortam değişkeniyle değiştirin.
- Üretimde `--debug` kullanmayın; HTTPS ve uygun bir WSGI sunucusu kullanın.
- Oturum çerezlerinin güvenliğini ve veritabanı ayarlarını barındırma ortamınıza göre yapılandırın.

## Testler

Proje kök klasöründe sanal ortam etkin durumdayken tüm birim ve entegrasyon testlerini çalıştırın:

```powershell
python -m unittest discover -v
```

Testler, ayrı PostgreSQL test veritabanı kullanarak oturum açma, rol yetkileri, oda atamaları, fotoğraflı talepler, teknisyen iş akışı, rapor API'si ve CSRF korumasını denetler.

### Render ve Supabase

1. Yeni bir Supabase projesi açın. Connect → Session pooler bağlantı adresini (5432) alın. Parola bölümüne gerçek veritabanı parolasını URL kodlamasıyla yerleştirin. API Keys bölümünden sunucuya özel sb_secret_ anahtarını alın.
2. Render üzerinde New → Blueprint ile render.yaml içeren GitHub dalını seçin. DATABASE_URL, SUPABASE_SECRET_KEY, MANAGER_EMAIL ve MANAGER_PASSWORD (12–128 karakter) değerlerini yalnızca Render paneline girin. SECRET_KEY otomatik oluşturulur.
3. Başlangıç komutu yurttakip şemasını, özel issue-photos alanını ve ilk yöneticiyi hazırlar. Yerel kayıtlar yüklenmez. İlk girişten sonra MANAGER_EMAIL ve MANAGER_PASSWORD ortam değişkenlerini kaldırabilirsiniz.
4. Önce onrender.com adresinde giriş, oda atama, fotoğraf yükleme ve erişim denetimini sınayın. Ardından Custom Domains bölümünde structacode.studio adresini ekleyin. Cloudflare DNS üzerinde Render’ın verdiği hedefi kullanın. Sertifika doğrulanana kadar DNS only seçin.

Ücretsiz Render hizmeti 15 dakika boşta kalınca uyuyabilir. Supabase düşük kullanımda projeyi bir hafta sonra duraklatabilir. Sunumdan önce iki hizmeti de kontrol edin.

# Proje 14 — İlerleme ve Rubrik Değerlendirmesi

Bu belge, `akış.pdf` içindeki Proje 14 tanımı, genel asgari proje koşulları ve 100 puanlık rubrik karşılaştırılarak hazırlanmıştır. Değerlendirme, depodaki kod ve dokümanlarda görülebilen kanıtlara dayanır; ders teslimi, canlı sunum ve sözlü savunma gibi repo dışı çalışmalar doğrulanamaz.

## Kısa özet

- Genel asgari koşulların 9’u karşılandı. Canlı dağıtım ve sunum bekliyor.
- Proje 14’ün sekiz özelliği ve teknisyen puanlaması uygulandı.

## Genel rubrik (100 puan)

| Aşama | Ölçüt | Puan | Durum | Kanıt / not |
|---|---|---:|---|---|
| 1 — Konu ve kapsam | Konunun açıklığı ve özgünlüğü | 2/2 | Tamam | Proje 14'e uygun yurt bakım yönetimi uygulaması ve üç rol mevcut. |
| 1 — Konu ve kapsam | Gerçekçi ve ölçülebilir kapsam | 2/2 | Tamam | Özellikler ve iş akışları README'de tanımlı. |
| 1 — Konu ve kapsam | Yazılı bildirimin zamanında ve eksiksiz teslimi | 0/1 | Kanıtlanamadı | Depoda teslim tarihi veya ders platformu kanıtı yok. |
| 2 — Veritabanı | ER diyagramının doğruluğu | 5/5 | Tamam | `docs/database-design.md` ilişkili varlıkları ve kardinaliteleri gösteriyor. |
| 2 — Veritabanı | 3NF normalizasyonu | 4/4 | Tamam | Aynı dokümanda 1NF, 2NF ve 3NF gerekçeleri yazılı. |
| 2 — Veritabanı | PostgreSQL şeması | 4/4 | Tamam | İki Alembic geçişi uygulandı. Sekiz tablodaki tüm kayıtlar kaynakla karşılaştırıldı. |
| 2 — Veritabanı | Tasarım kararlarının yazılı açıklaması | 2/2 | Tamam | Atama geçmişi, N:N beceriler, indeks ve puanlama kararları belgelenmiş. |
| 3 — Backend CRUD | Ana varlıklarda CRUD | 8/8 | Tamam | Oda, arıza ve teknisyen için kayıt geçmişini koruyan işlemler var. |
| 3 — Backend CRUD | Güvenli, parametreli veritabanı erişimi | 5/5 | Tamam | SQLAlchemy ORM sorguları kullanılıyor; interpolasyonlu SQL tespit edilmedi. |
| 3 — Backend CRUD | Route, form ve hata yönetimi | 4/4 | Tamam | Doğrulama, rol kontrolleri ve hata yanıtları mevcut; iş akışı testleri geçiyor. |
| 3 — Backend CRUD | Kod düzeni ve okunabilirlik | 3/3 | Tamam | Flask blueprint'leri, modeller, şablonlar, testler ve dokümantasyon ayrılmış. |
| 4 — Kimlik ve güvenlik | Kayıt, giriş, çıkış ve oturum | 7/7 | Tamam | Ayrı rol girişleri ve oturum akışları test ediliyor. |
| 4 — Kimlik ve güvenlik | Rol tabanlı yetkilendirme | 5/5 | Tamam | Öğrenci, teknisyen ve yönetici yetkileri hem sayfa hem API testlerinde kontrol ediliyor. |
| 4 — Kimlik ve güvenlik | Parola hash'i | 4/4 | Tamam | Parolalar hash doğrulamasıyla saklanıyor. |
| 4 — Kimlik ve güvenlik | SQLi ve XSS önlemleri | 4/4 | Tamam | ORM parametreleri, şablon kaçışları, CSRF ve sunucu tarafı doğrulama kullanılıyor. |
| 5 — API ve ORM | Uygun HTTP yöntemleri ve durum kodları | 8/8 | Tamam | GET/POST/PATCH uçları ve hata kodları test ediliyor. |
| 5 — API ve ORM | ORM kullanımı | 6/6 | Tamam | Veri erişimi SQLAlchemy modelleri üzerinden yapılıyor. |
| 5 — API ve ORM | Transaction ve indeksler | 3/3 | Tamam | ORM transaction'ları ve şemadaki indeks/kısıtlar mevcut. |
| 5 — API ve ORM | API'nin test edilmesi | 3/3 | Tamam | Yetki, doğrulama, oluşturma ve durum geçişi API testleri mevcut. |
| 6 — Teslim ve sunum | HTTPS ile canlıya dağıtım | 0/6 | Bekliyor | Depoda dağıtılmış uygulama adresi veya HTTPS kanıtı yok. |
| 6 — Teslim ve sunum | 12–15 dakikalık demo | 0/6 | Kanıtlanamadı | Repo dışı sunum henüz doğrulanmadı. |
| 6 — Teslim ve sunum | README, commit geçmişi ve yapı | 4/4 | Tamam | README, migration geçmişi, testler ve düzenli proje yapısı mevcut. |
| 6 — Teslim ve sunum | Sözlü savunma | 0/4 | Kanıtlanamadı | Bu ölçüt repo üzerinden değerlendirilemez. |

**Tahmini puan:** 4/5 + 15/15 + 20/20 + 20/20 + 20/20 + 4/20 = **83/100**. Bu resmi ders notu değildir.

## Proje 14'ün özellikleri

| Proje 14 işlevi | Durum | Açıklama |
|---|---|---|
| Öğrenciye oda atama ve doluluğu izleme | Tamam | Oda kapasitesi, etkin atama ve atama geçmişi yönetiliyor. |
| Fotoğraflı bakım talebi açma | Tamam | JPG/PNG/WEBP yükleme ve boyut sınırı var. |
| Talep durum akışı | Tamam | Açık → atanmış → işlemde → kapalı; her değişiklik geçmişe yazılıyor. |
| Yöneticinin uygun teknisyeni ataması | Tamam | Uzmanlığa göre atama yapılabiliyor. |
| Yalnız atanmış teknisyenin durumu güncellemesi | Tamam | Yetki kontrolleri sayfa/API akışlarında test ediliyor. |
| Odaya göre arıza geçmişi | Tamam | Yönetici açık ve kapanmış talepleri oda bazında görebilir. |
| Teknisyen iş yükü ve performans raporu | Tamam | Atama, kapatma ve ortalama çözüm süresi raporlanıyor. |
| Ortalama çözüm süresi istatistiği | Tamam | Kapanan taleplerin çözüm süresi hesaplanıyor. |
| Ek puan: kapanıştan sonra teknisyeni değerlendirme | Tamam | Öğrenci, atanmış teknisyen için 1–5 yıldız ve isteğe bağlı yorum bırakabiliyor. |

## Genel asgari koşullar

| Koşul | Durum |
|---|---|
| En az 3 ilişkili tablo (tercihen 5+) | Tamam — şemada 8 ilişkili tablo var. |
| En az bir 1:N ve bir N:N ilişki | Tamam — ör. oda-talep 1:N ve teknisyen-beceri N:N. |
| ERD ve 3NF açıklaması | Tamam — `docs/database-design.md`. |
| Kayıt, giriş, çıkış | Tamam — rol bazlı akışlar mevcut ve testli. |
| En az iki rol | Tamam — üç rol ve yetkilendirme mevcut. |
| En az üç varlıkta tam CRUD | Tamam — oda, arıza ve teknisyen. |
| REST API | Tamam — uçlar, yetki ve doğrulama mevcut. |
| Sunucu doğrulaması, hash, ORM ve SQLi/XSS temelleri | Tamam. |
| JOIN ve GROUP BY ile anlamlı rapor | Tamam — teknisyen iş yükü, çözümler ve puan özeti. |
| Dağıtım ve canlı demo | Bekliyor — canlı dağıtım henüz kanıtlanmadı. |
## Kalan işler

HTTPS dağıtımı, 12–15 dakikalık demo ve teknik savunma.

# BLG625 • Testleri geçen iki ajan yamasından hangisini seçmeli?

**13 Aralık 2026 | Çalışma planı | Hedef teslim 27 Aralık**  
Ninova için son tarih 28 Aralık 2026 saat 23.00, İstanbul. Rapor iki sütunlu A4 IEEE PDF, sunum 10 dakikalık PDF veya PPTX. Sunum günü 30 Aralık. [Ders yönergesi](yonerge.pdf), s. 1–4.

**14 Aralık uygulama durumu**
[Beş pilotun kodu ve alıştırma formu](../results/pilot.html) hazır. 69 çift teknik kontrolleri geçti. Bunların 50’si ana aday, 14’ü yedek. İlk katılımcının beş pilot yanıtı kayıtlı. Ana değerlendirme ve model çalışması henüz başlamadı. Ölçüt pilot ekranına eklendi. İki değerlendiricinin alıştırmada netleştirmesi bekleniyor.

**P01 alıştırması**
Scrapy’de eşit yükteki üç kuyruğu düşünün. Birinden son istek alındığında sıradaki seçimi takip edin. A için 371–403 ve 413–425, B için 372–412 ve 420–432 satırlarını inceleyin. `peek()` ve `pop()` aynı seçim kuralını kullanıyor. Hangisinin sırayı ilerlettiğini nereden anlıyorsunuz? Yarın eşitlik bozma kuralı değişirse hangi noktaları birlikte güncellemeniz gerekir? Her iki soruya iki yama için de cevap verin. Sistem oylarına bakmadan puanlarınızı kaydedin.

**Ölçüm kapsamı**
`src/analysis.py` pilotlarda her fonksiyonun çevrimsel ve bilişsel karmaşıklığını bir kez toplar. İç fonksiyonların gövdelerini üst fonksiyondan ayırır. Fonksiyon gövdelerindeki maksimum blok derinliğini ve modülün mantıksal satır sayısını ölçer. Bu dosyanın grafı modül içiyle sınırlı.

`src/repository.py` beş pilotun üçer sürümünde denendi. [Scrapy örneği](../results/graph.html) ayrı bir geliştirme ekranıdır. Depo grafı üst düzey importları, takma adları, self/cls çağrılarını ve kurucuda doğrudan oluşturulan bazı nesneleri izler. İç fonksiyonlar, dinamik yönlendirme ve kalıtım tam kapsanmaz. Çözülemeyen çağrılar ayrı saklanır. Bir bağlantının görünmemesi çağrının bulunmadığını kanıtlamaz. `get_quality_metrics` yalnız yönlendirme için kullanılır.

## 1. Karar ve araştırma sorusu

Bir geliştirici, aynı gereksinim için aynı kaynak sürümüne uygulanabilen iki alternatif çözüm görüyor. İkisi de benchmark kaydında başarılı. PoC, hangisinin anlaşılmasının ve ileride değiştirilmesinin daha kolay olduğunu öneriyor. İki çözüm denkse bunu belirtiyor. Öneriye dosya ve satır kanıtı ekliyor. Birleştirme kararı geliştiricide kalıyor.

**Ana soru**  
Statik metriklerle ilk LLM incelemesi aynı adayı seçemediğinde çağrı grafını araştıran ikinci ajanı çalıştırmak, aynı sayıda rastgele ikinci incelemeye kıyasla insanların tercihine uyumu artırıyor mu? Her örneği derinlemesine incelemeye göre çağrı sayısı, süre ve ücret nasıl değişiyor?

**Karşılaştırmalar**

1. M4, yalnızca Reviewer kullanan M2’ye göre insan tercihiyle uyumu artırıyor mu?
2. M4, eşit sayıda ikinci incelemeyi rastgele dağıtan M5’e göre daha başarılı mı?
3. M4’ün yönlendirdiği örneklerde araç erişimi, aynı ikinci incelemenin araçsız sürümü M6’ya göre ne kadar katkı sağlıyor?

Dersin 2. ve 5. seçenekleri yöntemi, 3. seçeneği incelenen kodu belirliyor. [TestGRAD](https://arxiv.org/abs/2610.10242) yeni testlerle adaylar arasında seçim yapıyor. [R4P](https://aclanthology.org/2026.findings-emnlp.1069/) birden fazla yamayı karşılaştıran bir doğrulayıcı eğitiyor. [ReviewBench-M](https://arxiv.org/abs/2612.07307) gerçek inceleme taleplerine yanıt veren kod değişikliklerini değerlendiriyor. Buradaki katkı, başarılı iki yama arasında **tasarım tercihi** için ikinci inceleme bütçesini metrik–LLM uyuşmazlığına göre dağıtma kuralını sınamak. Bu bir özgünlük gerekçesidir. Literatürde ilk olma iddiası yok.

## 2. Veri seçimi ve ilk karar noktası

[Kasım 2026 çalışmasının](https://arxiv.org/abs/2611.17440) [SWE-rebench çalışma kayıtları](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard-trajectories) içindeki `python_spring2026` bölümünü [görev tablosuna](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard) `instance_id` ile bağla. Görevler Mart–Mayıs 2026 döneminden. Aday yama için `model_patch`, başlangıç için `base_commit` kullan. Veri kümesindeki referans çözümü aday yapma.

| Sabitlenecek sürüm | Hugging Face revizyonu |
|---|---|
| Çalışma kayıtları | `ed7fa382d5a6bbdd1524a0fde184f76fc88982e8` |
| Görevler | `34d5a58864acf91613740a09ec5d205228dcfa39` |

**13 Aralık ön sayımı.** 37 dosyanın tamamında 18.468 kayıt ve görev tablosuyla eşleşen 110 Python görevi okundu. Aşağıdaki sayılar yama metni üzerinden hesaplandı.

| Filtre | Kalan |
|---|---:|
| OpenAI üretimi adayları çıkarınca en az iki başarılı kayıt bulunan görev | 94 |
| Farklı model adları, aynı tek Python üretim dosyası ve farklı kod satırları bulunan görev | 74 |
| Görev ve modül tekrarına izin vermeyen en büyük eşleştirme | **71 çift, 58 proje** |
| Ayrıca her yamada en çok 120 eklenen veya silinen kod satırı şartıyla yeniden eşleştirme | **69 çift, 57 proje** |

Dosya yollarıyla test, örnek, belge ve benzeri dizinleri ayırdım. Karşılaştırmada boş satır ve yalnızca yorum içeren değişiklikleri çıkardım. Modül anahtarı proje ve dosya yolu. Bu sayım ön elemedir. Uygulama ve soyut sözdizimi ağacı (AST) doğrulamasının sonucu aşağıdadır. 120 satır sınırı insan incelemesi için önerilen başlangıç filtresi. 55 doğrulanmış birim çıkmazsa önce bu sınırı kaldırıp yeniden say.

### Uygulama denetimi

18.468 kayıttan OpenAI dışındaki 7.089 başarılı kaydı taradım. İki adayın modeli farklı olmalı. 120 satır sınırı odak modülündeki eklenen ve silinen kod satırlarının toplamıdır. 500.000 karakteri aşan ham yama metinleri, karma üretim dilleri, desteklenmeyen yollar ve yeni veya silinen odak modülleri kapsam dışında kaldı. Test ve belgeler yama uygulanırken korunur, kalite incelemesine katılmaz.

- 72 görevden 74 görev ve dosya eşleşmesi çıktı. Bazı görevlerde birden fazla dosya seçeneği var.
- Her eşleşmede tohumdan türetilen sırayla, aynı kaynak sürümünün değişen dosyalarına ayrı ayrı uygulanabilen ilk uygun çift arandı. Bir adayda `git apply` başarısız oldu. Aynı görev için başka bir adayla uygun çift bulundu.
- Her çiftte üç modülün AST’leri karşılaştırıldı. Yorum, biçim veya docstring farkı tek başına kabul edilmedi. Test başarısı veri kümesinden geliyor. İşlevsel testler yeniden çalıştırılmadı.
- Tekrarları kaldıran eşleştirme 57 projede 69 çift verdi. 5 pilot 4 projeden, 50 ana aday 43 projeden, 14 yedek 14 projeden geliyor. Aynı proje farklı gruplarda bulunabilir. `data/sample.json` dosyasındaki aday kimlikleri ve SHA-256 özetleri kör değerlendiricilerden ayrı tutulur.

**Körleme kontrolü**
Altı ana ve bir yedek görevdeki uyarılar incelendi. Kod önerileri, bağlantılar ve özel işaretlemeler yerine gereksinimleri koruyan kısa İngilizce görev metinleri `src/prompts.py` içinde görev kimliğine bağlandı. İnsan ve model girdilerinde aynı `issue_for` işlevini kullan. Otomatik tarama bütün ipuçlarının kaldırıldığını garanti etmez. Örneklem kilidinden önce son metin kontrolünü ve lisans kayıtlarını tamamla.

**Yazılım birimi** bir Python modülü. Bir gözlem, aynı görev ve aynı temel modül için iki aday değişikliktir. İki aday tek gözlemdir. Aynı görevi ya da aynı proje ve dosya yolunu iki kez sayma. Python modülü seçimi, yeni yardımcı fonksiyonlara taşınan karmaşıklığın da incelenmesini sağlar.

1. `resolved=1` olan farklı üretici modellerin adaylarını al. Hakemin model ailesini üreticilerden ayır. Başarı kaydı, iki adayın her girdide eşdeğer olduğunu kanıtlamaz.
2. Önce aynı Python modülüne dokunan ve başka üretim kodu değiştirmeyen iki yama ara. Test, dokümantasyon ve üretilmiş kodu değerlendirmeden ayır. Her adayı temiz başlangıç kopyasına ayrı uygula. Sözdizimini denetle. Uygulanamayanları ve yalnızca biçim veya yorum farkı taşıyan çiftleri gerekçesiyle kaydet.
3. Modülün özgün yolu ile AST'sini doğrula. Çiftler arasında seçim yaparken metrik değerine, uyuşmazlığa veya insan tercihine bakma. Sabit tohum 625 ile farklı görev ve modül sayısını en yüksek tutan eşleştirmeden 5 pilot ve 50 ana örnek seç. Yedekleri aynı anda sırala. Pilot ana deneye girmesin.
4. 55 uygun görev ve modül çıkmazsa önce [Temmuz 2026 çok dilli bölümünün](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard-trajectories) Python görevlerini aynı kuralla tara. Gerekirse birden fazla modüle dokunan yamaları ayrı bir grup olarak kabul et. Ortak odak modülünü alfabetik sırayla önceden belirle, diğer değişiklikleri de göster. Yine 5 pilot ve 50 ana birim sağlanamazsa tam deneyi başlatma. Kapsamı yeniden değerlendir.
5. Örneklemi kilitlemeden önce proje sahipliği, lisans, kaynak URL'si, temel commit, iki yama özeti, adayların üreticileri ve dışlama nedenlerini kaydet. Hakeme ve etiketleyiciye verilen kopyalardan üretici adı, referans çözüm, araç günlükleri, test sonucu ve metrikleri çıkar.

**Eğitim verisi kontrolü.** [tigerless-labs/agent-memory](https://github.com/tigerless-labs/agent-memory) projesinin ilk Git kaydı 1 Eylül 2026 (`d048d19dc0f8d531d4226b151b17ee14810f41cb`). Ön incelemede Claude ortak yazarlığı belirtilen 53 commit içinde 150 ayrı değişmiş fonksiyon veya metot bulundu. Ortak yazarlık tam otomatik üretimi kanıtlamaz. Hakem seçilince kesim tarihi ve model sürümünü yeniden doğrula. Bu projeden farklı modüllerde, sözleşmesi korunmuş 10 önce/sonra çiftini ayrı bir kontrol olarak hedefle. Aynı kör tercih ölçütünü, istemleri ve tekrarları kullan. Tek bir değişikliğin önce/sonra sürümleri iki başarılı ajan yaması sayılmaz. Sonuçları ayrı tabloda ver, 50 ana birime ekleme. Bu kontrol tek başına ezberlemeyi veya yokluğunu kanıtlamaz.

## 3. PoC nasıl karar verecek?

**Girdi** aynı görevin kısa tanımı, temel sürüm ve anonim A/B yamaları. **Çıktı** tercih, iki kalite puanı, dayanak olarak kullanılan dosya ve satırlar, varsa ikinci incelemeyi başlatan neden, araç geçmişi, süre ve ücret. Araç kod yazmaz, yamaları birleştirmez. Refactoring önerisi tek cümlelik isteğe bağlı bir çıktıdır.

| Adım | Uygulama |
|---|---|
| Statik analiz | Her aday için temel sürüme göre odak modülünde toplam çevrimsel karmaşıklık, toplam bilişsel karmaşıklık, en yüksek iç içelik ve mantıksal satır farkını hesapla. Yeni ve silinen fonksiyonları hesaba kat. Aynı fonksiyonu iki kere sayma. |
| Metrik tercihi | Her ölçütte değişimi daha düşük olan adaya bir oy ver. Örneğin −2, −1’e üstün gelir. Eşit ölçütler oy kullanmasın. Oylar eşitse sonuç “denk”. Eşit ağırlık ve ilişkili ölçütlerin aynı etkiyi birkaç kez sayabilmesi sınırlılıktır. |
| İlk inceleme | Reviewer görev ve kodla bağımsız değerlendirme yapar. Ek araç çağırmaz. |
| Yönlendirme | Metrik tercihi ve Reviewer aynı adayı seçerse ilk kararı koru. Diğer durumlarda, iki taraf da “denk” dediğinde dahi, Investigator kararını kullan. |
| İkinci inceleme | Investigator önceki oyları görmez. Aynı girdiye ek olarak `get_callers`, `get_callees`, `get_function_source`, `get_dependencies` ve `get_changed_blocks` arasından en fazla dört salt okunur araç çağrısı seçer. İki adaya da erişebilir. Çözümlenemeyen dinamik çağrıları “bilinmiyor” diye kaydet. |
| Raporlama | Son kararın kaynağını ve kod kanıtını göster. Geçersiz yanıt veya zaman aşımı olursa “karar üretilemedi” olarak sakla. Bunu “denk” ile birleştirme. |

İlk aday model [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna). İki rol için aynı sürümü ve desteklenen aynı çıkarım ayarlarını kullan. Pilot için JSON geçerliliğini, doğru araç çağrısını, kanıt satırlarının bulunmasını ve maliyeti ölç. Model veya istem değişirse pilotu yeniden çalıştır. Modeli ana etiketlere göre seçme.

## 4. Deney ve insan referansı

Pilot için iki kişi aynı beş görevi değerlendirir. Ana çalışmanın önerilen dağılımında 10 gönüllü kişi başına 10 görevi inceler. Her görev iki farklı kişiye ters A/B yönünde verilir. Katılımcı sayısını ve dağılımı veri toplamadan önce kesinleştir. Görev sırasını karıştır. Katılımcılar birbirlerinin puanlarını ve sistem çıktılarını görmez. Eşleştirme anahtarını ayrı tut. Önce bireysel puanları sakla, sonra anlaşmazlıkları tartış. Uzlaşma yoksa kaydı işaretle ve sayısını raporla. Bilgi yetersiz yanıtlarını denk sayma. Her analizde kullanılan görev sayısını belirt.

- **Anlaşılabilirlik** için bir geliştiricinin davranışı takip ederken kaç ayrı noktayı birlikte düşünmesi gerektiğini değerlendir.
- **Değiştirilebilirlik** için benzer bir kural değiştiğinde kaç bağımsız dalı ya da kopyalanmış parçayı güncellemek gerekeceğini değerlendir.
- Her nitelik için −2 belirgin A üstünlüğü, −1 hafif A üstünlüğü, 0 denk, +1 hafif B üstünlüğü, +2 belirgin B üstünlüğü anlamına gelir. Genel tercihi ayrıca A, B veya denk olarak gerekçeyle kaydet. Puanları toplama. İnsanlardan iki patch’e dayalı somut bir gerekçe iste. Satır numarası isteğe bağlıdır. Sistem çıktısında en az bir kod konumu iste.
- Her rol için iki farklı istem kullan. İlki tanımlardan, ikincisi gözlenebilir kod kanıtlarından başlar. Her girdiyi her istemle üç bağımsız kez çalıştır. İki rol aynı tekrar içinde aynı A/B sırasını görsün. Yönü kayıt sırasında ortak kimliğe çevir. İstem başına üç tekrar boyunca sırayı sabit tut. Sıra etkisini ayrıca pilotta ters çevrilmiş çiftlerle kontrol et.

### Aynı kayıtlarla altı yöntem

| Yöntem | Hangi karar kullanılır? |
|---|---|
| M1 | Statik metrik oyu |
| M2 | Her zaman Reviewer |
| M3 | Her örnekte yalnızca Investigator. İlk kararı görmediği için maliyete Reviewer çağrısı eklenmez. |
| M4 | Uyuşmazlık veya denklik varsa Investigator, aksi durumda Reviewer |
| M5 | Her istem ve tekrarda M4 ile aynı sayıda rastgele örneği Investigator’a gönder. Seçimi 1.000 kez benzeterek dağılımı göster. |
| M6 | M4’ün yönlendirdiği aynı örneklerde yeni, araçsız bir Investigator çalıştır. Diğer örneklerde aynı Reviewer kararını kullan. |

M6 kontrolü için görev, A/B sırası, başlangıç mesajları, rol, model ve çıkarım ayarları eşleşir. M6 çağrısına araç tanımları, M4 geçmişi, metrik oyları ve ilk karar verilmez. Geçersiz ilk kararda M4 ve M6 sonuçları eksik olarak kaydedilir. İkinci inceleme hatası yalnız ilgili koşulu etkiler.

M4–M6 farkını önce yönlendirilen örneklerde, sonra tüm örneklerde eşleştirilmiş olarak raporla. Kaç kararın düzeldiğini ve kaçının bozulduğunu say. Araç çağırmayan M4 örneklerini de dahil et. Bu karşılaştırma araçlara erişim olanağının etkisini ölçer. Ek bağlam, çağrı sayısı ve işlem süresi de değişebileceğinden tek bir aracın nedensel etkisini ayırmaz.

Deney sırasında Investigator’ı bütün çiftlerde çalıştır. Böylece M4 ve M5'in kaçıracağı hatalar da görülebilir. Yönlendirmeyi her tekrar için saklanan kararlar üzerinden yeniden hesapla. Uygulama demosunda yalnızca M4'ün gerektirdiği çağrıları yap. M5 ikinci inceleme **sayısını** eşitler, gerçekleşen token maliyeti değişebilir. M4 maliyetine ilk incelemelerin tamamını ve yönlendirilen ikinci incelemeleri dahil et. M3’ten pahalı çıkması da mümkündür.

**Birincil sonuç** her yöntemin A/B/denk kararının insan uzlaşmasıyla tam uyumu. Her tekrardaki doğru kararı 1, diğerlerini 0 olarak kodla. Önce aynı örneğin altı sonucundaki uyum oranını, sonra görevler genelinde ortalamayı al. Sistem hatalarını paydada tut. M4 ile M5 arasındaki farkı ve M4'ün M2'ye göre düzelttiği veya bozduğu kararları ver. M3 ile M4'ün uyum ve maliyet farkını birlikte göster. Uyuşmazlık çok azsa kazanç hakkında güçlü çıkarım yapma.

**Ek ölçümler** arasında A ve B için ayrı ayrı bire karşı diğerleri düzeninde precision, recall ve F1, sıralı puanlarda Kendall τ-b, tekrarlar ve istemler arasında karar değiştirme oranı bulunur. İnsan uyumunu uzlaşmadan önce ölç. Her görevde farklı kişi çiftleri varsa ham uyumu ve Krippendorff α değerini raporla. Nitelik puanlarında sıralı, genel tercihte nominal ölçek kullan. Ağırlıklı Cohen κ ölçümünü yalnız aynı iki kişinin tüm görevleri puanladığı tasarımda sıralı puanlara uygula. Görev düzeyinde eşleştirilmiş 10.000 bootstrap tekrarıyla %95 güven aralığı ver. Aynı projede kümelenmeyi proje bazında yeniden örnekleyerek kontrol et. Altı çağrıyı altı bağımsız görev sayma. Sınıf başına destek sayılarını göster. 15–20 civarında pozitif örnek yoksa ilgili sınıf sonuçlarını betimleyici olarak yorumla.

**Maliyet** için 50 ana çift × 2 istem × 3 tekrar × 2 rol = 600 rol çalıştırması. Ana deneyde M6 için yönlendirilen her görev–istem–tekrar başına bir ek araçsız rol çalıştırması gerekir. Ana toplam 600 ile 900 arasındadır. 5 pilot ve 10 ek çift aynı düzenle 180 ile 270 arasında rol çalıştırması daha ekler. Araçlarla devam eden konuşmalar ve ters sıra kontrolü ek API çağrıları üretir. Tam koşudan önce pilotta ölçülen girdi, çıktı ve araç kullanımıyla tahmin yap. Gerçek deney bütçesini ve M4 kullanımında beklenen maliyeti ayrı raporla.

### Veri toplama sırasında yapılacaklar

- Tek dinamik ana grubun kimliğini ve veri sürümünü kaydet. Alıştırma kayıtlarını ayır. Dağıtım kişi başına en fazla 10 görev ve görev başına iki yanıt hedefler. Katılımcı sayısı baştan sabit değildir. Aynı grubun bağlantısını kullan.
- İzleme sırasında yalnızca katılım, süre ve kapsama sayılarını gör. Model istemlerini ve yönlendirme kuralını pilot görevlerde geliştir. Ana yanıtları model seçimi ve istem düzenleme için kullanma.
- Gönderilen yanıt, iki geçerli tercih ve uzlaşma sağlanan görev sayılarını ayrı raporla. Eksik katılımda önce tek yanıtlı görevleri tamamlamaya çalış. Çelişkili oyları otomatik olarak denk sayma. Aynı katılımcıların birden çok görevi değerlendirdiğini belirt.
- Önce kayıtlı örnek çıktılarla karar, araç bütçesi, satır doğrulama ve maliyet günlüğünü sına. Ardından beş pilotta gerçek model maliyetini ölç. Ana koşudan önce deney ayarlarını sabitle.

## 5. Teslim takvimi

| Tarih | Yapılacak iş | Aşamanın bittiğini nasıl anlayacağız? |
|---|---|---|
| 13 Aralık | Yöntem ve ön sayım | Bu plan ve veri koşulları kayıtlı. |
| 14–15 Aralık | Aday bulma ve kaynak sürümü kontrolü | Önce tek görevde iki yama temiz kopyalara uygulanıyor. Sonra en az 55 farklı görev ve modül doğrulanıyor. |
| 16 Aralık | Beş örnekle insan alıştırması | Ölçüt, kör formlar ve örneklem sabit. İki değerlendiricinin süre tahmini belli. |
| 17–19 Aralık | Bağımsız etiketleme ve statik analiz | İnsanlar etiketlerken yazılım yalnız pilot verisiyle deneniyor. Metrik oyu ve çağrı grafı kontrol edilmiş. |
| 20–21 Aralık | Uzlaşma ve iki rolün pilotu | İnsan etiketleri kilitli. Araçlar gerçek satırlara işaret ediyor. İstemler, model ve ücret tahmini kayıtlı. |
| 22–23 Aralık | Ana koşular ve ayrı sızıntı kontrolü | Her girdi, istem, tekrar ve rol için bir sonuç veya açıklanmış hata var. |
| 24–25 Aralık | Analiz ve gösterim | Altı yöntem tablosu, güven aralıkları, maliyet, varsa düzelen ve bozulan kararlardan birer örnek hazır. |
| 26–27 Aralık | Rapor, slaytlar ve prova | IEEE raporu, doğrulanmış kaynaklar, YZ kullanım beyanı ve 10 dakikalık sunum hazır. |
| 28 Aralık | Son kontrol ve Ninova | Dosyaları açıp kontrol et. Yüklemeyi saat 23.00’ten önce tamamla. |

**İlk çalışma oturumu tamamlandı.** Scrapy’nin `scrapy/pqueues.py` dosyasında iki yama ayrı ayrı uygulandı. Temel sürüm `2b174e348d88d19dd32135e8e483c4eb784aeca8`. [Pilot ekranında](../results/pilot.html) P01 örneğini seçerek üç sürümü yan yana inceleyebilirsin. Bu aşama için API anahtarı gerekmez.

**Demo** için ilk sürümde komut satırı ve tek bir okunabilir HTML raporu yeterli. İki yama, metrik oyları, seçilen komşu fonksiyonlar ve nihai öneri aynı örnek üzerinde izlenebilsin. Süre daralırsa canlı arayüzü ve refactoring önerisini çıkar. Birim sayısını, bağımsız etiketlemeyi, iki istemi ve üç tekrarı koru.

**Tekrarlanabilirlik** için model kimliği, tarih, parametreler, istem sürümleri, tohum, kod ve veri revizyonları, anonim etiketler, hatalar ve maliyetleri sakla. API anahtarlarını ve katılımcı kimliklerini pakete koyma. [Veri kullanım notlarını](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard-trajectories/blob/main/LEGAL.md) ve her kaynak projenin lisansını kontrol et. Paket hazır tutulur. Ninova'ya rapor ve sunum yüklenir.

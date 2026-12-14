# BLG625 • Tasarım kalitesine göre yama seçimi

Aynı görevi çözen iki ajan yamasından hangisi bakım açısından tercih edilmeli? Statik metriklerle ilk incelemenin uyuşmadığı durumlarda ikinci bir ajanın ne kadar fayda sağladığını sınayacağız.

**[Beş pilotu tarayıcıda aç](results/pilot.html)** · [Deney planı](docs/yama_secimi_plani.md) · [Ders yönergesi](docs/yonerge.pdf) · [Okuma notları](docs/literature_review.md)

## Yayındaki katılımcı sitesi

[Çevrimiçi site](https://blg625-patch-study-26.lastcastle2048.chatgpt.site) için bu bilgisayarda **[Yonetim.cmd](Yonetim.cmd)** dosyasını aç. Yönetim bağlantısı gizlidir. `results/raw/site-access.sqlite` dosyasını güvenli bir yerde yedekle ve paylaşma. [Pilot.cmd](Pilot.cmd) önceki yerel deneyi açar. Yerel yanıtlar çevrimiçi veritabanına aktarılmadı.

Havuzu, kişi sayısını ve kişi başı görev sayısını seç. **Atamaları gör** bölümünde kişi başına görevlerin sırası ve A/B yönü görünür. **Yeniden dağıt** örnekleri ve sıraları değiştirir. **Grubu ve bağlantıları oluştur** ile önizlemeyi sabitle. Katılımcılara farklı satırlardaki **Linki kopyala** düğmeleriyle birer bağlantı ver. Her bağlantı bir katılımcı kaydını açar. Aynı bağlantıyı iki kişiye gönderme. Bağlantıyı alan biri o kişinin yerine yanıt verebilir. Yanıtları grup seçerek indir.

Sabit grupta görev başına iki kişi atanır. Havuz büyüklüğü 50 veya 5'tir. Kişi sayısı × kişi başı görev sayısı çift olmalı ve havuzun iki katını aşmamalıdır. Daha küçük bir çarpım havuzun bir kısmını kullanır. Örneğin 20 × 5 ve 10 × 10 ana havuzun tamamını kapsar. 10 × 5 yalnızca 25 görevi kapsar. Farklı gruplar birbirinden bağımsızdır ve aynı görevleri içerebilir. Yeni ayarla oluşturulan grup önceki dağılımı değiştirmez.

## Veri ve yedekleme

Çevrimiçi gruplar Cloudflare D1 üzerindeki `DB` bağlantısının `reviews` tablosunda tutulur. Yerel pilot ve ana çalışma SQLite kullanır. **[Yedekle.cmd](Yedekle.cmd)** her çalıştırıldığında yeni bir `results/raw/backups/` alt klasörüne mevcut yerel veritabanlarını ve çevrimiçi çalışmanın `online.json` arşivini kaydeder. Çevrimiçi yedek için bu bilgisayardaki site anahtarı gerekir. Yönetici panelindeki **Tüm grupları yedekle** yalnızca çevrimiçi arşivi indirir.

Çevrimiçi arşiv grup ayarlarını, atamaları, taslakları ve yanıtları içerir. Erişim anahtarları dahil değildir. Bu bir veri arşividir. Aynı erişim bağlantılarını otomatik olarak geri yüklemez. Yerel SQLite yedekleri özel bağlantıları da içerir. Yedekleri gizli tut ve Git'e ekleme. Bu bilgisayarda Windows Görev Zamanlayıcı’daki `BLG625-Study-Backup` her gün Türkiye saatiyle 19.00’da çalışır. Kullanıcının oturumu açık olmalıdır. Kaçırılan çalıştırma ilk fırsatta başlatılır. Hata sonrası 15 dakika arayla üç yeniden deneme yapılır. `status.json` dosyasındaki `errors` listesi boşsa işlem başarılıdır. Arşiv klasör adlarında UTC kullanılır. Projeyi taşırsan görevdeki çalışma dizinini ve Python yolunu güncelle. Bu yedekler aynı bilgisayarda saklanır.

## Yerel katılımcı sitesi

Windows’ta [Pilot.cmd](Pilot.cmd) dosyasını çift tıkla. Açılan terminal çalıştığı sürece tarayıcıdaki **Araştırmacı paneli** kullanılabilir. Panelde bir katılımcının **Formu aç** bağlantısına tıkla. Bu bağlantı o kişinin kaydına yazar. Deneme için pilotu kullan. Üç seçim ve gerekçe zorunlu. Satır numarası isteğe bağlı. Formda satır numarasına tıklamak sürümü ve satırı otomatik seçer. “Taslak kaydedildi” yazısını gördükten sonra sekmeyi kapatabilirsin. Aynı bağlantı kaldığın yerden devam eder. Gönderilen karar kilitlenir.

Site yalnızca bu bilgisayarda çalışır. 127.0.0.1 adreslerini başka kişilere gönderme. Panelin bağlantısı tüm yanıtlara, katılımcı bağlantısı tek bir kişiye erişim verir. Bağlantıları gizli tut. Veri ve erişim anahtarları Git dışında `results/raw/pilot/study.sqlite` içinde saklanır. Terminali kapatmak kayıtları silmez. Panel, CSV veya JSON indirmeden önce gönderilmiş yanıtları yeniden okur. Taslaklar dışa aktarılmaz.

Pilot 2 × 5 görevlidir. Ana çalışma için örneklem sabitlendikten sonra `.\.venv\Scripts\python.exe -B -X utf8 src\study.py --main --open` kullan. Ana çalışma 10 × 10 görevli olup ayrı veritabanına yazar. Başlangıçta kaynaklar doğrulanır. İçerik değişirse yazılım eski yanıtları yeni örneklemle karıştırmayı engeller. İnternet üzerinden katılım için kaynak lisanslarını ve veri paylaşım koşullarını incele, kalıcı özel depolama ve HTTPS bulunan bir sunucuya taşı. Yerel geliştirme sunucusunu internete açma.

**Dışa aktarma** — `clarity`, `change` ve `choice` ortak aday sırasındadır. Negatif puan A’yı, pozitif puan B’yi destekler. Bilgi yetersiz olduğunda nitelik puanı boş, tercih `?` olur. `flip=1` gösterim sırasının ters olduğunu belirtir. JSON’daki `shown` alanı ve CSV’deki `shown_line` ile `shown_reason` katılımcının gördüğü sırayı korur. Satırdaki 0 başlangıç sürümüdür. `seconds` görevin ilk açılışından gönderimine kadar geçen saniyedir. Geçiş ekranındaki bekleme sonraki göreve dahil edilmez. `visible_seconds` görev ekranının görünür kaldığı yaklaşık süredir. Sekme görünürken verilen molaları da içerir. Taslak ve gönderim sırasında güncellenir. Tarayıcının aniden kapanması son aralığı kaybettirebilir. Önceki sürümde bu alan ölçülmedi ve boş kalır. `experience` sırasıyla 0, 1, 2, 3 kodlarıyla bir yıldan az, 1–3 yıl, 3–5 yıl ve 5 yıl üzeri Python deneyimidir. Paneldeki uyum iki geçerli genel tercih bulunan görevlerde ham eşleşme oranıdır.

## Çevrimdışı ilk deneme

1. `results/pilot.html` dosyasını Chrome veya Edge ile aç. İnternet veya API anahtarı gerekmez.
2. Sağ üstten bir pilot seç. İlk örnek Scrapy’de eşit yükteki kuyruklar arasında sırayla seçim yapılmasıyla ilgili. Görev metnini aç, değişen bölümleri veya tam dosyayı karşılaştır.
3. **Değerlendir** ile iki niteliğe puan ver, genel tercihini ve satır numarasıyla gerekçeni yaz. **Notları indir** seçeneği notları JSON olarak bilgisayarına kaydeder. İndirmeden kapatılan veya yenilenen sekmedeki notlar kaybolur.

**P01 için alıştırma.** Eşit yükteki üç kuyruktan biri boşalınca seçim nasıl devam ediyor? `pop()` ve `peek()` üzerinden aynı davranışı iki yamada da izleyin. Ölçütleri kodun üstündeki açılır bölümden okuyabilirsiniz.

## Çağrı grafı

[Scrapy grafını aç](results/graph.html). Bu ayrı ekran PoC incelemesi içindir. Kör puanlamayı önce pilot formunda tamamla. Başlangıç, A ve B arasında geçiş yap. `pop()` üzerinden seçim fonksiyonuna git veya **Dosyalar arası örnek** ile `qfactory` içinden `scrapy/utils/misc.py` dosyasına geç.

`src/repository.py` içindeki `snapshot` sabit commit arşivinden Python dosyalarını okur ve hedef dosyanın özetini doğrular. `Review` yalnız seçili modülü değiştirerek üç ayrı graf kurar. Kaynak ve çağrı satırları 1’den başlar. `get_changed_blocks` aralıkları Python dilimleri gibi sıfırdan başlar ve bitişi dışlar. Grafı yeniden üretmek için `.\.venv\Scripts\python.exe -B -X utf8 src\graph.py` çalıştır. HTML, kaynak kodunu içerir ve çevrimdışı açılır.

## Veri durumu

[SWE-rebench](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard-trajectories) kayıtlarından **69 ayrı görev ve modül çifti** doğrulandı. 5 pilot, 50 ana ve 14 yedek var. Başarı ölçütü benchmark'ın `resolved=1` kaydıdır. Kaynak dosyalarına iki yama ayrı ayrı uygulandı. Ortaya çıkan Python kodlarının başlangıçtan ve birbirinden farklı olduğu AST ile denetlendi. Üçüncü taraf projelerin testleri yeniden çalıştırılmadı.

Ana etiketleme ve model deneyi henüz başlamadı. `data/sample.json` üretici bilgilerini ve dosya özetlerini içerir. **Kör değerlendirme yapacak kişiler bu dosyayı açmamalı.** İşaretli altı ana görev ve bir yedek için tarafsız görev özetleri hazır. Ana örneklem henüz kilitli değil.

Pilotların dört metriğini ve modül içi çağrı grafını yeniden hesaplamak için `.\.venv\Scripts\python.exe -B -X utf8 src\analysis.py` çalıştır. Sonuçlar kör değerlendirmeyi korumak için yalnız `data/.cache/pilot-analysis.json` içinde saklanır. Etiketleme tamamlanmadan değerlendiricilere gösterme.

## Yeniden üretim

Git ve Python 3.14 ile sınandı. Bu bilgisayardaki `.venv` hazır. Yeni ortamda bir kez `python -m venv .venv` ve `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` çalıştır.

```powershell
.\.venv\Scripts\python.exe -B -X utf8 src\prepare.py
.\.venv\Scripts\python.exe -B -X utf8 src\report.py
.\.venv\Scripts\python.exe -B -X utf8 -m unittest discover -s tests -v
```

İlk komut sabit [görev tablosunu](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard) ve çalışma kayıtlarını okur, dokunulan kaynak dosyalarını GitHub’dan alır ve seçimi yeniden hesaplar. Önbellek `data/.cache/` altındadır. İkinci komut mevcut seçimden yalnız pilotları gösterir. Önbellek doluyken komutlar çevrimdışı da çalışır. Sadece ilk görevi sınamak için ilk komuta `--first` ekle.

`src/` içinde veri okuma, yama doğrulama, örnekleme ve raporlama ayrıdır. Testler `tests/` altındadır. Yönerge ve çalışma notları `docs/` altındadır. Çıktıları paylaşmadan önce [veri kullanım notlarını](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard-trajectories/blob/main/LEGAL.md) ve kaynak depoların lisanslarını kontrol et.

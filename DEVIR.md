# BLG625 · Oturum devir notu

**19 Aralık 2026 · İstanbul**

Bu dosyayı yeni oturumda önce oku. [Ana deney protokolü](docs/ana_deney.md), [GPU rehberi](docs/gpu_pilotu.md) ve [ders yönergesi](docs/yonerge.pdf) ayrıntıları içerir. Eski planlarda geçen RepoNormBench, fonksiyon etiketleme, Luna API ve başlangıç maliyet hesapları önceki tasarımlara aittir.

## Yeni oturumun ilk kontrolü

1. Bu notun sonundaki **Son çalışma ve sıradaki karar** bölümünü oku. Yereldeki sonuçlarla karşılaştır. Tamamlanmış ücretli bir deneyi tekrarlama.
2. `git status -sb` ve `git log -3 --oneline` çalıştır. Bu oturum başında ana dal `main`, son commit `18f9ce5`, yerel dal origin/main'in üç commit önündeydi. Site ayrı bir Git çalışma dizini olarak `?? site/` görünüyor. Sitedeki değişiklikleri ana repoya topluca ekleme.
3. Runpod panelinde eski ve yeni podların durumunu kontrol et. GPU modeli, saatlik ücret, SSH portu ve disk her yeni podda değişebilir. SSH adresini güncel panelden al. Özel anahtarı, erişim bağlantılarını, tünel bilgilerini veya kişi kayıtlarını Git'e koyma. Bu belgeye kimlik bilgileri eklenmedi.
4. 50 gerçek görevde koşu olup olmadığını `results/raw/main-v1/live/` içinde kontrol et. `simulation` altındaki 900 kayıt sentetiktir. Protokol değişmişse eski kayıtları silmeden ayrı çıktı klasörü kullan.
5. İnsan yanıtlarını model, istem veya eşik seçerken açma. Takip aşamasında sadece katılım ve kapsama sayıları gerekli.

## Teslim ve araştırma sorusu

İTÜ BLG625 Yazılım Tasarımı Kalitesi. Son teslim 28 Aralık 2026 saat 23.00, Ninova. Hedef 27 Aralık. A4 iki sütun IEEE raporu PDF, 10 dakikalık sunum PDF veya PPTX. Sunum günü 30 Aralık. Rapor ve slaytlar henüz hazırlanmadı. Kaynaklar, lisanslar, yeniden üretim adımları ve yapay zekâ kullanım beyanı son kontrolde yer almalı.

Aynı kodlama görevini çözmüş iki ajan patch’i arasında anlaşılabilirlik ve değiştirilebilirlik açısından insan tercihine daha yakın seçim yapmaya çalışıyoruz. Metrik oyu ile ilk LLM değerlendirmesinin çelişmesi veya denklik, ikinci ajanı çağırmak için iyi bir kural mı? İkinci ajanın ek maliyeti ve araç erişiminin katkısı ne? Kod otomatik değiştirilmez. `resolved=1` benchmark test kaydını gösterir. Davranış eşdeğerliğini kanıtlamaz.

## Veri ve uygulama

- [Örneklem](data/sample.json) Nebius SWE-rebench `python_spring2026` içinden sabit görev ve çalışma revizyonlarıyla üretildi. 69 doğrulanmış çiftin 5'i pilot, 50'si ana, 14'ü yedek. Seçilen P/S görevleri 1 Mart–12 Mayıs 2026 tarihli. [Modeller](configs/models.json) bu tarihlerden önceki revizyonlara sabitlendi. Eski depo kodlarının eğitimde bulunma riski devam ediyor. [Literatür](docs/literature_review.md) ve [araştırma planı](docs/yama_secimi_plani.md) tarihsel ayrıntılar içerir.
- `src/benchmark.py`, `pairs.py`, `prepare.py`, `report.py` ve `prompts.py` kaynakları hazırlar. Patch ve dosya özetleri doğrulanır. İnsan ve ajan aynı kör görev metnini alır. `main_inputs.py` 49 farklı ana commit arşivinden 50 görev indeksi hazırladı. Dagster S50 büyük arşiv istisnasıdır. Önbellek `data/.cache/` altında.
- `analysis.py` dört metrikte düşük değişime oy verir. Çevrimsel karmaşıklık, bilişsel karmaşıklık, azami iç içelik, mantıksal satır sayısı. `repository.py` salt okunur Python kaynak grafını kurar. Dinamik çağrılar ve çözümlenemeyen semboller sınırlılıktır.
- `code_context.py` ortak değişiklik pencerelerini, özgün satır numaralarını, kısa fonksiyon gövdelerini ve uzun kapsam başlıklarını korur. ±15 ve ±30 pilotta karşılaştırılır. `token_audit.py` model şablonlarını yerelde ölçer. En büyük görev S32. ±30 Devstral ilk Investigator girdisi 32.518 token, çıktı rezerviyle 32.768 sınırını aşabilir. ±15'te en büyük ilk girdi 25.330. Araç geçmişi ayrıca büyür.
- `workflow.py` LangGraph üzerinde metrik ve Reviewer adımlarını paralel yürütür. Reviewer araçsızdır. Investigator ilk oyu görmeden en fazla dört çağrı seçer. Araçlar `get_callers`, `get_callees`, `get_function_source`, `get_changed_blocks`, `get_dependencies`. `submit_decision` yalnızca son kararı iletir. Rol başına kanıt doğrulaması ayrı yapılır.
- `chat_policy.py`, `model_pilot.py` ve `experiment.py` iki İngilizce istemi ve rollerin JSON çıktısını yönetir. `visible-lines-v1` ile model sürüm/dosya/satır seçer. Alıntı o rolün erişebildiği koddan çıkarılır. Geçerli konum gerekçenin doğru olduğunu kanıtlamaz. Önceki P01 geliştirme denemelerinde JSON, araç adı ve alıntı hataları vardı. Bu denemeler pilot toplulaştırmasına dahil edilmez.

## Yöntemler ve analiz

| Yöntem | Kullanılan karar ve maliyet |
|---|---|
| M1 | Statik metriklerin tercihi |
| M2 | Yalnız Reviewer |
| M3 | Yalnız Investigator, tüm görevlerde |
| M4 | Her görevde Reviewer, metrikle anlaşmazlık veya herhangi bir denklikte Investigator'ın kararı |
| M5 | Her istem ve tohumda M4 ile aynı sayıda rastgele ikinci inceleme. 1.000 çekiliş, mevcut kararları kullanır |
| M6 | M4 ile aynı yönlendirme, ikinci rol araçsız ve bağımsız |

Deneyde M3 için her görevde Investigator çalıştığından logda araç kullanılması M4’ün mutlaka devreye girdiği anlamına gelmez. `escalated` alanına bak. M4 ve M5'in ikinci inceleme sayısı eşit, tokenları değişebilir. İnsan uzlaşmasıyla tam eşleşme birincil sonuç. Geçersiz kararlar paydada kalır. Yönlendirme, düzelen/bozulan kararlar, hata, araç, süre ve tokenlar ayrıca raporlanır. Altı ölçümü aynı görevin tekrarları olarak ele al. M4 farkları için 10.000 görev ve depo bootstrap örneklemesi planlandı.

## İnsan çalışması ve yedekler

[Çalışma sitesi](https://blg625-patch-study-26.lastcastle2048.chatgpt.site) özel katılımcı bağlantısı kullanır. Bağlantısız girişte davet ekranı normaldir. Yönetim için bu bilgisayarda `scripts/Yonetim.cmd`. Yönetim anahtarının yerel saklama alanı `results/raw/site-access.sqlite`. Paylaşma. Son bilinen canlı sürüm 6. Yeni yayın gerekiyorsa Sites üzerinden güncel canlı kaynağı aç. Yerel `site/` çalışma kopyasında eşitlenmemiş dosya olabilir.

Yönetimde dinamik grup, kişi başına görev sınırı, dengeleme, ters A/B gösterimi, taslak, görev başına görünür süre, kayıt ve dışa aktarma var. Mobilde Başlangıç/A/B sekmeleri, satır bölme ve yatay kaydırma var. Satır isteğe bağlı, gerekçe zorunlu. Çalışmadaki satır seçimi ile modelin kanıt doğrulaması farklı işlemlerdir.

D1 üzerinde `DB/reviews`, yerel pilot ve ana çalışmada SQLite. Windows görevi `BLG625-Study-Backup` saat 19.00 için kayıtlı. 19 Aralık 20.43.30 çalışması sonuç kodu 0. Elle yedek `scripts/Yedekle.cmd`. `results/raw/backups/20261219-174339-607692/online.json` içinde dört grup var. Bir grupta 10 gönderim, 10 farklı görev, iki yanıtlı görev 0. Bu yedek anlık durumu temsil eder. Henüz çift insan referansı üretilemiyor. Hedef 50 × 2 = 100 gönderim, dolayısıyla en az 90 ek geçerli değerlendirme gerekiyor. Çelişkiler veya bilgi yetersiz yanıtları ek katılım gerektirebilir. Tek ana grubu yönetimden doğrula. Başka gruplardaki test verilerini karıştırma.

Katılımcıların seçimleri yalnızca son analizde açılmalı. `main_analysis.py` belirtilen tek gruptaki onaylı gönderimleri kullanır. A/B tersliğini giderir, “?” yanıtını dışarıda bırakır, en az iki geçerli oy ve oybirliği ister. Uyuşmazlık denk sayılmaz. Ham uyum ve nominal Krippendorff alfa hesaplanır. İki ayrı nitelik için sıralı alfa ve Kendall τ-b henüz otomatik üretilmiyor. Önceki planda geçen ek eğitim sızıntısı kontrolü için 10 bağımsız çift ve canlı model A/B sırası testi de henüz tamamlanmadı.

## Dosyalar ve yeniden çalıştırma

Git'te kod, yapılandırma, `data/sample.json`, yerel HTML örnekleri ve belgeler var. Ham sonuçlar, SQLite, yedekler, erişim anahtarları, model ve depo önbellekleri Git dışında. Başka bilgisayara geçerken özellikle `results/raw/workflow`, `results/raw/main-v1`, `results/raw/backups` ve erişim dosyasını özel ve güvenli taşı. Sadece Git klonu kişisel sonuçları geri getirmez.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -B -X utf8 -m unittest discover -s tests
& $py -B -X utf8 src/main_inputs.py
```

Bu bilgisayarda Python 3.14 ve `requirements.txt` kullanılıyor. GPU ortamı Linux, Python 3.12, uv, Devstral ve GPT-OSS için vLLM 0.35.0, Llama için vLLM 0.24.0. `scripts/serve_pilot.py`, `src/model_files.py` ve `configs/models.json` dosyalarını dizinleriyle pod'a taşı. GPU'ya katılımcı veritabanını veya tüm yerel repoyu kopyalama. Önce `df -h /workspace /dev/shm` ve `nvidia-smi` ile kapasiteyi kontrol et. 50 GB overlay ve ayrı volume olmadığında bu koşuda model önbelleği 88 GB geçici RAM alanına alındı. Bu dosyalar pod kapatılınca kaybolabilir. Pod üzerindeki dizin `/workspace/blg625`.

```bash
cd /workspace/blg625
export HF_HOME=/dev/shm/blg625-hf
export HF_XET_CHUNK_CACHE_SIZE_BYTES=0
export UV_NO_CACHE=1
python3 scripts/serve_pilot.py llama --start
```

Çalışan sunucu varsa tekrar başlatma. Güncel paneldeki doğrudan TCP SSH bilgileriyle bağlantı kur. Örnek yerel port 18626. Tünel çalışırken başka bir PowerShell penceresinde aynı portu kullan.

```powershell
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:18626:127.0.0.1:8000 -p $port -i "$HOME/.ssh/id_ed25519" root@$ip
Invoke-RestMethod http://127.0.0.1:18626/v1/models
```

Pilotlar otomatik devam etmez. Tamamlanmış bir pilotu tekrar başlatmak yeni kayıt üretir. Aynı aralıkta yinelenen koşular özetleyicide reddedilir. Gerçek ana deneyde ise `src/main_run.py --profile devstral --port 18626 --live` komutu aynı ayarlarla tamamlanan hücreleri atlar. Yerel simülasyonun 900 kaydı eski kod parmak izine sahipse ayrı `--output` kullan. Eski manifesti değiştirme. Ayrıntılar [ana deney rehberinde](docs/ana_deney.md).

## Gerçek pilot kayıtları

Her modelde 5 görev × 2 istem × 2 pencere = 20 birim. Tek tohum 625, sıcaklık 0,2, azami 2.048 çıktı, 32.768 bağlam, aynı anda tek istek. Her birim birkaç LLM isteği içerir. Karşılaştırmalı serinin ilk klasörü `results/raw/workflow/20261216T214329801885Z`. Klasörler UTC zamanını kullanır. Her klasörde `runs.jsonl` var. Başarısız rol içeren serilerde `m5.jsonl` oluşturulmayabilir. Pilot aracı hatalı birim olduğunda geri kalan deneyleri sürdürüp en sonda 1 koduyla çıkabilir. Yeniden koşmadan önce her dosyadaki beş görev kimliğini doğrula.

17 Aralık İstanbul saatindeki ilk iki profil aynı RTX PRO 6000 Blackwell Server Edition 96 GB üzerinde, vLLM 0.35.0 ile koşuldu. Liste fiyatı 2,69 USD/saat. Son GPT-OSS klasörü `20261216T215854872548Z`. Aşağıdaki sayılar teknik geçerlilik ölçümleridir. Doğruluk için insan referansı gerekir.

- Devstral FP8, ±15 koşusunda 10/10 hatasız. Altı yönlendirmeden beşinde karar değişti. İki istemin M4 tercihleri beş görevden üçünde eşleşti. ±30 koşusunda 9/10 hatasız. P03 tanım isteminde geçersiz araç çağrısı var. Toplam 494,36 saniye.
- GPT-OSS MXFP4, Triton attention ile açıldı. 20 Investigator çağrı zincirinden hiçbirinde geçerli son karar alınamadı. Tüm rollerde 17 konum hatası, 6 çıktı sınırı hatası görüldü. Yönlendirme gerekmeyen durumlar sayesinde M4 ±15’te 5/10 ve ±30’da 3/10 geçerli sonuç verdi. Bu bulgu kullanılan entegrasyona özgüdür. Tek başına modelin kod kalitesini değerlendirme becerisini ölçmez.
- Ayrı P01 teşhis isteğinde GPT-OSS tek bir tamsayı yerine `372-398` gibi aralıklar ve bazı denemelerde sayısal metinler döndürdü. Daha düşük reasoning ve açık alan türü ile tek başına düzeltilemedi. Bu ek denemeler 20 birime dahil edilmedi. Aralıkları keyfî biçimde geçerli sayma. Sonraki teknik denemede modelin gördüğü her uygun satıra tekil bir kimlik verip araç kararını kısıtlı bir seçim olarak almayı sınayabilirsin. Protokol değişirse aynı koşullarla yeniden pilot yap.
- Yerel SQLite pilot verisinde 6/10 görev kaydı tamamlanmış, yerel ana veride 0/100. Bu sayılar çevrimiçi D1 arşivinden ayrıdır. Otomatik olarak birleştirme.

## Son çalışma ve sıradaki karar

19 Aralık'ta yeni podda NVIDIA RTX PRO 6000 Blackwell Workstation Edition 96 GB, sürücü 595.112.13 kullanıldı. SSH tüneli üzerinden localhost bağlantısı kuruldu. Model kimliği `llama-c862528b57a1`. Llama 3.3 70B W4A16, sabit Red Hat revizyonu. vLLM 0.35.0 ile compressed-tensors 0.20.1 eski `actorder=group` değerini reddetti. Ayrı ortamda vLLM 0.24.0 ve compressed-tensors 0.17.0 bu değeri kabul etti ancak eski sparsity alanını reddetti. Modelin sekiz safetensors dosyasını değiştirmeden yalnızca yerel yapılandırma kopyasından `format=dense` olan sparsity_config çıkarıldı. PyTorch 2.11.0+cu130, Transformers 5.27.1. Kurulum adımları sonradan `scripts/serve_pilot.py` içine alındı. Yeni podda betikle sıfırdan başlatma henüz denenmedi. Özgün podda elle oluşturulmuş `llama-dense` dizini, `dense.log` ve `dense.pid` kullanıldı.

Çalıştırılan yerel komut aşağıda. Bu kayıt geçmişi belgelemek içindir.

```powershell
& $py -B -X utf8 src/model_pilot.py --profile llama --port 18626 --live --radius 15 30
```

### Karşılaştırmalı pilot sonuçları

19 Aralık 21.08 itibarıyla 12 klasör × 5 görev = 60 karşılaştırmalı birim tamamlandı. Görev kimlikleri, revizyonlar, girdi özetleri ve üretim ayarları özetleyiciyle doğrulandı. Llama pilotu çıkış kodu 0 ile bitti. Tünel ve model sunucusuna artık ihtiyaç yok. Podun ücretli durumunu panelden ayrıca kontrol et.

| Model | Tüm roller geçerli ±15 / ±30 | M4 geçerli ±15 / ±30 | Kod inceleme aracı çağrısı toplamı |
|---|---|---|---|
| Devstral | 10/10 · 9/10 | 10/10 · 9/10 | 26 |
| GPT-OSS | 0/10 · 0/10 | 5/10 · 3/10 | 1 |
| Llama | 10/10 · 10/10 | 10/10 · 10/10 | 0 |

Llama her pencerede 5/10 kez ikinci incelemeye yönlendirildi ve bu beş kararın ikisi değişti. İki istemin M4 kararları ±15'te 4/5, ±30'da 2/5 görevde aynı. Toplam 352,96 saniye, 50 istek, 342.473 token ve yaklaşık 0,274 USD etkin işlem maliyeti. Investigator doğrudan `submit_decision` ile sonuca gidebiliyor. Bu işlem kod inceleme aracı sayılmaz. Araç erişimi ve araç kullanımı farklı ölçülmeli. İnsan referansı olmadan kararın düzelip düzelmediği bilinmiyor.

±15 ile Devstral için 300 birim yaklaşık 5,49 USD, Llama için 4,10 USD, toplam 9,59 USD etkin işlem tahmini. 5 pilot görev ana örneklemi temsil etmeyebilir. Bu bir harcama sınırı değildir.

[Özet CSV](docs/pilot_sonuclari.csv) her model ve pencere için iki istemin UTC klasörlerini son iki sütunda gösterir. İlk Llama klasörü `20261219T180223568578Z`. Özet komutu yereldir, GPU veya katılımcı verisi gerektirmez.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -B -X utf8 src/pilot_summary.py --start 20261216T214329801885Z --stop 20261219T180647101782Z --llama-hourly 2.79 --output docs/pilot_sonuclari.csv
```

Süreler işlenen birimlerin toplamıdır. `measured_usd` yalnızca bu süreyle liste ücretinin çarpımıdır. `estimated_300_usd` pilot ortalamasını 300 birime taşır. Kurulum, bekleme, kesinti ve daha uzun ana görevler hesaba katılmadı. GPT-OSS başarısız istekler nedeniyle eksik token bilgisi içeriyor. Hız veya doğruluk sıralaması çıkarma. Llama için kullanıcı listesindeki WK ücreti 2,79 USD/saat varsayıldı. Faturayı panelden doğrula.

47 yerel test geçti. Git commit veya push yapılmadı. README, DEVIR.md, GPU rehberi, sunucu betiği, profil testleri, özetleyici ve özet CSV yanında `src/experiment.py`, `src/order_check.py`, `src/token_audit.py`, `src/evidence_audit.py` ve `tests/test_order_check.py` değişikliklerini de gözden geçir.

### 19 Aralık · Çevrimdışı kontroller

Pilot sonrası iki kontrol yapıldı. GPU kiralanmadı ve insan tercihleri okunmadı. Aşağıdaki komutlar yerel önbellekleri kullanır.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -B -X utf8 src/order_check.py
& $py -B -X utf8 src/evidence_audit.py
```

**Sıra etkisi.** İlk komut özgün 60 pilot kaydını doğrular. P01–P05 için başlangıç sürümünü ve görev metnini korur, iki patch'i graf kurulmadan önce ters çevirir. ±15, tohum 625, iki istem. Sentetik model çıktıları karşılaştırılmaz. Statik M1 her iki istemde aynı beş görevde 5/5 tutarlı. Bu sadece beş farklı görevdir. Sonuçlar `results/raw/order-check/20261219T181124811170Z` ve `20261219T181134613921Z` altında. Canlı modelde sıra etkisi henüz ölçülmedi.

İleride bütçe onayı ve doğru sunucu bağlantısı varsa aynı komuta `--profile devstral --port 18626 --live` ekle. Llama sunucusuna geçince `--profile llama` seç. Her modelde yalnızca ters yönde 10 ek değerlendirme yapılır. Gerekirse tek istem için `--prompt definitions` veya `--prompt evidence` kullan. Aynı profil ve istemde mevcut canlı dosya varsa araç tekrarı durdurur. Yarım kalan dosyaları elle incele, otomatik devam yok. Ayrı tarihlerde çalıştırma ve örnekleme rastgeleliği de sonuçları etkileyebilir.

Her `summary.json` dosyasında `pairs` bütün görevleri, `valid` iki yönde de geçerli kararları sayar. `same_patch_or_tie` aynı patch veya iki denklik, `same_position` iki yönde de ilk ya da iki yönde de ikinci konum, `tie_switch` yalnızca tek yönde denklik demektir. `first_ab` ve `first_ba` ilk sütun tercihlerini sayar. M5 rastgele kontrol olduğu için kapsam dışında. Geçersiz çiftler toplamdan çıkarılmadan ayrıca raporlanmalı.

**GPT-OSS tanısı.** 20 Investigator sonucunda 17 görünür kanıt hatası ve 3 çıktı sınırı hatası, Reviewer'da ayrıca 3 çıktı sınırı hatası var. İkinci komut yerel GPT-OSS sohbet şablonunda ±15 için 55 görev × 2 istemde ilk Investigator mesajını inceler. 110/110 durumda `submit_decision` tanımında `evidence: any[]` görülüyor. Sistem mesajı alan adlarını veriyor, fakat araç imzasında iç türler ve seçenekler görünmüyor. Deneme sürümünde ana dosyadan tek bir görünür, boş olmayan satır için `A:25` gibi bir kimlik seçiliyor. 110/110 istekte seçeneklerin tamamı araç imzasına yansıdı. S32 tepe girdi 15.561 → 22.833 token. 2.048 çıktı payıyla kalan alan 7.887 token. Araç geçmişi dahil değil.

Bu yalnızca yerel şablon testi. vLLM sunucusunun gerçek serileştirmesi ve model başarı oranı doğrulanmadı. Mevcut `visible-lines-v1` davranışı korunuyor. Sonraki adım ayrı deney sürümünde çok dosyalı kanıt kimlikleri, görünürlük doğrulaması ve sınırlı P01 teknik denemesi. Çıktı sınırı hatalarını ayrıca ele al. Protokol değişirse eski pilotla doğrudan birleştirme.

### Kalan işler ve önerilen sıra

1. **Maliyet kontrolü.** Pilot sonuçları bu bilgisayarda. Model sunucusunun çalışması artık gerekli değil. Runpod panelinden iki podun da durumunu ve faturayı kontrol et. SSH bağlantısını kesmek GPU kiralamasını bitirmez. SSH portu ve disk yeni podda değişebilir.
2. **İnsan değerlendirmeleri.** Tek ana grubu doğrula, eksik görevleri aynı grupta dengele. Bir sonraki yedeği doğrula. Yanıt içeriklerini açmadan kapsama ve iki farklı katılımcı sayısını takip et. 50 görevde ikişer değerlendirme hedefi yetişmezse gerçekleşen kapsama ve uzlaşma sayısını açıkça raporla.
3. **Protokol kararı.** Önerim ±15 ile Devstral'ı birincil, Llama'yı ikinci model olarak önceden belirlemek. GPT-OSS için mevcut araç ve kanıt protokolü güvenilir çalışmadı. Üçlü plandan sapma kararı henüz alınmadı. Ya aynı protokolde model hatalarını açıkça raporla ya da düzeltmeyi ayrı sürümde sınayıp etkilenen modeller için eşit pilot koşullarını yeniden sağla. İnsan sonuçlarına göre model seçme. Araç kullanmayı sonradan zorunlu hale getirmek ayrı bir deney olur.
4. **Ana koşu öncesi.** P01–P05 üzerinde canlı modellerde A/B sırası duyarlılığını kontrol et. S32 gibi büyük girdilerde araç geçmişi dahil bağlam sınırını sınamayı unutma. Kapsamı, hata kuralını, model listesini, GPU bütçesini ve kontrol analizlerini yazılı olarak sabitle. 10 bağımsız çiftle ek kontrol yapılmayacaksa sınırlılıklara ekle. Güncel kodla temiz bir dizinde simülasyon ve devam testi yap.
5. **Gerçek deney.** Henüz başlatılmadı. İnsan etiketleri beklenmeden çalışabilir. Onaylanan her profil için 300 birim, iki modelde 600, üç modelde 900. Eşzamanlı ikinci yazıcı çalıştırma. Sonra `src/main_analysis.py` ile önce etiketsiz teknik özet, en sonda sabitlenmiş tek yedek ve grup ile insan uyumu. Kod ve ham çıktıları özel olarak yedekle.
6. **Teslim.** İngilizce/Türkçe dil ve biçim şartlarını yönergeden tekrar kontrol et. Yöntem şeması, örnek karar izi, kapsama, M1–M6 sonuçları, hata ve maliyet tabloları, belirsizlik aralıkları, sınırlılıklar, kaynaklar ve yapay zekâ beyanı ile raporu tamamla. Sunumu 10 dakika prova et. Ninova yükleme ve dosya kontrolü bekliyor.

### Yeni oturuma kopyalanacak mesaj

> Önce DEVIR.md, docs/ana_deney.md ve docs/pilot_sonuclari.csv dosyalarını oku. Git durumunu ve yerel sonuçların varlığını doğrula. Karşılaştırmalı pilot tamamlandı, tekrar çalıştırma. İnsan tercihlerini açma. Çevrimdışı sıra kontrolü ve şablon testi tamamlandı. GPT-OSS için ayrı kanıt prototipini ve canlı sıra kontrolü planını ele al. Ücretli ana deneye başlamadan kapsam ve bütçeyi netleştirelim.

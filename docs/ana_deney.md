# Ana deney protokolü · 19 Aralık 2026

## Kararlaştırılan kapsam ve birincil karşılaştırma

Bu revizyon teknik pilotlardan sonra, ana koşulardan ve insan tercihleriyle karşılaştırmadan önce hazırlandı. 19 Aralık 2026'da ana kapsam Devstral ve Llama olarak kararlaştırıldı; GPT-OSS sonuçları teknik ekte ayrı raporlanacak ve ana model karşılaştırmasına katılmayacak. Üçlü adil karşılaştırma bu kapsamda yapılmayacak. Model ve ayar seçimi için insan tercihleri kullanılmaz.

**Araştırma sorusu.** Aynı sayıda ikinci inceleme hakkı varken, statik metriklerle ilk ajanın anlaşamadığı veya herhangi birinin denklik bildirdiği görevleri seçmek insan uzlaşmasıyla uyumu rastgele seçimden daha fazla artırıyor mu?

**Ölçüm birimi.** Her görevde aynı başlangıç dosyasına uygulanan iki başarılı patch'in karşılaştırılması. S01–S50, 43 açık kaynak depoda 50 farklı depo ve Python modülü çifti. 100 adayın kayıtlı üretici adları arasında üç hakem yok. Test başarısı davranış eşdeğerliği anlamına gelmez. Anlaşılabilirlik ve değiştirilebilirlik birlikte değerlendirilir. A, B ve Denk nominal sınıflardır. İki ayrı −2…+2 puanı sıralıdır, ikincil analizde dağılım ve medyan kullanılır. İnsanlarla sıralama ilişkisini Kendall τ-b ile ölç.

**Birincil analiz.** Devstral için M4 eksi M5 tam uyum farkını yüzde puan ve görev bazında %95 bootstrap aralığıyla ver. M4 ilk ajanı izler, anlaşmazlık ve denklikte ikinci ajanın kararını kullanır. M5 aynı istem ve tohumda aynı sayıda görevi rastgele seçer. Seçim tüm 50 görevden yapılır, doğruluk yalnızca insan uzlaşması olanlarda hesaplanır. Aynı sayıdaki ikinci inceleme aynı token veya süre anlamına gelmez. M5 beklenen rol süresi ve araç sayısı seçim olasılıklarından hesaplanır. Token bilgisi eksikse sıfır yazma. Aralık sıfırı kapsıyorsa üstünlük iddiasında bulunma. Depo bazında yeniden örnekleme duyarlılık kontrolüdür.

**Destekleyici karşılaştırmalar.** M4−M2 ilk ajana ek katkıyı, M4−M3 her görevde yalnız ikinci ajanı kullanma seçeneğini, M4−M6 ise ikinci ajana araç sunmanın etkisini ölçer. M1 statik referanstır. M6 araçsız ikinci roldür. Araç sunmak, çağrı yapmak ve doğru kanıt bulmak farklı olaylardır. M3 bütün görevlerde çalışır. `route_outcomes` içindeki agree, disagree, tie, invalid grupları için M3 ile M2'nin doğruya ve yanlışa dönüş sayılarını göster. Uzlaşma olmayan görevler teknik kapsamada kalır. Bu alt gruplar betimseldir. Aynı görev birden fazla grupta görülebilir.

**Model kararı.** ±15 pilotunda Devstral 10/10 geçerli ve 17 inceleme aracı çağrısıyla birincil aday. Llama 10/10 geçerli ve sıfır araç çağrısıyla bağımsız bir modelde aynı soruyu sınamak için ikinci aday. Sonuçlar model başına ayrı sunulur. İki model aynı görevleri değerlendirdiğinden 100 bağımsız görev yoktur. GPT-OSS'un standart pilotunda Investigator 0/20 geçerliydi. Bu olumsuz sonucu raporla. Citation-v2/4.096 P01 teknik tanısında iki istem de geçerli sonuç verdi; bu tek görevlik sonuç standart protokol pilotunu geçersiz kılmaz ve teknik ekte ayrı kalır. Eski ve yeni puanları tek tabloda sıralama.

**Eğitim verisi riski.** [S28 başlangıç sürümünün](https://github.com/MemPalace/mempalace/commit/ba30ab6951c0e19f3d23828d371dd2f5af0be783) erişilebilen tek [kök commit'i](https://github.com/MemPalace/mempalace/commit/068dbd9a7be0af3c37bbbf1ed0e3dc477f850af8) 4 Nisan 2026 tarihli (UTC−07). Git geçmişinde `git log --max-parents=0 --format="%H %aI %cI" ba30ab6951c0e19f3d23828d371dd2f5af0be783` ile doğrulandı. Bu tarih [sabit hakem revizyonlarından](gpu_pilotu.md) sonra. Proje düzeyinde düşük risk gerekçesidir. Yeniden kullanılan kod, daha eski özel sürümler ve yeniden yazılmış Git geçmişi olasılığı sürer. S28 tek örnektir, ayrı bir performans tahmini değildir. S28 için insan uzlaşması yoksa bunu bildir. Önceki plandaki 10 ek çift genişletme seçeneğidir.

**Kapsama.** 50 görevde iki farklı katılımcı hedefi en az 100 geçerli değerlendirmedir. Katılımcı deneyimini toplulaştır, uzmanlık varsayma. Tek oy, yetersiz bilgi ve uyuşmazlık yüzünden elenenleri ayrı say. Yalnızca oybirliği olan örneklerle hesaplanan uyum daha kolay görevleri öne çıkarabilir. A, B ve Denk için görev sayıları ile sınıf başına precision, recall ve F1'i birlikte sun. Tekrarlar sınıf desteğini artırmaz.


[Deney ayarları](../configs/experiment.json) ve [model sürümleri](../configs/models.json) çalıştırıcı tarafından okunur. P01–P05 teknik pilotlar, S01–S50 ana görevlerdir. İnsan tercihlerini yalnızca model koşuları tamamlandıktan sonra analize ekle.

## İkincil analiz · Anlaşılabilirlik ve değiştirilebilirlik

`src/main_analysis.py` seçilen yedek ve grup verildiğinde `src/ordinal_analysis.py` modülünü çağırır. Katılımcı yanıtı içermeyen çalıştırmada bu alanlar üretilmez. İki nitelik ayrı değerlendirilir. Puanlar A ve B arasındaki göreli üstünlüğü gösterir. −2 açık A tercihi, 0 denklik, +2 açık B tercihidir. Ters gösterimde işaret çevrilir. Bu sonuçlar farklı modüllerin mutlak kalite sıralaması olarak yorumlanamaz.

1. **İnsan uyumu.** Her nitelik için ayrı ayrı en az iki farklı kişinin geçerli puan verdiği görevleri al. Genel tercihte oybirliği arama. “?” yalnız ilgili puandan çıkar. `human.ordinal` altında geçerli yanıt sayısı ve dağılımı, eşleşen görevler, çift sayısı, tam çift uyumu ve sıralı Krippendorff α yer alır. Uzaklık eşleşebilir puanların havuzlanmış orta sıraları arasındaki farkın karesidir. Tek puanlı görevler α'ya katılmaz.
2. **İnsan ve model ilişkisi.** Her görev için insan puanlarının medyanıyla ilgili yöntemin altı geçerli puanının medyanını eşleştir. M2 ilk ajanı, M3 ikinci ajanı kullanır. M4 ve M6 yönlendirmede sırasıyla araç erişimli ve araçsız ikinci ajanı, diğer durumlarda ilk ajanı kullanır. M1 ve M5 için nitelik puanı türetilmez. Eksik altılılar yalnızca ilgili ikincil analizden düşer. Birincil tercih ölçümündeki geçersiz kararlar paydada kalır.
3. **Kapsama ve bağlar.** `models.<profil>.ordinal.<yöntem>.<nitelik>` altındaki `valid_units`, `complete_tasks` ve `matched_tasks` ile kapsamı bildir. Yöntemlerin eşleşen görev kümeleri farklı olabilir. Görev medyanlarının frekanslarını ve Kendall τ-b'yi birlikte ver. Çift sayıda puanda ortadaki iki kodun orta noktası kullanılır. Örneğin −2 ve +2 medyanı 0 olsa da iki kişi anlaşmamıştır. Bu nedenle `split_medians` sayısını ve alt/üst medyanla hesaplanan `tau_low`, `tau_high` duyarlılık sonuçlarını da göster. Bunlar güven sınırları değildir.
4. **Belirsizlik.** Eşleşmiş medyan çiftlerini görev ve ayrıca depo düzeyinde yerine koyarak 10.000 kez örnekle. Tohum 625. `task_bootstrap` ve `repo_bootstrap` içinde %2,5 ve %97,5 yüzdeliklerini, küme sayısını ve tanımlı çekiliş sayısını raporla. Sabit bir puan dizisinde τ-b tanımsızdır. Tanımsız çekilişleri sıfır sayma. İki kümeden azsa veya hiç geçerli çekiliş yoksa aralık `null` olur. Az kümede veya çok sayıda tanımsız çekilişte sonuçlar keşifseldir. Katılımcıların yeniden örneklenmesine ilişkin belirsizlik bu aralıklara dahil değildir.

Yöntem denetimi için [SciPy Kendall τ-b tanımı](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.kendalltau.html) ve [sıralı Krippendorff α referans uygulaması](https://github.com/pln-fing-udelar/fast-krippendorff/blob/master/krippendorff/krippendorff.py).

## GPU öncesi doğrulama

Proje kökünde PowerShell ile çalıştır.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -B -X utf8 src/main_inputs.py
& $py -B -X utf8 src/main_run.py --profile devstral --profile llama --output results/raw/preflight-v2
& $py -B -X utf8 src/main_analysis.py results/raw/preflight-v2/simulation/devstral results/raw/preflight-v2/simulation/llama --out results/raw/preflight-v2/summary.json
```

İlk komut eksik veri ve arşivleri indirir. Kaynak dosya ve patch özetlerini kontrol eder. AST indekslerini yerelde sıkıştırılmış JSON olarak saklar. İkinci komut iki model profili için sentetik yanıtlarla grafı çalıştırır. Sentetik politika her zaman denklik üretir ve yönlendirmeyi tetikler. Simülasyon hızları, doğruluk ve yönlendirme sıklığı model sonucu olarak yorumlanamaz.

## Paralel çalışma ve hız kontrolü

Sunucu ve ana çalıştırıcıda `--concurrency` varsayılanı 1, seçenekleri 1, 2, 4 ve 8. Sunucu parametresi aynı anda işlenebilecek dizi sayısını sınırlar. Çalıştırıcı, her biri kendi istemi ve tohumu olan bağımsız değerlendirme birimlerini paralel yürütür. Bir birimin rol sırası ve araç geçmişi korunur. Birlikte en fazla iki görevin grafı yüklenir. Ana deneyde aynı profil ve çıktı dizini için tek süreç çalıştır. Farklı paralellik ayarıyla devam etmek için ayrı çıktı dizini gerekir.

**Performans denemesi.** Güncel `scripts/serve_pilot.py` dosyasını poda kopyala. İlk denemede Linux sunucusunda `python3 scripts/serve_pilot.py devstral --concurrency 4 --start` kullan. Sunucu hazırken yerel bilgisayarda aşağıdaki komut aynı sekiz değerlendirmeyi önce seri, ardından dörtlü çalıştırır. P01 ve P02, her iki istem, tohumlar 625 ve 626 kullanılır. 2,69 örnek saat ücretidir, güncel panel fiyatını gir.

```powershell
& $py -B -X utf8 src/throughput.py --profile devstral --concurrency 4 --port 18626 --hourly 2.69 --live
```

Çevrimdışı denemede hem `--live` hem `--hourly` kaldırılır. `results/raw/throughput/<UTC>/summary.json` duvar süresi, birim/saat, hata sayısı, model ve araç çağrıları, değişen karar sayısı ve seri sürenin paralel süreye oranını içerir. Hızlanmayı incelerken hatalı erken biten yanıtları ve araç çağrısı farkını kontrol et. Önbellek ve ısınma etkisini araştırmak için ayrı bir çalıştırmaya `--parallel-first` eklenebilir. Her canlı çağırma 16 birimi yeniden çalıştırır. GPT-OSS için bu araç standart protokolü kullanır, citation-v2 denemesinden ayrıdır.

Önce 4 ile başla. Hata artışı, bağlam sorunu veya sunucu kesintisi olursa 2 ya da 1 dene. Yeterli GPU belleği ölçülmeden 8'e geçme. Model başına seçilen ayarı kaydet. GPU ölçümü olmadan hız veya tasarruf iddiası kurma. 300 birim tahmini P01/P02'nin benzer yükünü varsayar. Kurulum, indirme, kesinti ve bekleme dahil değildir.

**Ana deney örneği.** Yalnızca kapsam ve bütçe kesinleşince `& $py -B -X utf8 src/main_run.py --profile devstral --concurrency 4 --port 18626 --live` kullanılabilir. Aynı komut tamamlanan birimleri atlar. Sunucu kesintisinde çalışan kardeş birimler sonuçlarını yazabilir. Başarılı komutların süreleri profil dizinlerinin yanında `timing-*.json` dosyalarına kaydedilir. Paralel koşuda örtüşen rol sürelerini toplayarak GPU ücreti hesaplama. Gerçek ücret için paneldeki kiralama süresini kullan.

## GPU oturumu ve bütçe

19 Aralık 2026'da kullanıcı Devstral + Llama ana deneyi için 15 USD sert tavan onayladı; mevcut L40S podunun ücretleri bu tavana dahil değil. Kullanıcı panelde L40S için 1,09 USD/saat compute + 0,007 USD/saat container storage (toplam 1,10 USD/saat) bildirdi. Birikmiş toplam tutar ayrıca verilmedi. Llama için yeni kiralama öncesi panel fiyatını ve kalan proje bütçesini kontrol et. İlk beş ana görevde gerçekleşen süreyi ve faturayı kontrol et; ana deney tahmini 15 USD'yi aşarsa sonraki aşamaya geçmeden dur ve yeniden onay al. Önceki 9,77–12,92 USD tahminleri eski fiyat ve hızlara dayanır, üst sınır değildir. L40S'teki 2,94× Devstral hızlanması küçük örnektir; ana yük için garanti sayılmaz.

İlk maliyet kontrolü için çalıştırıcıyı `--limit-pairs 6` ile başlat. Bu ilk altı görevin 36 birimini işler, fakat manifestte tam 50 görev ve aynı sabit ayarlar kalır. Gerçek süreyi ve panel ücretini değerlendir. Devam onaylanırsa aynı profil, concurrency, çıktı dizini ve diğer argümanlarla `--limit-pairs` olmadan tekrar çalıştır; tamamlanan 36 birimi atlar ve kalan 264 birimi sürdürür. Limit veya concurrency değişikliği yapmak için değil, aynı koşuyu bölerek sürdürmek için kullanılır.

1. Yeni podda modeli, saatlik ücreti, önbellek ve disk alanını kontrol et. Katılımcı verilerini yerelde tut. Her profili kendi doğrulanmış ortamında, sırayla aç. 50 GB diskli podda iki modeli önbellekte birlikte tutabileceğini varsayma.
2. Önce Devstral sunucusu hazırken `src/order_check.py --profile devstral --port 18626 --live` ile önceki 10 özgün pilot kararının ters sırasını çalıştır. Aynı girdiyi doğrula, sıra tutarlılığını raporla. Sıra duyarlılığına göre görev eleme. Ardından onaylı ana kapsamda 300 birim çalıştır.
3. Sunucuyu değiştirip Llama için aynı sırayı uygula. Örnek tünel portu 18626 ise ana deney komutlarına da `--port 18626` ekle. Profil başına 10 ters sıra + 300 ana birim. GPT-OSS 4.096 token tanı denemesini bu bütçeye katma.
4. İki ana profili etiketsiz analizle kontrol et. Sonuçlar yerelde doğrulanınca podu panelden durdur. Etiketleri daha sonra tek bir dondurulmuş yedekten ekle.

[±15 pilot süreleri](pilot_sonuclari.csv) 10 birim için Devstral 245,10 sn ve Llama 176,54 sn. 31'er grup doğrusal tahmini yaklaşık 3 saat 38 dk etkin süre. Aynı kartta 2,69–2,79 USD/saat varsayımıyla 9,77–10,13 USD. Örneğin 1 saat ek kurulum ve bekleme ile 12,46–12,92 USD. Bu bir üst sınır değildir. Ana görevler, önbellek ve donanım farklı olabilir. İlk beş ana görevin gerçekleşen sürelerini ve faturayı kontrol et. Ana tercihleri açma. Bütçe yetersizse kısmi kayıtları koru ve tamamlanmayan modeli bitmiş gibi raporlama.

## Gerçek deney

Ortak pilot tamamlandı. ±15 birincil seçim, ±30 pilot duyarlılık kontrolüdür. Her iki profil için aynı visible-lines-v1, sabit sıralama, araç bütçesi ve üretim ayarlarını koru. Model sürümü, şablon, niceleme, donanım ve sunucu farklarını raporla. Ayrı P01 teşhislerini ana deney klasörlerine ekleme.

Tek GPU'da hazır olan profilin adını kullan. Aynı komut yarıda kalan koşuyu sürdürür.

```powershell
& $py -B -X utf8 src/main_run.py --profile devstral --live
```

Sunucuyu değiştirerek aynı işlemi llama için tekrarla. Her profil 50 görev × 2 istem × 3 tohum ile 300 birim üretir. Sıcaklık 0,2, tohumlar 625–627, istek başına çıktı üst sınırı 2.048 token, Investigator için en fazla dört araç çağrısı. A/B yönü görev içinde sabittir. Üç tekrar aynı görev üzerinde bağımlı ölçümlerdir.

Her tamamlanan birim ayrı bir JSON dosyasına atomik yazılır. Taşıma veya sunucu hatasında koşu durur ve kesilen birim yeniden çalışır. Önceden tamamlanmış birimler atlanır. Kesilen birimin çağrıları yeniden ücret doğurabilir. Aynı profile aynı anda iki yazıcı başlatma. Yapılandırma veya kaynak değişirse ayrı bir `--output` kullan. Geçersiz JSON, araç hatası, bağlam taşması ve hatalı satır kanıtı ilgili rol için başarısızlık sayılır. Bu kayıtlar rastgele yeniden denenmez. Sonuç dosyalarında kod parçaları bulunur, `results/raw` özel kalır.

## Sonuçları karşılaştırma

```powershell
$dirs = @('results/raw/main-v1/live/devstral','results/raw/main-v1/live/llama')
& $py -B -X utf8 src/main_analysis.py @dirs
```

Etiketler hazır olduğunda aynı komuta `--backup` ile blg625-v1 biçiminde online.json dosyasını ve `--batch` ile önceden seçilmiş tek ana grup kimliğini ekle. Varsayılan çıktı `results/raw/main-v1/summary.json`. Analiz eksik koşuları ve uyuşmayan girdileri reddeder.

Yalnız onay verilmiş ve gönderilmiş tercihler sayılır. Ters gösterilen A/B ortak yöne çevrilir. “Bilgi yetersiz” dışarıda kalır. İki veya daha fazla geçerli tercihin tümü aynıysa referans oluşur. Anlaşmazlıklar uzlaşmasız kalır. Ham çift uyumu ve nominal Krippendorff alfa uzlaşmadan önce hesaplanır.

Birincil ölçü görev başına altı kararda tam uyumun görevler genelindeki ortalamasıdır. Her görev eşit sayıda tekrar içerir. Hatalı kararlar paydada kalır. M4–M2, M4–M3, M4–M5 ve M4–M6 için farkları görev ve depo bazında 10.000 kez eşleştirilmiş bootstrap ile değerlendir. M4–M6 için yönlendirilen alt kümeyi de raporla. M5 her istem ve tohumda M4 ile eşit sayıda ikinci inceleme kullanır. Beklenen doğruluğu seçim olasılığından, rastgele dağılımını 1.000 çekilişten hesapla. Rastgele dağılım aralığı bootstrap güven aralığından ayrıdır.

M3 yalnız Investigator, M4 Reviewer ve yönlendirilen Investigator, M6 Reviewer ve yönlendirilen araçsız kontrol maliyetini içerir. Süreler rol süreleridir. GPU faturası için kurulum, bekleme ve kesilen istekler dahil toplam kiralama süresini kullan. Bildirilmeyen token toplamları boş kalır.

# Ana deney protokolü · 17 Aralık 2026

[Deney ayarları](../configs/experiment.json) ve [model sürümleri](../configs/models.json) çalıştırıcı tarafından okunur. P01–P05 teknik pilotlar, S01–S50 ana görevlerdir. İnsan tercihlerini yalnızca model koşuları tamamlandıktan sonra analize ekle.

## GPU öncesi doğrulama

Proje kökünde PowerShell ile çalıştır.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -B -X utf8 src/main_inputs.py
& $py -B -X utf8 src/main_run.py
& $py -B -X utf8 src/main_analysis.py results/raw/main-v1/simulation/devstral results/raw/main-v1/simulation/gpt-oss results/raw/main-v1/simulation/llama --out results/raw/main-v1/simulation/summary.json
```

İlk komut eksik veri ve arşivleri indirir. Kaynak dosya ve patch özetlerini kontrol eder. AST indekslerini yerelde sıkıştırılmış JSON olarak saklar. İkinci komut üç model profili için sentetik yanıtlarla grafı çalıştırır. Sentetik politika her zaman denklik üretir ve yönlendirmeyi tetikler. Simülasyon hızları, doğruluk ve yönlendirme sıklığı model sonucu olarak yorumlanamaz.

## Gerçek deney

Önce [GPU pilotunu](gpu_pilotu.md) çalıştır. Geçerli JSON, satır kanıtı, araç çağrıları, bağlam sınırı ve istek başına süreyi incele. ±15 birincil seçim, ±30 pilot duyarlılık kontrolüdür. Teknik bir değişiklik gerekirse nedenini belgeleyip üç profilde de pilotu tekrarla. Ana sonuçlara veya insan tercihine bakarak ayar seçme.

Tek GPU'da hazır olan profilin adını kullan. Aynı komut yarıda kalan koşuyu sürdürür.

```powershell
& $py -B -X utf8 src/main_run.py --profile devstral --live
```

Sunucuyu değiştirerek aynı işlemi gpt-oss ve llama için tekrarla. Her profil 50 görev × 2 istem × 3 tohum ile 300 birim üretir. Sıcaklık 0,2, tohumlar 625–627, istek başına çıktı üst sınırı 2.048 token, Investigator için en fazla dört araç çağrısı. A/B yönü görev içinde sabittir. Üç tekrar aynı görev üzerinde bağımlı ölçümlerdir.

Her tamamlanan birim ayrı bir JSON dosyasına atomik yazılır. Taşıma veya sunucu hatasında koşu durur ve kesilen birim yeniden çalışır. Önceden tamamlanmış birimler atlanır. Kesilen birimin çağrıları yeniden ücret doğurabilir. Aynı profile aynı anda iki yazıcı başlatma. Yapılandırma veya kaynak değişirse ayrı bir `--output` kullan. Geçersiz JSON, araç hatası, bağlam taşması ve hatalı satır kanıtı ilgili rol için başarısızlık sayılır. Bu kayıtlar rastgele yeniden denenmez. Sonuç dosyalarında kod parçaları bulunur, `results/raw` özel kalır.

## Sonuçları karşılaştırma

```powershell
$dirs = @('results/raw/main-v1/live/devstral','results/raw/main-v1/live/gpt-oss','results/raw/main-v1/live/llama')
& $py -B -X utf8 src/main_analysis.py @dirs
```

Etiketler hazır olduğunda aynı komuta `--backup` ile blg625-v1 biçiminde online.json dosyasını ve `--batch` ile önceden seçilmiş tek ana grup kimliğini ekle. Varsayılan çıktı `results/raw/main-v1/summary.json`. Analiz eksik koşuları ve uyuşmayan girdileri reddeder.

Yalnız onay verilmiş ve gönderilmiş tercihler sayılır. Ters gösterilen A/B ortak yöne çevrilir. “Bilgi yetersiz” dışarıda kalır. İki veya daha fazla geçerli tercihin tümü aynıysa referans oluşur. Anlaşmazlıklar uzlaşmasız kalır. Ham çift uyumu ve nominal Krippendorff alfa uzlaşmadan önce hesaplanır.

Birincil ölçü görev başına altı kararda tam uyumun görevler genelindeki ortalamasıdır. Her görev eşit sayıda tekrar içerir. Hatalı kararlar paydada kalır. M4–M2, M4–M3, M4–M5 ve M4–M6 için farkları görev ve depo bazında 10.000 kez eşleştirilmiş bootstrap ile değerlendir. M4–M6 için yönlendirilen alt kümeyi de raporla. M5 her istem ve tohumda M4 ile eşit sayıda ikinci inceleme kullanır. Beklenen doğruluğu seçim olasılığından, rastgele dağılımını 1.000 çekilişten hesapla. Rastgele dağılım aralığı bootstrap güven aralığından ayrıdır.

M3 yalnız Investigator, M4 Reviewer ve yönlendirilen Investigator, M6 Reviewer ve yönlendirilen araçsız kontrol maliyetini içerir. Süreler rol süreleridir. GPU faturası için kurulum, bekleme ve kesilen istekler dahil toplam kiralama süresini kullan. Bildirilmeyen token toplamları boş kalır.

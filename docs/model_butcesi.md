# Hakem modeli ve deney bütçesi

14 Aralık 2026 · USD · Çevrimdışı tahmin

[GPU kiralama hesaplayıcısını](gpu_butcesi.html) indirip tarayıcıda açarak aynı deneyin maliyetini farklı hız ve önbellek varsayımlarıyla karşılaştırabilirsin.

### Eğitim verisiyle örtüşme kontrolü

14 Aralık 2026 tarihinde `data/sample.json` içindeki P01–P05 ve S01–S50 kayıtlarını [sabit SWE-rebench görev tablosunun](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard/tree/34d5a58864acf91613740a09ec5d205228dcfa39/data) `test` ve `2026_03` bölümleriyle eşleştirdik. Her görev için hem `instance_id` hem `base_commit` eşleşti. Aşağıdaki tarihler `created_at` alanından gelir. Ajan patch’lerinin üretim zamanını göstermez.

| Grup | Mart 2026 | Nisan | Mayıs | Tarih aralığı |
|---|---:|---:|---:|---|
| Pilot | 4 | 0 | 1 | 1 Mart – 1 Mayıs |
| Ana | 20 | 21 | 9 | 2 Mart – 12 Mayıs |

[Nemotron 3.5 Lightning](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-NVFP4) için ön eğitim kesimi Eylül 2025, son eğitim kesimi Mayıs 2026. Mayıs için gün belirtilmediğinden 55 görevin hiçbirinin son kesimden sonra oluşturulduğunu doğrulayamıyoruz. Bu model yalnızca ek analiz için düşünülebilir.

Tarih ayrımı öncelikliyse ilk GPU pilotu için [Nemotron 3 Nano 30B A3B FP8](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-FP8) önerilir. Ön eğitim kesimi 25 Haziran 2025, son eğitim kesimi 28 Kasım 2025. Tüm görev kayıtları bu tarihlerden sonra. Eski depo kodu ve daha önce yayımlanan problem açıklamaları hâlâ eğitimde bulunabilir. Deneyden önce model revizyonunu sabitle ve uzun bağlamı doğrula. GPU hız varsayımları model ölçümü değildir.

### Kısa bağlam seçeneği

`python src/context_audit.py` mevcut yerel önbellekle iki Reviewer isteminin görev başına büyük olanını ölçer. Her iki patch’in başlangıç dosyasındaki değişim bölgelerini birleştirir, karşılıklarını üç sürümde de özgün satır numaralarıyla gösterir. Görev metni ve karar şeması korunur. Değerler o200k_base tahminidir. Sohbet şablonu, araçlar ve çıktı hariçtir.

| 55 görev | Ortalama | En yüksek |
|---|---:|---:|
| Tam dosyalar | 51.917 | 440.857 |
| Her iki yönde 5 satır | 2.984 | 9.286 |
| Her iki yönde 15 satır | 4.373 | 13.972 |
| Her iki yönde 30 satır | 5.955 | 19.102 |
| 15 satır ve AST | 5.497 | 15.415 |
| 30 satır ve AST | 6.903 | 19.855 |

AST seçeneği kesitle örtüşen en fazla 80 satırlık fonksiyonları tamamlar. Sınıflar ve daha uzun fonksiyonlarda başlığın ilk 12 satırına kadarını ve tanım satırını ekler. Ayrıştırma başarısız olursa satır kesitleri korunur. Bu eşikler pilot için seçildi. Modelin kendi tokenizer’ı ve araç yanıtlarıyla toplam bağlam ayrıca doğrulanmalı.

Önerilen pilotta [Devstral Small 2](https://mistral.ai/news/devstral-2-vibe-cli/) veya [gpt-oss-20b](https://openai.com/index/introducing-gpt-oss/) için Mart 2026 öncesi yayımlanmış ağırlıkları sabitle. Reviewer, Investigator ve M6 aynı başlangıç kesitlerini alsın. Kanıt doğrulaması yalnızca görünen satırları ve araçlarla açılan aralıkları kabul etsin. Pilotlarda 15 ve 30 satırla karar değişimini kaydet. Asıl değerlendirmeden önce pencereyi sabitle. Araçlara bağlı kazanımın bir kısmı dışarıda kalan kodu geri getirmekten kaynaklanabilir. Mevcut deney ve aşağıdaki API hesabı tam dosyaları kullanıyor.

### API maliyet karşılaştırması

İlk aday **GPT-6 Luna**. Beş pilot ve 50 ana görevdeki 110 aday kaydının üretici model adları arasında OpenAI modeli görünmüyor. Bu kontrol olası eğitim verisi örtüşmesini dışlamaz. Kod değerlendirme başarısını henüz ölçmedik.

| Model | 1 milyon girdi / çıktı tokenı | Beş pilot | Ana deney | Pilot + ana |
|---|---:|---:|---:|---:|
| [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) | $0,10 / $0,50 | $0,44 | $10,64 | $11,08 |
| [GPT-6.1 Terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra) | $1 / $5 | $4,45 | $106,38 | $110,82 |
| [GPT-6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) | $2 / $10 | $8,89 | $212,75 | $221,65 |

Toplamlar yuvarlamadan önce toplanmıştır. Üç model de işlev çağrısı ve yapılandırılmış çıktı destekliyor. Araç kullanımı için Responses API hedefleniyor. Sol, kodlama ve ajan görevleri için daha pahalı bir karşılaştırma adayıdır. Terra'nın öne çıkan görsel yetenekleri bu çalışmada kullanılmıyor. [Standart fiyatlar](https://developers.openai.com/api/docs/pricing/) esas alındı. Model sayfalarındaki 272.000 girdi tokenı eşiği aşılınca isteğin tamamında girdi 2, çıktı 1,5 katsayısıyla hesaplandı.

## Hesap

Her iki istemin tam metnini, satır numaralı kaynakları ve görev açıklamasını 55 çiftte yerel olarak saydık. tiktoken 0.14.0 bu üç modeli otomatik eşlemediği için o200k_base yaklaşımını kullandık. Ana görevlerde ortalama 54.174, en yüksek 440.857 girdi tokenı hesaplandı. S20, S43 ve S49 eşik üstünde tahmin edildi. S20 sınıra yakın. Bu üç görev ana başlangıç girdilerinin yaklaşık %38,6’sını oluşturuyor.

50 görev × 2 istem × 3 tekrar = 300 birim. Her birimde Reviewer ve Investigator çalışır. M4 için yönlendirilen birimler M6 için bir ek araçsız inceleme gerektirir. M5 mevcut kayıtları kullanır. Her Investigator araç çağrısından sonra yeni bir model isteği üretir. Tam kaynaklar her istekte yeniden gönderilir. Araç şemaları ile biriken gözlemler beş çevrimdışı pilot izinden tahmin edildi. M6 görevleri bütçede ortalama girdi uzunluğunda varsayıldı.

| Ana deney senaryosu | Investigator başına araç | M6 oranı | Rol | Model isteği | Luna |
|---|---:|---:|---:|---:|---:|
| Hafif | 0 | %0 | 600 | 600 | $4,83 |
| Planlama | 2 | %50 | 750 | 1.350 | $10,64 |
| Yoğun | 4 | %100 | 900 | 2.100 | $16,46 |

Her nihai karar için 1.000, her ara araç isteği için 150 ücretli çıktı tokenı varsayıldı. Planlama senaryosunda ana toplam yaklaşık 73,78 milyon girdi ve 840 bin çıktı tokenıdır. Önbellek indirimi, ek yazma ücreti, sağlayıcı mesaj biçimi, ek muhakeme tokenları, yeniden denemeler, ters sıra kontrolü, ayrı sızıntı deneyi ve vergi dahil değildir. Yoğun senaryo bir harcama sınırı değildir.

## Pilot karar protokolü

1. İlk denemede beş pilotu tek istem ve tek tekrarla çalıştır. Luna için yaklaşık $0,08 öngörülüyor. Aynı denemeyi Sol ile yapmak yaklaşık $1,52 ekler. Bu deneme zaten tam pilotun bir parçası olarak saklanırsa maliyeti ikinci kez sayma.
2. Şema geçerliliğini, gerçek satırla eşleşmeyi, araç sonuçlarının kullanılıp kullanılmadığını, geçersiz araçları, gecikmeyi ve gerçek token sayılarını incele. Kod muhakemesini iki patch için verilen gerekçeleri elle okuyarak kontrol et. Ana insan etiketlerini model seçimi için açma.
3. Tam pilotta her istemi üç kez tekrarla. Karar tutarlılığını ve A/B sırasına duyarlılığı ayrıca izle. Modeli, istemleri ve ayarları ana deneyden önce sabitle. Gerçek kullanım ve yeniden denemelerle bütçeyi güncelle.

## Yeniden hesaplama

Önce `src/experiment.py --experiment` ile beş pilotun araç izini üret. Ardından sanal ortamda aşağıdaki komutu çalıştır. İlk sayımda tiktoken sözlüğü indirilir. Kaynak kod dosyaları API'ye gönderilmez.

```powershell
python src/budget.py results/raw/workflow/<UTC>/runs.jsonl --decision 1000 --request 150
```

Sonuç aynı klasörde `budget-1000-150.json` olarak saklanır. Gerçek ana koşuda ölçülen kullanım verisi tahminlerden ayrı raporlanmalıdır.

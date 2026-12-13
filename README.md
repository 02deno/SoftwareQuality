# BLG625 • Tasarım kalitesine göre yama seçimi

Aynı görevi çözen iki ajan yamasından hangisi bakım açısından tercih edilmeli? Statik metriklerle ilk incelemenin uyuşmadığı durumlarda ikinci bir ajanın ne kadar fayda sağladığını sınayacağız.

**[Beş pilotu tarayıcıda aç](results/pilot.html)** · [Deney planı](docs/yama_secimi_plani.md) · [Ders yönergesi](docs/yonerge.pdf) · [Okuma notları](docs/literature_review.md)

## İlk deneme

1. `results/pilot.html` dosyasını Chrome veya Edge ile aç. İnternet veya API anahtarı gerekmez.
2. Sağ üstten bir pilot seç. İlk örnek Scrapy’de eşit yükteki kuyruklar arasında sırayla seçim yapılmasıyla ilgili. Görev metnini aç, değişen bölümleri veya tam dosyayı karşılaştır.
3. **Değerlendir** ile iki niteliğe puan ver, genel tercihini ve satır numarasıyla gerekçeni yaz. **Notları indir** seçeneği notları JSON olarak bilgisayarına kaydeder. İndirmeden kapatılan veya yenilenen sekmedeki notlar kaybolur.

## Veri durumu

[SWE-rebench](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard-trajectories) kayıtlarından **69 ayrı görev ve modül çifti** doğrulandı. 5 pilot, 50 ana ve 14 yedek var. Başarı ölçütü benchmark'ın `resolved=1` kaydıdır. Kaynak dosyalarına iki yama ayrı ayrı uygulandı. Ortaya çıkan Python kodlarının başlangıçtan ve birbirinden farklı olduğu AST ile denetlendi. Üçüncü taraf projelerin testleri yeniden çalıştırılmadı.

Ana etiketleme ve model deneyi henüz başlamadı. `data/sample.json` üretici bilgilerini ve dosya özetlerini içerir. **Kör değerlendirme yapacak kişiler bu dosyayı açmamalı.** Altı ana görev metni olası ipuçları için inceleme bekliyor. Ana örneklem henüz kilitli değil.

## Yeniden üretim

Git ve Python 3.14 ile sınandı. Bu bilgisayardaki `.venv` hazır. Yeni ortamda bir kez `python -m venv .venv` ve `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` çalıştır.

```powershell
.\.venv\Scripts\python.exe -B -X utf8 src\prepare.py
.\.venv\Scripts\python.exe -B -X utf8 src\report.py
.\.venv\Scripts\python.exe -B -X utf8 -m unittest discover -s tests -v
```

İlk komut sabit [görev tablosunu](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard) ve çalışma kayıtlarını okur, dokunulan kaynak dosyalarını GitHub’dan alır ve seçimi yeniden hesaplar. Önbellek `data/.cache/` altındadır. İkinci komut mevcut seçimden yalnız pilotları gösterir. Önbellek doluyken komutlar çevrimdışı da çalışır. Sadece ilk görevi sınamak için ilk komuta `--first` ekle.

`src/` içinde veri okuma, yama doğrulama, örnekleme ve raporlama ayrıdır. Testler `tests/` altındadır. Yönerge ve çalışma notları `docs/` altındadır. Çıktıları paylaşmadan önce [veri kullanım notlarını](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard-trajectories/blob/main/LEGAL.md) ve kaynak depoların lisanslarını kontrol et.

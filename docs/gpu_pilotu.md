# BLG625 · Üç modelle GPU pilotu

## 17 Aralık güncellemesi

Devstral için P01 üzerinde ilk gerçek teknik deneme tamamlandı. Ön denemelerde serbest JSON, araç adı ve alıntı hataları görüldü. Son sürüm `visible-lines-v1` ile araçsız rolde JSON şeması, araçlı rolde zorunlu işlev seçimi ve son karar için `submit_decision` kullanıldı. Bu işlev bir depo aracı olarak sayılmaz. Model sürümü, dosya yolunu ve görünen satır numarasını seçer. Uygulama metni bu konumdan alır ve özgün kodla doğrular. Bu kontrol satırın gerekçeyi desteklediğini kanıtlamaz. İlk denemeleri karşılaştırmalı sonuçlara katma.

P01, ±15, tohum 625 için tanım isteminde 5 istek ve 37.775 token, kanıt isteminde 4 istek ve 26.067 token kaydedildi. Süreler sırasıyla 25,46 ve 27,60 saniye. Teknik deneme sırasında aynı örnekle istem geliştirildi. Bu sayılar ana deneyin başarı veya maliyet tahmini olarak kullanılmamalıdır. Aşağıdaki ölçümler güncel yanıt şemasını kullanır.

14 Aralık 2026. [Sabit sürümler](../configs/models.json) Mart 2026 öncesinde yayımlandı. Bu seçim eski repo kodunun eğitimde bulunma ihtimalini ortadan kaldırmaz.

| Profil | Ağırlık | Seçilen revizyon tarihi | İlk deneme kartı |
|---|---|---|---|
| devstral | [Devstral Small 2 24B FP8](https://huggingface.co/mistralai/Devstral-Small-2-24B-Instruct-2512/tree/f2ca762c466d28ab948b7205492ceb3914e73f8a) | 25 Şubat 2026 | L40S 48 GB |
| gpt-oss | [GPT-OSS 20B MXFP4](https://huggingface.co/openai/gpt-oss-20b/tree/6cee5e81ee83917806bbde320786a8fb61efebee) | 26 Ağustos 2025 | H100 80 GB |
| llama | [Llama 3.3 70B W4A16, Red Hat](https://huggingface.co/RedHatAI/Llama-3.3-70B-Instruct-quantized.w4a16/tree/c862528b57a16c7bf5bfa2c3b04a6134bb901bb5) | 22 Eylül 2025 | H100 80 GB |

Tablodaki kartlar ilk planı gösterir. Devstral ve GPT-OSS pilotları RTX PRO 6000 Blackwell Server Edition 96 GB üzerinde çalıştı. Llama için RTX PRO 6000 Workstation Edition 96 GB kullanıldı. Süreleri karşılaştırırken kart ve yazılım farklarını belirt. Llama için Meta lisansını ve kullanım koşullarını incele.

## İlk istek ölçümleri

Her hücre ortalama / maksimum token sayısını gösterir. 55 görev × 2 istem × 2 rol × 2 pencere × 3 profil ile 1.320 girdi yerelde işlendi. Her profilin kendi tokenizer.json ve sohbet şablonu kullanıldı. Investigator’a beş araç ve satır seçimini sınırlayan submit_decision tanımı eklendi.

| Model | AST ±15 Reviewer | AST ±15 Investigator | AST ±30 Reviewer | AST ±30 Investigator |
|---|---:|---:|---:|---:|
| Devstral | 6.292 / 18.490 | 8.964 / 25.330 | 7.991 / 23.880 | 11.212 / 32.518 |
| GPT-OSS | 5.360 / 15.278 | 5.643 / 15.561 | 6.766 / 19.718 | 7.049 / 20.001 |
| Llama | 5.283 / 15.110 | 8.093 / 21.330 | 6.675 / 19.526 | 9.943 / 27.210 |

Tüm maksimumlar S32'de. 32.768 bağlam ve 2.048 çıktı payıyla ±15 için en az 5.390 token kalır. ±30 için Devstral S32 üst sınırı 1.798 token aşar. Araç geçmişi büyüdüğünde bu pay aşılabilir. vLLM'in Harmony veya Mistral biçimlendirmesi de sayıları değiştirebilir. Canlı kullanımda sunucunun döndürdüğü sayıları esas al. Bağlam hatalarını kaydet, eksik yanıtları denklik olarak sayma.

Yerel önbellek hazırken ölçümü Windows'ta tekrarlamak için

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/model_files.py
.\.venv\Scripts\python.exe src/token_audit.py
```

Sonuçlar `results/raw/token-audit-visible-v1.json` altında. İkinci komut yalnızca model yapılandırmalarını ve tokenizer dosyalarını indirir.

## GPU kiralandıktan sonra

[Runpod SSH bağlantısı](https://docs.runpod.io/pods/configuration/use-ssh) için tam TCP erişimli bir Linux GPU podu kullan. Model API portunu internete açma. Yalnızca `configs/models.json`, `src/model_files.py` ve `scripts/serve_pilot.py` dosyalarını aynı dizin yapısında taşı. Katılımcı yanıtları ve proje deposu sunucuya gerekmez. Yerel PowerShell için örnek komutlar aşağıda. Değişkenleri podun SSH ekranına göre ayarla.

```powershell
ssh -p $port root@$ip 'mkdir -p /workspace/blg625/configs /workspace/blg625/src /workspace/blg625/scripts'
foreach ($file in 'configs/models.json','src/model_files.py','scripts/serve_pilot.py') {
  scp -P $port $file "root@${ip}:/workspace/blg625/$file"
}
ssh -o ExitOnForwardFailure=yes -p $port -L 8000:127.0.0.1:8000 root@$ip
```

SSH oturumunda aşağıdaki komutları çalıştır. İlk kurulum paketleri ve model ağırlıklarını indirir. `--start` olmadan komut sadece önizlenir.

```bash
cd /workspace/blg625
python3 -m pip install uv
python3 scripts/serve_pilot.py devstral --start
```

Sunucu hazır olduğunda ikinci bir yerel PowerShell penceresinde ilk görevi çalıştır.

```powershell
.\.venv\Scripts\python.exe -B -X utf8 src/model_pilot.py --profile devstral --live --pilot P01
```

İki istemde de JSON, alıntı, araç kullanımı ve token kayıtlarını kontrol et. Ardından beş pilotu her iki pencerede çalıştır.

```powershell
.\.venv\Scripts\python.exe -B -X utf8 src/model_pilot.py --profile devstral --live --radius 15 30
```

Sunucuyu Ctrl+C ile durdurup aynı adımları gpt-oss ve llama için tekrarla. Sonunda GPU ücretlendirmesini durdurmak için podu ayrıca kapat. Sunucu etiketi revizyonun ilk 12 karakterini taşır. Bu kontrol bağımsız bir ağırlık doğrulaması sağlamaz.

19 Aralık'taki podda disk alanı sınırlıydı. `df -h /dev/shm` ile boş alanı ve bellek limitini kontrol et. 88 GB paylaşımlı bellek ve 188 GB RAM limiti olan bu ortamda aşağıdaki komutlar kullanıldı. Önbellek geçicidir ve yaklaşık 37 GB yer kaplar.

```bash
export HF_HOME=/dev/shm/blg625-hf
export HF_XET_CHUNK_CACHE_SIZE_BYTES=0
python3 scripts/serve_pilot.py llama --start
```

Betik Llama için ayrı bir Python 3.12 ortamında vLLM 0.24.0 ve compressed-tensors 0.17.0 kurar. Sabit revizyonu indirir ve geçici dizinde ağırlıklara bağlantı verir. Yalnızca kopyalanan config.json içindeki eski `quantization_config.sparsity_config` alanını, biçimi `dense` ise çıkarır. Orijinal dosya ve `actorder=group` korunur. Bu adımlar ilk koşuda elle uygulandı. Betik aynı işlemi yeni podda tekrarlamak içindir.

## Pilot kararları

Karşılaştırmayı aynı görev, istem ve pencere üzerinden yap. Geçersiz karar oranı, araç çağrısı sayısı, insan tercihiyle uyum, ortanca süre ve token tüketimini model bazında raporla. Ana görevlerin etiketlerini pilotta kullanma. Önce ±15 ve ±30 sonuçlarını karşılaştırıp tek bir pencere seç. Aynı model ve tohum ayarlarıyla tekrarların bağımsız olduğu varsayılmamalı.

Devstral ve GPT-OSS için [vLLM 0.35.0](https://pypi.org/project/vllm/0.35.0/) kullanıldı. [Araç çağrısı ayarları](https://docs.vllm.ai/en/stable/features/tool_calling/) ve [GPT-OSS tarifi](https://docs.vllm.ai/projects/recipes/en/latest/OpenAI/GPT-OSS.html) temel alındı.

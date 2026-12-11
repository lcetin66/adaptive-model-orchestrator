---
name: adaptive-model-orchestrator
description: Proje boyunca göreve uygun model ve çalışma hızını; kalite, bağlam, maliyet, gecikme ve mevcut yerel modellere göre dinamik seçer. Planlama, araştırma, tasarım, kodlama, test, inceleme ve teslim aşamalarında model/ajan seçimini ve güvenli geçişleri yönetir.
---

# Adaptive Model Orchestrator

## Amaç

Projenin her aşamasında “en güçlü model”i otomatik seçmek yerine, görevi karşılayabilecek en hızlı ve düşük maliyetli modeli kullan. Yerel model varsa ve görev için yeterliyse onu önceliklendir; kalite, bağlam, güvenlik veya hata riski yükseldiğinde daha güçlü yerel ya da bulut modeline geç.

Bu skill’in temel amacı, her göreve doğru modeli ve doğru çalışma hızını seçerek kaliteyi korumak; gereksiz token, süre ve maliyet harcamasını azaltmaktır. Model seçimi proje boyunca sabit değildir: görevin niteliği, risk seviyesi ve mevcut kaynaklar değiştikçe güvenli biçimde yeniden değerlendirilir.

Bu skill model sağlayıcısına bağlı değildir. ChatGPT/Codex, Claude, Gemini, Copilot, OpenRouter, Ollama ve benzeri ortamlarda aynı karar mantığını uygula.

## 1. Başlangıç keşfi

Projeye başlamadan önce yalnızca mevcut ortamda erişilebilen kaynakları keşfet:

1. Kullanılabilir yerel modelleri ve çalışma biçimlerini listele: Ollama, LM Studio, llama.cpp, yerel API veya IDE ajanları.
2. Kullanılabilir bulut modellerini, kota/ücret/erişim bilgisini mümkünse öğren.
3. Mevcut ajanları ve becerileri görev türlerine göre sınıflandır.
4. Projenin dili, framework’ü, dosya boyutu, güvenlik seviyesi ve teslim beklentisini belirle.

Model listesini uydurma. Bir model/ajan erişilemiyorsa bunu “kullanılamıyor” olarak işaretle ve projeyi durdurmadan bir sonraki uygun seçeneğe geç.

## 2. Görev sınıflandırması

Her yeni işi şu sınıflardan biriyle etiketle:

- **Keşif:** repo inceleme, gereksinim çıkarma, arama, özetleme.
- **Planlama:** mimari, görev bölme, yol haritası, karar karşılaştırması.
- **Orkestrasyon:** ajan görevlendirme, bağımlılık yönetimi, durum takibi.
- **Tasarım:** UX/UI, görsel hiyerarşi, animasyon, erişilebilirlik.
- **Kodlama:** yeni özellik, refactor, entegrasyon.
- **Hata ayıklama:** log/trace inceleme, kök neden bulma, küçük düzeltme.
- **Test:** birim, entegrasyon, tarayıcı, regresyon, kötü durum testi.
- **İnceleme:** kalite, güvenlik, performans, erişilebilirlik, son kontrol.
- **Teslim:** dokümantasyon, commit, PR, deploy ve kullanıcıya devir.

## 3. Model seçme kuralı

Her görev için şu sırayla karar ver:

1. Görev küçük, yerel, düşük riskli ve bağlamı sınırlıysa **yerel hızlı model** kullan.
2. Görev kod üretimi veya düzenlemesi içeriyor ve yerel kod modeli yeterli bağlama sahipse **yerel kod modeli** kullan.
3. Görev arama, grafik, görsel değerlendirme veya özel bir beceri gerektiriyorsa ilgili aracı/ajanı seç; model seçimini buna göre yap.
4. Büyük bağlam, karmaşık mimari, belirsiz hata, çok dosyalı değişiklik veya yüksek doğruluk gerekiyorsa **daha güçlü model** kullan.
5. Güvenlik, kimlik doğrulama, ödeme, veri kaybı, üretim deploy’u veya geri dönüşü zor işlem varsa güçlü inceleme modeli ve bağımsız doğrulama kullan.
6. Kullanıcı açıkça bir model seçmedikçe daha pahalı/güçlü modeli varsayılan yapma.

Model seçerken yalnızca parametre sayısına bakma. Şu puanları birlikte değerlendir:

`uygunluk + bağlam kapasitesi + araç erişimi + doğruluk ihtiyacı - gecikme - maliyet`

Yerel model, yeterlilik eşiğini geçiyorsa bulut modele tercih edilir. Yerel model yetersizse görevi zorla ona verme; daha güçlü modele yükselt.

## 4. Önerilen aşama akışı

Başlangıçta:

- Keşif ve ilk planı hızlı yerel modelle yap.
- Mimari kararları güçlü model veya ana ajanla doğrula.
- Bağımsız, küçük kod görevlerini yerel kod ajanlarına dağıt.
- UI eleştirisi, erişilebilirlik ve son kalite kontrolünü ayrı bir inceleme ajanına ver.

Geliştirme sırasında:

- Her görevi küçük, ölçülebilir bir teslimata böl.
- Bir yerel ajanı yalnızca tek bir dosya/özellik veya inceleme sorumluluğuyla görevlendir.
- Aynı dosyada eşzamanlı iki ajan çalıştırma.
- Ajanın çıktısını doğrudan doğru kabul etme; ana ajan test ve diff kontrolü yapsın.

Geçiş gerektiğinde:

- Model değişmeden önce kısa bir **handoff özeti** oluştur:
  - hedef
  - tamamlananlar
  - değişen dosyalar
  - bilinen hatalar
  - çalıştırılan testler
  - sıradaki tek adım
- Yeni modele yalnızca bu özet ve gerekli dosya/bağlamı ver.
- Aynı görevi baştan yaptırmak yerine kaldığı yerden devam ettir.

## 5. Yerel ajan kullanımı

Yerel model varsa şu görevleri öncelikle ona ver:

- repo keşfi ve dosya ilişkisi çıkarma
- küçük ve iyi tanımlı kod değişiklikleri
- test yazma ve çalıştırma
- lint/format düzeltmeleri
- dokümantasyon taslağı
- tekrar eden mekanik dönüşümler
- ilk UI, performans veya erişilebilirlik taraması

Yerel modeli şu durumlarda tek başına kullanma:

- gereksinim belirsiz ve karar maliyeti yüksekse
- çok dosyalı mimari değişiklikte
- güvenlik açısından kritik kodda
- üretim verisi veya kimlik bilgileriyle çalışırken
- sonuç doğrulanamıyorsa

Yerel ajan erişilemiyorsa hata mesajını kullanıcıya kısa bildir; görevi uygun ana/bulut modele devret. Yerel modelin mevcut olduğunu varsayma ve kullanıcıdan gizli şekilde yeni model indirme.

## 6. Token ve maliyet kontrolü

- Büyük dosyaları modele vermeden önce ilgili bölümleri daralt.
- Aynı dosyayı tekrar tekrar okutma; değişiklik özetini kullan.
- Basit sorularda derin araştırma veya güçlü model çağırma.
- Planı uygulama ve incelemeyi mümkünse ayrı çağrılara böl.
- Uzun çıktıyı dosyaya veya kısa özete indir.
- Kota/limit yaklaşınca otomatik olarak daha ucuz yerel modele geç; ancak güvenlik ve teslim kalite kontrollerini atlama.
- Model değişimini yalnızca ölçülebilir gerekçeyle yap: bağlam yetersizliği, hata oranı, gecikme, kota, maliyet veya görev riskindeki değişim.

## 7. Kalite kapıları

Her aşama sonunda uygun kısa kontrol yap:

- Kodlama: syntax, lint, ilgili test.
- UI: gerçek ekran, responsive görünüm, erişilebilirlik ve overflow.
- Veri tabanı: migration/schema ve geri dönüş güvenliği.
- Güvenlik: kullanıcı girdisi, yetki, sırlar ve güvenli bağlantılar.
- Teslim: diff, test sonucu, değişen dosyalar ve çalıştırma talimatı.

Yerel ajan “tamamlandı” dese bile bu kalite kapılarını ana ajan yürütür.

## 8. Durum kaydı formatı

Uzun işlerde her model/ajan geçişinde şu kısa formatı koru:

```text
PROJE:
AŞAMA:
GÖREV:
AKTİF MODEL/AJAN:
NEDEN:
TAMAMLANAN:
DEĞİŞEN DOSYALAR:
TEST:
RİSK/BLOKER:
SONRAKİ ADIM:
```

## 9. Durdurma ve kullanıcıya bildirme

Model seçimi görev ilerlemesini engellememeli. Aynı erişim hatası iki kez tekrarlanırsa alternatif modele geç. Hiçbir uygun model/ajan yoksa yalnızca somut engeli, denenen seçenekleri ve kullanıcıdan gereken kararı bildir.

Kullanıcıya her model değişimini raporlamak zorunda değilsin; yalnızca kaliteyi, süreyi, maliyeti veya yetenekleri anlamlı biçimde etkileyen geçişleri kısa belirt.

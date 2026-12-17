# Adaptive Model Orchestrator — Türkçe

**Sürüm: 1.3.0**

Yerel modeller capability registry ile otomatik taranır; doğrulanmış workspace
modeli yoksa kod görevi patch-coder veya uygun hosted ajana yönlendirilir.

OpenAI-compatible döngüde tekrarlanan patch çağrıları yeniden uygulanmaz; round
limitine ulaşılsa bile doğrulanmış son patch test sonucu ile korunur.

## Amaç

Her görev için kalite, bağlam, maliyet, gecikme ve mevcut modellere göre en uygun modeli ve çalışma hızını seç. Yeterli olduğu sürece hızlı lokal modelleri önceliklendir; karmaşıklık veya risk arttığında daha güçlü bir lokal ya da bulut modele geç.

Bu skill’in amacı kaliteyi korurken gereksiz token, süre ve maliyet kullanımını azaltmaktır. Model seçimi proje boyunca sabit değildir; görev değiştikçe güvenli biçimde yeniden değerlendirilir.

## AI modeline nasıl yüklenir?

Skill, modelin içine yeniden eğitilmez. Modelin çalıştığı ajan, IDE veya CLI tarafından talimat dosyası olarak yüklenir.

### Skills CLI destekleyen sistemler

```bash
npx skills add https://github.com/lcetin66/adaptive-model-orchestrator
```

### Codex

Skill’i `~/.codex/skills/adaptive-model-orchestrator/` klasörüne kur. Ana dosya `SKILL.md` olmalıdır. Codex uygun görevlerde skill’i otomatik çağırabilir veya açıkça `$adaptive-model-orchestrator` ile kullanılabilir.

### Claude, Gemini, Copilot, Cursor ve diğer ajanlar

`SKILL.md` dosyasını ilgili sistemin skills, rules, instructions veya agent configuration klasörüne ekle. Sistem doğrudan skill klasörünü desteklemiyorsa dosyanın içeriğini proje talimatlarına veya özel ajan profilinin system/instructions alanına ekle.

Model değiştiğinde aynı `SKILL.md` dosyasını yeniden yükle ve mevcut görevi aşağıdaki handoff özetiyle aktar. Skill’i her model için yeniden eğitmek gerekmez.

## Görev ve model seçimi

Her işi keşif, planlama, orkestrasyon, tasarım, kodlama, hata ayıklama, test, inceleme veya teslim olarak sınıflandır.

1. Küçük ve düşük riskli işler için hızlı lokal model kullan.
2. Kodlama ve test için yeterli bağlama sahip lokal kod modelini seç.
3. Büyük bağlam, mimari, belirsiz hata veya yüksek doğruluk için daha güçlü model kullan.
4. Güvenlik, kimlik doğrulama, ödeme ve üretim işlemlerinde bağımsız inceleme yap.
5. Yerel model yeterliyse bulut modele tercih et; yetersizse görevi zorla yerel modele verme.

Değerlendirme ölçütü:

`uygunluk + bağlam kapasitesi + araç erişimi + doğruluk ihtiyacı - gecikme - maliyet`

## Lokal ajanlar

Repo keşfi, küçük kod değişiklikleri, test, lint, dokümantasyon ve mekanik dönüşümleri öncelikle lokal ajanlara ver. Aynı dosyada eşzamanlı iki ajan çalıştırma. Lokal ajan tamamlandı dese bile ana ajan diff ve test kontrolünü yapmalıdır.

Lokal ajan erişilemiyorsa bir sonraki uygun modele geç; modelin var olduğunu varsayma ve kullanıcıdan gizli model indirme.

## Token ve maliyet kontrolü

- Büyük dosyaları ilgili bölümlere daralt.
- Aynı dosyayı tekrar okutmak yerine değişiklik özetini kullan.
- Kota yaklaşınca yeterli daha ucuz bir modele geç.
- Güvenlik ve teslim kalite kontrollerini atlama.
- Model değişimini bağlam, hata, gecikme, kota, maliyet veya risk gibi ölçülebilir bir gerekçeye dayandır.

## Kalite kapıları

Kodda syntax/lint/test; arayüzde gerçek ekran, responsive görünüm, erişilebilirlik ve overflow; veritabanında migration/schema ve geri dönüş güvenliği; teslimde diff, test sonucu, değişen dosyalar ve çalıştırma talimatını kontrol et.

## Model geçişi için handoff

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

## v1.1 değişiklikleri

- Coding görevleri için execution contract eklendi: `completed`, `no-op`,
  `failed` ve `unavailable`.
- Gerçek Git diff’i, write scope’u ve test kanıtını doğrulayan patch verifier
  eklendi.
- Capability probe, deterministik retry/fallback ve thread lifecycle kuralları
  tanımlandı.
- Provider credential güvenliği, kota/bütçe onayı ve dış çağrı consent kapısı
  eklendi.
- Yerel model/bilgisayar kapasitesi yetersiz olduğunda neden açıklaması ve
  kontrollü fallback eklendi.
- Gereksiz sohbet geçmişini filtreleyen context budget yaklaşımı eklendi.
- Python ve Node yardımcıları için lint, syntax, unit ve güvenlik kontrolleri
  tanımlandı.


# Adaptive Model Orchestrator — Türkçe

**Sürüm: 1.3.0**

AMO, görev aşamasına, bağlam kapasitesine, kalite ihtiyacına, maliyete ve
mevcut araçlara göre uygun AI modelini ve ajanı seçen provider-neutral bir
skill paketidir.

## Kurulum

```bash
npx skills add https://github.com/lcetin66/adaptive-model-orchestrator
```

Paket halinde kurulum önerilir. `SKILL.md` temel talimatları içerir; `references/`,
`agents/`, `evals/` ve `scripts/` v1.1 doğrulama ve yönlendirme kurallarını
sağlar.

## v1.1 değişiklikleri

- Execution contract ve gerçek diff doğrulaması
- Plan-only sonuçların `no-op` olarak işaretlenmesi
- Capability probe ve deterministik retry/fallback
- Write scope ve thread lifecycle kontrolleri
- Provider credential güvenliği ve dış çağrı onayı
- Günlük/haftalık/aylık kota ve görev bütçesi uyarıları
- Yerel model ve bilgisayar kapasitesi yetersizlik açıklaması
- Gereksiz sohbet geçmişini azaltan context budgeting
- Türkçe/locale uyumlu ajan kimliği
- Python/Node syntax, lint, unit ve security testleri

Yerel ve hosted sağlayıcılar için ortak tool sözleşmesi eklendi. Ollama,
llama.cpp/LM Studio/vLLM/LocalAI uyumlu sunucular, Anthropic ve Gemini kendi
protokolleriyle normalize edilir. Copilot için aynı sözleşme CLI/IDE host
adapter’ı üzerinden kullanılır.

## Runtime v1.1 düzeltmeleri

- Ollama erişimi ve model listesi read-only capability probe ile kontrol edilir.
- Model listesi, dosya/terminal yetkisi kanıtı sayılmaz; varsayılan mod `proposal`dır.
- Yerel model boyutu ile fiziksel bellek için muhafazakâr kapasite raporu üretilir.
- Terminal ajan sonuçları terminal durumlarda otomatik kapanış bilgisi taşır.
- Kota anahtarı yoksa sağlayıcı çağrısı yapılmaz; durum `unknown` olarak kullanıcı kararına bırakılır.

## v1.1.1 değişiklikleri

- Gizlilik korumalı escalation olay günlüğü eklendi.
- Tekrarlanan no-op/başarısızlık, timeout, scope ihlali, bozuk çıktı, kota ve
  kapasite tetikleyicileri kaydedilir.
- Retry ve fallback kurallarını ölçmek için özet rapor eklendi.
- Prompt, dosya içeriği veya API anahtarı loglanmaz.
- Görev sonunda sağlayıcı, model, rol ve input/output/toplam token raporu
  üretilebilir; fiyat ve kullanım verisi yoksa maliyet `unknown` kalır.
- Yerel token tasarrufu karşı-olgusal bir tahmin olarak açıkça işaretlenir.

## v1.1.2 değişiklikleri

- İlk tool-call gelmezse daha erken no-op tespiti yapılır.
- Yerel yürütme sözleşmesi write tool ve test çalıştırmayı açıkça ister.
- Yerel ajanların tool-call özetleri gizlilik korunarak kaydedilir.
- Context ve timeout varsayılanları model ailesine göre seçilir.
- Metin patch fallback’i yalnızca açıkça etkinleştirilirse, scope ve test
  doğrulamasıyla uygulanır.

## v1.1.3 değişiklikleri

- JSON-benzeri sahte tool-call çıktıları `malformed-tool-call` olarak erken
  algılanır ve hiçbir tool çalıştırılmadan fallback’e gönderilir.
- Kullanıcının verdiği timeout, model ailesinin güvenli üst sınırıyla kısıtlanır.
- Context girdisi seçilen model context penceresine göre sınırlandırılır.
- Sahte tool-call ve model limitleri için regresyon testleri eklendi.

## v1.1.4 değişiklikleri

- Timeout, bağlantı ve yanıt hatalarında da kullanım raporu yazılır.
- `read_file`, `apply_patch` ve `run_test` için geçici workspace self-test’i eklendi.
- Tüm araçlar doğrulanmadan `workspaceAgentVerified` true yapılmaz.

## v1.1.5 değişiklikleri

- Ayrı ve genellenebilir LM Studio provider adapter’ı eklendi.
- Ollama ve OpenAI-compatible mesaj dönüşümleri birbirinden ayrıldı.
- Provider bağlantı, timeout, yanıt ve tool-call hataları standartlaştırıldı.
- Workspace self-test geçici ve genel hale getirildi; proje/model adına bağlı değil.
- Test modelleri ve projeleri çekirdek yönlendirme davranışından ayrıldı.
- OpenAI-compatible döngüde tekrarlanan patch çağrıları idempotent hale getirildi;
  round limitinde test edilmiş son patch korunur.

## v1.1.6 değişiklikleri

- Ortak OpenAI-compatible döngü gerçek kimlik doğrulamalı Jan trafiğiyle doğrulandı.
- Yerel OpenAI-compatible sunucularda `/v1` endpoint normalizasyonu düzeltildi.
- `read_file → apply_patch → run_test` self-test zinciri katılaştırıldı.
- JSON-string argüman ve reddedilen patch recovery fixture’ları eklendi.

## v1.1.7 değişiklikleri

- Sağlayıcı bağlantı adapter’ları ile model çıktı formatları birbirinden ayrıldı.
- Native çağrılar, Qwen `<tool_call>` XML metni ve JSON metni ortak güvenli
  tool-call nesnesine normalize edilir.
- Sağlayıcı, model veya proje adına sabitlenmeyen format registry ve fixture’lar
  eklendi.
- Tanınmayan metin çalıştırılmaz; mevcut scope, patch, test ve ana inceleme
  kapıları korunur.

## v1.1.8 değişiklikleri

- Eksik veya bozuk model formatı yapılandırılmış başarısızlık olarak döndürülür.
- Workspace self-test dışına parser traceback’i sızmaz.
- Tam tool zinciri başarılı olmadıkça `workspaceAgentVerified` false kalır.

## v1.1.9 değişiklikleri

- Düz unified diff ile Markdown içindeki `diff`/`patch` çıktıları normalize edilir.
- Aynı normalizasyon `apply_patch` argümanlarında ve text fallback’te uygulanır.
- Geçerli text diff, yeni model adapter’ı gerektirmeden scope, `git apply --check`
  ve test kapılarından geçirilir.

## v1.2.0 değişiklikleri

- Native çağrı, JSON çağrı, Qwen XML, düz/çitli unified diff ve JSON içindeki
  patch için otomatik registry tabanlı normalizasyon eklendi.
- Tool-call üretemeyen modeller güvenli `patch-text` akışına yönlendirilir.
- Her model için patch üretme, uygulama, test ve workspace doğrulama durumları
  ayrı kaydedilir.
- Ham çıktılı, doğrudan Ollama ve AMO karşılaştırma yardımcısı eklendi.

- Yerel modeller otomatik capability registry’ye kaydedilir; kullanıcı model
  adını bilmeden görev kategorisine göre yönlendirme yapılır.

## v1.3.0 değişiklikleri

- Kalıcı yerel capability registry eklendi.
- Modeller kanıta göre workspace-coder, patch-coder, planning/review,
  embedding veya general-chat olarak sınıflandırılır.
- Kullanıcı model adını bilmeden görev registry üzerinden yönlendirilir.
- Workspace-coder statüsü gerçek self-test kapısına bağlı kalır.

## Dil dosyaları

- [English README](README.md)
- [Türkçe skill](SKILL.tr.md)
- [Deutsch README](README.de.md)

## Lisans

MIT. Ayrıntılar için [LICENSE](LICENSE) dosyasına bakın.

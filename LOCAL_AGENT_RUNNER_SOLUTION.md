# Local Agent Runner Çözümü

## Teşhis

Ollama modelleri (`qwen2.5-coder`, `qwen3.5`, `devstral-small-2`) kod üretebiliyor; ancak mevcut host bağlantısında dosya sistemi, terminal ve `apply_patch` araçlarına erişimleri yok. Bu nedenle model yanıtı plan veya kod önerisi olabilir, fakat çalışma ağacında gözlemlenebilir değişiklik oluşturamaz.

Bir yerel modelin Ollama katalogunda bulunması, onun araç kullanan bir coding agent olduğu anlamına gelmez. Model adı, tool access ve filesystem access ayrı capability’lerdir.

## Kanıt ve sınıflandırma

- Model salt kod üretme görevini tamamlayabiliyor.
- Aynı model doğrudan dosya oluşturamayacağını belirtiyor.
- Yerel agent thread’i gerçek dosya içeriği yerine plan/placeholder döndürürse sonuç `no-op` sayılır.
- `completed` yalnızca gerçek diff ve başarılı test sonrasında kabul edilir.
- Fork edilmiş uzun sohbet bağlamı context limitini aşarsa sonuç `unavailable` veya `failed` olarak kaydedilir; tekrar denemede kısa handoff kullanılmalıdır.

## AMO v1.1 çözümü

### 1. Capability registry

Her model sağlayıcısı için şu alanlar tutulmalıdır:

```json
{
  "model": "qwen2.5-coder:latest",
  "provider": "ollama",
  "modelAvailable": true,
  "toolAccess": false,
  "filesystemAccess": false,
  "terminalAccess": false,
  "patchMode": "proposal",
  "contextLimit": null,
  "lastProbe": "",
  "failureCount": 0
}
```

`toolAccess` ve `filesystemAccess` doğrulanmadan model coding-agent olarak route edilmez.

### 2. Ollama adapter/runner

AMO’ya iki çalışma modu eklenmelidir:

- `proposal`: Ollama’ya kısa handoff verilir; model unified diff veya yapılandırılmış patch önerisi döndürür. Primary agent diff’i inceler, uygular ve test eder.
- `workspace-agent`: Host, modelin okuyabileceği/yazabileceği sınırlı workspace araçlarını sağlar. Runner; dosya okuma, dosya yazma, patch uygulama ve test komutlarını tool loop ile yürütür.

Ollama’nın model listesi tek başına `workspace-agent` kanıtı değildir. Runner yoksa güvenli varsayılan `proposal` modudur.

### 3. Execution contract zorunluluğu

Her görev şu sözleşmeyle sonuçlanır:

```json
{
  "status": "completed|no-op|failed|unavailable",
  "changedFiles": [],
  "tests": [],
  "risks": [],
  "nextStep": ""
}
```

Primary agent her zaman:

1. `changedFiles` listesini write scope ile karşılaştırır.
2. `git status --short` ve `git diff --stat` ile gerçek değişikliği kontrol eder.
3. Bildirilen test komutunun gerçekten çalıştırıldığını doğrular.
4. Diff yoksa `completed` sonucunu `no-op` olarak düzeltir.
5. İkinci no-op sonrasında aynı modeli tekrar seçmez; `proposal` moduna veya primary/uygun başka modele geçer.

### 4. Routing kuralları

- Salt keşif, özet, test önerisi ve patch taslağı: `proposal` yerel model.
- Gerçek kod değişikliği: yalnızca `toolAccess=true` ve `filesystemAccess=true` probe edilmiş runner.
- UI görevi: ayrıca görsel doğrulama aracı gerekir.
- Context probe başarısızsa kısa handoff ile tekrar denenir.
- Aynı model iki kez plan-only dönerse `no-op` kaydedilir ve fallback uygulanır.

## İlk implementasyon sırası

1. `capability registry` ve read-only capability probe.
2. Ollama `proposal` adapterı: kısa handoff → unified diff → contract.
3. Primary patch verifier ile önerilen diff kontrolü.
4. İzinli workspace için `workspace-agent` runner.
5. Runner smoke test: tek dosya değişikliği, gerçek diff ve test doğrulaması.
6. Thread cleanup, retry ve maliyet/latency raporu.

Bu çözüm tamamlanana kadar Ollama modelleri yanlış biçimde “kod yazdı” olarak raporlanmayacak; yalnızca doğrulanmış patch veya proposal olarak değerlendirilecektir.

## 2026-12-15 explicit context and bounded reads

The runner accepts one or more explicit `--context-file` arguments and prepends
their contents to the delegated task. This carries project identity, source of
truth, write rules, and test commands without treating a path in a prompt as a
filesystem permission.

The `read_file` tool supports bounded line ranges so large files do not consume
the entire local model context. Ollama requests also accept explicit
`--num-ctx` and `--keep-alive` controls.

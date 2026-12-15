# Adaptive Model Orchestrator — Türkçe

**Sürüm: 1.1.0**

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

## Dil dosyaları

- [English README](README.md)
- [Türkçe skill](SKILL.tr.md)
- [Deutsch README](README.de.md)

## Lisans

MIT. Ayrıntılar için [LICENSE](LICENSE) dosyasına bakın.

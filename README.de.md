# Adaptive Model Orchestrator — Deutsch

**Version: 1.3.0**

AMO ist ein provider-neutrales Skill-Paket, das je nach Aufgabenphase,
Kontextkapazität, Qualitätsbedarf, Kosten und verfügbaren Werkzeugen das
passende KI-Modell und den passenden Agenten auswählt.

## Installation

```bash
npx skills add https://github.com/lcetin66/adaptive-model-orchestrator
```

Die Installation des gesamten Pakets wird empfohlen. `SKILL.md` enthält die
Kernanweisungen; `references/`, `agents/`, `evals/` und `scripts/` enthalten die
v1.1-Regeln für Routing und Verifikation.

## Änderungen in v1.1

## Änderungen in v1.1.1

- Datenschutzfreundliche Eskalationsereignisse und Trigger-Zusammenfassungen.
- Erfassung von Retries, Timeouts, Scope-Verletzungen, fehlerhaften Ausgaben,
  Quoten- und Kapazitätsgrenzen.
- Keine Prompts, Dateiinhalte oder Zugangsdaten in den Logs.
- Aufgabenberichte können Anbieter, Modell, Rolle sowie Eingabe-, Ausgabe- und
  Gesamttoken erfassen; Kosten bleiben ohne Preise oder Nutzungsdaten `unknown`.
- Lokale Token-Einsparungen werden ausdrücklich als Schätzung gekennzeichnet.

## Änderungen in v1.1.2

- Ein fehlender erster Tool-Aufruf wird früher als No-op erkannt.
- Der lokale Ausführungsvertrag verlangt ausdrücklich Schreibwerkzeug und Test.
- Sichere Tool-Aufruf-Zusammenfassungen werden protokolliert.
- Context- und Timeout-Standards werden an die Modellfamilie angepasst.
- Ein optionaler Text-Patch-Fallback prüft Scope, Diff und Tests.

## Änderungen in v1.1.3

- JSON-ähnliche falsche Tool-Aufrufe werden als `malformed-tool-call` erkannt,
  ohne ein Tool auszuführen, und an den Fallback weitergeleitet.
- Angeforderte Timeouts werden durch konservative Modellgrenzen beschränkt.
- Der Context wird an das gewählte Modellfenster angepasst.
- Regressionstests für falsche Tool-Aufrufe und Modellgrenzen wurden ergänzt.

## Änderungen in v1.1.4

- Nutzungsberichte werden auch bei Timeout-, Verbindungs- und Antwortfehlern
  geschrieben.
- Ein temporärer Workspace-Selbsttest für `read_file`, `apply_patch` und
  `run_test` wurde ergänzt.
- `workspaceAgentVerified` bleibt falsch, bis alle erforderlichen Tools geprüft
  wurden.

## Änderungen in v1.1.5

- Ein separater, verallgemeinerbarer LM-Studio-Adapter wurde ergänzt.
- Ollama- und OpenAI-kompatible Nachrichtentransformationen bleiben getrennt.
- Provider-Verbindungs-, Timeout-, Antwort- und Tool-Call-Fehler wurden standardisiert.
- Der Workspace-Selbsttest ist temporär und unabhängig von Projekt- und Modellnamen.
- Testmodelle und Projekte bleiben außerhalb des Kern-Routings.
- Wiederholte OpenAI-kompatible Patch-Aufrufe sind idempotent; ein getesteter
  letzter Patch bleibt auch beim Erreichen des Round-Limits erhalten.

## Änderungen in v1.1.6

- Der gemeinsame OpenAI-kompatible Loop wurde mit authentifiziertem Jan-Verkehr
  verifiziert.
- Die `/v1`-Endpoint-Normalisierung lokaler Server wurde korrigiert.
- Der Self-Test `read_file → apply_patch → run_test` ist strikt.
- Fixtures für JSON-String-Argumente und abgelehnte Patch-Recovery wurden ergänzt.

## Änderungen in v1.1.7

- Provider-Transport-Adapter und Modell-Ausgabeformate wurden getrennt.
- Native Aufrufe, Qwen-`<tool_call>`-XML und JSON-Text werden in ein sicheres
  gemeinsames Tool-Call-Objekt normalisiert.
- Ein Format-Registry mit unabhängigen Fixtures wurde ergänzt, ohne Provider-,
  Modell- oder Projektnamen fest einzubauen.
- Unbekannter Text wird niemals ausgeführt; Scope-, Patch-, Test- und Review-
  Gates bleiben aktiv.

## Änderungen in v1.1.8

- Fehlende oder fehlerhafte Modellformate werden als strukturierter Fehler
  zurückgegeben.
- Parser-Tracebacks verlassen den Workspace-Selbsttest nicht mehr.
- `workspaceAgentVerified` bleibt falsch, bis die vollständige Tool-Kette gelingt.

## Änderungen in v1.1.9

- Plain Unified Diffs sowie Markdown-`diff`/`patch`-Ausgaben werden normalisiert.
- Dieselbe Normalisierung gilt für `apply_patch`-Argumente und den Text-Fallback.
- Gültige Text-Diffs durchlaufen Scope-, `git apply --check`- und Test-Gates ohne
  einen modellspezifischen Adapter.

## Änderungen in v1.2.0

- Automatische Registry-Normalisierung für native Aufrufe, JSON-Aufrufe, Qwen-
  XML, Plain-/Fence-Unified-Diffs und JSON-enthaltene Patches.
- Modelle ohne Tool-Calls werden sicher in den `patch-text`-Pfad geleitet.
- Patch-Erzeugung, Anwendung, Test und Workspace-Verifikation werden je Modell
  getrennt protokolliert.
- Ein Vergleichshelfer für direkte Ollama- und AMO-Aufrufe mit Rohantworten
  wurde ergänzt.
- Lokale Modelle werden automatisch in einer Capability-Registry erfasst und
  ohne manuelle Modellnamenauswahl nach Aufgabenkategorie geroutet.

## Änderungen in v1.3.0

- Eine persistente lokale Capability-Registry wurde ergänzt.
- Modelle werden anhand von Evidenz als Workspace-Coder, Patch-Coder,
  Planning/Review, Embedding oder General-Chat klassifiziert.
- Aufgaben werden ohne manuelle Modellnamenauswahl aus der Registry geroutet.
- Workspace-Coder bleibt an den echten Selbsttest gebunden.

- Execution Contract und Verifikation des echten Git-Diffs
- Plan-only-Ergebnisse werden als `no-op` statt als Erfolg behandelt
- Capability-Probes und deterministische Retry-/Fallback-Regeln
- Write-Scope- und Thread-Lifecycle-Prüfungen
- Sicherheit für Provider-Credentials und Zustimmung vor externen Aufrufen
- Warnungen für tägliche, wöchentliche und monatliche Quotas sowie Task-Budgets
- Erklärung unzureichender lokaler Modell- oder Hardwarekapazität
- Context-Budget zur Reduzierung irrelevanter Gesprächshistorie
- Lokalisierte Agentenidentität
- Python-/Node-Syntax-, Lint-, Unit- und Sicherheitsprüfungen

## Sprachdateien

- [English README](README.md)
- [Türkisches Skill](SKILL.tr.md)
- [Deutsches Skill](SKILL.de.md)

## Lizenz

MIT. Siehe [LICENSE](LICENSE) für Details.

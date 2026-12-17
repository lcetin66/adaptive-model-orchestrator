# Adaptive Model Orchestrator — Deutsch

**Version: 1.3.0**

Lokale Modelle werden automatisch über eine Capability-Registry erfasst; ohne
verifizierten Workspace-Agenten wird eine Coding-Aufgabe an Patch-Coder oder
einen passenden Hosted-Agenten weitergeleitet.

Im OpenAI-kompatiblen Loop werden wiederholte Patches nicht erneut angewendet;
ein verifizierter letzter Patch bleibt beim Round-Limit erhalten.

## Zweck

Wähle für jede Aufgabe das passende Modell und Arbeitstempo anhand von Qualität, Kontext, Kosten, Latenz und verfügbaren lokalen Modellen. Bevorzuge schnelle lokale Modelle, solange sie die Aufgabe zuverlässig bewältigen; wechsle bei höherer Komplexität oder höherem Risiko zu einem stärkeren lokalen oder gehosteten Modell.

Das Ziel ist, die Qualität zu halten und unnötige Token-, Zeit- und Kostenaufwände zu vermeiden. Die Modellauswahl bleibt während eines Projekts flexibel und wird bei veränderten Aufgaben oder Risiken sicher neu bewertet.

## Wie wird das Skill in ein KI-Modell geladen?

Das Skill wird nicht in das Modell nachtrainiert. Es wird vom Agenten, der IDE oder der CLI, in der das Modell läuft, als Anweisungsdatei geladen.

### Systeme mit Skills CLI

```bash
npx skills add https://github.com/lcetin66/adaptive-model-orchestrator
```

### Codex

Installiere das Skill unter `~/.codex/skills/adaptive-model-orchestrator/`. Die zentrale Datei muss `SKILL.md` heißen. Codex kann das Skill bei passenden Aufgaben automatisch aufrufen oder explizit mit `$adaptive-model-orchestrator` verwenden.

### Claude, Gemini, Copilot, Cursor und andere Agenten

Lege `SKILL.md` im jeweiligen Skills-, Rules-, Instructions- oder Agent-Configuration-Ordner ab. Wenn das System keine Skill-Ordner unterstützt, füge den Inhalt in die Projektanweisungen oder in das System/Instructions-Feld des benutzerdefinierten Agenten ein.

Beim Wechsel des Modells wird dieselbe `SKILL.md` erneut geladen und die aktuelle Aufgabe mit dem Handoff-Format übergeben. Ein erneutes Training des Modells ist nicht erforderlich.

## Aufgaben- und Modellauswahl

Ordne jede Aufgabe einer Kategorie zu: Discovery, Planung, Orchestrierung, Design, Coding, Debugging, Testing, Review oder Delivery.

1. Kleine Aufgaben mit geringem Risiko erhalten ein schnelles lokales Modell.
2. Für Coding und Tests wird ein passendes lokales Coding-Modell verwendet.
3. Große Kontexte, Architektur, unklare Fehler und hohe Genauigkeit erfordern ein stärkeres Modell.
4. Sicherheit, Authentifizierung, Zahlungen und Produktionsänderungen benötigen unabhängige Prüfung.
5. Ein ausreichendes lokales Modell wird gegenüber einem gehosteten Modell bevorzugt.

Bewertungsformel:

`Eignung + Kontextkapazität + Werkzeugzugriff + Genauigkeitsbedarf - Latenz - Kosten`

## Lokale Agenten

Gib Repository-Erkundung, kleine Codeänderungen, Tests, Linting, Dokumentation und mechanische Transformationen bevorzugt an lokale Agenten. Zwei Agenten dürfen nicht gleichzeitig dieselbe Datei ändern. Auch nach einer erfolgreichen Agentenantwort führt der Hauptagent Diff- und Testprüfungen durch.

Wenn ein lokaler Agent nicht verfügbar ist, wechsle zur nächsten geeigneten Option. Verfügbarkeit darf nicht erfunden werden und Modelle dürfen nicht heimlich heruntergeladen werden.

## Token- und Kostenkontrolle

- Große Dateien vor dem Senden auf relevante Abschnitte reduzieren.
- Änderungszusammenfassungen statt wiederholtem Laden derselben Datei verwenden.
- Bei näher rückenden Limits zu einem ausreichend leistungsfähigen, günstigeren Modell wechseln.
- Sicherheits- und Delivery-Prüfungen niemals überspringen.
- Modellwechsel nur mit messbarem Grund durchführen: Kontext, Fehlerquote, Latenz, Kontingent, Kosten oder Risiko.

## Qualitätsprüfungen

Für Code Syntax, Lint und Tests; für UI den echten Bildschirm, Responsive-Verhalten, Barrierefreiheit und Overflow; für Datenbanken Migration/Schema und Rollback-Sicherheit; für Delivery Diff, Testergebnis, geänderte Dateien und Startanleitung prüfen.

## Handoff beim Modellwechsel

```text
PROJEKT:
PHASE:
AUFGABE:
AKTIVES MODELL/AGENT:
GRUND:
ERLEDIGT:
GEÄNDERTE DATEIEN:
TESTS:
RISIKEN/BLOCKER:
NÄCHSTER SCHRITT:
```

## Änderungen in v1.1

- Ein Execution Contract für Coding-Aufgaben mit `completed`, `no-op`,
  `failed` und `unavailable` wurde ergänzt.
- Ein Patch-Verifier prüft echten Git-Diff, Write Scope und Testnachweise.
- Capability-Probes, deterministische Retry/Fallback-Regeln und Thread-Lifecycle
  wurden definiert.
- Credential-Sicherheit, Quota/Budget-Zustimmung und ein Consent-Gate für
  externe Aufrufe wurden ergänzt.
- Bei unzureichender lokaler Modell- oder Hardwarekapazität werden Ursache,
  Evidenz und kontrollierte Fallback-Optionen ausgegeben.
- Ein Context-Budget filtert irrelevante Gesprächshistorie.
- Python- und Node-Hilfsprogramme verfügen über Lint-, Syntax-, Unit- und
  Sicherheitsprüfungen.

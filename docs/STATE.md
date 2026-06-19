# STATE — Handoff / Arbeitsstand

> Lebendes Übergabe-Dokument. Bei Wiedereinstieg (oder nach Context-Compact):
> **dies zuerst lesen**, dann `docs/PLAN.md` + `docs/CONTRACT.md`.
> Stand: Hackathon-Bauphase, vor dem echten Cognee/Cloud-Lauf am Event.

## Was wir bauen (1 Absatz)

**Helios Company Brain — ein Wissens-Brain mit Immunsystem**, auf Cognee
(`1.2.0.dev1`). Statt auf menschliche Korrektur zu warten, stellt das Brain
**adversariale Selbst-Queries**, findet seine eigenen Widersprüche, löst die
sicheren automatisch auf (temporal+trust, Gate 0.85) und flaggt den Rest.
Der Kern-Beat: der `conflict_auditor`-Skill **verbessert sich live** über
Cognees offiziellen Skill-Loop (`SkillRunEntry → improve_skill(apply=True)`)
und fängt danach einen Alias-Konflikt, den er vorher übersah. Strategische
Pointe: wir lösen das **vom Gründer selbst zugegebene ungelöste Lint-Problem**
durch **seinen eigenen vorgeschriebenen Skill-Loop**.

## Verifizierte Zahlen (struktureller E2E mit Cognee-Stub; echtes Cognee noch nicht gelaufen)

| Metrik | Wert |
|---|---|
| Confidence „Who is backend lead?" | **0.42 → 0.91** |
| Brain-Health | **0.83 → 0.96** |
| Konflikte: Auditor v1 → v2 | **4 → 5** (Alias erkannt) |
| Lint | 5 auto-resolved, 6 superseded, 5 distilled, **0 flagged**, kein Rollback |
| Seed | 59 Facts, 4 Quellen (slack/notion/ticket/meeting), 5 designte Konflikte |

**Formeln (heilig, erklärbar):** `weight = source_trust * 0.5^(age_days/180)`;
`confidence = weight(Gewinner)/Σweights`; `health = 1 − (Facts in offenen
Konflikt-Clustern / aktive Facts)`. `_NOW` ist auf `2026-06-19` gepinnt
(kein Wall-Clock-Drift).

## Architektur (ehrliche Arbeitsteilung — so verteidigen!)

- **Cognee** = Wissensspeicher + Agent: `remember`/`recall`, `search(AGENTIC_
  COMPLETION, skills=…)`, Skill-Ingest, `SkillRunEntry`/`improve_skill`,
  `serve`/`push`. Session-Tier (`session_id`) = Scratchpad; permanenter Graph
  (kein `session_id`) = durable → das ist der **Distillation-Split**.
- **`Store` (provenance.py)** = deterministische Meta-Ebene daneben: Lineage,
  Confidence-Scoring, Gates, Snapshots/Rollback. Cognee bleibt Quelle der
  Wahrheit fürs Wissen; der Store macht das Scoring **erklärbar**.
- Jedes Modul **toleriert fehlendes Cognee** (degraded) → Demo überlebt dev1-
  Bugs. **Aber:** nicht als „fully Cognee-native" verkaufen (s. Risiko unten).

## Dateien (alle gebaut ✅)

```
brain/  models, config, ingest, query, provenance, audit, resolve, demo  (.py)
my_skills/  conflict_auditor/SKILL.md (v1) + SKILL_v2_reference.md, qa-answerer/SKILL.md
seed/  seed_data.py  (59 Facts, 5 Konflikte, Self-Check in __main__)
spike.py            # verifiziert dev1-API end-to-end VOR dem Bauen
docs/  CONTRACT.md (Interface-Vertrag), PLAN.md, plan.html, STATE.md (dies)
README.md, SUBMISSION.md (vorausgefüllt), Makefile, requirements.txt, .env.template
```

Anti-Self-Pollution: Layer 1–3 **echt** (Lineage, Confidence-Gate, Re-Audit-
Rollback); Layer 4–5 dokumentierte Guard-Stubs (`_guard_*` in resolve.py).

## NOCH OFFEN ⏳ (am Event, in dieser Reihenfolge — Konsens beider Sparrings)

1. **`spike.py` mit echten Event-Keys laufen** → dann `make push`. Verifiziert
   die riskanten APIs (Skills-Ingest, `AGENTIC_COMPLETION`, `SkillRunEntry`,
   `improve_skill`, `serve`, `push`). **Risiko zuerst killen, bevor weitergebaut.**
2. **Echte Cognee-Cloud** (serve + push) → „Best use of Cognee Cloud"-Bonus,
   Cloud-URL für die SUBMISSION capturen.
3. **Live-Rollback-Beat** (höchster Upside, noch NICHT gebaut): absichtlich
   schlechte Auflösung wird vom Re-Audit-Gate gestoppt + zurückgerollt →
   „Immunsystem" als Beweis statt Behauptung.
4. **SUBMISSION.md finalisieren**: Team-Namen, Demo-Video-Link, Cloud-URL.
5. **Demo 2–3× proben** (3-Min-Timing). **Vor jedem Lauf** `SKILL.md` auf v1
   zurücksetzen — die Demo überschreibt sie im degraded-Pfad mit v2.

## Sparring-Findings (Critic + Codex 5.5, beide konvergent)

- **Größtes Risiko:** Jury sieht „lokale Python-Engine mit Cognee drumrum".
  Gegenmittel: (a) EIN echter spike/cloud-Lauf als Beweis; (b) in Demo +
  SUBMISSION **explizit zeigen, wo Cognee echt arbeitet** (Skill-Ingest,
  agentic search, improve_skill, recall) vs. wo der Store deterministisch ist.
- **Glaubwürdigkeit:** Skill-Verbesserung muss den **echten** `improve_skill`
  laufen (ist verdrahtet), Fallback sichtbar als `[degraded]` labeln — nie als
  echt verkaufen (Jury baut die Engine). ✅ umgesetzt.
- **Rollback ehrlich framen:** es ist **Provenance-Rollback (Store) + keine
  Löschung von Originalen**, NICHT permanenter Graph-Rollback. So sagen.
- **Evidence-Block** ist maschinen-emittiert (demo.py druckt `error_type/
  feedback/success_score`) → 1:1 in SUBMISSION. ✅
- **Doku-Konsistenz (Cleanup-Pass erledigt):** Zahlen einheitlich (59 Facts,
  0.83→0.96, 4→5), `.env.template` durchgängig, improve_skill-Loop korrekt in
  `demo.py` (`improve_auditor_skill`), „Was Cognee / was Store"-Framing in
  SUBMISSION. Offen nur noch: TODO-Links/Team in SUBMISSION (am Event).

## Schnellstart

```bash
make setup            # uv venv + install + .env anlegen
# .env mit Kickoff-Keys füllen
make spike            # API-Check (Schritt 1 oben)
make demo             # 3-Min-Demo (python -m brain.demo, --auto / --push)
```

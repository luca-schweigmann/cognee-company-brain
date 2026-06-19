# Company Brain — mit Immunsystem

**Ein selbst-auditierendes Firmenwissen-System auf Cognee, das seine eigenen Widersprüche findet und heilt.**

---

## Was ist das?

"Company Brain mit Immunsystem" ist eine selbst-auditierende LLM-Wissensbasis auf Cognee. Statt auf Nutzerkorrekturen zu warten, führt das Brain ADVERSARIALE SELBST-ABFRAGEN durch, die aktiv nach eigenen Widersprüchen suchen. Gefundene Konflikte werden durch Cognees offiziellen Skill-Self-Improvement-Loop aufgelöst: SkillRunEntry → improve_skill. Die drei Hackathon-Operationen — Ingest, Query+Self-Improve, Lint — bauen eine kausale Kette: ein konflikter Graph → ehrliche Confidence 0.42 → adversariales Audit (Health 0.83) → Skill verbessert sich live (v1→v2, 4→5 Cluster) → Lint distilliert durable Facts (5 auto-resolved, 0 flagged) → Confidence 0.91, Health 0.96.

---

## Architektur

```
                    Company Brain — Zwei-Tier-Architektur
                    ======================================

  Rohdaten                    SESSION-TIER                   GRAPH-TIER
  (slack, notion,      ┌─────────────────────────┐    ┌────────────────────────┐
   tickets, meetings)  │  session_id="brain-      │    │   kein session_id      │
         │             │  session-1"              │    │                        │
         │             │                          │    │  • Firmenfacts (aktiv) │
         ▼             │  • Audit-Funde           │    │  • Skills              │
   ingest_facts()      │  • ConflictCluster-Logs  │    │  • Distillierte Facts  │
         │             │  • SkillRunEntry          │    │    (aufgelöst, durable)│
         └────────────►│  • Hypothesen            │    │                        │
                       │                          │    └────────────┬───────────┘
                       └──────────┬───────────────┘                 │
                                  │                                  │
                              resolve_cluster()                      │
                              (nur wenn confidence >= 0.85)          │
                                  │                                  │
                                  └──────────────────────────────────┘
                                     distilled Fact → permanenter Graph
```

Rohdaten (Slack-Threads, Notion-Seiten, Tickets, Meeting-Notizen) landen im SESSION-TIER. Das Brain analysiert den Graph adversarial, löst Konflikte auf und verschiebt erst dann gesicherte Facts in den permanenten GRAPH-TIER.

---

## Quickstart

```bash
git clone https://github.com/TODO/cognee-company-brain
cd cognee-company-brain
make setup          # pip install cognee==1.2.0.dev1, kopiert .env.template -> .env
# .env befüllen: COGNEE_API_KEY, optional COGNEE_CLOUD_URL
make spike          # end-to-end API-Test (prüft dev1-Integration)
make demo           # vollständiger 3-Minuten Demo-Run
make push           # Demo + Push auf Cognee Cloud (Bonus)
```

---

## Repo-Struktur

```
cognee-company-brain/
├── brain/
│   ├── config.py        # boot(), push_to_cloud() — Cognee-Integrationsschicht
│   ├── models.py        # Fact, ConflictCluster — Datenmodell
│   ├── ingest.py        # Operation 1: ingest_facts(), ingest_skills()
│   ├── query.py         # Operation 2: answer(), score_answer(), weight()
│   ├── audit.py         # Operation 3a: run_audit() — adversariales Audit
│   ├── resolve.py       # Operation 3b: lint(), resolve_cluster()
│   ├── provenance.py    # Store: snapshot(), rollback(), health()
│   └── demo.py          # Demo-Runner: python -m brain.demo
├── my_skills/
│   ├── conflict_auditor/SKILL.md   # selbstverbessernder Skill (v1→v2)
│   └── qa-answerer/SKILL.md        # Fragebeantwortung mit Quellen
├── seed/
│   └── seed_data.py     # load_seed() — 59 Facts aus 4 Quellen, 5 Konflikt-Cluster
├── docs/
│   ├── CONTRACT.md      # Interface-Vertrag aller Module
│   ├── PLAN.md          # Vollständiger Projektplan
│   └── plan.html        # Visueller Plan (standalone HTML)
├── .env.template
├── Makefile
└── SUBMISSION.md        # Hackathon-Einreichung
```

---

## Die drei Operationen

### Operation 1 — Ingest (`brain/ingest.py`)

Rohdaten werden in Cognees Graph übernommen. Facts landen initial im Session-Tier, Skills werden separat geladen.

```python
ingest_facts(facts, session_only=False)  # → cognee.remember(fact.to_text())
ingest_skills(skills_dir)               # → cognee.remember(skills_dir, content_type="skills")
```

### Operation 2 — Query + Self-Improve (`brain/query.py`)

Anfragen werden mit Confidence-Score beantwortet. Niedrige Scores triggern automatisch den Self-Improvement-Loop.

```python
answer(question, store)  # → cognee.recall(question) + score_answer(store.active_facts(key))
```

**Confidence-Formel:**

```
weight     = source_trust * 0.5^(age_days / 180)
confidence = weight(winner) / sum(weights)
```

**Self-Improvement:** `SkillRunEntry` → `improve_auditor_skill` (via `brain/demo.py`) → `cognee.improve_skill(apply=True)`

### Operation 3 — Lint (`brain/audit.py` + `brain/resolve.py`)

Das Herzstück: adversariale Selbst-Abfragen decken Widersprüche auf, Konflikte werden automatisch aufgelöst.

```python
run_audit(store, skills, session_id)
# → adversariale Queries via cognee.search(AGENTIC_COMPLETION, skills=['conflict_auditor'])

lint(store, clusters)
# → resolve_cluster() + Re-Audit + Rollback-Gate
```

**Anti-Selbst-Verschmutzung** — 5 Schutzebenen:

| Layer | Mechanismus |
|---|---|
| 1 | Lineage-Tracking |
| 2 | Confidence-Gate (Schwelle: 0.85) |
| 3 | Re-Audit + Rollback bei Regression |
| 4 | Diversity-Guard |
| 5 | No-Echo-Guard |

---

## Kausale Demo-Kette

```
Konflikter Graph
    → ehrliche Confidence: 0.42  (Query: "Wer ist der Backend-Lead?")
    → adversariales Audit startet (Health: 0.83, v1 findet 4/5 Cluster)
    → Skill verbessert sich live (v1 → v2, 4 → 5 Cluster, success_score 0.72 → 1.0)
    → Lint distilliert durable Facts (5 auto-resolved, 6 superseded, 5 distilled, 0 flagged)
    → Confidence nach Lint: 0.91, Health: 0.96
```

---

## Cognee Cloud

Das Brain unterstützt Cognee Cloud via `cognee.serve()` + `cognee.push()`. Mit gesetztem `COGNEE_CLOUD_URL` und `COGNEE_API_KEY` in `.env` schaltet `make push` den Cloud-Pfad aktiv. Fällt Cloud aus, läuft alles lokal weiter — kein Single Point of Failure.

**`.env.template`:**

```env
LLM_API_KEY=               # LLM-Provider-Key (am Event ausgehändigt)
COGNEE_API_KEY=ck_...
COGNEE_CLOUD_URL=          # optional — leer lassen für lokalen Betrieb
```

---

## Voraussetzungen

- Python 3.10+
- `cognee==1.2.0.dev1`
- `COGNEE_API_KEY` in `.env`

---

## Dokumentation

| Dokument | Inhalt |
|---|---|
| `docs/PLAN.md` | Vollständiger Projektplan |
| `docs/plan.html` | Visueller Plan (standalone HTML, im Browser öffnen) |
| `docs/CONTRACT.md` | Technischer Interface-Vertrag aller Module |
| `SUBMISSION.md` | Hackathon-Einreichung |

---

## Credits

Gebaut von **Team Helios Brain** beim Cognee Hackathon 2026.

Technologie: Python 3.10+, cognee==1.2.0.dev1.

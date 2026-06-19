# Company Brain — mit Immunsystem
## Hackathon Build Plan

**Projekt:** Self-auditing LLM knowledge base auf Cognee-Basis  
**Kern-Idee:** Statt auf User-Korrekturen zu warten, jagt das Brain seine eigenen Widersprueche durch adversarielle Self-Queries und loest sie ueber Cognees offiziellen Skill-Self-Improvement-Loop.

---

## Was wir haben / Was noch offen ist

### GEBAUT ✅ (fertig & strukturell end-to-end getestet mit cognee-Stub)

- Komplette Code-Basis: `brain/{models,config,ingest,query,provenance,audit,resolve,demo}.py`
- Die 3 Operationen: Ingest, Query+Self-improve, Lint — alle mit Code-Entry-Point
- Kern-Demo laeuft sauber: 0.42→0.91 Confidence, Health 0.83→0.96, v1 4→v2 5 Konflikte
- ECHTER Skill-Self-Improvement-Loop (`SkillRunEntry` → `improve_skill apply=True`) mit sichtbarem `[degraded]`-Fallback falls dev1 bricht
- Maschinen-emittierter Self-Improvement-Evidence-Block (geht 1:1 in SUBMISSION.md)
- Anti-Self-Pollution Layer 1-3 echt (Lineage, Confidence-Gate, Re-Audit-Rollback), 4-5 als Guards dokumentiert
- Seed-Daten (59 Facts aus 4 Quellen: slack, notion, ticket, meeting; 5 Konflikte), beide Skills (v1 + v2-Referenz), spike.py, Makefile, .env.template
- Doku: PLAN.md, plan.html, README.md, SUBMISSION.md (vorausgefuellt)

### NOCH OFFEN ⏳ (am Event mit echten Keys/Cognee zu erledigen)

- `spike.py` gegen echtes cognee 1.2.0.dev1 laufen lassen (verifiziert die API end-to-end, BEVOR weitergebaut wird)
- Echte Cognee-Cloud-Verbindung testen (`serve` + `push`) mit den am Kickoff ausgehaendigten Keys → "Best use of Cognee Cloud"-Bonus
- Optional aber hoher Upside: ein LIVE-Rollback-Beat (absichtlich schlechte Aufloesung wird vom Re-Audit-Gate gestoppt und zurueckgerollt — zeigt das "Immunsystem" als Beweis statt Behauptung)
- SUBMISSION.md finalisieren: Team-Namen, Demo-Video-Link, echte Cloud-Instanz-URL
- Demo 2-3x proben (3-Minuten-Timing)

---

## Die drei Pflicht-Operationen (Hackathon-Requirement)

| Operation | Was passiert | Entry Point | Cognee-API |
|-----------|-------------|-------------|------------|
| **INGEST** | Rohe Firmenwissen-Fakten werden ins Graphen eingespeist | `brain/ingest.py` → `ingest_facts()`, `ingest_skills()` | `cognee.remember()` |
| **QUERY + SELF-IMPROVE** | Antwort mit ehrlichem Confidence-Score; `conflict_auditor` SKILL.md verbessert sich run-over-run via `SkillRunEntry` → `improve_auditor_skill` → `cognee.improve_skill(apply=True)` | `brain/query.py` → `answer()`, `score_answer()`, `weight()` / `brain/demo.py` → `improve_auditor_skill()` | `cognee.search()`, `cognee.improve_skill()` |
| **LINT (Audit)** | Adversarielle Pruefung findet Conflict-Cluster, loest High-Confidence-Faelle (temporal+trust gate 0.85), flaggt Rest fuer Menschen; Lineage + Re-Audit-Rollback; verschmutzt sich nie selbst | `brain/audit.py` → `run_audit()` / `brain/resolve.py` → `lint()`, `resolve_cluster()` | `cognee.search()` + Session-Memory |

---

## Architektur: Two-Tier Distillation

```
RAW INPUTS
(Slack, Notion, Tickets, Meetings)
         |
         v
  [ cognee.remember() ]
         |
         v
+----------------------------------+
|       GRAPH TIER                 |
|   Permanent knowledge nodes      |
|   (no session_id)                |
|   Lineage: parent_ids attached   |
+----------------------------------+
         |
         | conflict detected
         v
+----------------------------------+
|       SESSION TIER               |
|   session_id = SESSION           |
|   Fleeting scratchpad:           |
|   - adversarial audit results    |
|   - raw conflict findings        |
|   - candidate resolutions        |
+----------------------------------+
         |
         | confidence >= 0.85
         | temporal + trust gate passed
         v
+----------------------------------+
|    DISTILLED FACTS               |
|    (Graph Tier, no session_id)   |
|    parent_ids = original IDs     |
|    originals KEPT (not deleted)  |
+----------------------------------+
         |
         | re-audit check
         v
  conflict count decreasing?
    YES -> commit
    NO  -> rollback to snapshot
```

Die Session-Tier ist ein reines Scratchpad. Nur was die Gates passiert, wandert dauerhaft in den Graph.

---

## Confidence-Formel (exakt)

```python
weight(fact) = source_trust * 0.5 ** (age_days / 180)

confidence = weight(winner_value) / sum(weights_all_values)

health = 1 - (facts_in_open_conflict_clusters / active_facts)
# clamped to [0.0, 1.0]
```

- `source_trust`: vordefinierter Wert pro Quelle (Notion > Slack > Meeting-Notizen)
- `age_days`: Tage seit Erstellungsdatum des Fakts
- Halbwertszeit 180 Tage — 6 Monate altes Wissen zaehlt halb so viel wie frisches

---

## Anti-Self-Pollution: 5 Schutzschichten

### Layer 1 — Lineage
Jedes distillierte Fakt traegt `parent_ids` mit den Ursprungs-Node-IDs. Keine orphaned Fakten im Graph. Ermoeglicht vollstaendige Rueckverfolgung.

### Layer 2 — Confidence Gate 0.85
Ein Conflict-Cluster wird nur dann automatisch aufgeloest, wenn `confidence >= 0.85`. Darunter: Flag fuer Menschen, kein Auto-Resolve.

### Layer 3 — Re-Audit Rollback
Nach jedem Resolve-Batch prueft `lint()` via Re-Audit: Hat die Anzahl offener Konflikte ab- oder zugenommen? Wenn zugenommen → automatischer Rollback auf den letzten Snapshot aus `brain/provenance.py` (Store.snapshot / Store.rollback). Das Brain kann sich nicht durch fehlerhafte Distillation schlechter machen als vorher.

### Layer 4 — Diversity Guard (Demo-Mention)
Eine einzelne Quelle kann keinen bestehenden Graphknoten ueberschreiben, selbst wenn sie hohes `source_trust` hat. Mindestens zwei unabhaengige Quellen muessen den Winner-Wert stuetzen.

### Layer 5 — No-Echo Guard (Demo-Mention)
Distillierte Fakten (mit `parent_ids`) koennen nicht erneut als Quelle in einen Distillations-Durchlauf eingehen. Verhindert, dass das System seine eigenen Ausgaben als Input recycelt.

---

## Skill-Self-Improvement: conflict_auditor v1 → v2

Der zentrale Demo-Moment. Cognees `improve_skill`-Loop in Action:

```
conflict_auditor v1
  - Findet 4 von 5 Conflict-Clustern
  - Verpasst Alias-Konflikt:
      frontend-lead.person="David Park" vs. lead-frontend-engineer.person="Sarah Kim"
      (zwei intern konsistente Entities, die nur ueber den Alias-Bridge kollidieren)
  - SkillRunEntry: success_score=0.72, error_type="alias_detection_miss",
    feedback="Alias-Normalisierung fehlt — frontend-lead == lead-frontend-engineer"

improve_skill(skill="conflict_auditor", entry=run_entry)
  -> Neue Regel in SKILL.md eingefuegt: Alias-Normalisierung via
     bekannte Rollen-Alias-Liste + Normalisierungs-Lookup

conflict_auditor v2
  - Findet 5 von 5 Conflict-Clustern
  - Alle drei Hackathon-Operationen in einer kausalen Kette sichtbar
```

Dateipfade:
- `my_skills/conflict_auditor/SKILL.md` — Skill-Definition, wird durch `improve_skill` editiert
- `my_skills/qa-answerer/SKILL.md` — beantwortet Queries mit Confidence-Score

---

## 6 Demo-Beats (3 Minuten gesamt)

### Beat 1 — Setup [0:00–0:30]
Boot (cloud oder lokal via `brain/config.py` → `boot()`), Ingest der Skill-Definitionen, dann Ingest von 59 Fakten aus 4 simulierten Quellen (Slack, Notion, Tickets, Meeting-Protokolle) mit 5 eingebauten Conflict-Clustern.

```bash
make setup
make spike   # Spike: verify dev1 API end-to-end
```

### Beat 2 — Das kaputte Brain [0:30–1:00]
Query: "Wer ist der Backend-Lead?"

Ergebnis: `confidence=0.42`, 3 widerspruechliche Fakten sichtbar. Das Brain **verweigert eine Antwort** — anstatt zu halluzinieren, gibt es die Widersprueche zurueck und fragt den Menschen.

```python
# brain/query.py → answer()
# Wenn confidence < CONFIDENCE_MIN_ANSWER: return Conflict-Bericht statt Antwort
```

### Beat 3 — Adversarielle Audit [1:00–1:30]
Das Brain greift sich selbst an. `run_audit()` schickt adversarielle Self-Queries durch alle Schluessel-Felder.

Ergebnis: 4 von 5 Conflict-Clustern gefunden, `health=0.83`. Findings landen nur im Session-Tier — nicht im permanenten Graph.

```bash
make audit
```

### Beat 4 — THE CORE BEAT: Skill Self-Improvement [1:30–2:00]
`conflict_auditor v1` hat den Alias-Konflikt verpasst (`frontend-lead` vs. `lead-frontend-engineer`). `SkillRunEntry` wird mit `success_score=0.72` und `error_type="alias_detection_miss"` angelegt. `improve_skill` aendert `SKILL.md`. Re-Audit mit v2 findet jetzt **5/5** Konflikte.

Alle drei Pflicht-Operationen (Ingest, Query, Lint) in einer kausalen Kette.

### Beat 5 — Distill + Lint [2:00–2:30]
`lint()` loest alle Cluster auf, bei denen `confidence >= 0.85` und temporale Heuristik + Trust-Gate bestanden. Distillierte Fakten gehen in den permanenten Graph (ohne session_id). Rollback-Gate prueft: Konfliktanzahl gesunken? Commit.

```bash
make lint
```

### Beat 6 — Verbessertes Brain [2:30–3:00]
Dieselbe Query: "Wer ist der Backend-Lead?"

Ergebnis: `confidence=0.91`, Lineage sichtbar (Winner: "Maya"), `health=0.83 → 0.96`.

---

## Seed-Daten: 5 Conflict-Cluster

Datei: `seed/seed_data.py` → `load_seed()`

Insgesamt 59 Fakten aus 4 simulierten Quellen (slack, notion, ticket, meeting). Die 5 eingebauten Widersprueche:

| Cluster | Schluessel | Widerspruchstyp |
|---------|-----------|-----------------|
| 1 | `backend_lead` | Zwei Namen, unterschiedliches Alter (Maya vs. Jonas) |
| 2 | `api_rate_limit` | Zwei Zahlen, ein Ticket vs. ein Slack-Post |
| 3 | `launch_date_v2` | Drei Daten, zwei Quellen widersprechen Notion |
| 4 | `pricing_tier_enterprise` | Zwei Preise, unterschiedliche source_trust-Werte |
| 5 | `frontend-lead` / `lead-frontend-engineer` (Alias) | `frontend-lead.person="David Park"` vs. `lead-frontend-engineer.person="Sarah Kim"` — zwei intern konsistente Entities die nur ueber den Alias-Bridge kollidieren; v1 uebersieht das, v2 findet es |

Cluster 5 ist der gezielte v1-Blinde-Fleck fuer den Skill-Improvement-Beat.

---

## Code-Struktur und Entry Points

```
brain/
  config.py       boot(), push_to_cloud()
  ingest.py       ingest_facts(), ingest_skills()
  query.py        answer(), score_answer(), weight()
  audit.py        run_audit()
  resolve.py      lint(), resolve_cluster()
  provenance.py   Store (snapshot, rollback, health)
  demo.py         main()  →  python -m brain.demo

my_skills/
  conflict_auditor/SKILL.md   (v1 → v2 durch improve_skill)
  qa-answerer/SKILL.md

seed/
  seed_data.py    load_seed()  (59 Fakten, 5 Conflict-Cluster)

docs/
  PLAN.md         dieses Dokument
  CONTRACT.md
```

---

## 3-Stunden Build-Timeline

| Zeit | Phase | Ziel / Deliverable |
|------|-------|-------------------|
| 0:00–0:20 | **Spike** | `make spike`: cognee.remember + cognee.search end-to-end gegen dev1 API, Verbindung bestaetigt |
| 0:20–1:30 | **Core Loop** | `ingest_facts()`, `conflict_auditor` v1 in SKILL.md, `run_audit()`, `SkillRunEntry` → `improve_skill()` → v2 laeuft durch |
| 1:30–2:00 | **Distillation + Provenance** | `lint()`, `resolve_cluster()`, `Store.snapshot()`, `Store.rollback()`, Re-Audit-Gate |
| 2:00–2:30 | **Seed Data** | 59 Fakten aus 4 Quellen, 5 Cluster, source_trust-Werte, `load_seed()` produktionsfertig |
| 2:30–3:00 | **Demo + Cloud** | `brain/demo.py` end-to-end, `make push` / `cognee.push()`, SUBMISSION.md ausfuellen |

**Makefile-Targets:**

```makefile
make setup   # dependencies + cognee boot + skill ingest
make spike   # end-to-end API-Verifikation
make demo    # vollstaendiger Demo-Ablauf (alle 6 Beats)
make push    # cognee.push() → Cognee Cloud
```

---

## Submission-Scoring: Mapping-Tabelle

| Scoring-Feld | Was wird bewertet | Unser Nachweis |
|---|---|---|
| **Three Operations** | Ingest, Query, Lint je mit Code-Referenz | `ingest_facts()`, `answer()`, `lint()` — alle in brain/ |
| **Self-Improvement Evidence** | SkillRunEntry before/after, error_type, feedback, success_score | v1 score=0.72, error_type="alias_detection_miss" → v2 score=1.0 |
| **Agents/Skills used** | Welche Skills, wie eingesetzt | `conflict_auditor`, `qa-answerer` in `my_skills/` |
| **Architecture** | Two-tier Diagram required | Dieses Dokument, Sektion "Two-Tier Distillation" |
| **Cognee Cloud usage** | `cognee.serve` + `cognee.push`, `--push` flag | `brain/config.py` → `push_to_cloud()`, `make push` |
| **Demo reproducibility** | make setup / make spike / make demo / make push | Makefile mit 4 Targets |

---

## Warum das gewinnt

**Problem-Fit:** Das Brain loest das vom Founder selbst oeffentlich eingeraeumte ungeloeste Problem (Lint / Selbstkorrektur) — mit dem eigenen, vorgeschriebenen Skill-Self-Improvement-Mechanismus.

**Kausale Kette:** `conflict_auditor v1 → SkillRunEntry → improve_skill → v2` ist keine abstrakte Demo. Es ist eine lebendige, nachvollziehbare Verbesserung die waehrend der Praesentation passiert.

**Eine Zahl erzaehlt die Geschichte:** Confidence 0.42 → 0.91 und Health 0.83 → 0.96 sind messbarer Fortschritt. Kein Handwaving.

**Mapping zu Cognees eigener Architektur:** Session-Tier vs. Graph-Tier ist exakt Cognees eigene Session-Memory vs. permanente Graphstruktur — nicht eine Erfindung on top, sondern eine saubere Nutzung des vorhandenen Designs.

**Alle drei Operations in einer Demo:** Ingest passiert am Anfang, Query zeigt das Problem, Lint loest es — mit Skill-Improvement als verbindendem Element. Prueferinnen muessen nichts nachvollziehen, sie sehen es live.

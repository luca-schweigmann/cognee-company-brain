# Interface-Vertrag — verbindlich für alle parallelen Agents

Dieses Dokument ist die Quelle der Wahrheit für die Modul-Schnittstellen. Jeder
Agent baut **nur seine zugewiesenen Dateien** und hält sich exakt an die hier
definierten Signaturen. So passen disjunkt gebaute Module garantiert zusammen.

Python 3.10–3.14, `async`/`await`, keine externen Deps außer `cognee==1.2.0.dev1`.
Deutsch in Kommentaren/Prints, Englisch in Code-Identifiern. Keine Emojis im Code
außer in bewusst gesetzten Print-Statements (Demo-Lesbarkeit).

---

## FERTIG (nicht anfassen) — gegen diese Signaturen bauen

### `brain/models.py`
```python
@dataclass
class Fact:
    entity: str; attribute: str; value: str
    source: str; source_trust: float; timestamp: str   # ISO "YYYY-MM-DD"
    status: str = "active"        # active | superseded | flagged | distilled
    lineage: list[str] = []       # IDs der Eltern-Facts
    session_only: bool = False
    id: str = ""                  # auto aus Inhalt, stabil
    @property
    def key(self) -> tuple[str, str]: ...   # (entity, attribute)
    def to_text(self) -> str: ...           # NL-Form für cognee.remember()

@dataclass
class ConflictCluster:
    entity: str; attribute: str; facts: list[Fact]
    @property
    def values(self) -> list[str]: ...
```

### `brain/config.py`
```python
DATASET = "company-brain"; SESSION = "brain-session-1"; SKILLS_DIR = "./my_skills"
def result_items(result) -> list[dict]      # dev1-Caveat: dict ODER .items
async def boot(use_cloud: bool | None = None) -> bool   # prune+setup, optional serve()
async def push_to_cloud(dataset=DATASET) -> None
```

### `brain/ingest.py`
```python
async def ingest_facts(facts: list[Fact], session_only: bool = False) -> int
async def ingest_skills(skills_dir: str = SKILLS_DIR) -> list[str]   # -> skill names
```

### `brain/query.py`
```python
@dataclass
class Answer:
    question: str; value: str | None; confidence: float
    supporting: list[Fact]; conflicting: list[Fact]
    def render(self) -> str
def weight(fact: Fact) -> float                              # source_trust * recency
def score_answer(facts: list[Fact]) -> Answer | None
async def answer(question: str, store: Store, session_id=None) -> Answer
```
Confidence-Formel (heilig, nicht ändern): `weight = source_trust * 0.5**(age_days/180)`;
`confidence = weight(Gewinner-Value) / sum(weights aller Werte)`.

---

## ZU BAUEN

### `brain/provenance.py` — Agent A (Codex)
Das Lineage/Snapshot/Rollback-Substrat. Hält den strukturierten Fact-State
parallel zum Cognee-Graph (Cognee = Wissensspeicher, Store = Meta/Lineage).

```python
class Store:
    facts: dict[str, Fact]                    # id -> Fact (alle, auch superseded)
    def add(self, fact: Fact) -> None
    def active_facts(self, key: tuple[str,str] | None = None) -> list[Fact]
    def by_key(self) -> dict[tuple[str,str], list[Fact]]   # nur status=="active"
    def supersede(self, fact_id: str, by: str) -> None     # status=superseded, by=Gewinner-id
    def add_distilled(self, fact: Fact, parents: list[str]) -> None  # lineage=parents, status=distilled
    def flag(self, fact_id: str) -> None                   # status=flagged (needs-human)
    def snapshot(self) -> str                              # gibt snapshot_id, deep copy
    def rollback(self, snapshot_id: str) -> None           # State zurücksetzen
    def health(self) -> float                              # 0..1, s.u.
    def stats(self) -> dict                                # {active, superseded, distilled, flagged}
    def save(self, path="provenance_state.json") -> None
    @classmethod
    def load(cls, path="provenance_state.json") -> "Store"
```
**health()** = erklärbar: `1 - (offene_Konflikt-Cluster / Anzahl_distinct_keys)`,
geclamped 0..1. Sinkt mit Widersprüchen, steigt nach Resolve. Distillation:
`add_distilled` schreibt den aufgelösten Fact, Eltern bleiben (nie löschen).

### `brain/audit.py` — Agent A (Codex)
Operation 3 (Lint), Erkennungs-Hälfte. Die adversariale Selbst-Befragung.

```python
async def run_audit(store: Store, skills: list[str] | None = None,
                    session_id: str = SESSION) -> list[ConflictCluster]:
    """Brain greift sich selbst an. Zwei Wege, beide liefern dieselbe
    ConflictCluster-Liste:
      1) Strukturell über store.by_key(): Keys mit >=2 distinct aktiven values.
      2) Agentisch über cognee.search(AGENTIC_COMPLETION, skills=['conflict_auditor'],
         session_id=...): das Skill stellt die adversarialen Queries gegen den Graph.
    Funde gehen NUR in Session-Memory (session_id), nichts Dauerhaftes ändert sich
    hier. Wenn der Skill-Pfad (dev1) bricht: strukturellen Fallback nutzen, Print-Warnung.
    """

def cluster_conflicts(facts: list[Fact]) -> list[ConflictCluster]   # reine Struktur-Hilfe
```
Adversariale Query-Typen, die das Skill abbildet: (a) gleiche (entity,attribute),
≥2 values; (b) durch neueren Fact superseded; (c) high-trust vs low-trust Quelle.

### `brain/resolve.py` — Agent A (Codex)
Operation 3 (Lint), Auflösungs-Hälfte. **Eine** deterministische Strategie für die
Demo (temporal/recency), die anderen nur als Code-Guard (nicht in der Demo).

```python
CONFIDENCE_GATE = 0.85

async def resolve_cluster(cluster: ConflictCluster, store: Store) -> dict:
    """Temporal+Trust: Gewinner = max(weight). Wenn winner_confidence >= GATE:
    Verlierer via store.supersede(...) entwerten, aufgelösten Fact via
    store.add_distilled(...) in den Graph (cognee.remember ohne session_id).
    Sonst: alle Beteiligten store.flag(...) -> 'needs human'.
    Returns {'resolved': bool, 'winner': str|None, 'confidence': float,
             'superseded': [ids], 'flagged': [ids]}."""

async def lint(store: Store, clusters: list[ConflictCluster]) -> dict:
    """Re-Audit-Gate (Layer 3): snapshot vorher; alle Cluster auflösen;
    danach run_audit erneut; wenn Konflikte STIEGEN -> rollback. Sonst commit.
    Returns Health vorher/nachher + Zähler (auto_resolved, flagged, superseded, distilled)."""
```
Anti-Self-Pollution: Layer 1 (lineage) + 2 (confidence-gate) + 3 (re-audit-rollback)
sind ECHT implementiert. Layer 4 (diversity: Single-Source darf nicht überschreiben)
+ 5 (no-echo: distilled darf nicht erneut distillieren) als `_guard_*`-Funktionen
mit Docstring vorhanden, in der Demo nur erwähnt.

### `brain/demo.py` — Agent B (Claude)
Der 3-Minuten-Runner. Erzählt die Story in genau den Beats aus `docs/PLAN.md`.
Liest Seed-Daten, durchläuft: boot → ingest → query(kaputt) → audit →
**Skill verbessert sich live** → re-query(gut) → lint → Health-Report.
`--push` Flag ruft am Ende `push_to_cloud()`. Jede Zahl auf dem Screen kommt aus
einer echten Funktion (kein hardcoded Print). Entry: `async def main(push=False)`,
`python -m brain.demo`.

### `seed/seed_data.py` — Agent B (Claude)
`def load_seed() -> list[Fact]`. 59 Facts aus 4 fiktiven Quellen (slack,
notion, ticket, meeting) einer fiktiven Firma. Darin **5 offen dokumentierte
Konflikt-Cluster** (Kommentar `# CONFLICT 1: ...`):
1. `backend-lead.person`: 3 widersprüchliche Werte (Demo-Hauptfrage), Gewinner
   = neueste + höchste Trust = "Maya".
2. stale roadmap (altes vs neues Zieldatum)
3. duplicate customer name (Schreibvarianten)
4. contradictory deadline
5. source-trust conflict (low-trust slack vs high-trust notion)
Konflikt 1 so bauen, dass score_answer() ~0.42 vor und ~0.91 nach Resolve liefert.

### `my_skills/conflict_auditor/SKILL.md` + `my_skills/qa-answerer/SKILL.md` — Agent B
Frontmatter `description:` + `allowed-tools:` (siehe Repo-Starter). `qa-answerer`
= Antworter mit Quellen. `conflict_auditor` = die selbstverbessernde Skill: v1
übersieht Titel/Rollen-Aliase (z.B. "backend lead" == "lead backend engineer"),
nach `improve_skill` enthält sie die Alias-Regel und findet den 5. Konflikt.
Beide Versionen (vorher/nachher) in der SUBMISSION dokumentieren.

### Doku — Agent C (Claude)
`docs/PLAN.md`, `docs/plan.html` (schön, standalone), `README.md`,
`SUBMISSION.md` (Template aus dem Repo, mit unseren Antworten vorausgefüllt).
```

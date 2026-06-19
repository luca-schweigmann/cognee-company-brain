"""Lineage, Snapshots und Rollback fuer den strukturierten Brain-State.

Cognee bleibt der Wissensspeicher. Store haelt daneben die erklaerbare Meta-
Ebene: welche Facts aktiv sind, welche entwertet wurden, welche Distillation
aus welchen Eltern entstanden ist und worauf wir fuer Rollback zurueckfallen.
"""

from __future__ import annotations

import copy
import json
from dataclasses import asdict

from .models import Fact


class Store:
    facts: dict[str, Fact]

    def __init__(self, facts: dict[str, Fact] | None = None) -> None:
        self.facts = facts or {}
        self._snapshots: dict[str, dict[str, Fact]] = {}
        self._snapshot_counter = 0

    def add(self, fact: Fact) -> None:
        self.facts[fact.id] = fact

    def active_facts(self, key: tuple[str, str] | None = None) -> list[Fact]:
        facts = [fact for fact in self.facts.values() if fact.status == "active"]
        if key is not None:
            facts = [fact for fact in facts if fact.key == key]
        return sorted(facts, key=lambda f: (f.entity, f.attribute, f.timestamp, f.id))

    def by_key(self) -> dict[tuple[str, str], list[Fact]]:
        grouped: dict[tuple[str, str], list[Fact]] = {}
        for fact in self.active_facts():
            grouped.setdefault(fact.key, []).append(fact)
        return grouped

    def supersede(self, fact_id: str, by: str) -> None:
        fact = self.facts.get(fact_id)
        if fact is None:
            return
        fact.status = "superseded"
        if by and by not in fact.lineage:
            fact.lineage.append(by)

    def add_distilled(self, fact: Fact, parents: list[str]) -> None:
        fact.status = "distilled"
        fact.lineage = list(dict.fromkeys(parents))
        self.facts[fact.id] = fact

    def flag(self, fact_id: str) -> None:
        fact = self.facts.get(fact_id)
        if fact is None:
            return
        fact.status = "flagged"

    def snapshot(self) -> str:
        self._snapshot_counter += 1
        snapshot_id = f"snap_{self._snapshot_counter:04d}"
        self._snapshots[snapshot_id] = copy.deepcopy(self.facts)
        return snapshot_id

    def rollback(self, snapshot_id: str) -> None:
        if snapshot_id not in self._snapshots:
            raise KeyError(f"Unbekannter Snapshot: {snapshot_id}")
        self.facts = copy.deepcopy(self._snapshots[snapshot_id])

    def health(self) -> float:
        """Anteil aktiver Facts, die in KEINEM Widerspruch stehen.

        Erklaerbar in einem Satz: 1 - (Facts in offenen Konflikt-Clustern /
        aktive Facts). Fact-basiert statt key-basiert, damit ein Cluster mit
        vielen widerspruechlichen Facts die Health staerker drueckt als ein
        einzelner Ausreisser — und die Kurve nach dem Linting ehrlich steigt.
        """
        active = self.active_facts()
        if not active:
            return 1.0
        conflicted = 0
        for facts in self.by_key().values():
            if len({fact.value for fact in facts}) >= 2:
                conflicted += len(facts)
        health = 1.0 - (conflicted / len(active))
        return max(0.0, min(1.0, round(health, 4)))

    def stats(self) -> dict:
        counts = {"active": 0, "superseded": 0, "distilled": 0, "flagged": 0}
        for fact in self.facts.values():
            if fact.status in counts:
                counts[fact.status] += 1
        return counts

    def save(self, path="provenance_state.json") -> None:
        payload = {
            "facts": [asdict(fact) for fact in self.facts.values()],
        }
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, sort_keys=True)

    @classmethod
    def load(cls, path="provenance_state.json") -> "Store":
        with open(path, encoding="utf-8") as fh:
            payload = json.load(fh)
        facts = {
            fact.id: fact
            for fact in (Fact(**item) for item in payload.get("facts", []))
        }
        return cls(facts=facts)

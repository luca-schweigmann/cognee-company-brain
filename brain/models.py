"""Datenmodell des Company Brain.

Ein Fact ist die atomare Wissenseinheit. Konflikte entstehen, wenn zwei aktive
Facts dieselbe (entity, attribute)-Kombination, aber verschiedene values haben.
Das ganze Audit/Resolve/Lint dreht sich um genau diese Definition.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field


@dataclass
class Fact:
    entity: str          # Subjekt, z.B. "backend-lead"
    attribute: str       # Praedikat, z.B. "person"
    value: str           # Objekt, z.B. "Maya"
    source: str          # Herkunft, z.B. "slack", "notion", "ticket-4821"
    source_trust: float  # 0..1 — wie verlaesslich ist die Quelle
    timestamp: str       # ISO-Datum, fuer temporale Aufloesung
    status: str = "active"          # active | superseded | flagged | distilled
    lineage: list[str] = field(default_factory=list)  # IDs der Eltern-Facts
    session_only: bool = False      # True = lebt nur im Session-Scratchpad
    id: str = ""

    def __post_init__(self) -> None:
        if not self.id:
            raw = f"{self.entity}|{self.attribute}|{self.value}|{self.source}|{self.timestamp}"
            self.id = "f_" + hashlib.sha1(raw.encode()).hexdigest()[:10]

    @property
    def key(self) -> tuple[str, str]:
        """(entity, attribute) — der Schluessel, an dem Konflikte erkannt werden."""
        return (self.entity, self.attribute)

    def to_text(self) -> str:
        """Natuerlichsprachliche Form, die an cognee.remember() geht."""
        return (
            f"{self.entity}.{self.attribute} = {self.value} "
            f"(source: {self.source}, trust: {self.source_trust:.2f}, date: {self.timestamp})"
        )


@dataclass
class ConflictCluster:
    entity: str
    attribute: str
    facts: list[Fact]

    @property
    def values(self) -> list[str]:
        return sorted({f.value for f in self.facts})

    def __str__(self) -> str:
        vs = " vs ".join(self.values)
        return f"{self.entity}.{self.attribute}: {vs} ({len(self.facts)} facts)"

"""Company Brain — ein selbst-auditierendes LLM-Wissens-Brain auf Cognee.

Oeffentliches Paket-API (= Teil des Interface-Vertrags). Reihenfolge der
Module entlang der drei Hackathon-Operationen:

    ingest   -> Operation 1: Ingest
    query    -> Operation 2: Query + Self-improve (Antwort-Pfad)
    audit    -> Operation 3: Lint (adversariale Selbst-Befragung)
    resolve  -> Operation 3: Lint (Konfliktaufloesung, eine Strategie + Guards)
    provenance -> Lineage, Snapshots, Rollback (Distillation-Substrat)
"""

from .models import ConflictCluster, Fact
from .query import Answer, answer, score_answer

__all__ = [
    "Fact",
    "ConflictCluster",
    "Answer",
    "answer",
    "score_answer",
]

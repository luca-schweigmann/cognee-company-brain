"""Konfliktaufloesung fuer Operation 3 (Lint).

Implementiert sind Layer 1-3: Lineage, Confidence-Gate und Re-Audit-Rollback.
Layer 4-5 bleiben als Guards dokumentiert, damit die Demo die Schutzschichten
erklaeren kann, ohne zusaetzliche Strategien zu mischen.
"""

from __future__ import annotations

from dataclasses import replace

from .audit import run_audit
from .models import ConflictCluster, Fact
from .provenance import Store
from .query import score_answer, weight

CONFIDENCE_GATE = 0.85
# Gegen-Evidenz unter diesem Anteil des Gewinner-Gewichts gilt als Rauschen und
# wird NICHT entwertet — konservativ, vermeidet vorschnelles Loeschen (Layer-1-Geist).
SIGNIFICANCE_RATIO = 0.25


def _guard_single_source_override(cluster: ConflictCluster) -> None:
    """Layer 4: Eine einzelne Quelle duerfte kuenftig keinen diversen Quellenmix ueberschreiben."""


def _guard_no_echo_distillation(cluster: ConflictCluster) -> None:
    """Layer 5: Bereits distilled Facts duerften kuenftig nicht erneut als Eltern distilled werden."""


async def resolve_cluster(cluster: ConflictCluster, store: Store) -> dict:
    """Temporal+Trust mit Post-Resolution-Gate.

    Kernidee: Die Ist-Confidence eines Clusters ist NIEDRIG, gerade WEIL er
    widerspruechlich ist (Henne-Ei). Das Gate darf deshalb nicht auf die Ist-
    Confidence schauen, sondern auf die Confidence, die NACH dem Entwerten der
    signifikanten Verlierer entstuende. Ist die hoch genug, ist die Aufloesung
    eindeutig -> commit. Sonst: alle Beteiligten fuer den Menschen flaggen.
    """
    active_facts = [fact for fact in cluster.facts if fact.status == "active"]
    if not active_facts:
        return {"resolved": False, "winner": None, "confidence": 0.0,
                "superseded": [], "flagged": []}

    winner = max(active_facts, key=weight)
    w_win = weight(winner) or 1e-9
    # Signifikante Gegen-Evidenz: anderer Wert UND nicht nur Rauschen.
    losers = [
        f for f in active_facts
        if f.value != winner.value and weight(f) >= SIGNIFICANCE_RATIO * w_win
    ]
    # Confidence, die nach dem Entwerten der Verlierer gaelte.
    remaining = [f for f in active_facts if f not in losers]
    post = score_answer(remaining)
    post_confidence = post.confidence if post else 0.0

    if losers and post_confidence >= CONFIDENCE_GATE:
        superseded = [f.id for f in losers]
        for f in losers:
            store.supersede(f.id, winner.id)

        # Distillation: der aufgeloeste Fact wandert dauerhaft in den Graph
        # (cognee.remember OHNE session_id). Originale bleiben (nie loeschen).
        distilled = replace(
            winner,
            source=f"distilled:{winner.source}",
            status="distilled",
            lineage=[],
            session_only=False,
            id="",
        )
        store.add_distilled(distilled, [f.id for f in active_facts])
        try:
            import cognee
            await cognee.remember(distilled.to_text())  # permanenter Graph
        except Exception as exc:  # noqa: BLE001
            print(f"[resolve] Durable Distillation uebersprungen: {exc}")

        return {"resolved": True, "winner": winner.id, "confidence": round(post_confidence, 2),
                "superseded": superseded, "flagged": []}

    # Nicht eindeutig genug -> Mensch entscheidet.
    flagged = [f.id for f in active_facts]
    for f in active_facts:
        store.flag(f.id)
    return {"resolved": False, "winner": None, "confidence": round(post_confidence, 2),
            "superseded": [], "flagged": flagged}


async def lint(store: Store, clusters: list[ConflictCluster]) -> dict:
    """Re-Audit-Gate: Snapshot, Resolve, Audit; bei mehr Konflikten Rollback."""
    before_health = store.health()
    before_conflicts = len(clusters)
    snapshot_id = store.snapshot()
    counters = {"auto_resolved": 0, "flagged": 0, "superseded": 0, "distilled": 0}

    for cluster in clusters:
        result = await resolve_cluster(cluster, store)
        if result["resolved"]:
            counters["auto_resolved"] += 1
            counters["distilled"] += 1
        counters["flagged"] += len(result["flagged"])
        counters["superseded"] += len(result["superseded"])

    after_clusters = await run_audit(store)
    rolled_back = len(after_clusters) > before_conflicts
    if rolled_back:
        store.rollback(snapshot_id)
        after_health = store.health()
    else:
        after_health = store.health()

    return {
        "health_before": before_health,
        "health_after": after_health,
        "rolled_back": rolled_back,
        "conflicts_before": before_conflicts,
        "conflicts_after": len(after_clusters) if not rolled_back else before_conflicts,
        "counters": counters,
    }

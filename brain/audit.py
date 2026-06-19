"""Adversariale Selbst-Befragung des Company Brain.

Der stabile Pfad ist strukturell: gleiche Keys mit mehreren aktiven Values.
Der Cognee-Skill-Pfad ist fuer die Hackathon-Demo wichtig, bleibt aber wegen
dev1 defensiv: Wenn er bricht, bleibt das Audit deterministisch nutzbar.
"""

from __future__ import annotations

from .config import DATASET, SESSION
from .models import ConflictCluster, Fact
from .provenance import Store


def cluster_conflicts(facts: list[Fact]) -> list[ConflictCluster]:
    grouped: dict[tuple[str, str], list[Fact]] = {}
    for fact in facts:
        if fact.status != "active":
            continue
        grouped.setdefault(fact.key, []).append(fact)

    clusters: list[ConflictCluster] = []
    for (entity, attribute), key_facts in grouped.items():
        values = {fact.value for fact in key_facts}
        if len(values) >= 2:
            clusters.append(ConflictCluster(entity=entity, attribute=attribute, facts=key_facts))
    return sorted(clusters, key=lambda c: (c.entity, c.attribute))


async def run_audit(
    store: Store,
    skills: list[str] | None = None,
    session_id: str = SESSION,
) -> list[ConflictCluster]:
    """Brain greift sich selbst an und liefert strukturelle ConflictCluster.

    Cognee-Funde werden nur in Session-Memory geschrieben. Die Rueckgabe bleibt
    bewusst der erklaerbare Store-Blick, damit Resolve/Lint demo-stabil sind.
    """
    structural = cluster_conflicts(
        [fact for facts in store.by_key().values() for fact in facts]
    )
    skill_names = skills or ["conflict_auditor"]

    try:
        import cognee
        from cognee import SearchType

        prompt = (
            "Audit this company brain adversarially. Find contradictory active "
            "facts with the same entity.attribute, stale facts superseded by newer "
            "facts, and high-trust versus low-trust source conflicts. Write findings "
            "only to this session memory."
        )
        result = await cognee.search(
            prompt,
            query_type=SearchType.AGENTIC_COMPLETION,
            datasets=[DATASET],
            skills=skill_names,
            max_iter=4,
            session_id=session_id,
        )
        try:
            await cognee.remember(
                f"Audit-Funde: {len(structural)} offene Konflikt-Cluster. Agentischer Pfad: {result}",
                session_id=session_id,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"[audit] Session-Memory uebersprungen: {exc}")
    except Exception as exc:  # noqa: BLE001
        print(f"[audit] Skill-Pfad fehlgeschlagen, struktureller Fallback: {exc}")

    return structural

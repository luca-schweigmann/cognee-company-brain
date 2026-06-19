"""Operation 1: INGEST — rohes Firmenwissen ins Brain.

Zwei Wege, exakt entlang des Hackathon-Distillation-Splits:
  - ingest_facts(..., session_only=True)  -> Session-Scratchpad (session_id=...)
  - ingest_facts(..., session_only=False) -> permanenter Graph (kein session_id)
  - ingest_skills(...)                     -> Skills in den Graph (content_type='skills')
"""

from __future__ import annotations

from .config import DATASET, SESSION, SKILLS_DIR, result_items
from .models import Fact


async def ingest_facts(facts: list[Fact], session_only: bool = False) -> int:
    """Facts via cognee.remember() einspeisen. Returns Anzahl gespeicherter Facts."""
    import cognee

    n = 0
    for fact in facts:
        kwargs: dict = {}
        if session_only or fact.session_only:
            kwargs["session_id"] = SESSION  # heisser, fluechtiger Tier
        await cognee.remember(fact.to_text(), **kwargs)
        n += 1
    tier = "session" if session_only else "graph"
    print(f"[ingest] {n} facts -> {tier}")
    return n


async def ingest_skills(skills_dir: str = SKILLS_DIR) -> list[str]:
    """Skills in den Graph einspeisen, Skill-Namen zurueckgeben.

    dev1-Caveat: Namen aus remembered.items lesen (nicht aus dem Verzeichnis),
    weil der served Pfad sie ggf. zu 'skill-0000' kanonisiert.
    """
    import cognee

    remembered = await cognee.remember(skills_dir, dataset_name=DATASET, content_type="skills")
    names = [it["name"] for it in result_items(remembered) if it.get("kind") == "skill"]
    if not names:
        raise RuntimeError("Keine Skills eingespeist — Pfad/Format pruefen.")
    print(f"[ingest] skills: {names}")
    return names

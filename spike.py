"""20-Minuten-Spike: Risiko zuerst killen.

Verifiziert, ob die Cognee-1.2.0.dev1-API end-to-end auf diesem Rechner laeuft,
BEVOR wir Architektur drauf bauen. Der Gruender hat Instabilitaet angekuendigt
("some instability possible") — also testen wir jeden kritischen Call einzeln
und defensiv, statt blind ein Skelett zu bauen, das auf einem kaputten Call
stirbt.

Lauf:
    uv venv && source .venv/bin/activate
    uv pip install cognee==1.2.0.dev1
    export LLM_API_KEY="<vom-event>"
    # optional fuer Cloud-Checks:
    export COGNEE_CLOUD_URL="https://your-instance.cognee.ai"
    export COGNEE_API_KEY="ck_..."
    python spike.py

Output ist eine PASS/FAIL-Matrix. Was rot ist, formt unseren Plan um.
"""

import asyncio
import os
import sys
import traceback

RESULTS: list[tuple[str, bool, str]] = []


def record(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, ok, detail))
    mark = "PASS" if ok else "FAIL"
    line = f"[{mark}] {name}"
    if detail:
        line += f"  ->  {detail}"
    print(line, flush=True)


async def check(name: str, coro) -> object | None:
    """Ein API-Call, isoliert. Exception = FAIL, kein Crash des ganzen Spikes."""
    try:
        result = await coro
        record(name, True, _short(result))
        return result
    except Exception as exc:  # noqa: BLE001 - wir wollen ALLES fangen
        record(name, False, f"{type(exc).__name__}: {exc}")
        return None


def _short(obj: object, n: int = 90) -> str:
    s = repr(obj)
    return s if len(s) <= n else s[:n] + "..."


async def main() -> int:
    print("=" * 70)
    print("COGNEE dev1 SPIKE — laeuft die API end-to-end?")
    print("=" * 70)

    if not os.environ.get("LLM_API_KEY"):
        print("\n[WARN] LLM_API_KEY nicht gesetzt — Calls mit LLM werden failen.\n")

    # --- Import: existiert das Paket ueberhaupt in der erwarteten Form? ---
    try:
        import cognee
        from cognee import SearchType
        record("import cognee + SearchType", True, f"v{getattr(cognee, '__version__', '?')}")
    except Exception as exc:  # noqa: BLE001
        record("import cognee", False, f"{type(exc).__name__}: {exc}")
        traceback.print_exc()
        _summary()
        return 1

    # --- Setup / frischer Stand ---
    await check("prune_data", cognee.prune.prune_data())
    await check("prune_system", cognee.prune.prune_system(metadata=True))
    try:
        from cognee.modules.engine.operations.setup import setup
        await check("setup()", setup())
    except Exception as exc:  # noqa: BLE001
        record("import setup()", False, f"{type(exc).__name__}: {exc}")

    # --- Tier 1: remember -> permanenter Graph (ohne session_id) ---
    await check(
        "remember() -> graph",
        cognee.remember("Retention is calculated as active users / signups over 30 days."),
    )

    # --- Tier 2: remember -> session memory (mit session_id) ---
    await check(
        "remember(session_id=) -> session",
        cognee.remember("User asked about retention.", session_id="spike-1"),
    )

    # --- recall (auto-routing) ---
    await check("recall() auto", cognee.recall("How is retention calculated?"))

    # --- recall session-first ---
    await check(
        "recall(session_id=)",
        cognee.recall("What did the user ask?", session_id="spike-1"),
    )

    # --- Skills ingest: DER Kern-Mechanismus des Hackathons ---
    remembered = await check(
        "remember(dir, content_type='skills')",
        cognee.remember("./my_skills", content_type="skills"),
    )
    skill_names: list[str] = []
    if remembered is not None:
        try:
            items = getattr(remembered, "items", None) or remembered["items"]  # type: ignore[index]
            skill_names = [it["name"] for it in items if it.get("kind") == "skill"]
            record("skill names aus remembered.items", bool(skill_names), str(skill_names))
        except Exception as exc:  # noqa: BLE001
            record("skill names lesen", False, f"{type(exc).__name__}: {exc}")

    # --- AGENTIC_COMPLETION search mit skills ---
    if skill_names:
        await check(
            "search(AGENTIC_COMPLETION, skills=)",
            cognee.search(
                "How is retention calculated? Return JSON with a score 0..1.",
                query_type=SearchType.AGENTIC_COMPLETION,
                datasets=["main_dataset"],
                skills=skill_names,
                max_iter=4,
                session_id="spike-1",
            ),
        )

        # --- SkillRunEntry -> propose (apply=False) ---
        try:
            from cognee.memory import SkillRunEntry
            proposal = await check(
                "remember(SkillRunEntry, propose)",
                cognee.remember(
                    SkillRunEntry(
                        selected_skill_id=skill_names[0],
                        task_text="Answer how retention is calculated",
                        result_summary="Cited no sources.",
                        success_score=0.3,
                        feedback=-1.0,
                    ),
                    session_id="spike-1",
                    skill_improvement={
                        "skill_name": skill_names[0],
                        "apply": False,
                        "score_threshold": 0.9,
                    },
                ),
            )
            # --- improve_skill(apply=True): der zweite Schritt des Loops ---
            pid = None
            if proposal is not None:
                try:
                    pitems = getattr(proposal, "items", None) or proposal["items"]  # type: ignore[index]
                    pid = next(
                        (it["proposal_id"] for it in pitems
                         if it.get("kind") == "skill_improvement_proposal"),
                        None,
                    )
                    record("proposal_id vorhanden", pid is not None, str(pid))
                except Exception as exc:  # noqa: BLE001
                    record("proposal_id lesen", False, f"{type(exc).__name__}: {exc}")
            if pid is not None:
                try:
                    from cognee import improve_skill  # Pfad ggf. anpassen
                    await check(
                        "improve_skill(apply=True)",
                        improve_skill(skill_names[0], proposal_id=pid, apply=True),
                    )
                except Exception as exc:  # noqa: BLE001
                    record("import improve_skill", False, f"{type(exc).__name__}: {exc}")
        except Exception as exc:  # noqa: BLE001
            record("import SkillRunEntry", False, f"{type(exc).__name__}: {exc}")

    # --- Cognee Cloud (optional, aber hoechstgewichtet) ---
    url, key = os.environ.get("COGNEE_CLOUD_URL"), os.environ.get("COGNEE_API_KEY")
    if url and key:
        served = await check("serve(url, api_key)", cognee.serve(url=url, api_key=key))
        if served is not None:
            await check("push('company-brain')", cognee.push("company-brain"))
    else:
        record("Cloud-Checks", False, "COGNEE_CLOUD_URL/COGNEE_API_KEY nicht gesetzt — uebersprungen")

    return _summary()


def _summary() -> int:
    print("\n" + "=" * 70)
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    total = len(RESULTS)
    print(f"ERGEBNIS: {passed}/{total} Checks gruen")
    fails = [n for n, ok, _ in RESULTS if not ok]
    if fails:
        print("\nFAIL — diese Calls formen unseren Plan um:")
        for n in fails:
            print(f"  - {n}")
    print("=" * 70)
    # Skill-Loop ist der Kern: wenn der bricht, ist das ein roter Alarm.
    core = {"remember(dir, content_type='skills')", "search(AGENTIC_COMPLETION, skills=)"}
    core_ok = all(ok for n, ok, _ in RESULTS if n in core)
    if not core_ok:
        print(">>> KERN-LOOP gebrochen. Vor dem Bauen mit Orga klaeren / Plan anpassen.")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

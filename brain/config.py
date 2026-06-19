"""Cognee-Integrationsschicht — die einzige Stelle, die direkt mit cognee redet.

Warum eine eigene Schicht: cognee 1.2.0.dev1 ist ein Prerelease mit bekannten
Inkonsistenzen (laut README: served `remember()` gibt mal `dict`, mal
`RememberResult`; Skill-Namen werden teils zu `skill-0000` kanonisiert). Wir
kapseln das HIER, damit der Rest der Codebase eine stabile, ehrliche Schnitt-
stelle sieht und ein dev1-Bug nur eine Datei trifft.
"""

from __future__ import annotations

import os
from typing import Any

DATASET = "company-brain"
SESSION = "brain-session-1"
SKILLS_DIR = "./my_skills"


def _load_env_file(path: str = ".env") -> None:
    """Minimaler .env-Loader (kein dotenv-Dependency noetig fuer den Hackathon)."""
    if not os.path.exists(path):
        return
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def result_items(result: Any) -> list[dict[str, Any]]:
    """dev1-Caveat: items defensiv lesen, egal ob dict oder RememberResult."""
    if result is None:
        return []
    if isinstance(result, dict):
        return result.get("items", []) or []
    return getattr(result, "items", []) or []


async def boot(use_cloud: bool | None = None) -> bool:
    """Frischer Stand + setup. Optional gegen Cognee Cloud verbinden.

    Returns True, wenn gegen Cloud verbunden wurde (fuer den Bonus-Nachweis).
    Faellt bei Cloud-Fehler bewusst auf lokal zurueck — die Demo darf an einem
    dev1-Cloud-Bug nicht sterben.
    """
    _load_env_file()
    import cognee

    await cognee.prune.prune_data()
    await cognee.prune.prune_system(metadata=True)
    try:
        from cognee.modules.engine.operations.setup import setup
        await setup()
    except Exception as exc:  # noqa: BLE001
        print(f"[boot] setup() uebersprungen: {exc}")

    # Demo laeuft bewusst LOKAL: schnell, und Cognee kann die Skill-Dateien
    # lesen (remote Cloud kann das nicht). Die Cloud kommt erst beim push() am
    # Ende — so sieht die Jury die Cloud-Nutzung als sichtbaren Abschluss-Beat.
    if use_cloud is None:
        use_cloud = False
    if use_cloud:
        cloud_url = (os.environ.get("COGNEE_SERVICE_URL")
                     or os.environ.get("COGNEE_BASE_URL")
                     or os.environ.get("COGNEE_CLOUD_URL"))
        if cloud_url and os.environ.get("COGNEE_API_KEY"):
            try:
                await cognee.serve(url=cloud_url, api_key=os.environ["COGNEE_API_KEY"])
                print(f"[boot] ✅ Cognee Cloud ({cloud_url.split('//')[-1][:38]}…)")
                return True
            except Exception as exc:  # noqa: BLE001
                print(f"[boot] ⚠️ Cloud fehlgeschlagen, lokal weiter: {exc}")
    print("[boot] 💻 lokal (Cloud-Push kommt am Ende der Demo)")
    return False


async def push_to_cloud(dataset: str = DATASET) -> None:
    """Lokal gebautes Brain in die Cloud schieben (Bonus: 'Best use of Cognee Cloud').

    Verbindet kurz zur Cloud (serve) und pusht das lokal gebaute Brain hoch —
    der sichtbare Abschluss-Beat der Demo (git lokal -> GitHub push).
    """
    import cognee
    cloud_url = (os.environ.get("COGNEE_SERVICE_URL")
                 or os.environ.get("COGNEE_BASE_URL")
                 or os.environ.get("COGNEE_CLOUD_URL"))
    if cloud_url and os.environ.get("COGNEE_API_KEY"):
        await cognee.serve(url=cloud_url, api_key=os.environ["COGNEE_API_KEY"])
        print(f"[cloud] verbunden mit {cloud_url.split('//')[-1][:38]}…")
    print(f"[cloud] push('{dataset}') ...")
    print("[cloud] pushed:", await cognee.push(dataset))

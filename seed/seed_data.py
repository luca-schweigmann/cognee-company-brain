"""Seed-Daten fuer das Helios Company Brain.

~55 Facts aus 4 Quellen (slack, notion, ticket, meeting) der fiktiven Firma Helios.
Enthaelt 5 dokumentierte Konflikt-Cluster, die vom Auditor erkannt werden sollen.

Konflikte im Ueberblick:
  CONFLICT 1: backend-lead.person — 3 widerspruechliche Werte + 1 alter Alias-Eintrag
               Gewinner: "Maya" (neueste Quelle + hoechste Trust).
               score_answer() -> ~0.42 BEFORE, ~0.91 AFTER (2 Verlierer superseded).
  CONFLICT 2: roadmap.target-date — stale vs neues Zieldatum
  CONFLICT 3: customer.canonical-name — Schreibvariante ("Acme Corp" vs "ACME Corporation")
  CONFLICT 4: sprint-42.deadline — widerspruechliche Deadlines aus ticket vs meeting
  CONFLICT 5: backend-lead.role-title — Alias-Konflikt ("backend lead" vs "lead backend engineer")
               WIRD von Auditor v1 NICHT erkannt (kein identischer attribute-Key),
               WIRD von Auditor v2 erkannt (Alias-Regel).
"""

from __future__ import annotations

import sys
import os

# sys.path fuer direkten Aufruf
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from brain.models import Fact


def load_seed() -> list[Fact]:
    """Alle Seed-Facts laden. Liefert eine geordnete Liste aller ~55 Facts."""
    facts: list[Fact] = []

    # =========================================================================
    # CONFLICT 1: backend-lead.person
    # Drei widerspruechliche Werte aus verschiedenen Quellen + ein Alias-Eintrag.
    #
    # Parameter (durch mathematische Rueckrechnung ermittelt):
    #   Maya:       trust=0.85, date=2026-04-15  -> w = 0.6618
    #   Tom:        trust=0.82, date=2026-01-03  -> w = 0.4310
    #   Alex:       trust=0.78, date=2026-01-08  -> w = 0.4180
    #   MayaPetrov: trust=0.55, date=2024-12-14  -> w = 0.0656 (Alias-Eintrag, bleibt aktiv)
    #
    # BEFORE (alle 4 aktiv):
    #   confidence(Maya) = 0.6618 / (0.6618 + 0.4310 + 0.4180 + 0.0656) = ~0.42
    # AFTER (Tom + Alex superseded, nur Maya + MayaPetrov aktiv):
    #   confidence(Maya) = 0.6618 / (0.6618 + 0.0656) = ~0.91
    # =========================================================================

    # CONFLICT 1: Gewinner-Fact (Maya, neuester + hoechste Trust)
    facts.append(Fact(
        entity="backend-lead", attribute="person", value="Maya",
        source="notion", source_trust=0.85, timestamp="2026-04-15",
    ))

    # CONFLICT 1: Erster Verlierer (Tom — wird superseded)
    facts.append(Fact(
        entity="backend-lead", attribute="person", value="Tom",
        source="slack", source_trust=0.82, timestamp="2026-01-03",
    ))

    # CONFLICT 1: Zweiter Verlierer (Alex — wird superseded)
    facts.append(Fact(
        entity="backend-lead", attribute="person", value="Alex",
        source="ticket", source_trust=0.78, timestamp="2026-01-08",
    ))

    # CONFLICT 1 + 5 (versteckter Alias-Eintrag): alter Slack-Eintrag "Maya Petrov"
    # Derselbe Mensch wie "Maya", aber voller Name -> verschiedener value-String.
    # Dieser Fakt bleibt nach der Aufloesung aktiv und traegt dazu bei, dass
    # die After-Confidence 0.91 statt 1.0 betraegt.
    # CONFLICT 5 greift hier: "backend-lead.person" mit Wert "Maya Petrov" ist
    # durch "lead backend engineer.person" mit demselben Wert verknuepft —
    # Auditor v1 sieht das NICHT (verschiedene attribute-Keys), v2 schon.
    facts.append(Fact(
        entity="backend-lead", attribute="person", value="Maya Petrov",
        source="slack", source_trust=0.55, timestamp="2024-12-14",
    ))

    # =========================================================================
    # CONFLICT 5: ECHTER Alias-Konflikt — zwei je fuer sich KONSISTENTE Entities,
    # die dieselbe Rolle bezeichnen und sich NUR ueber die Alias-Bruecke
    # widersprechen. Jede Entity hat genau EINEN Wert -> Auditor v1 (exakte
    # (entity,attribute)-Keys) findet hier KEINEN Konflikt. Auditor v2 erkennt
    # "frontend-lead" ≈ "lead-frontend-engineer" -> David Park vs Sarah Kim = CONFLICT.
    # Das ist der versteckte Konflikt, den der Self-Improvement-Loop erst sichtbar
    # macht (Beat 4: v1 findet 4, v2 findet 5).
    # Gegenstueck ist frontend-lead.person = "David Park" (weiter unten, konsistent).
    # =========================================================================
    facts.append(Fact(
        entity="lead-frontend-engineer", attribute="person", value="Sarah Kim",
        source="notion", source_trust=0.78, timestamp="2026-02-10",
    ))

    # =========================================================================
    # CONFLICT 2: roadmap.target-date — stale vs aktuell
    # Altes Notion-Dokument (2025-Q2) vs neue Ticket-Aktualisierung (2025-Q4)
    # =========================================================================

    # CONFLICT 2: alter Roadmap-Zieldatum (Notion, stale)
    facts.append(Fact(
        entity="helios-v2-roadmap", attribute="target-date", value="2025-06-30",
        source="notion", source_trust=0.80, timestamp="2025-01-15",
    ))

    # CONFLICT 2: neues Roadmap-Zieldatum nach Shift (Ticket)
    facts.append(Fact(
        entity="helios-v2-roadmap", attribute="target-date", value="2025-12-31",
        source="ticket", source_trust=0.85, timestamp="2025-08-20",
    ))

    # =========================================================================
    # CONFLICT 3: Kundenname als Schreibvariante
    # "Acme Corp" (Slack) vs "ACME Corporation" (Notion) — selber Kunde
    # =========================================================================

    # CONFLICT 3: Kundenprofil aus Slack-Channel (inoffiziell)
    facts.append(Fact(
        entity="customer-001", attribute="canonical-name", value="Acme Corp",
        source="slack", source_trust=0.60, timestamp="2025-09-01",
    ))

    # CONFLICT 3: Kundenprofil aus Notion-CRM (offiziell)
    facts.append(Fact(
        entity="customer-001", attribute="canonical-name", value="ACME Corporation",
        source="notion", source_trust=0.90, timestamp="2025-10-15",
    ))

    # =========================================================================
    # CONFLICT 4: widerspruechliche Deadline fuer Sprint 42
    # Ticket sagt 2026-02-28, Meeting-Notiz sagt 2026-03-07
    # =========================================================================

    # CONFLICT 4: Deadline aus Jira-Ticket
    facts.append(Fact(
        entity="sprint-42", attribute="deadline", value="2026-02-28",
        source="ticket", source_trust=0.88, timestamp="2026-01-05",
    ))

    # CONFLICT 4: Deadline aus Meeting-Notiz (spaeter)
    facts.append(Fact(
        entity="sprint-42", attribute="deadline", value="2026-03-07",
        source="meeting", source_trust=0.75, timestamp="2026-01-19",
    ))

    # =========================================================================
    # KONFLIKTFREIE FACTS — realistische Firmendaten von Helios
    # =========================================================================

    # --- Firmenstammdaten ---
    facts.append(Fact(
        entity="helios", attribute="founded", value="2020",
        source="notion", source_trust=0.95, timestamp="2024-01-10",
    ))
    facts.append(Fact(
        entity="helios", attribute="headquarters", value="Berlin",
        source="notion", source_trust=0.95, timestamp="2024-01-10",
    ))
    facts.append(Fact(
        entity="helios", attribute="employee-count", value="47",
        source="notion", source_trust=0.90, timestamp="2026-03-01",
    ))
    facts.append(Fact(
        entity="helios", attribute="product", value="AI-powered analytics platform",
        source="notion", source_trust=0.92, timestamp="2025-06-01",
    ))
    facts.append(Fact(
        entity="helios", attribute="annual-revenue", value="3.2M EUR",
        source="notion", source_trust=0.88, timestamp="2026-01-15",
    ))
    facts.append(Fact(
        entity="helios", attribute="funding-stage", value="Series A",
        source="notion", source_trust=0.92, timestamp="2025-09-10",
    ))

    # --- Menschen / Rollen ---
    facts.append(Fact(
        entity="cto", attribute="person", value="Jonas Weber",
        source="notion", source_trust=0.95, timestamp="2024-06-01",
    ))
    facts.append(Fact(
        entity="ceo", attribute="person", value="Sara Hofer",
        source="notion", source_trust=0.95, timestamp="2024-06-01",
    ))
    facts.append(Fact(
        entity="product-lead", attribute="person", value="Lena Koch",
        source="notion", source_trust=0.90, timestamp="2025-11-01",
    ))
    facts.append(Fact(
        entity="frontend-lead", attribute="person", value="David Park",
        source="notion", source_trust=0.90, timestamp="2025-12-01",
    ))
    facts.append(Fact(
        entity="data-lead", attribute="person", value="Nina Braun",
        source="notion", source_trust=0.88, timestamp="2026-02-01",
    ))
    facts.append(Fact(
        entity="devops-lead", attribute="person", value="Carlos Reyes",
        source="notion", source_trust=0.87, timestamp="2025-10-15",
    ))

    # Maya-spezifische (nicht-konfliktbehaftete) Facts
    facts.append(Fact(
        entity="maya", attribute="team", value="backend",
        source="notion", source_trust=0.88, timestamp="2026-04-01",
    ))
    facts.append(Fact(
        entity="maya", attribute="started", value="2023-09-01",
        source="notion", source_trust=0.90, timestamp="2023-09-01",
    ))
    facts.append(Fact(
        entity="maya", attribute="tech-stack", value="Python, FastAPI, PostgreSQL",
        source="notion", source_trust=0.85, timestamp="2026-01-20",
    ))

    # --- Projekte ---
    facts.append(Fact(
        entity="helios-v2-roadmap", attribute="owner", value="Lena Koch",
        source="notion", source_trust=0.90, timestamp="2025-09-01",
    ))
    facts.append(Fact(
        entity="helios-v2-roadmap", attribute="status", value="in-progress",
        source="ticket", source_trust=0.85, timestamp="2026-05-10",
    ))
    facts.append(Fact(
        entity="helios-v2-roadmap", attribute="priority", value="P0",
        source="notion", source_trust=0.92, timestamp="2025-11-15",
    ))
    facts.append(Fact(
        entity="project-atlas", attribute="owner", value="Carlos Reyes",
        source="notion", source_trust=0.88, timestamp="2025-08-01",
    ))
    facts.append(Fact(
        entity="project-atlas", attribute="status", value="planning",
        source="ticket", source_trust=0.80, timestamp="2026-04-01",
    ))
    facts.append(Fact(
        entity="project-atlas", attribute="target-date", value="2026-09-30",
        source="notion", source_trust=0.85, timestamp="2026-03-15",
    ))

    # --- Sprints ---
    facts.append(Fact(
        entity="sprint-42", attribute="owner", value="Maya",
        source="notion", source_trust=0.88, timestamp="2026-01-10",
    ))
    facts.append(Fact(
        entity="sprint-42", attribute="velocity", value="42 story points",
        source="ticket", source_trust=0.85, timestamp="2026-02-10",
    ))
    facts.append(Fact(
        entity="sprint-41", attribute="deadline", value="2026-01-24",
        source="ticket", source_trust=0.90, timestamp="2026-01-03",
    ))
    facts.append(Fact(
        entity="sprint-41", attribute="velocity", value="38 story points",
        source="ticket", source_trust=0.90, timestamp="2026-01-28",
    ))

    # --- Kunden ---
    facts.append(Fact(
        entity="customer-001", attribute="industry", value="e-commerce",
        source="notion", source_trust=0.88, timestamp="2025-03-01",
    ))
    facts.append(Fact(
        entity="customer-001", attribute="contract-value", value="120K EUR",
        source="notion", source_trust=0.90, timestamp="2025-10-20",
    ))
    facts.append(Fact(
        entity="customer-002", attribute="canonical-name", value="Baufeld GmbH",
        source="notion", source_trust=0.92, timestamp="2025-07-01",
    ))
    facts.append(Fact(
        entity="customer-002", attribute="industry", value="construction",
        source="notion", source_trust=0.88, timestamp="2025-07-01",
    ))
    facts.append(Fact(
        entity="customer-002", attribute="contract-value", value="85K EUR",
        source="notion", source_trust=0.88, timestamp="2026-02-15",
    ))
    facts.append(Fact(
        entity="customer-003", attribute="canonical-name", value="TechVentures AG",
        source="notion", source_trust=0.92, timestamp="2025-11-01",
    ))
    facts.append(Fact(
        entity="customer-003", attribute="contract-value", value="200K EUR",
        source="notion", source_trust=0.90, timestamp="2026-01-10",
    ))

    # --- Metriken ---
    facts.append(Fact(
        entity="helios", attribute="nps-score", value="67",
        source="notion", source_trust=0.88, timestamp="2026-03-31",
    ))
    facts.append(Fact(
        entity="helios", attribute="monthly-active-users", value="12400",
        source="notion", source_trust=0.85, timestamp="2026-05-31",
    ))
    facts.append(Fact(
        entity="helios", attribute="churn-rate", value="2.3%",
        source="notion", source_trust=0.85, timestamp="2026-03-31",
    ))

    # --- Tech-Stack ---
    facts.append(Fact(
        entity="helios", attribute="backend-language", value="Python",
        source="notion", source_trust=0.95, timestamp="2024-01-10",
    ))
    facts.append(Fact(
        entity="helios", attribute="frontend-framework", value="Next.js",
        source="notion", source_trust=0.92, timestamp="2025-03-15",
    ))
    facts.append(Fact(
        entity="helios", attribute="primary-database", value="PostgreSQL",
        source="notion", source_trust=0.95, timestamp="2024-01-10",
    ))
    facts.append(Fact(
        entity="helios", attribute="cloud-provider", value="AWS",
        source="notion", source_trust=0.92, timestamp="2024-06-01",
    ))

    # --- Meeting-Notizen (allgemein) ---
    facts.append(Fact(
        entity="all-hands-2026-q1", attribute="date", value="2026-02-12",
        source="meeting", source_trust=0.90, timestamp="2026-02-12",
    ))
    facts.append(Fact(
        entity="all-hands-2026-q1", attribute="key-decision", value="Shift to event-driven architecture",
        source="meeting", source_trust=0.88, timestamp="2026-02-12",
    ))
    facts.append(Fact(
        entity="all-hands-2026-q1", attribute="owner", value="Jonas Weber",
        source="meeting", source_trust=0.88, timestamp="2026-02-12",
    ))

    # --- Slack-Infos (allgemein, niedrigere Trust) ---
    facts.append(Fact(
        entity="helios", attribute="next-hiring-plan", value="3 backend engineers Q3 2026",
        source="slack", source_trust=0.60, timestamp="2026-05-20",
    ))
    facts.append(Fact(
        entity="helios", attribute="office-days", value="Tuesday, Thursday",
        source="slack", source_trust=0.70, timestamp="2026-04-01",
    ))

    # --- Onboarding & Prozesse ---
    facts.append(Fact(
        entity="onboarding", attribute="duration", value="2 weeks",
        source="notion", source_trust=0.90, timestamp="2025-06-01",
    ))
    facts.append(Fact(
        entity="onboarding", attribute="owner", value="Lena Koch",
        source="notion", source_trust=0.88, timestamp="2025-09-15",
    ))
    facts.append(Fact(
        entity="helios", attribute="deployment-frequency", value="multiple per day",
        source="notion", source_trust=0.85, timestamp="2026-04-01",
    ))
    facts.append(Fact(
        entity="helios", attribute="incident-response-sla", value="30 minutes P0",
        source="notion", source_trust=0.90, timestamp="2026-01-15",
    ))

    return facts


# =============================================================================
# Selbst-Check: Confidence-Zahlen verifizieren
# Nur relevante Objekte importieren (kein cognee-Import beim Modul-Load)
# =============================================================================

if __name__ == "__main__":
    # Importiere nur die direkt benoetigten Funktionen (vermeidet cognee-Import)
    from brain.models import Fact
    from brain.query import score_answer, weight as _weight

    all_facts = load_seed()
    print(f"Seed geladen: {len(all_facts)} Facts")

    # CONFLICT 1: backend-lead.person
    bl_facts = [f for f in all_facts if f.entity == "backend-lead" and f.attribute == "person"]
    print(f"\nCONFLICT 1 Facts ({len(bl_facts)}):")
    for f in bl_facts:
        w = _weight(f)
        print(f"  [{f.source:8s}] {f.value:20s} trust={f.source_trust:.2f}  date={f.timestamp}  w={w:.4f}")

    # BEFORE: alle 4 aktiv
    ans_before = score_answer(bl_facts)
    print(f"\nBEFORE confidence (alle aktiv): {ans_before.confidence:.4f}  winner={ans_before.value}")

    # AFTER: Tom + Alex als superseded markieren, nur Maya + MayaPetrov aktiv
    from copy import deepcopy
    bl_after = deepcopy(bl_facts)
    for f in bl_after:
        if f.value in ("Tom", "Alex"):
            f.status = "superseded"
    active_after = [f for f in bl_after if f.status == "active"]
    ans_after = score_answer(active_after)
    print(f"AFTER confidence (Tom+Alex superseded): {ans_after.confidence:.4f}  winner={ans_after.value}")

    # Pruefe ob Zielwerte erreicht
    assert 0.38 <= ans_before.confidence <= 0.48, (
        f"FEHLER: BEFORE confidence {ans_before.confidence:.4f} nicht in [0.38, 0.48]"
    )
    assert 0.87 <= ans_after.confidence <= 0.95, (
        f"FEHLER: AFTER confidence {ans_after.confidence:.4f} nicht in [0.87, 0.95]"
    )
    assert ans_before.value == "Maya", f"FEHLER: Gewinner vor Resolve ist nicht Maya: {ans_before.value}"
    assert ans_after.value == "Maya", f"FEHLER: Gewinner nach Resolve ist nicht Maya: {ans_after.value}"

    print(f"\n✅ Selbst-Check bestanden: BEFORE={ans_before.confidence:.3f}, AFTER={ans_after.confidence:.3f}")
    print("   Ziel: BEFORE ~0.42, AFTER ~0.91")

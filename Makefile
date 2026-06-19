.PHONY: setup spike demo push reset clean

# 1. Umgebung aufsetzen — Python 3.11 erzwingen (cognee braucht >=3.10,<3.15;
#    der System-Python 3.9 reicht NICHT).
setup:
	uv venv --python 3.11 && . .venv/bin/activate && uv pip install -r requirements.txt
	cp -n .env.template .env || true
	@echo ">> .env mit den Kickoff-Keys fuellen, dann: make spike"

# 2. Risiko zuerst killen — laeuft die dev1-API end-to-end?
spike:
	. .venv/bin/activate && python spike.py

# 3. Der 3-Minuten-Demo-Runner
demo:
	. .venv/bin/activate && python -m brain.demo

# 4. Brain in die Cloud schieben (Bonus)
push:
	. .venv/bin/activate && python -m brain.demo --push

# 5. Demo-Hygiene: conflict_auditor SKILL.md auf v1 zuruecksetzen.
#    Die Demo schreibt sie im Self-Improvement-Beat auf v2 — vor jedem neuen
#    Lauf zuruecksetzen, sonst startet Beat 4 schon "verbessert".
reset:
	cp my_skills/conflict_auditor/SKILL_v1_reference.md my_skills/conflict_auditor/SKILL.md
	@echo ">> SKILL.md auf v1 zurueckgesetzt — bereit fuer 'make demo'"

clean:
	rm -rf .cognee cognee_data provenance_state.json __pycache__ brain/__pycache__

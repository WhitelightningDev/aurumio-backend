PY=python

.PHONY: dev migrate seed precommit

dev:
	bash scripts/dev.sh

migrate:
	bash scripts/migrate.sh

seed:
	$(PY) scripts/seed.py

precommit:
	pre-commit run --all-files


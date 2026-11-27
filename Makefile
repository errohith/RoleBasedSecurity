# One-command reproduction. Requires .env (copy .env.example) and Docker or an existing pgvector DB.
PY := .venv/bin/python

.PHONY: setup db all chunking bootstrap ingest retrieval matrix security demo revoke-demo down

setup:            ## create .venv and install dependencies
	python3 -m venv .venv && $(PY) -m pip install -q --upgrade pip && $(PY) -m pip install -q -r requirements.txt

db:               ## start the pgvector container (host port from PG_PORT in .env, default 5432)
	docker compose --env-file .env up -d --wait

chunking:         ## Exercise A (~2-4 min)
	$(PY) compare_chunking.py

bootstrap:        ## database, schema, roles, RLS, users
	$(PY) bootstrap.py

ingest:           ## Exercise B
	$(PY) ingest.py

retrieval:        ## Exercise B admin ground truth
	$(PY) retrieval_check.py

matrix:           ## Exercise D
	$(PY) run_matrix.py

security:         ## Exercise E (non-zero exit on any failure)
	$(PY) test_security.py

demo:             ## same question, two identities
	$(PY) search.py --user priya --question "How does a Kubernetes Deployment manage application replicas?"
	$(PY) search.py --user arjun --question "How does a Kubernetes Deployment manage application replicas?"

all: bootstrap ingest retrieval matrix security   ## full pipeline (chunking comparison excluded: slow)

down:
	docker compose --env-file .env down

revoke-demo:      ## manual Exercise E: revoke + restore Meena, searching before/after
	$(PY) search.py --user meena --question "What are recommended Kubernetes RBAC practices?"
	$(PY) membership.py revoke --user meena --group SECURITY_ENGINEERING
	$(PY) search.py --user meena --question "What are recommended Kubernetes RBAC practices?"
	$(PY) membership.py restore --user meena --group SECURITY_ENGINEERING
	$(PY) search.py --user meena --question "What are recommended Kubernetes RBAC practices?"

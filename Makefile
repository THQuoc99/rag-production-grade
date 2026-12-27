PYTHON ?= python
.PHONY: setup serve test eval check worker openapi
setup:
	$(PYTHON) -m pip install -r requirements.txt
	$(PYTHON) -m app init
serve:
	$(PYTHON) -m uvicorn app.main:create_app --factory --no-access-log
worker:
	$(PYTHON) -m app worker
test:
	$(PYTHON) -m unittest discover -s tests -v
eval:
	$(PYTHON) -m app.evaluation.run
check: test
	$(PYTHON) -m scripts.check_repo
openapi:
	$(PYTHON) -m app openapi > docs/openapi.json

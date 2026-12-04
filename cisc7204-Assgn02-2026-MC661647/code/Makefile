PYTHON ?= python3

.PHONY: setup smoke data pipeline test notebooks dashboard clean-sample

setup:
	$(PYTHON) -m pip install -r requirements.txt

smoke:
	$(PYTHON) run_all.py --stage smoke

data:
	$(PYTHON) run_all.py --stage data

pipeline:
	$(PYTHON) run_all.py --stage pipeline

notebooks:
	$(PYTHON) notebooks/build_notebooks.py --execute

test:
	PAIR14_MODE=sample $(PYTHON) -m pytest tests -q

dashboard:
	$(PYTHON) dashboard/app.py

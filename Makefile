PY ?= python3
CLONE ?= workspace/click

.PHONY: install generate validate test lint oracle eval-dry eval report all clean
install:
	pip install -r requirements.txt

generate:
	$(PY) generate_visual_tasks.py

validate:
	$(PY) validate_harbor_tasks.py --repo-path $(CLONE)

test:
	$(PY) -m pytest -q tests

lint:
	harbor lint generated_tasks/click-*

oracle:
	./scripts/run_oracle_all.sh

eval-dry:
	$(PY) evaluate_models.py --dry-run --modality both

# e.g. make eval PROVIDER=gemini MODEL=gemini-2.5-flash   (needs GEMINI_API_KEY)
PROVIDER ?= anthropic
MODEL ?= claude-sonnet-5-5
eval:
	$(PY) evaluate_models.py --provider $(PROVIDER) --model $(MODEL) --modality both --runs 3

report:
	$(PY) evaluate_models.py --report results/*.json

all: generate validate test eval-dry

clean:
	rm -rf generated_tasks workspace jobs eval results

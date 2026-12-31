PYTHON ?= python

# Codespaces installs requirements.txt into the user site-packages in the
# background. Without a virtual environment, Python would import those packages
# while they are still being written.
VENV_PYTHON := .venv/bin/python

.PHONY: setup pipeline dashboard

setup:
	$(PYTHON) -m venv .venv
	$(VENV_PYTHON) -m pip install -r requirements.txt

pipeline:
	$(VENV_PYTHON) load_data.py
	$(VENV_PYTHON) -m src.part2_initial_analysis
	$(VENV_PYTHON) -m src.part3_statistical_analysis
	$(VENV_PYTHON) -m src.part4_data_subset_analysis
	$(VENV_PYTHON) -m src.dashboard

dashboard:
	$(VENV_PYTHON) -m src.dashboard
	@echo "Dashboard: http://localhost:8501"
	$(VENV_PYTHON) -m http.server 8501 --directory docs

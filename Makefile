PYTHON ?= python

.PHONY: setup pipeline dashboard

setup:
	$(PYTHON) -m pip install -r requirements.txt

pipeline:
	$(PYTHON) load_data.py
	$(PYTHON) -m src.part2_initial_analysis
	$(PYTHON) -m src.part3_statistical_analysis
	$(PYTHON) -m src.part4_data_subset_analysis
	$(PYTHON) -m src.dashboard

dashboard:
	$(PYTHON) -m src.dashboard
	@echo "Dashboard: http://localhost:8501"
	$(PYTHON) -m http.server 8501 --directory docs

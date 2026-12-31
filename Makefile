PYTHON ?= python

.PHONY: setup pipeline dashboard

setup:
	$(PYTHON) -m pip install -r requirements.txt

pipeline:
	$(PYTHON) load_data.py
	$(PYTHON) -m src.part2_initial_analysis
	$(PYTHON) -m src.part3_statistical_analysis
	$(PYTHON) -m src.part4_data_subset_analysis

# The Codespaces proxy serves the app from a different origin than the server
# sees, so Streamlit's origin checks would block the page's websocket.
dashboard:
	$(PYTHON) -m streamlit run src/dashboard.py --server.port 8501 --server.headless true \
		--server.enableCORS false --server.enableXsrfProtection false \
		--browser.gatherUsageStats false

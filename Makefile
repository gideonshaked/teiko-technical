PYTHON ?= python

.PHONY: setup pipeline dashboard

setup:
	$(PYTHON) -m pip install -r requirements.txt

pipeline:
	$(PYTHON) load_data.py
	$(PYTHON) analysis.py
	$(PYTHON) figures.py

# The Codespaces proxy serves the app from a different origin than the server
# sees, so Streamlit's origin checks would block the page's websocket.
dashboard:
	$(PYTHON) -m streamlit run dashboard.py --server.port 8501 --server.headless true \
		--server.enableCORS false --server.enableXsrfProtection false \
		--browser.gatherUsageStats false

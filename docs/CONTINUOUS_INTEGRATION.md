# SentinelOps — Continuous Integration Guide

## 1. Overview
The GitHub Actions workflow (`.github/workflows/ci.yml`) validates SentinelOps on `ubuntu-latest` using **Python 3.12** on every `push` and `pull_request` to `main`/`master`.

## 2. Jobs
1. **`test`**: Installs `requirements.txt`, runs `pip check`, executes `scripts/verify_environment.py`, runs `pytest -v`, and uploads `junit-results.xml`.
2. **`pipeline-and-training`** (runs after `test`): Executes `incident_simulator`, `data_processor`, `feature_engineering`, and `train_models`, uploading `model_comparison.csv` and `model_metadata.json`.

## 3. What CI Does Not Verify
- Interactive Streamlit UI rendering in a browser.
- Long-running `uvicorn` server startup on Windows.

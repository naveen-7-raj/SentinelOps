# Contributing to SentinelOps

## Development Environment
- **Python**: 3.12 (required for `numpy<2.0.0` compatibility)
- **Hardware**: CPU-only, 16 GB RAM (Windows/Linux)
- **Setup**:
  ```powershell
  .\scripts\setup_windows.ps1
  .\.venv312\Scripts\Activate.ps1
  ```

## Testing & Pull Requests
1. Create a feature branch from `main`.
2. Run `pytest -v` and `python scripts/verify_environment.py`.
3. Ensure no `.venv*`, `*.db`, raw/processed CSVs, or `.joblib` artifacts are committed.
4. Open a Pull Request using `.github/PULL_REQUEST_TEMPLATE.md`.

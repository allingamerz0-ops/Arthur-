$ErrorActionPreference = "Stop"

python -m pytest tests

Write-Host "Python unit checks passed."
Write-Host "Start the API with:"
Write-Host "uvicorn backend_python.app.main:app --host 0.0.0.0 --port 8000"
Write-Host "Then run:"
Write-Host "python testing_scripts/smoke_api.py http://localhost:8000"


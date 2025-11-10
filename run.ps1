Write-Host "Starting Candidate Sync API..." -ForegroundColor Green
uvicorn main:app --reload --host 0.0.0.0 --port 8000


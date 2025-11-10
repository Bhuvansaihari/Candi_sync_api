@echo off
echo Starting Candidate Sync API...
uvicorn main:app --reload --host 0.0.0.0 --port 8000


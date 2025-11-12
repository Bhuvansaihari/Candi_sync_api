# Candidate Sync API

FastAPI service that looks up candidates in SQL Server and propagates selected fields to the Supabase `auto_apply_cand` table.

## Quick Start

### 1. Install Dependencies

```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Windows CMD:
.venv\Scripts\activate.bat
# Linux/Mac:
source .venv/bin/activate

# Install packages
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file in the root directory with your credentials:

```env
SQLSERVER_CONNECTION_STRING=Driver={ODBC Driver 18 for SQL Server};Server=54.225.171.211;Database=TalentArbor;UID=bhuvansai;PWD=Rangam@2025;Encrypt=yes;TrustServerCertificate=yes;
SUPABASE_URL=https://dgmerpfdrhbbttdgwnkb.supabase.co
SUPABASE_SERVICE_KEY=your-service-role-key-here
SUPABASE_TABLE=auto_apply_cand
LOG_LEVEL=INFO
LOG_JSON=false
SQLSERVER_POOL_SIZE=20
SQLSERVER_MAX_OVERFLOW=10
CACHE_TTL_SECONDS=300
RATE_LIMIT_CANDIDATE_SYNC=10/minute
```

**Important for SSL Certificate:**
- For **ODBC Driver 18**: Use `TrustServerCertificate=yes` (as shown above) to trust the server certificate for development
- For **ODBC Driver 17**: You can use `TrustServerCertificate=no` or remove it
- For **production**, you should install the proper SSL certificate instead of using `TrustServerCertificate=yes`

**Important Notes:**
- Make sure you have the correct ODBC Driver installed. Check with:
  ```powershell
  Get-OdbcDriver | Where-Object {$_.Name -like "*SQL Server*"}
  ```
  Update the driver name in the connection string if needed (e.g., `ODBC Driver 18 for SQL Server`).
- `SQLSERVER_POOL_SIZE` controls how many connections are kept in the pool (default 15)
- `SQLSERVER_MAX_OVERFLOW` controls extra connections allowed beyond the pool size (default 5)
- `CACHE_TTL_SECONDS` controls how long candidate lookups stay in cache (default 300 seconds, set to 0 to disable)
- `RATE_LIMIT_CANDIDATE_SYNC` controls rate limiting for the candidate sync endpoint (default `10/minute`)
- Replace `SUPABASE_SERVICE_KEY` with your actual service role key (not the anon key) from Supabase Dashboard → Project Settings → API.

### 3. Run the API

**Option 1: Using the run script (Windows)**
```bash
# PowerShell
.\run.ps1

# or CMD
run.bat
```

**Option 2: Direct command**
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at: `http://localhost:8000`

### 4. Test the API

**Using curl:**
```bash
curl -X POST http://localhost:8000/candidate-sync ^
  -H "Content-Type: application/json" ^
  -d "{\"email\":\"test@example.com\"}"
```

**Using PowerShell:**
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/candidate-sync" `
  -Method POST `
  -ContentType "application/json" `
  -Body '{"email":"test@example.com"}'
```

**View API Documentation:**
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API Endpoints

### POST /candidate-sync

Synchronizes a candidate from SQL Server to Supabase.

**Request Body:**
```json
{
  "email": "candidate@example.com"
}
```

**Response (Success - 200):**
```json
{
  "success": true,
  "message": "Candidate synchronized successfully.",
  "data": {
    "candidate_id": 123,
    "first_name": "John",
    "last_name": "Doe",
    "email": "candidate@example.com",
    ...
  }
}
```

**Response (Not Found - 404):**
```json
{
  "detail": "We could not find an account with that email."
}
```

**Response (Multiple Accounts - 409):**
```json
{
  "detail": "Found multiple accounts with your email please contact the support team."
}
```

## Testing

Run the test suite:
```bash
pytest
```

## Requirements

- Python 3.11+
- ODBC Driver for SQL Server (17 or 18 recommended)
- Access to TalentArbor SQL Server database
- Supabase project with `auto_apply_cand` table

## Troubleshooting

### ODBC Driver Error
If you get an error about the ODBC driver not being found:
1. Install the Microsoft ODBC Driver for SQL Server
2. Check available drivers: `Get-OdbcDriver | Where-Object {$_.Name -like "*SQL Server*"}`
3. Update the driver name in your `.env` file

### SSL Certificate Error
If you get an error about "certificate chain was issued by an authority that is not trusted":
- For **ODBC Driver 18**: Change `TrustServerCertificate=no` to `TrustServerCertificate=yes` in your connection string
- For **ODBC Driver 17**: This error is less common, but you can also set `TrustServerCertificate=yes`
- **Note**: Using `TrustServerCertificate=yes` is acceptable for development but should be avoided in production

### Connection Timeout
If you experience connection timeouts:
- Check your SQL Server credentials and network connectivity
- Increase `SQLSERVER_CONNECT_TIMEOUT` and `SQLSERVER_QUERY_TIMEOUT` in `.env`

### Supabase Insert Errors
- Ensure you're using the **service_role** key (not anon key) for write operations
- Verify the `auto_apply_cand` table exists and has the correct schema
- Check Supabase logs for detailed error messages


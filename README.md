# LeetCode Contest Backend

A lightweight FastAPI backend that exposes only LeetCode contest metadata for a Google Apps Script leaderboard.

## What it does

- Detects the latest completed weekly contest
- Detects the latest completed biweekly contest
- Fetches contest metadata and problem slugs
- Caches contest results in `cache/contest_cache.json`
- Retries transient LeetCode failures with exponential backoff
- Returns clean JSON for Google Apps Script

## API

- `GET /` — service status
- `GET /health` — health check
- `GET /contest/latest` — latest completed contest across weekly/biweekly
- `GET /contest/weekly` — latest completed weekly contest
- `GET /contest/biweekly` — latest completed biweekly contest
- `GET /contest/{slug}` — metadata for a specific contest slug

## Response format for Google Apps Script

`GET /contest/latest` returns:

```json
{
  "title": "",
  "slug": "",
  "start_time": 0,
  "duration": 0,
  "end_time": 0,
  "problems": []
}
```

## Environment variables

- `CACHE_FILE` — cache file path
- `CACHE_TTL_SECONDS` — cache freshness window
- `REQUEST_TIMEOUT_SECONDS` — request timeout for LeetCode calls
- `RETRY_ATTEMPTS` — number of retry attempts
- `RETRY_BASE_DELAY_SECONDS` — initial retry delay
- `MAX_CONTEST_NUMBERS` — upper bound for search
- `CORS_ORIGINS` — comma-separated list of allowed origins

## Local development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --reload
```

## Tests

```bash
pytest
```

## Deployment

### Railway

- Push the repository to GitHub
- Create a new Railway service from the repo
- Railway will use the `Procfile` or the default `uvicorn` start command

### Render

- Create a new Web Service
- Use `pip install -r requirements.txt` as the build command
- Use `uvicorn app:app --host 0.0.0.0 --port $PORT` as the start command

### Fly.io

- Run `fly launch`
- Use the included `Dockerfile`
- Deploy without any code changes

## Notes

- The backend does not store user data.
- The backend does not require a database.
- Only GET endpoints are exposed.

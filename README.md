# PhilGEPS Bid Monitor

A lightweight FastAPI dashboard for public open tender listings. No database needed.

## Deploy to Vercel
Import this repository, use FastAPI framework detection and root directory '.', then set environment variable MONITOR_PASSWORD to a strong private password (for preview and production). Log in using username monitor and that password. Do not commit secrets. Deploy after reviewing the pull request.

Official guide: https://vercel.com/docs/frameworks/backend/fastapi

## Local
Create a virtual environment, run pip install -r requirements.txt, then uvicorn app:app --reload. Open http://127.0.0.1:8000. Local access is unauthenticated unless MONITOR_PASSWORD is set.

## Tests
Run python -m unittest discover -s tests.

## Scope and limitations
Search matches listing titles and agency names, with optional publication date filter. Sequential batches of at most 25 pages, duplicate removal, stop control, CSV/XLSX export. No fabricated sample data. ABC, descriptions, attachment extraction, database and scheduling are not implemented in this initial version. Listing access and pagination were inspected using web browsing; live Python and Vercel requests still need verification. The parser assumes seven listing columns based on the public bulletin board. Requests stop on disallowed robots.txt rules or source errors; review applicable terms and permission before use. Browser delay is not a distributed rate limiter: keep access restricted to trusted users, and do not run concurrent scans. If robots.txt cannot be retrieved except HTTP 404, the scraper fails closed. Do not bypass source access controls. For commercial use select an appropriate Vercel plan.

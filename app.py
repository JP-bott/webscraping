from pathlib import Path
from datetime import datetime, timedelta, timezone
from io import BytesIO
import csv
import io
import os
import secrets
import requests
from fastapi import FastAPI, Query, HTTPException, Depends
from fastapi.responses import HTMLResponse, StreamingResponse, Response
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel
from openpyxl import Workbook
from scraper import fetch_page, matches

app = FastAPI(title="PhilGEPS Bid Monitor")
security = HTTPBasic(auto_error=False)
def authorize(credentials: HTTPBasicCredentials = Depends(security)):
    password = os.getenv("MONITOR_PASSWORD")
    if not password and not os.getenv("VERCEL"):
        return
    if not password:
        raise HTTPException(503, "Configure MONITOR_PASSWORD before using this deployment.")
    if not credentials or not secrets.compare_digest(credentials.username.encode(), b"monitor") or not secrets.compare_digest(credentials.password.encode(), password.encode()):
        raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate":"Basic"})

@app.get("/", response_class=HTMLResponse, dependencies=[Depends(authorize)])
def home():
    return Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")

@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)

@app.get("/api/search", dependencies=[Depends(authorize)])
def search(page: int = Query(1, ge=1, le=1000), keywords: str = Query("", max_length=1000), days: int = Query(0, ge=0, le=365)):
    try:
        rows = fetch_page(page)
    except (requests.RequestException, ValueError) as exc:
        raise HTTPException(502, f"Page {page}: {exc}") from exc
    cutoff = datetime.now(timezone(timedelta(hours=8))).date() - timedelta(days=max(0,days-1))
    results = []
    for row in rows:
        if not matches(row, keywords):
            continue
        if days:
            try:
                if datetime.strptime(row["published"], "%d-%b-%Y").date() < cutoff:
                    continue
            except ValueError:
                continue
        results.append(row)
    return {"page":page,"scanned":len(rows),"results":results}

class Row(BaseModel):
    reference: str
    title: str
    mode: str
    classification: str
    agency: str
    published: str
    closing: str
    url: str

def safe(value):
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t","\r","\n")) else value

@app.post("/api/export/{kind}", dependencies=[Depends(authorize)])
def export(kind: str, rows: list[Row]):
    if len(rows) > 2000:
        raise HTTPException(400, "Export limited to 2000 rows.")
    fields = list(Row.model_fields)
    values = [[safe(getattr(r,k)) for k in fields] for r in rows]
    if kind == "xlsx":
        wb = Workbook()
        ws = wb.active
        ws.title = "Open tenders"
        ws.append(fields)
        for row in values:
            ws.append(row)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        for col, width in zip("ABCDEFGH",[15,65,35,25,50,18,25,70]):
            ws.column_dimensions[col].width = width
        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    elif kind == "csv":
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(fields)
        writer.writerows(values)
        buf = BytesIO(out.getvalue().encode("utf-8-sig"))
        media = "text/csv"
    else:
        raise HTTPException(404, "Unsupported format")
    return StreamingResponse(buf, media_type=media, headers={"Content-Disposition":f'attachment; filename="philgeps.{kind}"'})

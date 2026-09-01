"""Minimal web demo for Track 3 — audit a host via a live Telegraph miner."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.templating import Jinja2Templates

from src.prober import TLSProber
from src.telegraph_client import DEFAULT_MINER_BASE_URL, TelegraphClient

load_dotenv()

ROOT = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(ROOT / "templates"))

app = FastAPI(
    title="CertSentinel",
    description="Track 3 demo — TLS audit via Telegraph miners",
    version="0.2.1",
)


def _page(
    request: Request,
    *,
    miner_url: str,
    result=None,
    error=None,
    host: str | None = None,
    port: int | None = None,
):
    # Starlette modern API: TemplateResponse(request, name, context)
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "miner_url": miner_url,
            "result": result,
            "error": error,
            "host": host,
            "port": port,
        },
    )


@app.get("/health")
@app.head("/health")
async def health():
    return {
        "status": "ok",
        "app": "certsentinel-agent",
        "track": 3,
        "protocol": "telegraph",
        "consume_mode": os.getenv("TELEGRAPH_CONSUME_MODE", "engine_first"),
        "telegraph_engine_url": os.getenv(
            "TELEGRAPH_ENGINE_URL", "https://devnode.telegraphprotocol.com"
        ),
        "default_miner": os.getenv("MINER_BASE_URL", DEFAULT_MINER_BASE_URL),
    }


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return _page(
        request,
        miner_url=os.getenv("MINER_BASE_URL", DEFAULT_MINER_BASE_URL),
    )


@app.head("/")
async def index_head():
    """Render probes HEAD / on deploy; avoid 405 noise."""
    return PlainTextResponse("", status_code=200)


@app.post("/audit", response_class=HTMLResponse)
async def audit_form(
    request: Request,
    host: str = Form(...),
    port: int = Form(443),
    miner_url: str = Form(""),
):
    url = (miner_url or os.getenv("MINER_BASE_URL") or DEFAULT_MINER_BASE_URL).rstrip("/")
    error = None
    result = None
    try:
        telemetry = TLSProber(host=host.strip(), port=int(port)).probe_endpoint()
        diagnosis = await TelegraphClient(miner_base_url=url).diagnose_telemetry(telemetry)
        result = {"telemetry": telemetry, "diagnosis": diagnosis, "miner_url": url}
    except Exception as exc:
        error = str(exc)

    return _page(
        request,
        miner_url=url,
        result=result,
        error=error,
        host=host,
        port=port,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "webapp:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8080")),
        reload=False,
    )

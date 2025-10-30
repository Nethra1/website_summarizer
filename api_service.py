import base64
import logging
import os
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, HttpUrl

# Reuse existing summarization logic without modifying current modules
from website_summarizer import summarize_website


# ---------------------------
# Configuration and Logging
# ---------------------------
API_USERNAME = os.getenv("API_USERNAME")
API_PASSWORD = os.getenv("API_PASSWORD")

if not API_USERNAME or not API_PASSWORD:
    logging.warning(
        "API basic auth credentials are not set. Set API_USERNAME and API_PASSWORD for production."
    )

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger("api_service")


# ---------------------------
# Auth dependency (HTTP Basic)
# ---------------------------
def require_basic_auth(request: Request) -> None:
    auth_header: Optional[str] = request.headers.get("Authorization")
    if not API_USERNAME or not API_PASSWORD:
        # If credentials aren't configured, allow for local/dev use but warn.
        logger.debug("Skipping auth: credentials not configured")
        return

    if not auth_header or not auth_header.startswith("Basic "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
            headers={"WWW-Authenticate": "Basic"},
        )

    try:
        encoded = auth_header.split(" ", 1)[1]
        decoded = base64.b64decode(encoded).decode("utf-8")
        username, password = decoded.split(":", 1)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed credentials",
            headers={"WWW-Authenticate": "Basic"},
        )

    if username != API_USERNAME or password != API_PASSWORD:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )


# ---------------------------
# Schemas
# ---------------------------
class SummarizeRequest(BaseModel):
    url: HttpUrl


class SummarizeResponse(BaseModel):
    url: HttpUrl
    summary: str


# ---------------------------
# App
# ---------------------------
app = FastAPI(title="Website Summarizer API", version="1.0.0")

# CORS (tighten in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["*"],
)

# Thread pool for blocking work
executor = ThreadPoolExecutor(max_workers=int(os.getenv("WORKERS", "8")))


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/v1/summarize", response_model=SummarizeResponse)
def summarize(payload: SummarizeRequest, _: None = Depends(require_basic_auth)):
    url_str = str(payload.url)
    logger.info("Summarize request received", extra={"url": url_str})

    # Execute blocking summarization in a thread to avoid blocking the event loop
    future = executor.submit(summarize_website, url_str)
    try:
        summary: str = future.result()
    except Exception as exc:
        logger.exception("Summarization failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return SummarizeResponse(url=payload.url, summary=summary)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception):
    logger.exception("Unhandled error")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal Server Error", "detail": str(exc)},
    )


# Entrypoint for `uvicorn api_service:app --reload`
def get_app() -> FastAPI:
    return app



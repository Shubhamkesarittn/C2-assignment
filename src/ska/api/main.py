from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from ska.api.routes.ask import router as ask_router
from ska.config import get_settings
from ska.index.ingest import get_chroma_collection, ingest_documents


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    Path(settings.data_dir).mkdir(parents=True, exist_ok=True)
    try:
        col = get_chroma_collection(settings)
        if col.count() == 0:
            ingest_documents(settings)
    except Exception:
        ingest_documents(settings)
    yield


app = FastAPI(title="Secure Knowledge Assistant", version="1.0.0", lifespan=lifespan)
app.include_router(ask_router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


_DEMO_HTML = (Path(__file__).resolve().parent / "demo_page.html").read_text(encoding="utf-8")


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def demo_page() -> HTMLResponse:
    """Screenshot-friendly demo UI (answer + citation first)."""
    return HTMLResponse(_DEMO_HTML)


def run() -> None:
    import uvicorn

    settings = get_settings()
    uvicorn.run("ska.api.main:app", host=settings.host, port=settings.port, reload=False)
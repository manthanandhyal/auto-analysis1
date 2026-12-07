import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.dataset import router as dataset_router
from app.routes.reports import router as reports_router

# Load backend/.env if present (keeps API keys strictly server-side)
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

app = FastAPI(
    title="AutoInsight AI API",
    description="Backend API for CSV and Excel dataset ingestion, analysis, cleaning, visualization, AI insights, and PDF reporting.",
    version="2.0.0",
)

default_origins = [
    "https://auto-analysis1.vercel.app",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "http://[::1]:8080",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]
extra_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(dict.fromkeys(default_origins + extra_origins)),
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$|^https://[a-zA-Z0-9.-]+\.vercel\.app$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

app.include_router(dataset_router)
app.include_router(reports_router)


@app.get("/api/health")
@app.get("/health")
def health_check():
    """Verify the backend service is running."""
    return {"status": "ok"}

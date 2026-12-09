from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError, TimeoutError as DatabaseTimeout
from app.config import settings
from app.routers import api

app = FastAPI(title="Kopi Niaga API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.exception_handler(OperationalError)
@app.exception_handler(DatabaseTimeout)
async def database_unavailable(request, exc):
    return JSONResponse(
        status_code=503,
        content={"detail": "Database belum dapat diakses. Silakan coba lagi."},
    )

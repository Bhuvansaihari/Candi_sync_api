from __future__ import annotations

from contextlib import asynccontextmanager
import logging
import time

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from config import Settings, get_settings
from db.sql_server import SQLServerRepository
from db.supabase import SupabaseRepository
from logger import setup_logging
from schemas import CandidateContact, CandidateSyncRequest, CandidateSyncResponse
from services.cache import TTLCache
from services.candidate_sync import (
    CandidateNotFoundError,
    MultipleCandidatesFoundError,
    sync_candidate_by_email,
)

settings = get_settings()
limiter = Limiter(key_func=get_remote_address, default_limits=[settings.rate_limit_candidate_sync])


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(settings.log_level, settings.log_json)

    app.state.settings = settings
    app.state.sql_repo = SQLServerRepository(
        settings.sqlserver_connection_string.get_secret_value(),
        connect_timeout=settings.sqlserver_connect_timeout,
        query_timeout=settings.sqlserver_query_timeout,
        pool_size=settings.sqlserver_pool_size,
        max_overflow=settings.sqlserver_max_overflow,
    )
    app.state.supabase_repo = SupabaseRepository(
        settings.supabase_url,
        settings.supabase_service_key.get_secret_value(),
        settings.supabase_table,
    )
    app.state.cache = TTLCache(ttl_seconds=settings.cache_ttl_seconds)
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    
    # Configure CORS after settings are loaded
    configure_cors(app, settings)

    yield


app = FastAPI(title="Candidate Sync API", version="1.0.0", lifespan=lifespan)
app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)


def configure_cors(app: FastAPI, settings: Settings) -> None:
    if settings.allowed_origins:
        origins = [origin.strip() for origin in settings.allowed_origins.split(",") if origin.strip()]
        if origins:
            app.add_middleware(
                CORSMiddleware,
                allow_origins=origins,
                allow_credentials=True,
                allow_methods=["*"],
                allow_headers=["*"],
            )




def get_sql_repo(request: Request) -> SQLServerRepository:
    return request.app.state.sql_repo


def get_supabase_repo(request: Request) -> SupabaseRepository:
    return request.app.state.supabase_repo


def get_cache(request: Request) -> TTLCache:
    return request.app.state.cache


@app.middleware("http")
async def add_timing_header(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration = time.perf_counter() - start
    response.headers["X-Process-Time"] = f"{duration:.6f}"
    return response


@app.post(
    "/candidate-sync",
    response_model=CandidateSyncResponse,
    status_code=status.HTTP_200_OK,
)
async def sync_candidate(
    request: Request,
    payload: CandidateSyncRequest,
    sql_repo: SQLServerRepository = Depends(get_sql_repo),
    supabase_repo: SupabaseRepository = Depends(get_supabase_repo),
    cache: TTLCache = Depends(get_cache),
) -> CandidateSyncResponse:
    logger = logging.getLogger("candidate-sync")

    try:
        candidate: CandidateContact = await sync_candidate_by_email(
            payload.email,
            sql_repo,
            supabase_repo,
            cache,
        )
        logger.info("Candidate sync succeeded", extra={"email": payload.email})
        return CandidateSyncResponse(
            success=True,
            message="Candidate synchronized successfully.",
            data=candidate,
        )
    except CandidateNotFoundError:
        logger.info("Candidate not found", extra={"email": payload.email})
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="We could not find an account with that email.",
        )
    except MultipleCandidatesFoundError:
        logger.warning("Multiple candidate records found", extra={"email": payload.email})
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Found multiple accounts with your email please contact the support team.",
        )
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception("Candidate sync failed", extra={"email": payload.email})
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to process your request at this time.",
        ) from exc


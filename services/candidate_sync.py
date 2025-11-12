from __future__ import annotations

import asyncio
import logging
from hashlib import md5
from typing import Optional

from db.sql_server import SQLServerRepository
from db.supabase import SupabaseRepository, serialize_candidate
from schemas import CandidateContact
from services.cache import TTLCache

logger = logging.getLogger(__name__)


class CandidateNotFoundError(Exception):
    pass


class MultipleCandidatesFoundError(Exception):
    pass


def _cache_key(email: str) -> str:
    return md5(email.lower().encode("utf-8")).hexdigest()


async def sync_candidate_by_email(
    email: str,
    sql_repo: SQLServerRepository,
    supabase_repo: SupabaseRepository,
    cache: Optional[TTLCache] = None,
) -> CandidateContact:
    """Lookup candidate in SQL Server and persist to Supabase."""

    if cache:
        cached = cache.get(_cache_key(email))
        if cached:
            logger.debug("Serving candidate from cache", extra={"email": email})
            return cached

    records = await asyncio.to_thread(sql_repo.fetch_candidates_by_email, email)
    if not records:
        logger.info("No candidate record found for email", extra={"email": email})
        raise CandidateNotFoundError(f"No candidate found for {email}")
    if len(records) > 1:
        logger.warning(
            "Multiple candidate records found for email",
            extra={"email": email, "count": len(records)},
        )
        raise MultipleCandidatesFoundError(f"Multiple candidates found for {email}")

    candidate = records[0]
    payload = serialize_candidate(
        candidate_id=candidate.candidate_id,
        first_name=candidate.first_name,
        last_name=candidate.last_name,
        email=email,
        password=candidate.password,
        birth_date=candidate.birth_date,
        ssn=candidate.ssn,
        over_18_age=candidate.over_18_age,
        mobile=candidate.mobile,
        home=candidate.home,
        work=candidate.work,
        work_ext=candidate.work_ext,
        relocation=candidate.relocation,
    )

    await asyncio.to_thread(supabase_repo.upsert_candidate, payload)

    result = CandidateContact(
        candidate_id=candidate.candidate_id,
        first_name=candidate.first_name,
        last_name=candidate.last_name,
        email=email,
        password=candidate.password,
        birth_date=candidate.birth_date,
        ssn=candidate.ssn,
        over_18_age=candidate.over_18_age,
        mobile=candidate.mobile,
        home=candidate.home,
        work=candidate.work,
        work_ext=candidate.work_ext,
        relocation=candidate.relocation,
    )

    if cache:
        cache.set(_cache_key(email), result)

    return result

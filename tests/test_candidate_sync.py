from datetime import date
from typing import Any, Dict, List

import pytest

from db.sql_server import CandidateRecord
from services.candidate_sync import (
    CandidateNotFoundError,
    MultipleCandidatesFoundError,
    sync_candidate_by_email,
)


class DummySQLRepo:
    def __init__(self, records: List[CandidateRecord]) -> None:
        self._records = records
        self.fetch_count = 0

    def fetch_candidates_by_email(self, email: str) -> List[CandidateRecord]:
        self.fetch_count += 1
        return self._records


class DummySupabaseRepo:
    def __init__(self) -> None:
        self.upserts: List[Dict[str, Any]] = []

    def upsert_candidate(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        self.upserts.append(payload)
        return payload


class DummyCache:
    def __init__(self) -> None:
        self.store: Dict[str, Any] = {}

    def get(self, key: str):
        return self.store.get(key)

    def set(self, key: str, value: Any):
        self.store[key] = value


@pytest.fixture(autouse=True)
def patch_to_thread(monkeypatch: pytest.MonkeyPatch) -> None:
    async def immediate(func, *args, **kwargs):
        return func(*args, **kwargs)

    monkeypatch.setattr("services.candidate_sync.asyncio.to_thread", immediate)


@pytest.mark.asyncio
async def test_sync_candidate_success() -> None:
    record = CandidateRecord(
        candidate_id=1,
        first_name="John",
        last_name="Doe",
        email="john@example.com",
        password="secret",
        birth_date=date(1990, 1, 1),
        ssn="123-45-6789",
        over_18_age=True,
        mobile="1234567890",
        home=None,
        work=None,
        work_ext=None,
        relocation=True,
    )
    sql_repo = DummySQLRepo([record])
    supabase_repo = DummySupabaseRepo()
    cache = DummyCache()

    result = await sync_candidate_by_email("john@example.com", sql_repo, supabase_repo, cache)

    assert result.email == "john@example.com"
    assert len(supabase_repo.upserts) == 1
    inserted = supabase_repo.upserts[0]
    assert inserted["cand_id"] == 1  # Should match CandidateID from SQL Server
    assert inserted["email"] == "john@example.com"
    assert inserted["relocation"] is True
    assert inserted["first_name"] == "John"


@pytest.mark.asyncio
async def test_sync_candidate_not_found() -> None:
    sql_repo = DummySQLRepo([])
    supabase_repo = DummySupabaseRepo()
    cache = DummyCache()

    with pytest.raises(CandidateNotFoundError):
        await sync_candidate_by_email("missing@example.com", sql_repo, supabase_repo, cache)


@pytest.mark.asyncio
async def test_sync_candidate_multiple_found() -> None:
    record = CandidateRecord(
        candidate_id=1,
        first_name="John",
        last_name="Doe",
        email="john@example.com",
        password=None,
        birth_date=None,
        ssn=None,
        over_18_age=None,
        mobile=None,
        home=None,
        work=None,
        work_ext=None,
        relocation=None,
    )
    sql_repo = DummySQLRepo([record, record])
    supabase_repo = DummySupabaseRepo()
    cache = DummyCache()

    with pytest.raises(MultipleCandidatesFoundError):
        await sync_candidate_by_email("john@example.com", sql_repo, supabase_repo, cache)


@pytest.mark.asyncio
async def test_sync_candidate_uses_cache() -> None:
    record = CandidateRecord(
        candidate_id=1,
        first_name="Jane",
        last_name="Smith",
        email="jane@example.com",
        password=None,
        birth_date=None,
        ssn=None,
        over_18_age=True,
        mobile=None,
        home=None,
        work=None,
        work_ext=None,
        relocation=False,
    )
    sql_repo = DummySQLRepo([record])
    supabase_repo = DummySupabaseRepo()
    cache = DummyCache()

    await sync_candidate_by_email("jane@example.com", sql_repo, supabase_repo, cache)
    assert sql_repo.fetch_count == 1

    # Second call should hit cache and not increment fetch count
    await sync_candidate_by_email("jane@example.com", sql_repo, supabase_repo, cache)
    assert sql_repo.fetch_count == 1


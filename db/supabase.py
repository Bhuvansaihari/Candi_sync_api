from __future__ import annotations

from datetime import date
from typing import Any, Dict, Optional

from supabase import Client, create_client


class SupabaseRepository:
    """Repository responsible for writing candidate data into Supabase."""

    def __init__(self, url: str, service_key: str, table: str = "auto_apply_cand") -> None:
        self._client: Client = create_client(url, service_key)
        self._table = table

    def upsert_candidate(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        response = (
            self._client.table(self._table)
            .upsert(payload, on_conflict="cand_id")
            .execute()
        )
        if response.data:
            return response.data[0]
        return {}


def serialize_candidate(
    *,
    candidate_id: int,
    first_name: Optional[str],
    last_name: Optional[str],
    email: str,
    password: Optional[str],
    birth_date: Optional[date],
    ssn: Optional[str],
    over_18_age: Optional[bool],
    mobile: Optional[str],
    home: Optional[str],
    work: Optional[str],
    work_ext: Optional[str],
    relocation: Optional[bool],
) -> Dict[str, Any]:
    """Prepare a dictionary suitable for Supabase insertion.
    
    Note: cand_id is set from SQL Server's CandidateID to preserve the original ID.
    The upsert is based on email (unique constraint).
    """

    return {
        "cand_id": candidate_id,  # Use CandidateID from SQL Server
        "first_name": first_name or "",
        "last_name": last_name or "",
        "email": email,
        "password": password or "",
        "birth_date": birth_date.isoformat() if birth_date else None,
        "ssn": ssn,
        "over_18_age": over_18_age,
        "mobile": mobile,
        "home": home,
        "work": work,
        "work_ext": work_ext,
        "relocation": relocation,
    }

